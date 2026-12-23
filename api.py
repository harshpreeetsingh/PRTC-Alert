#!/usr/bin/env python3
"""Serve the public app and the latest successful RSS snapshot."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import json, os, urllib.parse

ROOT = Path(__file__).parent
ASSETS = {
    '/':'text/html', '/index.html':'text/html', '/styles.css':'text/css',
    '/app.js':'text/javascript', '/sw.js':'text/javascript',
    '/manifest.webmanifest':'application/manifest+json', '/icon.svg':'image/svg+xml'
}

class Handler(BaseHTTPRequestHandler):
    timeout=10

    def end_headers(self):
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Referrer-Policy","no-referrer")
        self.send_header("Content-Security-Policy","default-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'")
        self.send_header("Cache-Control","no-cache")
        super().end_headers()

    def send_json(self, data, status=200):
        raw=json.dumps(data).encode(); self.send_response(status); self.send_header('Content-Type','application/json'); self.send_header('Content-Length',str(len(raw))); self.end_headers(); self.wfile.write(raw)
    def do_GET(self):
        parsed=urllib.parse.urlparse(self.path)
        if parsed.path == '/api/health': return self.send_json({'ok':True,'service':'prtc-alert'})
        if parsed.path == '/api/incidents':
            q=urllib.parse.parse_qs(parsed.query).get('district',[''])[0].lower()
            live=ROOT/'incidents.json'
            if not live.exists():
                return self.send_json({'updated':None,'incidents':[],'available':False},503)
            try:
                data=json.loads(live.read_text())
                if not isinstance(data.get('incidents'),list) or not data.get('updated'):
                    raise ValueError()
            except (OSError,ValueError,AttributeError):
                return self.send_json({'updated':None,'incidents':[],'available':False},503)
            items=[i for i in data['incidents'] if not q or any(q in d.lower() for d in i['districts'])]
            return self.send_json({'updated':data['updated'],'incidents':items})
        if parsed.path not in ASSETS:
            return self.send_error(404)
        file=ROOT / (parsed.path.lstrip('/') or 'index.html')
        if file.is_file() and not file.is_symlink():
            data=file.read_bytes(); self.send_response(200); self.send_header('Content-Type', ASSETS[parsed.path]); self.send_header('Content-Length',str(len(data))); self.end_headers(); self.wfile.write(data); return
        self.send_error(404)
    def log_message(self, *_): pass

if __name__ == '__main__':
    print('PRTC Alert running at http://localhost:8080')
    ThreadingHTTPServer((os.getenv('BIND_HOST','127.0.0.1'),int(os.getenv('PORT','8080'))),Handler).serve_forever()
