"""Send only public report fields to the configured Worker."""
import json
import os
from pathlib import Path
from urllib.request import Request, build_opener, HTTPRedirectHandler

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args):
        return None

def publish():
    from alerts import recent
    snapshot=json.loads(Path('incidents.json').read_text())
    eligible={i['id'] for i in recent(snapshot['incidents'])}
    compact=[]
    for i in snapshot['incidents']:
        src=i['sources'][0]
        if len(src['url'])>2000:
            continue
        compact.append(dict(title=i['title'][:240],summary=i['impact']+' · Unverified report',
                            sources=[dict(name=src['name'][:80],url=src['url'])],
                            published=i['published'],notify=i['id'] in eligible))
    snapshot['incidents']=compact
    while len(json.dumps(snapshot).encode())>110000:
        compact.pop()
    req=Request(os.environ['FEED_ORIGIN']+'/api/feed',json.dumps(snapshot).encode(),
                {'User-Agent':'PRTC-Alert-Feed/1.0 (+https://github.com/harshpreeetsingh/PRTC-Alert)','Content-Type':'application/json','Authorization':'Bearer '+os.environ['FEED_SECRET']})
    with build_opener(NoRedirect).open(req,timeout=120) as res:
        result=json.load(res)
        if not result.get('ok'):
            raise RuntimeError('Feed not saved')
        print('Published',result['count'],'reports')

if __name__=='__main__':
    import sys
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    import poller
    poller.poll()
    publish()
