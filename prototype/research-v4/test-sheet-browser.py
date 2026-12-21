"""Isolated Playwright end-to-end fixture for staged sheet/receipt workflow (not native devices)."""
import hashlib, http.server, json, os, re, shutil, subprocess, sys, tempfile, threading, zipfile
from functools import partial
from pathlib import Path
from playwright.sync_api import sync_playwright

here = Path(__file__).resolve().parent
with tempfile.TemporaryDirectory(prefix="atlas4-sheet-test-") as work:
    d = Path(work)
    site = d / "site" / "research"; site.mkdir(parents=True)
    for name in ("test-sheet.html", "test-sheet.js", "test-sheet-validation.js"):
        shutil.copyfile(here/name, site/name)
    (site/"research.css").write_text("body{max-width:70rem;margin:auto}")
    meta = {"head":"b"*40, "tree":"a"*40}
    subprocess.run([sys.executable, here/"stamp-test-sheet.py", site/"test-sheet.html", meta["head"], meta["tree"]], check=True)
    html = (site/"test-sheet.html").read_bytes()
    meta["files"] = {"site/research/test-sheet.html":{"bytes":len(html),"sha256":hashlib.sha256(html).hexdigest()}}
    (d/"manifest.json").write_text(json.dumps(meta))
    goodzip = d/"kit.zip"
    with zipfile.ZipFile(goodzip,"w") as z:
        for f in [d/"manifest.json", *(site.glob("*"))]:
            z.write(f, f.relative_to(d))
    subprocess.run([sys.executable, here/"make-test-receipt.py", goodzip], check=True)
    rec = d/"kit.zip.test-receipt.json"
    r = json.loads(rec.read_text())
    assert r["zipSha256"] == hashlib.sha256(goodzip.read_bytes()).hexdigest()
    assert r["zipBytes"] == goodzip.stat().st_size
    port = http.server.ThreadingHTTPServer(("127.0.0.1",0), partial(http.server.SimpleHTTPRequestHandler,directory=d))
    threading.Thread(target=port.serve_forever,daemon=True).start()
    addr = f"http://127.0.0.1:{port.server_port}/site/research/test-sheet.html"
    with sync_playwright() as p:
        for name,width in [("chromium",1280),("chromium",390),("webkit",1280),("webkit",390)]:
            bin = os.environ.get("ATLAS_CHROMIUM" if name=="chromium" else "ATLAS_WEBKIT")
            if name=="webkit" and not bin:
                print("WPE NOT_RUN");continue
            with getattr(p,name).launch(executable_path=bin,headless=True) as b:
                profile = b.new_context(viewport={"width":width,"height":850},accept_downloads=True)
                page = profile.new_page(); page.goto(addr)
                page.on("dialog",lambda dialog: dialog.accept())
                assert meta["head"] in page.locator("#build-info").inner_text()
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                page.locator("#receipt").set_input_files(rec)
                page.get_by_text(re.compile(r["zipSha256"])).wait_for()
                for k,v in {"tester":"担当A","device":"Fixture","os":"Linux","browser":name,"browserVersion":b.version,"conditions":"隔離ブラウザー"}.items():page.locator("#"+k).fill(v)
                page.locator("#orientation").select_option("BOTH")
                page.locator("#now").click()
                page.get_by_label("T01 判定").select_option("PASS")
                page.get_by_label("T01 観察").fill("起動成功")
                page.locator("#save").click()
                page.get_by_text(re.compile("保存し読戻しました")).wait_for()
                with page.expect_download() as ref:
                    page.locator("#download").click()
                dt = json.loads(Path(ref.value.path()).read_text())
                assert dt["release"]["zipSha256"] == r["zipSha256"]
                assert dt["results"][0]["status"] == "PASS"
                page.close()
                page=profile.new_page();page.goto(addr);page.on("dialog",lambda dialog:dialog.accept())
                assert page.get_by_label("T01 判定").input_value() == "NOT_RUN"
                page.locator("#receipt").set_input_files(rec)
                page.get_by_text(re.compile(r["zipSha256"])).wait_for()
                page.locator("#restore").click()
                assert page.get_by_label("T01 判定").input_value() == "PASS"
                page.get_by_label("T01 観察").fill("反映前")
                page.locator("#record").fill(json.dumps(dt))
                page.locator("#import").click()
                assert page.get_by_label("T01 観察").input_value() == "起動成功"
                dt["release"]["zipSha256"]="d"*64
                page.locator("#record").fill(json.dumps(dt))
                page.locator("#import").click()
                page.get_by_text(re.compile("別の配布版です")).wait_for()
                assert page.get_by_label("T01 判定").input_value() == "PASS"
                page.locator("#notes-only").click()
                assert "起動成功" in page.locator("#old-notes").input_value() and "PASS" not in page.locator("#old-notes").input_value()
                page.locator("#record").fill('{"test":1,"test":2}')
                page.locator("#import").click()
                page.get_by_text(re.compile("キーが重複")).wait_for()
                # Same code, different package receipt must not restore former PASS.
                second = d/"second.json"
                second.write_text(json.dumps({**r,"zipSha256":"d"*64}))
                page.locator("#receipt").set_input_files(second)
                page.get_by_text(re.compile("d"*64)).wait_for()
                assert page.get_by_label("T01 判定").input_value() == "NOT_RUN"
                page.locator("#restore").click()
                page.get_by_text(re.compile("この配布版の記録はありません")).wait_for()
                print(name,width,b.version,"PASS")
    port.shutdown()
