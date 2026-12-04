#!/usr/bin/env python3
"""Lokale testserver voor site/ op http://localhost:8080.

Stuurt de globalHeaders uit staticwebapp.config.json mee (CSP enz.), toont 404.html bij een
onbekende URL en volgt de redirects/rewrites uit de config, zodat je lokaal ziet wat Azure doet.
"""
import json
import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

SITE = Path(__file__).resolve().parent.parent / 'site'
CONF = json.loads((SITE / 'staticwebapp.config.json').read_text(encoding='utf-8'))


class Handler(SimpleHTTPRequestHandler):
    def end_headers(self):
        for k, v in CONF.get('globalHeaders', {}).items():
            self.send_header(k, v)
        super().end_headers()

    def route(self):
        path = urlsplit(self.path).path
        for r in CONF.get('routes', []):
            pat = r['route']
            hit = path.lower().startswith(pat[:-1].lower()) if pat.endswith('*') else path.lower() == pat.lower()
            if hit and ('redirect' in r or 'rewrite' in r):
                return r
        return None

    def do_GET(self):
        r = self.route()
        if r and 'redirect' in r:
            self.send_response(r.get('statusCode', 302))
            self.send_header('Location', r['redirect'])
            self.end_headers()
            return
        if r and 'rewrite' in r:
            q = urlsplit(self.path).query
            self.path = r['rewrite'] + ('?' + q if q else '')
        target = Path(self.translate_path(self.path))
        if target.is_dir():
            target = target / 'index.html'
        if not target.exists():
            body = (SITE / '404.html').read_bytes()
            self.send_response(404)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        super().do_GET()


if __name__ == '__main__':
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8080
    print(f'http://localhost:{port}')
    ThreadingHTTPServer(('127.0.0.1', port), partial(Handler, directory=str(SITE))).serve_forever()
