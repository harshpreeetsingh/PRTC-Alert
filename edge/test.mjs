import assert from 'node:assert/strict'
import {buildPushPayload} from '@block65/webcrypto-web-push'
const b64=buf=>Buffer.from(buf).toString('base64url')
const key=await crypto.subtle.generateKey({name:'ECDSA',namedCurve:'P-256'},true,['sign','verify'])
const vapid={subject:'https://example.org',publicKey:b64(await crypto.subtle.exportKey('raw',key.publicKey)),privateKey:(await crypto.subtle.exportKey('jwk',key.privateKey)).d}
const device=await crypto.subtle.generateKey({name:'ECDH',namedCurve:'P-256'},true,['deriveBits'])
const sub={endpoint:'https://web.push.apple.com/example',keys:{auth:b64(crypto.getRandomValues(new Uint8Array(16))),p256dh:b64(await crypto.subtle.exportKey('raw',device.publicKey))}}
const payload=await buildPushPayload({data:'PRTC test',options:{ttl:3600}},sub,vapid)
assert.equal(payload.method.toUpperCase(),'POST')
assert.equal(new Headers(payload.headers).get('Content-Encoding'),'aes128gcm')
assert.equal(payload.body.byteLength,4096)
console.log('Encrypted notification generated')
