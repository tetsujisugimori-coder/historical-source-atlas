"""Focused independent expected-value Playwright acceptance."""
import contextlib,json,os,re,subprocess,sys
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
out=Path(sys.argv[1]).resolve()
photos=Path(sys.argv[2]).resolve()
photos.mkdir(exist_ok=True)
server=subprocess.Popen([sys.executable,str(out/"serve_atlas.py"),"--port","0","--no-open"],stdout=subprocess.PIPE,text=True)
url=server.stdout.readline().strip().split("Atlas: ",1)[1]
results=[]
try:
 with sync_playwright() as p:
  engines=[("Chromium",p.chromium,{"executable_path":os.environ.get("ATLAS_CHROMIUM","/usr/bin/chromium"),"args":["--no-sandbox"]})]
  if os.environ.get("ATLAS_WEBKIT"):engines.append(("WPE-WebKit",p.webkit,{"executable_path":os.environ["ATLAS_WEBKIT"]}))
  for name,engine,launch in engines:
   with contextlib.closing(engine.launch(**launch)) as browser:
    for width in (390,1280):
     page=browser.new_page(viewport={"width":width,"height":820})
     errors=[]
     page.on("pageerror",lambda err: errors.append(str(err)))
     hits=page.locator("#results [data-id]")
     cases=[]
     page.goto(url)
     expect(hits).to_have_count(249)
     assert set(hits.evaluate_all("(xs)=>xs.map(x=>x.dataset.id)"))==set([f"EK-{i:04d}" for i in range(1,193)]+[f"HG-{i:04d}" for i in range(1,58)])
     assert page.locator('#results [data-id="HG-0058"]').count()==0
     for n in range(52,58):
      slug=f"HG-{n:04d}"; page.goto(url+"?q="+slug)
      expect(hits).to_have_count(1)
      expect(hits.first).to_have_attribute("data-id",slug)
      expect(hits.first.locator("a").first).to_have_attribute("href","../hojo-godaiki/#"+slug)
      expect(hits.first.get_by_text("固定翻刻の節へ")).to_have_attribute("href",re.compile("oldid=214098"))
     page.goto(url+"?q=HG-0058")
     expect(hits).to_have_count(0)
     cases.append("published-scope-and-volume10-6-positive-1-negative")
     page.goto(url+"?q=EK-0130&work=EIKYOUKI")
     expect(hits).to_have_count(1)
     expect(hits.first).to_have_attribute("data-id","EK-0130")
     expect(hits.first.locator("h2")).to_have_text("京都軍之事")
     expect(hits.first.get_by_text("固定翻刻の節へ")).to_have_attribute("href",re.compile("oldid=218476"))
     page.locator('#results a').first.click()
     expect(page).to_have_url(re.compile(r'\?ref=EK-0130#EK-0130$'))
     page.go_back()
     expect(hits.first).to_have_attribute("data-id","EK-0130")
     expect(page.locator('[name="q"]')).to_have_value("EK-0130")
     cases.append("combined-filter-direct-return")
     page.goto(url+"?work=EIKYOUKI")
     far=page.locator('[data-id="EK-0018"] a').first
     far.evaluate("a=>a.scrollIntoView({block:'center'})")
     scroll=page.evaluate("window.scrollY")
     assert scroll>500,scroll
     far.click()
     page.go_back()
     page.wait_for_function("y=>Math.abs(window.scrollY-y)<=5",arg=scroll)
     expect(page.locator('[name="work"]')).to_have_value("EIKYOUKI")
     cases.append("scroll-position-restored")
     page.goto(url+"?q=EK-0130&work=HOJO-GODAIKI")
     expect(hits).to_have_count(0)
     expect(page.locator("#results")).to_contain_text("条件に合う記事がありません")
     page.goto(url+"?from=1600&to=1400")
     expect(hits).to_have_count(0)
     expect(page.locator("#count")).to_contain_text("年の範囲")
     cases+=["empty-work-mismatch","inverse-date-range"]
     page.goto(url+"?castle=古河城")
     expect(page.locator('#results [data-id="EK-0138"]')).to_be_visible()
     page.goto(url+"?castle=これは史料にない城名")
     expect(hits).to_have_count(0)
     cases.append("castle-positive-negative")
     page.goto(url+"?view=timeline&q=HG-0040")
     expect(hits.first).to_have_attribute("data-id","HG-0040")
     expect(hits.first).to_contain_text("天文六年夏")
     expect(hits.first).to_contain_text("月日への換算なし")
     page.goto(url+"?view=timeline&certainty=sequence")
     expect(hits).to_have_count(1)
     expect(hits.first).to_have_attribute("data-id","EK-0056")
     expect(hits.first).to_contain_text("歴史上の発生順の認定には用いない")
     cases.append("season-and-text-order")
     page.goto(url+"?view=themes&q=HG-0022")
     expect(hits.first).to_contain_text("編集分類： 政治・統治")
     expect(hits.first).to_contain_text("老士の伝聞")
     page.goto(url+"?view=person")
     expect(hits).to_have_count(8)
     expect(page.locator("#results")).to_contain_text("別表記です")
     cases.append("theme-voice-eight-mentions")
     page.goto(url+"?compare=EK-0130&compare=HG-0040&compare=bad&compare=EK-0130")
     expect(page.locator(".compare-card")).to_have_count(2)
     expect(page.locator(".compare-card").first).to_contain_text("EK-0130")
     expect(page.locator(".compare-card").last).to_contain_text("HG-0040")
     page.get_by_role("button",name="HG-0040を比較から外す").click()
     expect(page.locator(".compare-card")).to_have_count(1)
     page.reload()
     expect(page.locator(".compare-card")).to_have_count(1)
     assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
     cases+=["comparison-URL-validation-reload","no-overflow"]
     page.goto(url+"?q=HG-0040&view=timeline&compare=EK-0130&compare=HG-0040")
     expect(hits).to_have_count(1)
     page.screenshot(path=str(photos/f"{name}-{width}.png"),full_page=True)
     page.goto(url+"test-sheet.html")
     page.evaluate("""localStorage.setItem("atlas-research-v2-test-sheet", JSON.stringify({schema:1,device:"old243",results:[{id:"基本 01",status:"PASS",note:"old243"}]}))""")
     page.reload()
     expect(page.get_by_label("基本 01 判定")).to_have_value("NOT_TESTED")
     page.get_by_label("基本 01 判定").select_option("PASS")
     page.get_by_label("基本 01 観察").fill("合成テスト・実機合格ではない")
     page.get_by_role("button",name="このブラウザーへ保存").click()
     page.reload()
     expect(page.get_by_label("基本 01 判定")).to_have_value("PASS")
     expect(page.get_by_label("追加 06 判定")).to_have_value("NOT_TESTED")
     page.get_by_role("button",name="控えを表示").click()
     assert json.loads(page.locator("#record").input_value())["results"][0]["note"]=="合成テスト・実機合格ではない"
     cases.append("worksheet-persistence-export")
     assert not errors,errors
     results.append({"engine":name,"version":browser.version,"width":width,"cases":cases})
     page.close()
finally:
 server.terminate()
 server.wait(timeout=5)
 (photos/"browser-results.json").write_text(json.dumps(results,ensure_ascii=False,indent=2)+"\n")
print(json.dumps(results,ensure_ascii=False,indent=2))
