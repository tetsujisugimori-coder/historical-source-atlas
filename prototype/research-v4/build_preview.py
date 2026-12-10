"""Build a fixed private Atlas v4 review preview; no deployment."""
import hashlib,json,shutil,subprocess,sys
from pathlib import Path
here=Path(__file__).resolve().parent
repo=here.parent.parent
output=Path(sys.argv[1]).resolve()
def git(*args): return subprocess.check_output(["git","-C",str(repo),*args],text=True).strip()
if output.exists(): raise SystemExit("Use a new output folder")
if git("status","--porcelain","--untracked-files=all"): raise SystemExit("Build from a clean fixed checkout")
head,tree=git("rev-parse","HEAD"),git("rev-parse","HEAD^{tree}")
subprocess.run([sys.executable,str(here.parent/"build_pages.py"),str(output/"site")],check=True)
for p in (here/"package").iterdir():
 if p.is_file():shutil.copyfile(p,output/p.name)
p=output/"site"/"works"/"index.html"
html=p.read_text(encoding="utf8")
marker="</ul></main>"
assert html.count(marker)==1
p.write_text(html.replace(marker,'<li><a href="../research/">史料横断閲覧 第4次研究試作</a><p>正式公開とは別です</p></li>'+marker),encoding="utf8")
research=output/"site"/"research";research.mkdir()
for n in ("index.html","research.css","app.js","test-sheet.html","test-sheet.js","test-sheet-validation.js"):
 shutil.copyfile(here/n,research/n)
for n in ("date-coverage.json","coverage.json","study-data.js","coverage.csv"):
 q=here/n
 if q.is_file():shutil.copyfile(q,research/n)
subprocess.run([sys.executable,str(here/"stamp-test-sheet.py"),str(research/"test-sheet.html"),head,tree],check=True)
manifest=dict(repository="tetsujisugimori-coder/historical-source-atlas",head=head,tree=tree,version="atlas-research-v4",scope="243 publicly available articles; private preview (not a release)")
manifest["files"]={p.relative_to(output).as_posix():{"bytes":p.stat().st_size,"sha256":hashlib.sha256(p.read_bytes()).hexdigest()} for p in sorted(output.rglob("*")) if p.is_file()}
(output/"manifest.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
