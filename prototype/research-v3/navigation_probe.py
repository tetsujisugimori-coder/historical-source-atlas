"""Bounded research probe. Does not replace an official GitHub run."""
import hashlib,json,os,subprocess,sys,time,threading
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from playwright.sync_api import sync_playwright
repo=sys.argv[1]
refs=['3e31b98422b035d793462959ae279e895f3f4b64','04bd3ae4eaa07e46ae604071f51ee5262df23d3a']
files={}
for ref in refs:
 def at(path):return subprocess.check_output(['git','-C',repo,'show',f'{ref}:{path}'])
 files[ref]=at('prototype/eikyouki/index.html')
expected=json.loads(at('prototype/eikyouki/eikyouki_records.json'))['publication']['articles']['EK-0130']['narrative_text']
visible="""() => [...document.querySelectorAll('.article')].filter(e=>e.getClientRects().length).map(e=>e.id)"""
class Handler(BaseHTTPRequestHandler):
 def do_GET(self):
  base=self.path.split('/')[1]
  raw=files.get(base)
  if raw is None:self.send_error(404);return
  self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8')
  self.send_header('Content-Length',str(len(raw)));self.end_headers()
  if '?ref=EK-0130' in self.path and self.path.startswith('/'+base+'/delay/'):
   self.wfile.write(raw[:4000]);self.wfile.flush();time.sleep(.36);self.wfile.write(raw[4000:])
  else: self.wfile.write(raw)
 def log_message(self,*args):pass
svc=ThreadingHTTPServer(('127.0.0.1',0),Handler)
threading.Thread(target=svc.serve_forever,daemon=True).start()
out=[]
with sync_playwright() as p:
 env=os.environ
 engines=[('Chromium',p.chromium,env.get('ATLAS_CHROMIUM','/usr/bin/chromium'))]
 if env.get('ATLAS_WEBKIT'):engines.append(('WPE-WebKit',p.webkit,env['ATLAS_WEBKIT']))
 for name,engine,exe in engines:
  with engine.launch(executable_path=exe,args=['--no-sandbox'] if name=='Chromium' else []) as br:
   for ref in refs:
    for width in [375,1280]:
     for mode in ['no-preference','reduce']:
      for test in ['normal','delay','wrong-body','wrong-id']:
       with br.new_page(viewport={'width':width,'height':900},reduced_motion=mode) as page:
        seed=f'http://127.0.0.1:{svc.server_port}/{ref}/{test}/'
        if test in ('wrong-body','wrong-id'):
         def fault(route):
          body=files[ref].decode()
          if test=='wrong-body':body=body.replace('</body>','<script>document.querySelector("#EK-0130 .narrative-text")?.replaceChildren("故障対照");</script></body>')
          else:body=body.replace('</body>','<script>document.querySelector("#EK-0130")?.remove();</script></body>')
          return route.fulfill(body=body,status=200,content_type='text/html; charset=utf-8')
         page.route('**/*ref=EK-0130*',fault)
        page.goto(seed+'#EK-0131')
        page.locator('#EK-0131[open] .narrative-reference').filter(has_text='EK-0130').click()
        page.wait_for_url('**/*ref=EK-0130#EK-0130',wait_until='commit')
        try: snapshot=page.evaluate(visible)
        except Exception: snapshot=None
        try:
         page.wait_for_function('text=>document.readyState!=="loading" && document.querySelector("#EK-0130[open] .narrative-text")?.textContent===text',arg=expected,timeout=2200)
         accepted=page.evaluate(visible)==['EK-0130']
        except Exception:accepted=False
        ok=accepted==(test in ['normal','delay'])
        out.append(dict(engine=name,version=br.version,ref=ref,width=width,motion=mode,case=test,immediate=snapshot,body_check=accepted,pass_=ok))
        print(name,ref[:7],width,mode,test,ok,flush=True)
svc.shutdown()
print(json.dumps(out,ensure_ascii=False),flush=True)
sys.exit(not all(x['pass_'] for x in out))
