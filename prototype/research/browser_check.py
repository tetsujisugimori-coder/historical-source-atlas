"""Bounded browser acceptance of the research surface; canonical HTML untouched."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright
import argparse, json

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass

def check(page, origin, filename):
    def rows(): return page.locator("article").count()
    def selectors(**q):
        for name,value in q.items(): page.locator('[name="'+name+'"]').select_option(value)
    def submit(): page.get_by_role('button',name='適用').click()
    page.goto(origin+'/works/')
    page.get_by_role('link',name='史料横断閲覧').click()
    assert rows()==243
    selectors(work='HOJO-GODAIKI',volume='8')
    page.locator('[name=q]').fill('関東侍老')
    submit()
    assert rows()==1 and page.locator('article').get_attribute('data-id')=='HG-0044'
    assert 'volume=8' in page.url
    page.get_by_role('link',name='記事へ').click()
    assert page.url.endswith('/hojo-godaiki/#HG-0044') and page.locator('#HG-0044').count()==1
    page.go_back()
    assert rows()==1 and page.locator('[name=q]').input_value()=='関東侍老'
    page.goto(origin+'/research/?view=timeline&work=HOJO-GODAIKI&from=1537&to=1537&certainty=relative')
    assert rows()==1 and page.locator('article').get_attribute('data-id')=='HG-0040'
    assert page.get_by_text('天文六年夏',exact=False).count()==1
    assert '1537-06-01' not in page.locator('#results').inner_text()
    page.goto(origin+'/research/?view=themes&theme=仏教・神道・信仰')
    assert rows()==1 and page.locator('article').get_attribute('data-id')=='EK-0138'
    page.goto(origin+'/research/?view=person')
    assert rows()==8
    assert '同一性未確認' in page.locator('#results').inner_text()
    assert '長氏' in page.locator('#results').inner_text()
    assert '氏茂' in page.locator('#results').inner_text()
    assert page.evaluate("document.documentElement.scrollWidth===window.innerWidth")
    page.screenshot(path=str(filename))
    page.goto(origin+'/research/?from=1700&to=1500')
    assert rows()==0 and '範囲' in page.locator('#count').inner_text()

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('site',type=Path);p.add_argument('dir',type=Path)
    p.add_argument('chromium');p.add_argument('webkit');a=p.parse_args()
    s=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(a.site)));Thread(target=s.serve_forever,daemon=True).start()
    a.dir.mkdir(exist_ok=True,parents=True)
    with sync_playwright() as pw:
        for engine,binary in [('chromium',a.chromium),('webkit',a.webkit)]:
            b=getattr(pw,engine).launch(executable_path=binary,args=['--no-sandbox'] if engine=='chromium' else [])
            try:
                for w in [1280,390]:
                    page=b.new_page(viewport={"width":w,"height":900});page.set_default_timeout(9000)
                    check(page,'http://127.0.0.1:'+str(s.server_port),a.dir/(engine+'-'+str(w)+'.png'))
                    print(json.dumps({'engine':engine,'width':w,'status':'PASS'}),flush=True);page.close()
            finally: b.close()
    s.shutdown()
