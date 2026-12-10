"""Build an isolated, read-only Atlas research preview. No change to Pages pipeline."""
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
repo = here.parent.parent
output = Path(sys.argv[1]).resolve()
if output.exists():
    raise SystemExit("Use a new output directory")
build = lambda ref: subprocess.check_output(["git", "-C", str(repo), "rev-parse", ref], text=True).strip()
if subprocess.check_output(["git", "-C", str(repo), "status", "--porcelain", "--untracked-files=all"], text=True):
    raise SystemExit("Build from a clean fixed checkout")
subprocess.run([sys.executable, str(here.parent/"build_pages.py"), str(output/"site")], check=True)
for src in (here/"package").iterdir():
    shutil.copyfile(src, output/src.name)
works = output/"site"/"works"/"index.html"
marker = "</ul></main>"
base = works.read_text(encoding="utf-8")
if base.count(marker) != 1:
    raise ValueError("Unexpected isolated works index")
works.write_text(base.replace(marker, '<li><a href="../research/">史料横断閲覧</a><p>記事検索・年表・主題・人物比較（第3次試作）</p></li>\n'+marker),encoding="utf-8")
research = output/"site"/"research"
research.mkdir()
for name in ("index.html","research.css","app.js","test-sheet.html","test-sheet.js"):
    shutil.copyfile(here/name, research/name)
files = {p.relative_to(output).as_posix(): {"bytes":p.stat().st_size,
         "sha256":hashlib.sha256(p.read_bytes()).hexdigest()}
         for p in sorted(output.rglob("*")) if p.is_file()}
manifest = {"head":build("HEAD"),"tree":build("HEAD^{tree}"),"scope":"243 articles, isolated research preview; not a release","files":files}
(output/"manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2)+"\n",encoding="utf-8")
