from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from functools import partial
from ipaddress import ip_address,ip_network
from urllib.parse import unquote,urlsplit
import argparse,threading,webbrowser
p=argparse.ArgumentParser();p.add_argument('--lan',help='Private IPv4 interface, e.g. 192.168.1.12');p.add_argument('--no-open',action='store_true')
a=p.parse_args();addr='127.0.0.1'
if a.lan:
 ip=ip_address(a.lan)
 if ip.version!=4 or not any(ip in ip_network(c) for c in ['10.0.0.0/8','172.16.0.0/12','192.168.0.0/16']):p.error('Specify an RFC1918 IPv4 LAN interface')
 addr=str(ip)
class Preview(SimpleHTTPRequestHandler):
 def list_directory(self,path):
  self.send_error(404);return None
 def send_head(self):
  if a.lan:
   k=unquote(urlsplit(self.path).path)
   parts=k.strip('/').split('/')
   exact={'/','/index.html','/scene.js','/household-data.json','/placement-phase3.json','/heritage.html','/IPHONE-TEST.md'}
   allowed={'assets':{'.glb'},'vendor':{'.js'},'museum':{'.html','.glb','.js','.png','.md'},'flags':{'.html','.mjs','.glb','.js','.json'}}
   if any(x in {'.','..'} or '\\' in x for x in parts) or not (k in exact or k=='/flags/' or len(parts)>1 and Path(parts[-1]).suffix.lower() in allowed.get(parts[0],set()) and not k.endswith('.blend')):
    self.send_error(404);return None
  return super().send_head()
base=Path(__file__).resolve().parent;http=partial(Preview,directory=str(base))
with ThreadingHTTPServer((addr,8798),http) as s:
 url='http://'+addr+':8798/';print('Workshop 3: '+url+'  Ctrl+C to stop.',flush=True)
 if not a.no_open:threading.Thread(target=lambda:webbrowser.open(url),daemon=True).start()
 try:s.serve_forever()
 except KeyboardInterrupt:pass
