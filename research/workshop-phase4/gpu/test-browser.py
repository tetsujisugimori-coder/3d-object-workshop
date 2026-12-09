from pathlib import Path
from playwright.sync_api import sync_playwright
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from functools import partial
from threading import Thread
import json,sys
target=Path(sys.argv[1])
s=ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory=str(target)))
Thread(target=s.serve_forever,daemon=True).start()
base=f'http://127.0.0.1:{s.server_port}/gpu/'
def run(browser,w,h,name,full):
 page=browser.new_page(viewport={'width':w,'height':h})
 fail=[]
 page.on('pageerror',lambda e:fail.append(str(e)))
 page.goto(base,wait_until='networkidle');page.wait_for_function("window.bv")
 if page.evaluate('window.bv.error||null'):raise RuntimeError(page.evaluate("window.bv.error"))
 def b(a,n,m,v=False,quick=False):return page.evaluate('x=>window.bv.bench(x)',dict(kind=a,n=n,mode=m,moving=v,diagnosticQuick=quick))
 if full:
  for n in [1,10,100,500,1000,3000]:
   order=['individual','instance'] if (n in (1,100,1000)) else ['instance','individual']
   rows={}
   for m in order:
    try:rows[m]=b('flag',n,m,False,n>=500)
    except Exception as e:
     if n<1000 or '停止' not in str(e):raise
     print('bounded stop',n,m,str(e).splitlines()[0],flush=True)
   if len(rows)<2:continue
   one,inst=rows['individual']['frames'],rows['instance']['frames']
   assert all(x['calls']==22*n and x['triangles']==2180*n for x in one)
   assert all(x['calls']==22 and x['triangles']==2180*n for x in inst)
  for m in ['merge','light','lod','cull']:
   q=b('flag',100,m,m in ('lod','cull'))
   if m=='merge':assert q['frames'][0]['triangles']==218000
   if m=='lod':assert q['lodRebuilds']>0
  for k in ['crate','bale','fence','tree','stone']:
   for m in ['individual','instance','merge','light','lod','cull']:
    q=b(k,10,m,m in ('lod','cull'))
  for n in [1,10,100,500,1000,3000,5000,10000]:
   b('stone',n,'instance')
  for c in [('flag',5000,'instance'),('flag',1000,'merge'),('stone',10000,'lod'),('bale',1000,'individual')]:
   try:b(*c)
   except Exception as e:assert '停止' in str(e)
   else:raise AssertionError(c)
 else:
  q=b('flag',10,'instance');assert all(f['calls']==22 and f['triangles']==21800 for f in q['frames'])
  q=b('crate',10,'merge'); assert all(f['calls']==16 for f in q['frames'])
  q=b('stone',100,'lod',True); assert q['lodRebuilds']>0
  q=b('flag',100,'cull',True); assert any(f['calls']<2200 for f in q['frames'])
 assert not fail,fail
 page.screenshot(path=str(target/'gpu'/f'BV-{name}-{w}.png'),full_page=True)
 page.locator('#count').select_option('1')
 with page.expect_download() as d:page.locator('#save').click()
 assert d.value.suggested_filename=='Workshop4-BV.json'
 rows=page.evaluate('window.bv.history')
 (target/'gpu'/f'BV-{name}-{w}.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2))
 print(name,w,len(rows),rows[0]['env']['renderer'],flush=True)
 page.close()
with sync_playwright() as pw:
 if len(sys.argv)>2 and sys.argv[2]=='edge':
  with pw.chromium.launch(channel='msedge',headless=False,args=['--no-first-run']) as edge:run(edge,1280,850,'windows-edge',True)
 else:
  with pw.chromium.launch(executable_path='/workspace/scratch/e622c1e9421e/yama-work/run-browser/chromium',headless=True,args=['--no-sandbox','--use-angle=swiftshader','--enable-unsafe-swiftshader']) as cb:
   run(cb,1280,850,'chromium',True)
   run(cb,390,844,'chromium',False)

