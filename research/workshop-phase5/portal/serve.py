"""Loopback preview; LAN is explicit RFC1918 and published preview paths only."""
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from ipaddress import IPv4Address,IPv4Network
from urllib.parse import unquote,urlsplit
from pathlib import Path
from functools import partial
from threading import Thread
import argparse,webbrowser
ROOT=Path(__file__).resolve().parent
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--lan-stdin',action='store_true')
p.add_argument('--port',type=int,default=8800)
p.add_argument('--no-open',action='store_true')
a=p.parse_args()
addr='127.0.0.1'
if a.lan_stdin:
    try: ip=IPv4Address(input('Private IPv4 from ipconfig: ').strip())
    except ValueError: p.error('A private IPv4 adapter address is required.')
    if not any(ip in IPv4Network(x) for x in ('10.0.0.0/8','172.16.0.0/12','192.168.0.0/16')):
        p.error('A private IPv4 adapter address is required.')
    addr=str(ip)
lan_index={'/': 'index.html','/art/':'art/index.html','/ground/':'ground/index.html','/gpu/':'gpu/index.html'}
web_root={'index.html','README.md','device-test.html','device-test.js','portal.css'}
allowed_classes={'.html','.js','.mjs','.css','.json','.glb','.png','.jpg','.md'}
def safe_path(raw):
    path=unquote(urlsplit(raw).path)
    if not path.startswith('/') or any(x in ('..','.') or '\\' in x for x in path.split('/')):return False
    target=(ROOT/path.lstrip('/')).resolve()
    if not target.is_relative_to(ROOT):return False
    clean=lan_index.get(path,path.strip('/'))
    if not a.lan_stdin:return True
    if clean in web_root:return True
    if clean.startswith('phase3/'):
        return clean=='phase3/flags/results-phase3.json' or clean=='phase3/flags/asset.glb' or (clean.startswith('phase3/assets/') and clean.endswith('.glb'))
    if clean.startswith(('art/','ground/','ground5/','gpu/','study/')):
        return 'verification' not in clean.split('/') and target.suffix.lower() in allowed_classes or path in lan_index
    return False
class Handler(SimpleHTTPRequestHandler):
    def list_directory(self,path):
        self.send_error(404);return None
    def send_head(self):
        if not safe_path(self.path):
            self.send_error(404);return None
        return super().send_head()
if __name__=='__main__':
    with ThreadingHTTPServer((addr,a.port),partial(Handler,directory=str(ROOT))) as server:
        url=f'http://{addr}:{server.server_port}/'
        print('Workshop 5: '+url+'\nCtrl+C to stop.',flush=True)
        if not a.no_open and not a.lan_stdin:Thread(target=lambda:webbrowser.open(url),daemon=True).start()
        try: server.serve_forever()
        except KeyboardInterrupt: pass
