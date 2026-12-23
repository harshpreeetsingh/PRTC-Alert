#!/bin/sh
# Run from edge with Node and Wrangler on PATH. No real push endpoints are contacted.
set -eu
mkdir -p .wrangler
temp=$(mktemp -d .wrangler/push-test.XXXXXX)
pid=''
trap 'if [ -n "$pid" ]; then kill "$pid" 2>/dev/null || true; fi; rm -rf "$temp"' EXIT
cp wrangler.jsonc "$temp/"
mkdir "$temp/public"
echo "test" > "$temp/public/index.html"
python3 - "$temp" <<'PY'
import sys
from pathlib import Path
source=Path('worker.js').read_text()
assert 'fetch(sub.endpoint,' in source
source=source.replace('fetch(sub.endpoint,',"fetch('http://127.0.0.1:18187/api/mock',")
source=source.replace('const {pathname,origin}=new URL(req.url)',"""const {pathname,origin}=new URL(req.url)
  if(pathname==='/api/mock')return new Response(null,{status:201})""")
source=source.replace('if(!await this.store.getAlarm())await this.store.setAlarm(Date.now()+1500)','')
(Path(sys.argv[1])/'worker.js').write_text(source)
PY
wrangler dev --local --port 18187 -c "$temp/wrangler.jsonc" >"$temp/log" 2>&1 &
pid=$!
for i in 1 2 3 4 5 6 7 8 9 10; do
  curl -fs http://127.0.0.1:18187/api/push >/dev/null && break
  sleep 1
done
kill -0 "$pid"
node --input-type=module <<'JS'
const b64=buf=>Buffer.from(buf).toString('base64url')
const device=await crypto.subtle.generateKey({name:'ECDH',namedCurve:'P-256'},true,['deriveBits'])
const sub={endpoint:'https://web.push.apple.com/example-only-test'+Date.now(),keys:{auth:b64(crypto.getRandomValues(new Uint8Array(16))),p256dh:b64(await crypto.subtle.exportKey('raw',device.publicKey))}}
for(const [route,status] of [['subscribe',200],['test',200],['test',429],['unsubscribe',200],['test',404]]){
 const r=await fetch('http://127.0.0.1:18187/api/'+route,{method:'POST',headers:{Origin:'http://127.0.0.1:18187','Content-Type':'application/json'},body:JSON.stringify(sub)})
 console.log(route,r.status)
 if(r.status!==status) throw Error(route)
}
JS
