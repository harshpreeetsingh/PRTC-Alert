const CACHE='prtc-alert-v4'
const assets=['./','./index.html','./styles.css','./app.js','./manifest.webmanifest','./icon.svg']
self.addEventListener('install',event=>event.waitUntil(caches.open(CACHE).then(c=>c.addAll(assets)).then(()=>self.skipWaiting())))
self.addEventListener('activate',event=>event.waitUntil(caches.delete('prtc-alert-v3').then(()=>self.clients.claim())))
self.addEventListener('fetch',event=>{
  if(event.request.method!=='GET'||!assets.some(path=>new URL(path,self.registration.scope).href===event.request.url))return
  event.respondWith(fetch(event.request).catch(()=>caches.open(CACHE).then(c=>c.match(event.request))))
})
self.addEventListener('push',event=>{
  const body=event.data?.text()||'Check the latest Punjab bus reports.'
  event.waitUntil((async()=>{
    const test=body.startsWith('PRTC test')
    await self.registration.showNotification('PRTC Alert',{body,tag:test?'prtc-test':'prtc-news',icon:'./icon.svg'})
    const windows=await self.clients.matchAll({type:'window',includeUncontrolled:true})
    for(const client of windows)client.postMessage({type:'prtc-notified',test})
  })())
})
self.addEventListener('notificationclick',event=>{
  event.notification.close()
  event.waitUntil(self.clients.openWindow(self.registration.scope))
})
