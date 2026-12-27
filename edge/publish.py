"""Publish only public news fields on a dedicated data branch."""
import json
from pathlib import Path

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
    Path("reports.json").write_text(json.dumps(snapshot))
    print('Prepared',len(compact),'reports')

def refresh():
    import poller
    if not poller.poll():
        print("::warning::All feeds unavailable. Leaving public-feed unchanged.")
        return False
    publish()
    return True

if __name__=='__main__':
    import sys
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    import os
    updated = refresh()
    if os.getenv("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as output:
            print(f"updated={str(updated).lower()}", file=output)
