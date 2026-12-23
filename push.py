"""Web Push subscriptions for a single persistent app instance."""
import base64, json, os, re, sqlite3, time
from pathlib import Path
from contextlib import closing
from alerts import recent, digest

def config():
    return os.getenv('PUSH_ORIGIN',''), Path(os.getenv('PUSH_DIR','.push'))

def db():
    origin, root = config()
    if not origin:
        raise RuntimeError('Push is off')
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    con = sqlite3.connect(root/'devices.sqlite')
    con.execute('CREATE TABLE IF NOT EXISTS devices(endpoint TEXT PRIMARY KEY, info TEXT, since REAL, seen TEXT)')
    return con

def public_key():
    from cryptography.hazmat.primitives import serialization as s
    key = s.load_pem_private_key((config()[1]/'private.pem').read_bytes(), None)
    raw = key.public_key().public_bytes(s.Encoding.X962,s.PublicFormat.UncompressedPoint)
    return base64.urlsafe_b64encode(raw).decode().rstrip('=')

def update(info, remove=False):
    if not isinstance(info,dict):
        raise ValueError()
    endpoint = info.get('endpoint')
    if not isinstance(endpoint,str) or not re.fullmatch(
            r'https://(fcm\.googleapis\.com|updates\.push\.services\.mozilla\.com|web\.push\.apple\.com)/[!-~]{10,2048}',endpoint):
        raise ValueError()
    with closing(db()) as con, con:
        con.execute('BEGIN IMMEDIATE')
        if remove:
            con.execute('DELETE FROM devices WHERE endpoint=?',(endpoint,))
            return
        keys = info.get('keys')
        if not isinstance(keys,dict):
            raise ValueError()
        for name,length in [('auth',22),('p256dh',87)]:
            val = keys.get(name)
            if not isinstance(val,str) or len(val)!=length or not re.fullmatch('[a-zA-Z0-9_-]+',val):
                raise ValueError()
        from cryptography.hazmat.primitives.asymmetric import ec
        ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(),base64.urlsafe_b64decode(keys['p256dh']+'='))
        if con.execute('SELECT count(*) FROM devices').fetchone()[0]>=500:
            raise ValueError()
        con.execute('INSERT OR IGNORE INTO devices VALUES (?,?,?,?)',
                    (endpoint,json.dumps(dict(endpoint=endpoint,keys={k:keys[k] for k in ('auth','p256dh')})),time.time(),'[]'))

def send(items):
    from pywebpush import webpush, WebPushException
    import requests
    class Direct(requests.Session):
        def request(self,*args,**kwargs):
            kwargs['allow_redirects']=False
            return super().request(*args,**kwargs)
    candidates = list(recent(items))
    with closing(db()) as con, Direct() as session:
        for endpoint,info,since,history in con.execute('SELECT * FROM devices').fetchall():
            from datetime import datetime
            new = [i for i in candidates if i['id'] not in json.loads(history)
                   and datetime.fromisoformat(i['published']).timestamp() >= since]
            if not new:
                continue
            try:
                reply = webpush(json.loads(info),data=digest(new),
                    vapid_private_key=str(config()[1]/'private.pem'),
                    vapid_claims={'sub':config()[0]},requests_session=session,timeout=8,ttl=3600)
                status = reply.status_code
            except WebPushException as exc:
                status = getattr(exc.response,'status_code',None)
            except Exception:
                print('Push delivery deferred')
                continue
            with con:
                if status in (404,410):
                    con.execute('DELETE FROM devices WHERE endpoint=?',(endpoint,))
                elif status in (200,201,202):
                    saved = (json.loads(history)+[i['id'] for i in new])[-500:]
                    con.execute('UPDATE devices SET seen=? WHERE endpoint=?',(json.dumps(saved),endpoint))

if __name__=='__main__':
    from cryptography.hazmat.primitives import serialization as s
    from cryptography.hazmat.primitives.asymmetric import ec
    root = config()[1]
    root.mkdir(mode=0o700,parents=True,exist_ok=True)
    os.umask(0o077)
    with (root/'private.pem').open('xb') as f:
        key = ec.generate_private_key(ec.SECP256R1())
        f.write(key.private_bytes(s.Encoding.PEM,s.PrivateFormat.PKCS8,s.NoEncryption()))
