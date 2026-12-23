const CACHE='prtc-alert-v2'
const assets=['./','./index.html','./styles.css','./app.js','./manifest.webmanifest','./icon.svg']
self.addEventListener('install',event=>event.waitUntil(caches.open(CACHE).then(c=>c.addAll(assets))))
self.addEventListener('activate',event=>event.waitUntil(caches.delete('prtc-alert-v1')))
self.addEventListener('fetch',event=>{
  if(event.request.method!=='GET'||!assets.some(path=>new URL(path,self.registration.scope).href===event.request.url))return
  event.respondWith(fetch(event.request).catch(()=>caches.open(CACHE).then(c=>c.match(event.request))))
})
