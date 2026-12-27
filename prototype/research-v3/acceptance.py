"""Browser integration and named controls. python FILE http://.../research/ OUT_DIR."""
from pathlib import Path
from urllib.parse import urlencode
import json,os,sys
from playwright.sync_api import sync_playwright
url=sys.argv[1].rstrip('/')+'/'
out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
castle_expected=set('EK-0052 EK-0053 EK-0054 EK-0055 EK-0056 EK-0057 EK-0058 EK-0059 EK-0060 EK-0061 EK-0062 EK-0063 EK-0064 EK-0065 EK-0066 EK-0067 EK-0068 EK-0069 EK-0079 EK-0082 EK-0083 EK-0084 EK-0085 EK-0086 EK-0087 EK-0088 EK-0089 EK-0090 EK-0091 EK-0092 EK-0093 EK-0094 EK-0095 EK-0096 EK-0097 EK-0098 EK-0099 EK-0100 EK-0101 EK-0102 EK-0132 EK-0133 EK-0134 EK-0135 EK-0136 EK-0137 EK-0138 EK-0144 EK-0146 EK-0147 EK-0148 EK-0149 EK-0152 EK-0157 EK-0158 EK-0159 EK-0167 EK-0187 EK-0192 HG-0007 HG-0013 HG-0023 HG-0037 HG-0043 HG-0048 HG-0053 HG-0054 HG-0055'.split())
manual_expected=set('EK-0138 EK-0186 HG-0001 HG-0022 HG-0044'.split())
person_expected=set('HG-0001 HG-0002 EK-0184 EK-0186 EK-0187 EK-0189 EK-0190 EK-0192'.split())
report=[]
with sync_playwright() as pw:
 for engine,path in [('chromium',os.environ.get('ATLAS_CHROMIUM','/usr/bin/chromium')),('webkit',os.environ.get('ATLAS_WEBKIT'))]:
  if path is None: continue
  kwargs={'executable_path':path}
  if engine=='chromium': kwargs['args']=['--no-sandbox']
  browser=getattr(pw,engine).launch(**kwargs)
  for width,height in [(1280,900),(390,844)]:
    context=browser.new_context(viewport={'width':width,'height':height})
    page=context.new_page();page.set_default_timeout(6000)
    errs=[]
    page.on('pageerror',lambda err:errs.append(str(err)))
    checks=[]
    def check(label,flag):
        checks.append({'case':label,'passed':bool(flag)})
    def visit(name=None,**q):
        page.goto(url+('?' + urlencode(q,doseq=True) if q else ''))
        page.wait_for_function("document.querySelector('#count')?.textContent!==''")
        if name: page.screenshot(path=str(out/f'{engine}-{width}-{name}.png'))
        return page.locator('#results article').evaluate_all('(xs)=>xs.map(x=>x.dataset.id)')
    ids=visit('initial')
    check('249 exact IDs',sorted(ids)==sorted([f'EK-{i:04d}' for i in range(1,193)]+[f'HG-{i:04d}' for i in range(1,58)]))
    check('castle independent baseline ordering-agnostic IDs',set(visit('castle',view='themes',theme='城郭',themeScope='words'))==castle_expected)
    check('manual five IDs',set(visit('topics',view='themes',themeScope='manual'))==manual_expected)
    check('intentional overlap one',len(castle_expected&manual_expected)==1)
    check('no inferred source confirmation',visit(view='themes',themeScope='sourceConfirmed')==['HG-0040'])
    check('no inferred automatic classification',visit(view='themes',themeScope='auto')==[])
    check('manual and castle do not mix',visit(view='themes',theme='城郭',themeScope='manual')==[])
    check('person representative eight',set(visit('people',view='person'))==person_expected)
    check('unaltered distinct person labels',all(x in page.locator('#results').inner_text() for x in ['いせ新九郎氏茂','伊勢新九郎長氏入道宗瑞']))
    check('HG-0040 tradition indexed',visit('timeline',q='HG-0040',view='timeline',dateScope='tradition',**{'from':1213,'to':1213})==['HG-0040'])
    check('HG-0040 not representative',visit(q='HG-0040',dateScope='article',**{'from':1213,'to':1213})==[])
    check('unanchored not unbounded',visit(q='HG-0040',dateScope='embedded',**{'from':9999,'to':9999})==[])
    check('undated representative retained',visit('unknown',q='HG-0040',view='timeline',certainty='unknown')==['HG-0040'])
    check('unanchored + edition visible',all(x in page.locator('#results').inner_text() for x in ['二十四五年以来','固定翻刻','代表年代未付与']))
    check('reverse years rejected',visit(**{'from':1550,'to':1530})==[] and '確認' in page.locator('#count').inner_text())
    check('all six volume X IDs searchable with no representative year',all(visit(q=f'HG-{i:04d}',certainty='unknown')==[f'HG-{i:04d}'] for i in range(52,58)))
    check('volume X not represented as arbitrary year',all(visit(q=f'HG-{i:04d}',dateScope='article',**{'from':1,'to':9999})==[] for i in range(52,58)))
    check('absent ID negative',visit(q='HG-0058')==[])
    visit('compare',compare=['HG-0040','HG-0022','HG-0058'])
    check('comparison restored and unpublished ignored',page.locator('#compare .compare-card').count()==2 and 'HG-0058' not in page.locator('#compare').inner_text())
    check('comparison includes evidence details',all(x in page.locator('#compare').inner_text() for x in ['照合範囲','成立事情','年代の根拠','固定翻刻の該当節へ']))
    visit(q='EK-0130')
    page.locator('#results article a',has_text='記事へ').click()
    page.wait_for_function("location.hash==='#EK-0130'")
    check('direct article exists',page.locator('#EK-0130').count()==1)
    page.go_back()
    page.wait_for_selector('#results article[data-id="EK-0130"]')
    check('back filter restored',page.locator('[name=q]').input_value()=='EK-0130')
    page.goto(url+'test-sheet.html')
    page.screenshot(path=str(out/f'{engine}-{width}-device.png'))
    page.locator('#device').fill('synthetic')
    page.locator('#export').click()
    valid=json.loads(page.locator('#record').input_value())
    def importing(raw,accept=True):
        page.locator('#record').fill(raw)
        page.once('dialog',lambda d:d.accept() if accept else d.dismiss())
        page.locator('#import').click()
        if ('読込みを中止' in page.locator('#state').inner_text()):
            page.remove_listener('dialog',page.listeners('dialog')[0]) if hasattr(page,'listeners') and page.listeners('dialog') else None
        return page.locator('#state').inner_text()
    valid['device']='receipt'
    assert valid['corpus']==249
    prior=dict(valid);prior.pop('corpus')
    prior['results'][0]['status']='PASS'
    page.locator('#record').fill(json.dumps(prior));page.locator('#import').click()
    check('243 legacy verdict not imported','中止' in page.locator('#state').inner_text() and page.locator('#device').input_value()=='synthetic')
    page.once('dialog',lambda d:d.accept())
    page.locator('#record').fill(json.dumps(valid)); page.locator('#import').click()
    check('valid JSON stages only',page.locator('#device').input_value()=='receipt' and page.evaluate("localStorage.getItem('atlas-research-v3-249-test-sheet')") is None)
    for name,bad in [('invalid JSON','{'),('unknown schema',json.dumps(dict(valid,schema=99))),('duplicate ID',json.dumps(dict(valid,results=[valid['results'][0],*valid['results'][:-1]]))),('missing status',json.dumps(dict(valid,results=[{'id':valid['results'][0]['id'],'note':''},*valid['results'][1:]])))]:
        page.locator('#record').fill(bad);page.locator('#import').click()
        check(name,'中止' in page.locator('#state').inner_text() and page.locator('#device').input_value()=='receipt')
    page.locator('#save').click();page.reload()
    check('storage survives reload',page.locator('#device').input_value()=='receipt')
    old=dict(valid,schema=1,device='v1');page.locator('#record').fill(json.dumps(old))
    page.once('dialog',lambda d:d.accept());page.locator('#import').click()
    check('old schema restores without replacing storage',page.locator('#device').input_value()=='v1' and page.evaluate("JSON.parse(localStorage.getItem('atlas-research-v3-249-test-sheet')).device")=='receipt')
    page.evaluate("()=>{Storage.prototype.setItem=function(){throw new Error('quota fault');};}")
    page.once('dialog',lambda d:d.accept());page.locator('#save').click()
    check('save failure leaves old state','保存できません' in page.locator('#state').inner_text() and page.evaluate("JSON.parse(localStorage.getItem('atlas-research-v3-249-test-sheet')).device")=='receipt')
    check('no runtime errors',not errs)
    report.append(dict(engine=engine,browser=browser.version,width=width,checks=checks,errors=errs))
    context.close()
  browser.close()
(out/'v3-browser-results.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print([(x['engine'],x['width'],sum(y['passed'] for y in x['checks']),len(x['checks'])) for x in report])
if not report or any(not y['passed'] for x in report for y in x['checks']): sys.exit(1)
