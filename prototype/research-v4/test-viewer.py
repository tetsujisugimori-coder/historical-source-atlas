import os,re,json,pathlib,collections
from playwright.sync_api import sync_playwright
P=pathlib.Path(__file__).resolve().parent
def records(p):
 return json.loads(re.search(r'id="atlas-data" type="application/json">(.*?)</script>',p.read_text(),re.S)[1])['rows']
a=records(P.parent/'research-v3/index.html');b=records(P/'index.html')
cols=['id','year','fixedSource','precision','date','name','place','source']
expected=lambda rows:[tuple(r.get(c) for c in cols) for r in rows]
assert expected(a)==expected(b) and len(set(x['id'] for x in b))==249
d=json.loads((P/'date-coverage.json').read_text())
assert [x['id'] for x in d['rows']]==[x['id'] for x in b]
assert collections.Counter(x['status'] for x in d['rows'])=={'UNCHECKED':244,'PARTIAL':5}
assert len([d for r in b if r['id']=='HG-0040' for d in r['dates'] if d.get('indexed') is not False])==11
url=(P/'index.html').as_uri()
root=pathlib.Path(os.environ.get('BROWSERS','/workspace/scratch/e622c1e9421e/yama-work/run-browser'))
shots=pathlib.Path(os.environ.get('ATLAS4_SHOTS','/tmp/atlas4/viewer-shots'));shots.mkdir(exist_ok=True)
cases=[
 ('',249,None),('?coverage=PARTIAL',5,None),('?coverage=VERIFIED',0,None),('?q=HG-0040&dateScope=embedded&from=1537&to=1537&datePrecision=season',1,['天文六年の夏']),('?q=HG-0040&dateScope=embedded&from=1537&to=1537&datePrecision=day',1,['同十五日']),('?q=HG-0040&dateScope=article&from=1537&to=1537',0,None),('?q=HG-0040&dateScope=tradition&from=1189&to=1189',1,['文治五年の夏']),('?q=HG-0040&dateScope=tradition&from=1537&to=1537',0,None),('?q=HG-0044&datePrecision=sequence',1,['三十年以前']),('?q=HG-0044&datePrecision=sequence&from=1219',0,None),('?q=EK-0056&datePrecision=sequence',1,['其後']),('?q=HG-0022&datePrecision=season&from=1491',1,['延徳年中の秋']),('?q=HG-0022&datePrecision=day&from=1491',0,None),('?view=themes&themeScope=sourceConfirmed&theme=宗教・信仰',2,None),('?view=themes&themeScope=sourceConfirmed&theme=教訓',1,None),('?view=themes&themeScope=words&theme=城郭',68,None),('?view=themes&themeScope=manual',5,None)
]
cases.extend((f'?q=HG-{i:04d}&coverage=UNCHECKED&certainty=unknown',1,None) for i in range(52,58))
cases.extend((f'?q=HG-{i:04d}&dateScope=article&from=1&to=9999',0,None) for i in range(52,58))
cases.append(('?q=HG-0058',0,None))
with sync_playwright() as pw:
 for tag,ex,browser in [('Chromium',pathlib.Path(os.environ.get('ATLAS_CHROMIUM',str(root/'chromium'))),pw.chromium),('WPE',pathlib.Path(os.environ.get('ATLAS_WEBKIT',str(root/'webkit-2336/minibrowser-wpe/MiniBrowser'))),pw.webkit)]:
  opts={'executable_path':str(ex)}
  if tag=='Chromium': opts['args']=['--no-sandbox']
  with browser.launch(**opts) as driver:
   for w in (390,1280):
    page=driver.new_page(viewport={'width':w,'height':920});errs=[];page.on('pageerror',lambda e: errs.append(str(e)))
    for params,n,wanted in cases:
     page.goto(url+params,wait_until='domcontentloaded')
     cnt=page.locator('#results article').count()
     assert cnt==n,(tag,w,params,cnt,n)
     assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),(tag,w,params,'overflow')
     if wanted:
      matches=page.locator('.date-matches .dateLine').all_inner_texts()
      assert len(matches)==len(wanted) and all(a in b for a,b in zip(wanted,matches)),(tag,w,params,matches,wanted)
     if params in ('',cases[3][0],cases[13][0]):
      page.screenshot(path=str(shots/f'{tag}-{w}-{n}.png'))
    assert not errs,errs
    print(tag,w,len(cases),'PASS')
