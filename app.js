const $ = s => document.querySelector(s)
const examples = [
  {from:'Patiala',to:'Chandigarh',depot:'Via Rajpura'},
  {from:'Ludhiana',to:'Patiala',depot:'Via Sangrur'}
]
function element(tag,text,style) {
  const node=document.createElement(tag)
  if (text!=null) node.textContent=text
  if (style) node.className=style
  return node
}
function readRoutes() {
  const raw=localStorage.getItem('prtcRoutes')
  if (!raw) return examples.slice()
  const routes=JSON.parse(raw)
  if (!Array.isArray(routes)||routes.some(r=>!r||typeof r.from!=='string'||typeof r.to!=='string')) {
    throw Error('Invalid saved routes')
  }
  return routes
}
function renderRoutes() {
  const container=$('#routes')
  container.replaceChildren()
  try {
    for(const [i,r] of readRoutes().entries()){
      const card=element('article'),body=element('div')
      body.append(element('b',r.from+' → '+r.to),element('small','PRTC • '+(r.depot||'Saved route')))
      card.append(element('div',r.from[0],i?'route-icon pale':'route-icon'),body,
        element('span',examples.includes(r)?'Sample':'Saved','ok'))
      container.append(card)
    }
  } catch {container.textContent='Saved routes unavailable. Check browser storage.'}
}
function addRoute(){ $('#routeDialog').showModal() }
$('#editRoutes').onclick=addRoute
$('.search').onclick=addRoute
$('.search').onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();addRoute()}}
$('#routeDialog form').onsubmit=e=>{
  if(e.submitter?.value==='cancel')return
  e.preventDefault()
  const [from,to,depot]=['from','to','depot'].map(id=>$('#'+id).value.trim())
  if(!from||!to)return alert('Enter both stops.')
  try{
    const routes=localStorage.getItem('prtcRoutes')?readRoutes():[]
    if(!routes.some(r=>r.from===from&&r.to===to&&r.depot===depot)){
      routes.push({from,to,depot})
      localStorage.setItem('prtcRoutes',JSON.stringify(routes))
    }
    renderRoutes()
    e.target.reset()
    $('#routeDialog').close()
  }catch{alert('Could not save this route. Your existing data was left in place.')}
}
const list=$('#updates')
let reports=[]
function showReports(all=false){
  list.replaceChildren()
  for(const item of reports.slice(0,all?50:3)){
    const card=element('article'),body=element('div')
    body.append(element('b',item.title),element('small',item.summary))
    for(const source of item.sources||[]){
      try{
        const u=new URL(source.url)
        if(u.protocol!=='https:'||u.username||u.password)continue
        const link=element('a',source.name||u.hostname)
        link.href=u.href;link.target='_blank';link.rel='noopener noreferrer'
        body.append(link)
      }catch{}
    }
    card.append(element('span','','dot yellow'),body,element('time',item.published?.slice(0,10)))
    list.append(card)
  }
  $('#allUpdates').hidden=reports.length<=3||all
}
async function loadReports(){
  try{
    const response=await fetch('./api/incidents',{cache:'no-store'})
    if(!response.ok)throw Error()
    const data=await response.json(),checked=Date.parse(data.updated)
    if(!Number.isFinite(checked)||!Array.isArray(data.incidents))throw Error()
    reports=data.incidents
    showReports()
    $('.live').textContent=Date.now()-checked>7200000?'LAST SAVED REPORTS':'NEWS REPORTS'
    $('.notice-top span:last-child').textContent=new Date(checked).toLocaleString()
    $('#headline').textContent=reports[0]?.title||'No matching reports returned'
    $('#summary').textContent='News reports are unverified. Confirm your trip with the depot.'
    $('.sources span').textContent=reports.length+' reports'
  }catch{
    list.textContent='News feed unavailable. Check with your depot before travelling.'
    $('#allUpdates').hidden=true
  }
}
$('#allUpdates').onclick=()=>showReports(true)
$('#sourcesBtn').onclick=()=>list.scrollIntoView()
$('#settings').onclick=()=>alert('Saved routes are stored only in this browser.')
renderRoutes()
loadReports()
if('serviceWorker'in navigator&&location.protocol!=='file:')navigator.serviceWorker.register('./sw.js').catch(()=>{})

const panel=$('#pushDialog'), message=$('#pushStatus'), toggle=$('#togglePush')
$('#closePush').onclick=()=>panel.close()
const testPush=document.createElement('button')
testPush.textContent='Send test'
testPush.hidden=true
toggle.before(testPush)
let received=false
navigator.serviceWorker?.addEventListener('message',event=>{
  if(event.data?.type!=='prtc-notified'||event.origin!==location.origin)return
  received=true
  if(panel.open)message.textContent=event.data.test?'Test notification received on this device.':'Notification received on this device.'
})
$('.bell').onclick=async()=>{
  panel.showModal()
  toggle.hidden=true
  testPush.hidden=true
  message.textContent='Checking availability…'
  if(/iPhone|iPad|iPod/.test(navigator.userAgent)&&!navigator.standalone){message.textContent='In Safari tap Share → Add to Home Screen. Open PRTC Alert from there and tap Alerts again to enable notifications.';return}
  if(!window.isSecureContext||!('serviceWorker'in navigator)||!('PushManager'in window)||!('Notification'in window)){
    message.textContent='Open over HTTPS. On iPhone or iPad, add this app to your Home Screen and open it from there (iOS 16.4+).'
    return
  }
  try{
    const reg=await navigator.serviceWorker.register('./sw.js')
    const old=await reg.pushManager.getSubscription()
    let key
    if(!old){
      const res=await fetch('./api/push',{cache:'no-store'})
      key=(await res.json()).key
      if(!key)throw Error()
    }
    toggle.hidden=false
    toggle.textContent=old?'Turn off':'Enable'
    message.textContent=old?'Punjab-wide alerts are on.':'Get unverified Punjab bus reports, even when the app is closed. We store a device subscription until you turn this off. Saved routes stay on your phone.'
    testPush.hidden=!old
    testPush.onclick=async()=>{
      testPush.disabled=toggle.disabled=true
      received=false
      message.textContent='Sending a test notification…'
      try{
        const res=await fetch('./api/test',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(old)})
        if(!received)message.textContent=res.ok?'Test sent. Waiting for device confirmation…':
          res.status===429?'Wait a minute before testing again.':
          res.status===404?'Turn alerts off and enable them again to reconnect.':'Could not send a test. Try again later.'
      }catch{message.textContent='Check your connection and try again.'}
      finally{testPush.disabled=toggle.disabled=false}
    }
    toggle.onclick=async()=>{
      toggle.disabled=true
      let sub=old
      try{
        if(!old){
          received=false
          if(await Notification.requestPermission()!=='granted'){
            message.textContent='Allow notifications in device settings to receive alerts.'
            return
          }
          sub=await reg.pushManager.subscribe({userVisibleOnly:true,applicationServerKey:key})
        }
        const res=await fetch(old?'./api/unsubscribe':'./api/subscribe',{
          method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(sub)
        })
        if(!res.ok){
          const detail=await res.json().catch(()=>({}))
          console.warn('PRTC notification registration',res.status,detail.error,detail.status,detail.reason)
          throw Error()
        }
        if(old)await old.unsubscribe()
        message.textContent=old?'Alerts turned off.':received?'Notification received on this device.':'Alerts enabled for new reports.'
        testPush.hidden=toggle.hidden=true
      }catch{
        if(!old&&sub)await sub.unsubscribe().catch(()=>{})
        message.textContent='Could not update alerts. Check connectivity and retry.'
      }finally{toggle.disabled=false}
    }
  }catch{message.textContent='Push is unavailable on this server. Check the reports here instead.'}
}
