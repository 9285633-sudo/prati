const C='budget-v1',F=['./','manifest.webmanifest','icon-192.png','icon-512.png'];
self.addEventListener('install',e=>e.waitUntil(caches.open(C).then(c=>c.addAll(F)).then(()=>self.skipWaiting())));
self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x.startsWith('budget-')&&x!=C).map(x=>caches.delete(x)))).then(()=>self.clients.claim())));
// The newest page when online, the saved one when offline. Only the real page is ever saved, not an error or a block page.
self.addEventListener('fetch',e=>{const r=e.request;if(r.method!='GET'||!r.url.startsWith(self.registration.scope))return;
 if(r.mode=='navigate')e.respondWith((async()=>{const c=await caches.open(C);try{const n=await fetch(r);if(n.ok&&(await n.clone().text()).includes("'budget-app'"))await c.put('./',n.clone());return n}catch{return await c.match('./')||Response.error()}})());
 else e.respondWith(caches.match(r).then(m=>m||fetch(r)))});
