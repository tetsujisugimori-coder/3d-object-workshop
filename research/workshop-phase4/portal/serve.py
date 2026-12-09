from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from ipaddress import ip_address,ip_network
from urllib.parse import urlsplit,unquote
from pathlib import Path
from functools import partial
from threading import Thread
import argparse,webbrowser
from preview_policy import visible
ROOT=Path(__file__).resolve().parent
p=argparse.ArgumentParser()
g=p.add_mutually_exclusive_group()
g.add_argument('--lan')
g.add_argument('--lan-stdin',action='store_true')
p.add_argument('--port',type=int,default=8799)
p.add_argument('--no-open',action='store_true')
a=p.parse_args()
if a.lan_stdin:
    a.lan=input('Private IPv4 address: ').strip()
    if not a.lan:p.error('A private IPv4 address is required for LAN.')
addr='127.0.0.1'
if a.lan:
    try:ip=ip_address(a.lan)
    except ValueError:p.error('Enter a private IPv4 address from your home network.')
    if ip.version!=4 or not any(ip in ip_network(x) for x in ('10.0.0.0/8','172.16.0.0/12','192.168.0.0/16')):
        p.error('Enter a private IPv4 address from your home network.')
    addr=str(ip)
class Preview(SimpleHTTPRequestHandler):
    def list_directory(self,path):
        self.send_error(404);return None
    def send_head(self):
        decoded=unquote(urlsplit(self.path).path)
        parts=decoded.strip('/').split('/')
        local=Path(self.translate_path(self.path)).resolve()
        if not local.is_relative_to(ROOT) or any(x in ('.','..') or '\\' in x for x in parts):
            self.send_error(404);return None
        if a.lan and not visible(decoded):
            self.send_error(404);return None
        return super().send_head()
with ThreadingHTTPServer((addr,a.port),partial(Preview,directory=str(ROOT))) as server:
    url=f'http://{addr}:{server.server_port}/'
    print(f'Workshop 4: {url}\nCtrl+C to stop.',flush=True)
    if not a.no_open and not a.lan:Thread(target=lambda:webbrowser.open(url),daemon=True).start()
    try:server.serve_forever()
    except KeyboardInterrupt:pass
