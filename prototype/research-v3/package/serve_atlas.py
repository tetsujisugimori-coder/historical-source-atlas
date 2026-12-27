"""Atlas read-only preview for localhost or an explicitly selected household LAN interface."""
import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from ipaddress import ip_address, ip_network
from pathlib import Path
from secrets import token_urlsafe
from threading import Thread
from urllib.parse import urlsplit
import webbrowser

def launch():
    parser=argparse.ArgumentParser()
    parser.add_argument('--lan',default=None,help='Explicit RFC1918 IPv4 interface on Windows')
    parser.add_argument('--prompt-lan',action='store_true')
    parser.add_argument('--port',type=int,default=8765)
    parser.add_argument('--no-open',action='store_true')
    a=parser.parse_args()
    if a.prompt_lan: a.lan=input('Private IPv4 address (Windows ipconfig): ').strip()
    if a.prompt_lan and not a.lan: parser.error('Specify a local IPv4 address')
    ip=ip_address(a.lan) if a.lan else ip_address('127.0.0.1')
    if a.lan and not any(ip in ip_network(r) for r in ('10.0.0.0/8','172.16.0.0/12','192.168.0.0/16')):
        parser.error('LAN address must be a private IPv4 interface. No wildcard bind.')
    prefix='/'+token_urlsafe(18) if a.lan else ''
    root=Path(__file__).resolve().parent/'site'
    class Handler(SimpleHTTPRequestHandler):
        def permitted(self):
            raw=urlsplit(self.path).path
            return not prefix or raw.startswith(prefix+'/')
        def translate_path(self,path):
            if prefix:
                path=path[len(prefix):]
            return super().translate_path(path)
        def list_directory(self,path):
            self.send_error(404)
        def do_GET(self):
            if not self.permitted(): self.send_error(404);return
            super().do_GET()
        def do_HEAD(self):
            if not self.permitted(): self.send_error(404);return
            super().do_HEAD()
        def end_headers(self):
            self.send_header('Cache-Control','no-store')
            self.send_header('Referrer-Policy','no-referrer')
            super().end_headers()
        def log_message(self,*args):
            pass # do not log the private URL
    factory=partial(Handler,directory=str(root))
    with ThreadingHTTPServer((str(ip),a.port),factory) as s:
        url=f'http://{ip}:{s.server_port}{prefix}/research/'
        print('Atlas:',url,flush=True)
        print('Private household network only; HTTP is not encrypted. Stop with Ctrl+C.',flush=True)
        if not a.no_open and not a.lan:
            Thread(target=lambda: webbrowser.open(url),daemon=True).start()
        try:s.serve_forever()
        except KeyboardInterrupt:pass

if __name__=='__main__':launch()
