"""Local-only staged navigation observation (Atlas AJ), never formal CI."""
import argparse, hashlib, json, re, subprocess, threading, time
from collections import Counter
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit, parse_qs
from playwright.sync_api import sync_playwright, TimeoutError as PWTimeout

REFS = ['3e31b98422b035d793462959ae279e895f3f4b64', '04bd3ae4eaa07e46ae604071f51ee5262df23d3a']
CASES = {'normal': True, 'late-chunk': True, 'wrong-body': False, 'missing-id': False, 'deadline': False}
DEADLINE_MS = 1200
ORIGINAL='EK-0131'; DEST='EK-0130'

def sha(s):
    return hashlib.sha256(s).hexdigest()

def alter(raw, object_id, function):
    pat = re.compile(rb'(<script id="' + object_id.encode() + rb'" type="application/json">)(.*?)(</script>)',re.S)
    def replace(m):
        new=json.dumps(function(json.loads(m[2])), ensure_ascii=False, separators=(',', ':')).replace('<','\\u003c').encode()
        return m[1]+new+m[3]
    out,n=pat.subn(replace,raw)
    assert n==1, (n, object_id)
    return out

# Browser instrumentation watches public DOM and independently checks separately pinned text.
# It is injected by the probe, not shipped product behavior.
INIT = r"""(cfg)=>{
const events=[], seen=new Set(); let raf=false;
const stamp=(n,x={})=>{ if(!seen.has(n)){seen.add(n);events.push({phase:n,doc_ms:performance.now(),...x});}};
window.__atlasAJ={events,origin:performance.timeOrigin};
const isTarget=new URL(location.href).searchParams.get("ref")===cfg.target;
const id=isTarget?cfg.target:cfg.original;const expected=isTarget?cfg.expected:cfg.backBody;
stamp('document-script-start',{id,readyState:document.readyState});
function scan(){
  const payload=document.getElementById('payload'),prov=document.getElementById('provenance');
  if(!seen.has('embedded-data-ready') && payload && prov){
    try{const rows=JSON.parse(payload.textContent);JSON.parse(prov.textContent);stamp('embedded-data-ready',{records:rows.length,hasExpectedId:rows.some(r=>r.id===id)});}catch{}
  }
  const q=document.getElementById('search')?.value,count=document.getElementById('count')?.textContent;
  if(q===id&&count?.length)stamp('article-filter',{query:q,count});
  const target=document.getElementById(id),ids=[...document.querySelectorAll('.article')].filter(e=>e.getClientRects().length).map(e=>e.id);
  if(target && ids.length===1&&ids[0]===id){
    stamp('article-visible',{ids});if(target.open)stamp('details-open');
  }
  const story=target?.querySelector('.narrative-text');
  if(story&&story.getClientRects().length)stamp('visible-body-observed',{exact:story.textContent===expected});
  if(target?.open&&story&&story.getClientRects().length&&story.textContent===expected&&q===id&&count==='1'&&ids.length===1&&ids[0]===id){
    stamp('visible-body-exact');
    if(!raf){raf=true;requestAnimationFrame(()=>requestAnimationFrame(()=>{
      // Two frame callbacks and a live layout box are a proxy, not a compositor proof.
      if(story.getClientRects().length&&story.textContent===expected&&target.open)stamp('layout-double-raf');
    }));}
  }
}
new MutationObserver(scan).observe(document,{attributes:true,childList:true,subtree:true,characterData:true});
document.addEventListener('DOMContentLoaded',()=>{stamp('dom-content-loaded');scan();},{once:true});
window.addEventListener('load',()=>stamp('window-load'),{once:true});
window.addEventListener('pageshow',e=>{window.__atlasAJ.pageshow={doc_ms:performance.now(),persisted:e.persisted};scan();});
}"""

def execute(opts):
    def read(ref,path):
        return subprocess.check_output(['git','-C',str(opts.repo),'show',f'{ref}:{path}'])
    material={}
    for ref in REFS:
        html=read(ref,'prototype/eikyouki/index.html')
        corpus=read(ref,'prototype/eikyouki/eikyouki_records.json')
        articles=json.loads(corpus)['publication']['articles']
        bodies={i:articles[i]['narrative_text'] for i in [ORIGINAL,DEST]}
        wrong=alter(html,'provenance',lambda p:(p['publication']['articles'][DEST].update(narrative_text='故障対照') or p))
        missing=alter(html,'payload',lambda rows:[r for r in rows if r['id']!=DEST])
        material[ref] = {'html':html,'wrong-body':wrong,'missing-id':missing,'bodies':bodies,
                         'input':{'head':ref,'tree':subprocess.check_output(['git','-C',str(opts.repo),'rev-parse',ref+'^{tree}'],text=True).strip(),
                                  'html_sha256':sha(html),'oracle_json_sha256':sha(corpus),'body_sha256':sha(bodies[DEST].encode())}}
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            url=urlsplit(self.path); parts=url.path.strip('/').split('/')
            if len(parts)!=2 or parts[0] not in material or parts[1] not in CASES:
                self.send_error(404);return
            ref,case=parts; target=parse_qs(url.query).get('ref')==[DEST]
            data=material[ref].get(case,material[ref]['html']) if target else material[ref]['html']
            self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8')
            self.send_header('Content-Length',str(len(data)));self.end_headers()
            try:
                if target and case in ('late-chunk','deadline'):
                    self.wfile.write(data[:4000]);self.wfile.flush();time.sleep(.34 if case=='late-chunk' else 1.8)
                    self.wfile.write(data[4000:])
                else:self.wfile.write(data)
            except (BrokenPipeError, ConnectionResetError): pass
        def log_message(self,*a): pass
    cases=[]
    with ThreadingHTTPServer(('127.0.0.1',0),Handler) as svc:
      threading.Thread(target=svc.serve_forever,daemon=True).start()
      try:
        with sync_playwright() as pw:
          engines=[('Chromium',pw.chromium,opts.chromium),('WPE-WebKit',pw.webkit,opts.wpe),('Playwright-WebKit',pw.webkit,opts.gtk)]
          for name,eng,bin_path in engines:
            if not bin_path:continue
            with eng.launch(executable_path=str(bin_path),args=['--no-sandbox'] if name=='Chromium' else []) as browser:
              for ref in REFS:
                bodies=material[ref]['bodies']
                for width in (375,1280):
                  for motion in ('no-preference','reduce'):
                    for test, expected in CASES.items():
                      with browser.new_page(viewport={'width':width,'height':900},reduced_motion=motion) as page:
                        page.add_init_script('('+INIT+')('+json.dumps(dict(original=ORIGINAL,target=DEST,expected=bodies[DEST],backBody=bodies[ORIGINAL]))+');')
                        base=f'http://127.0.0.1:{svc.server_port}/{ref}/{test}/'
                        page.goto(base+'#'+ORIGINAL)
                        page.wait_for_function('window.__atlasAJ?.events.some(e=>e.phase==="layout-double-raf")',timeout=4000)
                        marks=[]
                        match=lambda u: parse_qs(urlsplit(u).query).get('ref')==[DEST] and urlsplit(u).fragment in ('',DEST)
                        start=time.monotonic()
                        mark=lambda phase,**kw:marks.append({'phase':phase,'elapsed_ms':round((time.monotonic()-start)*1000,3),**kw})
                        page.on('framenavigated',lambda frame: mark('main-frame-url-commit') if frame==page.main_frame and match(frame.url) else None)
                        page.on('response',lambda response:mark('http-response',status=response.status) if match(response.url) else None)
                        page.locator('#EK-0131[open] .narrative-reference').filter(has_text=DEST).click(no_wait_after=True,timeout=4000)
                        page.wait_for_url('**/*ref=EK-0130#EK-0130',wait_until='commit',timeout=4000)
                        mark('url-only-accepted')
                        weak=True
                        immediate=page.evaluate('''() => ({ready:document.readyState,ids:[...document.querySelectorAll(".article")].map(e=>e.id)})''')
                        elapsed=(time.monotonic()-start)*1000
                        try:
                            page.wait_for_function('window.__atlasAJ?.events.some(e=>e.phase==="layout-double-raf")',timeout=max(1,DEADLINE_MS-elapsed))
                            strong=(time.monotonic()-start)*1000 <= DEADLINE_MS
                            mark('body-verifier-result',pass_=strong)
                        except PWTimeout:
                            strong=False;mark('deadline-timeout')
                        reached=page.evaluate('window.__atlasAJ')
                        # Back is verified independently of forward verdict and does not increase its deadline.
                        page.go_back(wait_until='commit',timeout=5000)
                        page.wait_for_function('location.hash==="#EK-0131" && !new URL(location.href).searchParams.has("ref") && window.__atlasAJ?.events.some(e=>e.phase==="layout-double-raf")',timeout=5000)
                        mark('back-original-document-article-body-verified')
                        ret=page.evaluate('window.__atlasAJ')
                        row=dict(engine=name,version=browser.version,head=ref,width=width,motion=motion,case=test,
                                 expected=expected,weak=weak,strong=strong,pass_=strong==expected,
                                 immediate=immediate,driver=marks,target_document=reached,back_document=ret)
                        cases.append(row)
                        print(name,ref[:7],width,motion,test,strong,row['pass_'],flush=True)
      finally: svc.shutdown()
    summary=Counter((r['engine'],r['case'],r['strong']) for r in cases)
    opts.output.write_text(json.dumps({'routing':'loopback only','deadline_driver_ms_from_click_start':DEADLINE_MS,'provenance':[m['input'] for m in material.values()],
                    'paint':'Double rAF + nonempty exact body layout, not a browser compositor completion signal.',
                    'data':'Parseable embedded payload and provenance observed; separate from DOMContentLoaded. No API fetch assumed.',
                    'not_run':[name for name,path in [('Chromium',opts.chromium),('WPE-WebKit',opts.wpe),('Playwright-WebKit',opts.gtk)] if not path],
                    'summary':[{'engine':k[0],'case':k[1],'body_accept':k[2],'count':v} for k,v in sorted(summary.items())],
                    'cases':cases},ensure_ascii=False,indent=2)+'\n')
    return 0 if cases and all(r['pass_'] for r in cases) else 1

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('repo',type=Path);p.add_argument('output',type=Path)
    p.add_argument('--chromium',type=Path);p.add_argument('--wpe',type=Path);p.add_argument('--gtk',type=Path)
    raise SystemExit(execute(p.parse_args()))
