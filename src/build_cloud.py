import re,shutil
s=open('index.html',encoding='utf8').read()
def r(a,b):
    global s
    assert s.count(a)==1,(s.count(a),a[:90]); s=s.replace(a,b)
r('</style>','''#gate{direction:rtl;text-align:right;min-height:100vh;background:var(--top);padding:max(6vh,24px) 16px 40px}.gb{max-width:440px;margin:auto}.gb h1{color:#fff;font-size:30px;margin-bottom:18px}.gf{background:var(--card);border-radius:18px;padding:24px;display:grid;gap:14px}.gf input[dir=ltr]{text-align:left}.gf input[readonly]{background:var(--soft)}.gok{background:var(--soft);border-radius:10px;padding:10px 14px}.gp{color:#cfe6ea;font-size:14px;margin-top:16px}
</style>''')
r('<div class="top">','<div id="gate" hidden></div>\n<div class="top" hidden>');r('<div class="app" id="app">','<div class="app" id="app" hidden>')
r('<div id="v-set" hidden>','''<div id="v-set" hidden>
 <section><div class="sh"><h2>החשבון שלי</h2></div><p><bdi id="acct"></bdi></p><div class="row" style="margin-top:10px"><button id="outb">יציאה</button><button id="pwb">שינוי סיסמה</button><button class="t" id="delb">מחיקת החשבון</button></div></section>''')
s=re.sub(r'<footer class="sm".*?</footer>','<footer class="sm" style="border-top:1px solid var(--line);margin-top:40px;padding-top:14px">הנתונים נשמרים בשרת בחשבון שלך. קובצי בנק ואשראי נקראים במכשיר, ורק התנועות שאישרת נשמרות.</footer>',s)
s=s.replace('הנתונים נשמרים במכשיר בלבד.">','כניסה עם מייל וסיסמה מכל מחשב.">')
s=re.sub(r"<script>\nif\(location.protocol=='https:'.*?</script>\n",'',s,flags=re.S)
a=s.index("const tok=new URLSearchParams");b=s.index("listen();return chain}")+len("listen();return chain}")
s=s[:a]+"function keep(w,old){const p=cloud.push(w,old);listen();return p}"+s[b:]
r("(local[c]??={})[id]=v;return keep()}","const o=local[c]?.[id];(local[c]??={})[id]=v;return keep([[c,id,v]],[[c,id,o]])}")
r("delete local[c]?.[id];return keep()}","const o=local[c]?.[id];delete local[c]?.[id];return keep([[c,id,null]],[[c,id,o]])}")
r("if(local){for(const[c,id,v]of jobs)if(v)","if(local){const old=jobs.map(([c,id])=>[c,id,local[c]?.[id]]);for(const[c,id,v]of jobs)if(v)")
r("try{await keep();return jobs.length}catch{toast('הנתונים לא נשמרו במכשיר');return 0}","try{await keep(jobs,old);return jobs.length}catch(e){if(e.text)toast('לא נשמר. '+e.text);return 0}")
r("toast(e?.code=='file'?","if(e?.code!='signed_out')toast(e?.code=='cloud'?'לא נשמר. '+(e.text||'נסה שוב'):e?.code=='file'?")
a=s.index("if(!window.claude?.use){");b=s.index("})();\n}",a)
s=s[:a]+"try{cloud.email=(await cloud.call('me')).email}catch(e){return cloud.gate('login',e.code=='signed_out'?'':MSG[e.code]||MSG.net)}await cloud.start()\n"+s[b:]
r("\ntry{skip","\ntry{skip") if s.count("\ntry{skip")==1 else None
r("defDate();draw();\n(async",open('src/cloud.js',encoding='utf8').read()+"defDate();draw();\n(async")
open('cloud/public/index.html','w',encoding='utf8').write(s)
for f in('icon-192.png','icon-512.png','manifest.webmanifest'):shutil.copy(f,'cloud/public/')
