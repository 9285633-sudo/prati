// Accounts and per-account storage for the home budget app (Cloudflare Worker + D1).
// The browser stretches the password (PBKDF2, 600,000 rounds) and sends only the result;
// the server stores a salted hash of that result, never the password.
const SCHEMA = [
  `CREATE TABLE IF NOT EXISTS users(id TEXT PRIMARY KEY, email TEXT NOT NULL UNIQUE, salt TEXT NOT NULL, hash TEXT NOT NULL, rev INTEGER NOT NULL DEFAULT 0, created INTEGER NOT NULL)`,
  `CREATE TABLE IF NOT EXISTS sessions(id TEXT PRIMARY KEY, uid TEXT NOT NULL, expires INTEGER NOT NULL)`,
  `CREATE INDEX IF NOT EXISTS sessions_uid ON sessions(uid)`,
  `CREATE TABLE IF NOT EXISTS codes(email TEXT NOT NULL, kind TEXT NOT NULL, hash TEXT NOT NULL, salt TEXT, pass TEXT, tries INTEGER NOT NULL DEFAULT 0, expires INTEGER NOT NULL, PRIMARY KEY(email, kind))`,
  `CREATE TABLE IF NOT EXISTS limits(k TEXT PRIMARY KEY, n INTEGER NOT NULL, expires INTEGER NOT NULL)`,
  `CREATE TABLE IF NOT EXISTS docs(uid TEXT NOT NULL, c TEXT NOT NULL, id TEXT NOT NULL, v TEXT, rev INTEGER NOT NULL, PRIMARY KEY(uid, c, id)) WITHOUT ROWID`,
  `CREATE INDEX IF NOT EXISTS docs_rev ON docs(uid, rev)`,
];
const MIN = 60e3, HOUR = 60 * MIN, DAY = 24 * HOUR;
const hex = b => [...new Uint8Array(b)].map(x => x.toString(16).padStart(2, '0')).join('');
const rnd = n => hex(crypto.getRandomValues(new Uint8Array(n)));
const sha = async s => hex(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(s)));
const same = (a, b) => { let d = a.length ^ b.length; for (let i = 0; i < a.length; i++) d |= a.charCodeAt(i) ^ b.charCodeAt(i % b.length || 0); return d === 0; };
class Err extends Error { constructor(status, code) { super(code); this.status = status; } }
const json = (o, status = 200, h = {}) => new Response(typeof o == 'string' ? o : JSON.stringify(o), { status, headers: { 'content-type': 'application/json; charset=utf-8', 'cache-control': 'no-store', 'x-content-type-options': 'nosniff', ...h } });

let ready;
const init = db => ready ??= db.batch(SCHEMA.map(s => db.prepare(s))).catch(e => { ready = null; throw e; });

// Counts an attempt; refuses once the allowance for the window is used up.
async function limit(db, k, max, ms) {
  const now = Date.now(), r = await db.prepare(`INSERT INTO limits(k,n,expires) VALUES(?1,1,?2) ON CONFLICT(k) DO UPDATE SET n=CASE WHEN expires<?3 THEN 1 ELSE n+1 END, expires=CASE WHEN expires<?3 THEN ?2 ELSE expires END RETURNING n`).bind(k, now + ms, now).first();
  if (r.n > max) throw new Err(429, 'too_many');
}
const email = v => { v = String(v ?? '').trim().toLowerCase(); if (v.length > 200 || !/^[^\s@<>"',;:\\]+@[^\s@<>"',;:\\]+\.[^\s@<>"',;:\\]{2,}$/.test(v)) throw new Err(400, 'bad_email'); return v; };
const key = v => { if (!/^[0-9a-f]{64}$/.test(v)) throw new Err(400, 'bad_request'); return v; };

async function mail(env, to, subject, lines) {
  const text = lines.join('\n\n'), html = `<div dir="rtl" style="font:16px/1.6 Arial,sans-serif;text-align:right">${lines.map(l => `<p>${/^\d{6}$/.test(l) ? `<b style="font-size:30px;letter-spacing:4px">${l}</b>` : l}</p>`).join('')}</div>`;
  const name = 'ניהול תקציב הבית', from = env.MAIL_FROM;
  let url, h, body;
  if (env.BREVO_KEY) { url = 'https://api.brevo.com/v3/smtp/email'; h = { 'api-key': env.BREVO_KEY }; body = { sender: { name, email: from }, to: [{ email: to }], subject, textContent: text, htmlContent: html }; }
  else { url = 'https://api.resend.com/emails'; h = { authorization: 'Bearer ' + env.RESEND_KEY }; body = { from: `${name} <${from}>`, to: [to], subject, text, html }; }
  const r = await fetch(env.MAIL_TEST_URL || url, { method: 'POST', headers: { ...h, 'content-type': 'application/json' }, body: JSON.stringify(body) });
  if (!r.ok) { console.error('mail failed', r.status, (await r.text()).slice(0, 300)); throw new Err(502, 'mail_failed'); }
}
const mailOn = env => !!(env.MAIL_FROM && (env.BREVO_KEY || env.RESEND_KEY));

async function sendCode(env, db, to, kind, extra = {}) {
  const code = String(crypto.getRandomValues(new Uint32Array(1))[0] % 1e6).padStart(6, '0');
  await db.prepare(`INSERT INTO codes(email,kind,hash,salt,pass,tries,expires) VALUES(?,?,?,?,?,0,?) ON CONFLICT(email,kind) DO UPDATE SET hash=excluded.hash,salt=excluded.salt,pass=excluded.pass,tries=0,expires=excluded.expires`).bind(to, kind, await sha(to + kind + code), extra.salt ?? null, extra.pass ?? null, Date.now() + 15 * MIN).run();
  await mail(env, to, kind == 'new' ? 'קוד לאימות המייל' : 'קוד לאיפוס הסיסמה', ['שלום,', kind == 'new' ? 'הקוד להשלמת ההרשמה:' : 'הקוד לאיפוס הסיסמה:', code, 'הקוד תקף ל-15 דקות. אין למסור אותו לאיש.', 'אם לא ביקשת קוד, אפשר להתעלם מהודעה זו.']);
}
async function useCode(db, e, kind, code) {
  const r = await db.prepare(`UPDATE codes SET tries=tries+1 WHERE email=? AND kind=? AND expires>? AND tries<5 RETURNING *`).bind(e, kind, Date.now()).first();
  if (!r || !same(r.hash, await sha(e + kind + String(code ?? '').trim()))) throw new Err(400, 'bad_code');
  const d = await db.prepare(`DELETE FROM codes WHERE email=? AND kind=? AND hash=?`).bind(e, kind, r.hash).run();
  if (!d.meta.changes) throw new Err(400, 'bad_code');
  return r;
}
async function session(db, uid, stay, secure) {
  const t = rnd(32), ms = stay ? 60 * DAY : 12 * HOUR;
  await db.batch([db.prepare(`DELETE FROM sessions WHERE expires<?`).bind(Date.now()), db.prepare(`DELETE FROM limits WHERE expires<?`).bind(Date.now()), db.prepare(`DELETE FROM codes WHERE expires<?`).bind(Date.now()), db.prepare(`INSERT INTO sessions(id,uid,expires) VALUES(?,?,?)`).bind(await sha(t), uid, Date.now() + ms)]);
  return `sid=${t}; Path=/; HttpOnly; SameSite=Strict${secure ? '; Secure' : ''}${stay ? `; Max-Age=${ms / 1000}` : ''}`;
}
const token = req => /(?:^|; )sid=([0-9a-f]{64})/.exec(req.headers.get('cookie') || '')?.[1];
async function who(req, db) {
  const t = token(req), u = t && await db.prepare(`SELECT u.id,u.email,u.salt,u.hash,u.rev FROM sessions s JOIN users u ON u.id=s.uid WHERE s.id=? AND s.expires>?`).bind(await sha(t), Date.now()).first();
  if (!u) throw new Err(401, 'signed_out');
  return u;
}
async function checkPass(db, u, k) { await limit(db, 'pass:' + u.id, 10, 15 * MIN); if (!same(u.hash, await sha(u.salt + key(k)))) throw new Err(400, 'bad_login'); }

async function api(req, env, url) {
  const db = env.DB, path = url.pathname.slice(5), secure = url.protocol == 'https:';
  await init(db);
  const ip = await sha('ip' + (req.headers.get('cf-connecting-ip') || ''));
  if (req.method == 'GET') {
    if (path == 'me') { const u = await who(req, db); return json({ email: u.email }); }
    if (path == 'data') {
      const u = await who(req, db), since = Math.max(0, parseInt(url.searchParams.get('since')) || 0);
      if (since && since >= u.rev) return json({ rev: u.rev, docs: [] });
      const { results } = await db.prepare(since ? `SELECT c,id,v FROM docs WHERE uid=? AND rev>? AND rev<=?` : `SELECT c,id,v FROM docs WHERE uid=? AND rev>? AND rev<=? AND v IS NOT NULL`).bind(u.id, since, u.rev).all();
      return json(`{"rev":${u.rev},"docs":[${results.map(r => `["${r.c}","${r.id}",${r.v ?? 'null'}]`).join(',')}]}`);
    }
    throw new Err(404, 'not_found');
  }
  if (req.method != 'POST') throw new Err(405, 'bad_request');
  // Only this site's own page may post.
  if (req.headers.get('x-budget') != '1' || (req.headers.get('origin') && req.headers.get('origin') != url.origin)) throw new Err(403, 'bad_request');
  if (+(req.headers.get('content-length') || 0) > 15e5) throw new Err(413, 'too_big');
  const raw = await req.text(); if (raw.length > 15e5) throw new Err(413, 'too_big');
  let b; try { b = JSON.parse(raw || '{}'); } catch { throw new Err(400, 'bad_request'); }
  if (!b || typeof b != 'object') throw new Err(400, 'bad_request');

  if (path == 'login') {
    const e = email(b.email); key(b.key);
    await limit(db, 'login-ip:' + ip, 60, 15 * MIN); await limit(db, 'login:' + e + ':' + ip, 10, 15 * MIN); await limit(db, 'login-all:' + e, 100, HOUR);
    const u = await db.prepare(`SELECT id,salt,hash FROM users WHERE email=?`).bind(e).first();
    if (!same(await sha((u?.salt ?? 'x') + b.key), u?.hash ?? 'x'.repeat(64))) throw new Err(400, 'bad_login');
    return json({ email: e }, 200, { 'set-cookie': await session(db, u.id, b.stay === true, secure) });
  }
  if (path == 'register') {
    if (!env.INVITE_CODE || !mailOn(env)) throw new Err(503, 'closed');
    const e = email(b.email); key(b.key);
    await limit(db, 'reg-ip:' + ip, 20, HOUR);
    if (!same(await sha(String(b.invite ?? '').trim()), await sha(env.INVITE_CODE.trim()))) throw new Err(400, 'bad_invite');
    await limit(db, 'mail:' + e, 4, HOUR); await limit(db, 'mail-day', 250, DAY);
    // The answer is the same whether or not the address already has an account.
    if (await db.prepare(`SELECT 1 FROM users WHERE email=?`).bind(e).first()) await mail(env, e, 'כבר קיים חשבון', ['שלום,', 'התקבלה בקשה להרשמה עם כתובת המייל הזו, אבל כבר יש לך חשבון.', 'אפשר להיכנס עם הסיסמה הקיימת, או לבחור "שכחתי סיסמה" במסך הכניסה.']);
    else { const salt = rnd(16); await sendCode(env, db, e, 'new', { salt, pass: await sha(salt + b.key) }); }
    return json({ ok: true });
  }
  if (path == 'verify') {
    const e = email(b.email); await limit(db, 'code-ip:' + ip, 40, HOUR);
    const r = await useCode(db, e, 'new', b.code), id = rnd(16);
    try { await db.prepare(`INSERT INTO users(id,email,salt,hash,created) VALUES(?,?,?,?,?)`).bind(id, e, r.salt, r.pass, Date.now()).run(); } catch { throw new Err(400, 'bad_code'); }
    return json({ email: e }, 200, { 'set-cookie': await session(db, id, b.stay === true, secure) });
  }
  if (path == 'forgot') {
    if (!mailOn(env)) throw new Err(503, 'closed');
    const e = email(b.email); await limit(db, 'forgot-ip:' + ip, 20, HOUR); await limit(db, 'mail:' + e, 4, HOUR);
    if (await db.prepare(`SELECT 1 FROM users WHERE email=?`).bind(e).first()) { await limit(db, 'mail-day', 250, DAY); await sendCode(env, db, e, 'reset'); }
    return json({ ok: true });
  }
  if (path == 'reset') {
    const e = email(b.email); key(b.key); await limit(db, 'code-ip:' + ip, 40, HOUR);
    await useCode(db, e, 'reset', b.code);
    const u = await db.prepare(`SELECT id FROM users WHERE email=?`).bind(e).first(), salt = rnd(16); if (!u) throw new Err(400, 'bad_code');
    await db.batch([db.prepare(`UPDATE users SET salt=?,hash=? WHERE id=?`).bind(salt, await sha(salt + b.key), u.id), db.prepare(`DELETE FROM sessions WHERE uid=?`).bind(u.id)]);
    return json({ email: e }, 200, { 'set-cookie': await session(db, u.id, b.stay === true, secure) });
  }
  if (path == 'logout') {
    const t = token(req); if (t) await db.prepare(`DELETE FROM sessions WHERE id=?`).bind(await sha(t)).run();
    return json({ ok: true }, 200, { 'set-cookie': `sid=; Path=/; HttpOnly; SameSite=Strict${secure ? '; Secure' : ''}; Max-Age=0` });
  }
  const u = await who(req, db);
  if (path == 'data') {
    if (!Array.isArray(b.writes) || !b.writes.length || b.writes.length > 1000) throw new Err(400, 'bad_request');
    const seen = new Map;
    for (const w of b.writes) {
      const [c, id, v] = Array.isArray(w) ? w : [];
      if (typeof c != 'string' || typeof id != 'string' || !/^[a-z]+(\/[\w-]+){0,2}$/.test(c) || c.length > 60 || !/^[\w-]{1,80}$/.test(id) || !(v === null || (typeof v == 'object' && !Array.isArray(v)))) throw new Err(400, 'bad_request');
      const s = v === null ? null : JSON.stringify(v); if (s && s.length > 4e5) throw new Err(413, 'too_big');
      seen.set(c + ' ' + id, [c, id, s]);
    }
    if (seen.size > 40 || Math.random() < .03) { const n = await db.prepare(`SELECT COUNT(*) n, COALESCE(SUM(LENGTH(v)),0) z FROM docs WHERE uid=?`).bind(u.id).first(); if (n.n + seen.size > 40000 || n.z + raw.length > 15e6) throw new Err(507, 'full'); }
    const [r] = await db.batch([
      db.prepare(`UPDATE users SET rev=rev+1 WHERE id=? RETURNING rev`).bind(u.id),
      db.prepare(`INSERT INTO docs(uid,c,id,v,rev) SELECT ?1, json_extract(value,'$[0]'), json_extract(value,'$[1]'), json_extract(value,'$[2]'), (SELECT rev FROM users WHERE id=?1) FROM json_each(?2) WHERE true ON CONFLICT(uid,c,id) DO UPDATE SET v=excluded.v, rev=excluded.rev`).bind(u.id, JSON.stringify([...seen.values()])),
    ]);
    return json({ rev: r.results[0].rev });
  }
  if (path == 'password') {
    key(b.next); await checkPass(db, u, b.key); const salt = rnd(16);
    await db.batch([db.prepare(`UPDATE users SET salt=?,hash=? WHERE id=?`).bind(salt, await sha(salt + b.next), u.id), db.prepare(`DELETE FROM sessions WHERE uid=? AND id<>?`).bind(u.id, await sha(token(req)))]);
    return json({ ok: true });
  }
  if (path == 'delete') {
    await checkPass(db, u, b.key);
    await db.batch(['docs', 'sessions'].map(t => db.prepare(`DELETE FROM ${t} WHERE uid=?`).bind(u.id)).concat(db.prepare(`DELETE FROM codes WHERE email=?`).bind(u.email), db.prepare(`DELETE FROM users WHERE id=?`).bind(u.id)));
    return json({ ok: true });
  }
  throw new Err(404, 'not_found');
}
export default {
  async fetch(req, env) {
    const url = new URL(req.url);
    if (!url.pathname.startsWith('/api/')) return env.ASSETS.fetch(req);
    try { return await api(req, env, url); }
    catch (e) { if (e instanceof Err) return json({ error: e.message }, e.status); console.error(e?.stack || e); return json({ error: 'server' }, 500); }
  },
};
