import json
s=open('windows/Budget/app/budget.html',encoding='utf8').read()
def r(a,b):
    global s
    assert s.count(a)==1,(s.count(a),a); s=s.replace(a,b)
r('</head>','<meta name="description" content="כלי חינמי לניהול תקציב הבית: תכנון הקצבות, רישום הכנסות והוצאות ומאזן חודשי ושנתי. הנתונים נשמרים במכשיר בלבד."><meta name="theme-color" content="#0b4a57"><link rel="manifest" href="manifest.webmanifest"><link rel="icon" href="icon-192.png"><link rel="apple-touch-icon" href="icon-192.png"></head>')
r('</main>','</main><footer class="sm" style="border-top:1px solid var(--line);margin-top:40px;padding-top:14px">הנתונים נשמרים בדפדפן שבמכשיר זה ואינם נשלחים לשום שרת, אלא אם הפעלת בעצמך סנכרון למאגר פרטי שלך. כדאי לשמור גיבוי מדי פעם מתוך ההגדרות.</footer>')
r('</body>','''<script>
if(location.protocol=='https:'||location.hostname=='localhost'){if('serviceWorker' in navigator)navigator.serviceWorker.register('sw.js').catch(()=>{});document.addEventListener('submit',()=>navigator.storage?.persist?.().catch(()=>{}),{once:true})}
</script>
</body>''')
open('index.html','w',encoding='utf8').write(s)
open('manifest.webmanifest','w',encoding='utf8').write(json.dumps({"name":"ניהול תקציב הבית","short_name":"תקציב הבית","lang":"he","dir":"rtl","start_url":"./","scope":"./","display":"standalone","background_color":"#ffffff","theme_color":"#0b4a57","shortcuts":[{"name":"רישום מהיר","url":"./#quick"}],"icons":[{"src":f"icon-{n}.png","sizes":f"{n}x{n}","type":"image/png","purpose":p} for n in(192,512) for p in('any','maskable')]},ensure_ascii=False,indent=1))
open('sw.js','w',encoding='utf8').write('''const C='budget-v1',F=['./','manifest.webmanifest','icon-192.png','icon-512.png'];
self.addEventListener('install',e=>e.waitUntil(caches.open(C).then(c=>c.addAll(F)).then(()=>self.skipWaiting())));
self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x.startsWith('budget-')&&x!=C).map(x=>caches.delete(x)))).then(()=>self.clients.claim())));
// The newest page when online, the saved one when offline. Only the real page is ever saved, not an error or a block page.
self.addEventListener('fetch',e=>{const r=e.request;if(r.method!='GET'||!r.url.startsWith(self.registration.scope))return;
 if(r.mode=='navigate')e.respondWith((async()=>{const c=await caches.open(C);try{const n=await fetch(r);if(n.ok&&(await n.clone().text()).includes("'budget-app'"))await c.put('./',n.clone());return n}catch{return await c.match('./')||Response.error()}})());
 else e.respondWith(caches.match(r).then(m=>m||fetch(r)))});
''')
from PIL import Image,ImageDraw
i=Image.new('RGB',(1024,1024),'#0b4a57');d=ImageDraw.Draw(i)
for x,h,c in((270,250,'#5cc6d2'),(440,390,'#ffc64a'),(610,520,'#ffffff')):d.rounded_rectangle((x,770-h,x+140,770),28,fill=c)
for n in(192,512):i.resize((n,n),Image.LANCZOS).save(f'icon-{n}.png')
