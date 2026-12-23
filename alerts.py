"""Only notify on fresh, sourced transport disruption headlines."""
from datetime import datetime, timezone, timedelta
import json, os, re
from pathlib import Path
from urllib.request import Request, urlopen

def recent(items):
    now = datetime.now(timezone.utc)
    for item in items:
        try:
            age = now - datetime.fromisoformat(item['published'])
        except (TypeError, ValueError, KeyError):
            continue
        if not timedelta(0) <= age <= timedelta(hours=12):
            continue
        title = item['title']
        if (re.search(r'\b(prtc|punbus|punjab roadways)\b', title, re.I)
                and re.search(r'strike|protest|stoppage|halt|suspend|cancel|disrupt|block|chakka jam|resum', title, re.I)):
            yield item

def digest(items):
    first = items[0]
    return f"{len(items)} new report(s) · Unverified\n{first['title'][:160]}\nSource: {first['sources'][0]['name'][:60]}. Check with your depot."

def native(path=Path('sent.json')):
    import poller
    poller.poll()
    snapshot = json.loads((poller.ROOT/'incidents.json').read_text())
    candidates = list(recent(snapshot['incidents']))
    seen = set(json.loads(path.read_text())) if path.exists() else set()
    new = [i for i in candidates if i['id'] not in seen]
    topic = os.environ['NTFY_TOPIC']
    if not re.fullmatch(r'[a-zA-Z0-9_-]{32,64}', topic):
        raise ValueError('Invalid notification configuration')
    if new and path.exists():
        url = new[0]['original_url']
        headers = {'Title':'PRTC Alert', 'Cache':'no'}
        if re.fullmatch(r'https://news\.google\.com/[!-~]{1,1500}', url):
            headers['Click'] = url
        request = Request('https://ntfy.sh/'+topic, digest(new).encode(), headers)
        with urlopen(request, timeout=20) as response:
            if response.status != 200:
                raise RuntimeError('Push rejected')
        print('Sent one digest')
    else:
        print('Baseline recorded' if not path.exists() else 'No new reports')
    path.write_text(json.dumps(sorted(seen | {i['id'] for i in candidates})[-2000:]))

if __name__ == '__main__':
    native()
