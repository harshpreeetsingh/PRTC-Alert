import {DurableObject} from 'cloudflare:workers'
import {buildPushPayload} from '@block65/webcrypto-web-push'


const json=(data,status=200)=>Response.json(data,{status,headers:{'Cache-Control':'no-store','X-Content-Type-Options':'nosniff'}})
const b64=buf=>btoa(String.fromCharCode(...new Uint8Array(buf))).replaceAll('+','-').replaceAll('/','_').replaceAll('=','')
const provider=/^https:\/\/(fcm\.googleapis\.com|updates\.push\.services\.mozilla\.com|web\.push\.apple\.com)\/[!-~]{10,2048}$/
const fresh=item=>Date.now()-Date.parse(item.published)<43200000 && Date.parse(item.published)<=Date.now()
export class Alerts extends DurableObject {
 constructor(ctx,env){
  super(ctx,env)
  this.store=ctx.storage
  this.writes=0
  this.minute=0
  ctx.blockConcurrencyWhile(async()=>{
   this.vapid=await this.store.get('vapid')
   if(!this.vapid){
    const keys=await crypto.subtle.generateKey({name:'ECDSA',namedCurve:'P-256'},true,['sign','verify'])
    this.vapid={publicKey:b64(await crypto.subtle.exportKey('raw',keys.publicKey)),privateKey:(await crypto.subtle.exportKey('jwk',keys.privateKey)).d}
    await this.store.put('vapid',this.vapid)
   }
   if(!await this.store.getAlarm())await this.store.setAlarm(Date.now()+1500)
  })
 }
 async notify(sub,data,origin){
  const init=await buildPushPayload({data,options:{ttl:3600}},sub,{...this.vapid,subject:origin})
  delete init.headers['content-length']
  const res=await fetch(sub.endpoint,{...init,method:'POST',redirect:'manual',signal:AbortSignal.timeout(10000)})
  return res.status
 }
 async alarm(){
  await this.store.setAlarm(Date.now()+300000)
  const url='https://raw.githubusercontent.com/harshpreeetsingh/PRTC-Alert/public-feed/reports.json'
  const res=await fetch(url,{signal:AbortSignal.timeout(10000)})
  if(!res.ok)throw Error('Could not load published reports')
  const snapshot=await res.json()
  if(!Array.isArray(snapshot.incidents)||snapshot.incidents.length>50||
     !(Math.abs(Date.now()-Date.parse(snapshot.updated))<7200000))return
  const current=await this.store.get('news')
  if(!current||Date.parse(snapshot.updated)>=Date.parse(current.updated))await this.deliver(snapshot)
 }
 async deliver(snapshot){
  await this.store.put('news',snapshot)
  const devices=await this.store.list({prefix:'device:'})
  for(const [id,entry] of devices){
   const items=snapshot.incidents.filter(i=>i.notify&&fresh(i)&&Date.parse(i.published)>=entry.since&&!entry.seen.includes(i.title))
   if(!items.length)continue
   try{
    const status=await this.notify(entry.sub,'Unverified · '+items[0].title+' · '+items[0].sources[0].name,entry.origin)
    await this.store.transaction(async tx=>{
     if((await tx.get(id))?.since!==entry.since)return
     if(status===404||status===410)await tx.delete(id)
     else if(status>=200&&status<300)await tx.put(id,{...entry,seen:entry.seen.concat(items.map(i=>i.title)).slice(-64)})
    })
   }catch{console.warn('Notification deferred')}
  }
 }
 async fetch(req){
  const {pathname,origin}=new URL(req.url)
  if(req.method==='GET'){
   if(pathname==='/api/push')return json({key:this.vapid.publicKey})
   if(pathname==='/api/incidents'){
    const data=await this.store.get('news')
    return data?json(data):json({available:false},503)
   }
   return json({},404)
  }
  if(req.method!=='POST'||!['/api/subscribe','/api/unsubscribe','/api/test'].includes(pathname))return json({},404)
  if(req.headers.get('Origin')!==origin||req.headers.get('Content-Type')!=='application/json')return json({},403)
  if(!Number(req.headers.get('Content-Length'))||Number(req.headers.get('Content-Length'))>4096)return json({},413)
  const minute=Math.floor(Date.now()/60000)
  if(minute!==this.minute){this.minute=minute;this.writes=0}
  if(++this.writes>30)return json({},429)
  const sub=await req.json().catch(()=>null)
  if(typeof sub?.endpoint!=='string'||!provider.test(sub.endpoint))return json({},400)
  const id='device:'+b64(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(sub.endpoint)))
  if(pathname==='/api/unsubscribe'){await this.store.delete(id);return json({ok:true})}
  if(!/^[\w-]{87}$/.test(sub.keys?.p256dh)||!/^[\w-]{22}$/.test(sub.keys?.auth))return json({},400)
  if(pathname==='/api/test'){
   const result=await this.store.transaction(async tx=>{
    const entry=await tx.get(id)
    if(!entry||entry.sub.keys.auth!==sub.keys.auth||entry.sub.keys.p256dh!==sub.keys.p256dh)return 404
    if(Date.now()-(entry.lastTest||0)<60000)return 429
    await tx.put(id,{...entry,lastTest:Date.now()})
    return 200
   })
   if(result!==200)return json({},result)
   try{
    const status=await this.notify(sub,'PRTC test · Notifications are working. This is not a bus alert.',origin)
    return status>=200&&status<300?json({ok:true}):json({},503)
   }catch{return json({},503)}
  }
  if(await this.store.get(id))return json({ok:true})
  if((await this.store.list({prefix:'device:'})).size>=35)return json({},503)
  try{
   const status=await this.notify(sub,'Alerts enabled. New Punjab bus reports will appear here.',origin)
   if(status<200||status>=300)return json({error:'provider',status},503)
  }catch(e){return json({error:'delivery',reason:e.name},503)}
  await this.store.put(id,{sub,origin,since:Date.now(),seen:[]})
  return json({ok:true})
 }
}
export default {fetch(req,env){return env.STORE.getByName('punjab').fetch(req)}}
