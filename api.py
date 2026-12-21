#!/usr/bin/env python3
"""Small dependency-free API for the PRTC Alert MVP.

The production worker can replace DEMO_INCIDENTS with RSS/official-source
adapters while keeping the same incident schema and confidence rules.
"""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import json, re, urllib.parse

ROOT = Path(__file__).parent
DEMO_INCIDENTS = [
    {"id":"prtc-talks-01","title":"Talks scheduled with transport unions","summary":"A meeting is scheduled with union representatives. No shutdown has been confirmed.","state":"planned","impact":"watch","districts":["Patiala","Ludhiana","Sangrur"],"starts":"2026-12-21T10:00:00+05:30","ends":"2026-12-21T22:00:00+05:30","sources":[{"name":"Punjab Transport Department","tier":1},{"name":"The Tribune Punjab","tier":2}],"confidence":0.86},
    {"id":"depot-rally-02","title":"Gate rallies at selected PRTC depots","summary":"A rally may slow departures around selected depots. Buses are not confirmed stopped statewide.","state":"planned","impact":"delay","districts":["Ludhiana","Patiala"],"starts":"2026-12-21T14:00:00+05:30","ends":"2026-12-21T18:00:00+05:30","sources":[{"name":"Union public notice","tier":2},{"name":"Hindustan Times Chandigarh","tier":2}],"confidence":0.71}
]

def confidence(sources, official=False):
    score = 0.45 + min(len(sources), 4) * 0.1
    if official: score += 0.25
    return round(min(score, .99), 2)

class Handler(BaseHTTPRequestHandler):
    def send_json(self, data, status=200):
        raw=json.dumps(data).encode(); self.send_response(status); self.send_header('Content-Type','application/json'); self.send_header('Content-Length',str(len(raw))); self.end_headers(); self.wfile.write(raw)
    def do_GET(self):
        parsed=urllib.parse.urlparse(self.path)
        if parsed.path == '/api/health': return self.send_json({'ok':True,'service':'prtc-alert'})
        if parsed.path == '/api/incidents':
            q=urllib.parse.parse_qs(parsed.query).get('district',[''])[0].lower()
            live=ROOT/'incidents.json'
            data=json.loads(live.read_text()) if live.exists() else {'updated':'2026-12-21T08:00:00+05:30','incidents':DEMO_INCIDENTS}
            items=[i for i in data['incidents'] if not q or any(q in d.lower() for d in i['districts'])]
            return self.send_json({'updated':data['updated'],'incidents':items})
        file=ROOT / (parsed.path.lstrip('/') or 'index.html')
        if file.exists() and file.is_file():
            data=file.read_bytes(); self.send_response(200); self.send_header('Content-Type', 'text/html' if file.suffix=='.html' else 'application/octet-stream'); self.send_header('Content-Length',str(len(data))); self.end_headers(); self.wfile.write(data); return
        self.send_error(404)
    def log_message(self, *_): pass

if __name__ == '__main__':
    print('PRTC Alert running at http://localhost:8080')
    ThreadingHTTPServer(('127.0.0.1',8080),Handler).serve_forever()
