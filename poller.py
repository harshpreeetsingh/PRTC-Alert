#!/usr/bin/env python3
"""Source-first PRTC news poller.

Uses public Google News RSS search feeds, keeps the original article URL and
publisher, and writes incidents.json. It intentionally does not claim that a
single report is verified.
"""
from pathlib import Path
from hashlib import sha256
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from urllib.parse import quote, urlparse
from urllib.request import Request, urlopen
import html, json, re, time, xml.etree.ElementTree as ET

ROOT=Path(__file__).parent
QUERIES=['PRTC protest Punjab','PRTC strike Punjab','PUNBUS strike','Punjab Roadways protest','PRTC Patiala','PRTC Chandigarh','PRTC Ludhiana','PRTC bus service stopped']
DISTRICTS=['Patiala','Chandigarh','Ludhiana','Sangrur','Bathinda','Jalandhar','Amritsar','Mohali','Rajpura','Barnala','Moga','Fazilka','Ferozepur','Hoshiarpur']
IMPACT_WORDS={'stopped':'possible shutdown','halt':'possible shutdown','chakka jam':'possible shutdown','strike':'possible disruption','protest':'possible delay','rally':'possible delay','resume':'service resumed','call off':'service resumed','postponed':'protest postponed','defer':'protest postponed'}

def get(url):
    req=Request(url,headers={'User-Agent':'PRTC-Alert/0.1 news-monitor'})
    with urlopen(req,timeout=20) as response:
        payload=response.read(2000001)
    if len(payload)>2000000:
        raise ValueError("Oversized feed")
    return payload
def clean(s): return re.sub(r'\s+',' ',html.unescape(s or '')).strip()
def impact(title,summary):
    text=(title+' '+summary).lower()
    for word,label in IMPACT_WORDS.items():
        if word in text:return label
    return 'possible update'
def districts(text): return [d for d in DISTRICTS if d.lower() in text.lower()]
def poll():
    successful=0; seen={}; now=datetime.now(timezone.utc).isoformat()
    for query in QUERIES:
        url='https://news.google.com/rss/search?q='+quote(query+' when:7d')+'&hl=en-IN&gl=IN&ceid=IN:en'
        try: root=ET.fromstring(get(url))
        except Exception as e: print('feed error',query,e); continue
        if root.find('./channel') is None: continue
        successful+=1
        for item in root.findall('./channel/item'):
            title=clean(item.findtext('title')); link=clean(item.findtext('link')); desc=clean(item.findtext('description')); pub=clean(item.findtext('pubDate')); source=clean(item.findtext('source')) or urlparse(link).netloc
            if not title or not link.startswith("https://") or link in seen: continue
            if not re.search(r'prtc|punbus|roadways|bus',title+' '+desc,re.I): continue
            try:
                published=parsedate_to_datetime(pub).isoformat()
            except Exception:
                continue
            area=districts(title+' '+desc); seen[link]={'id':'news-'+sha256(link.encode()).hexdigest()[:24],'title':title,'summary':impact(title,desc)+'. Source report: '+(desc[:220] if desc else title),'state':'reported','impact':impact(title,desc),'districts':area or ['Punjab'],'published':published,'checked':now,'sources':[{'name':source,'url':link,'type':'news'}],'confidence':0.45,'original_url':link}
    if not successful:
        print('No usable feeds. Keeping last successful snapshot.')
        return False
    items=sorted(seen.values(),key=lambda x:x['published'],reverse=True)[:50]
    (ROOT/'incidents.tmp').write_text(json.dumps({'updated':now,'incidents':items},ensure_ascii=False,indent=2))
    (ROOT/'incidents.tmp').replace(ROOT/'incidents.json')
    print('saved',len(items),'incidents')
    import push
    if push.config()[0]:
        try:
            push.send(items)
        except Exception as exc:
            print('Push batch failed',type(exc).__name__)
    return True

if __name__=='__main__':
    interval=max(1800,int(__import__('os').environ.get('PRTC_POLL_SECONDS','3600')))
    while True:
        try:
            poll()
        except (OSError,ValueError) as exc:
            print('Poll failed:',type(exc).__name__)
        time.sleep(interval)
