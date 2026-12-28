"""Rebuild private Atlas v4 ZIP and external receipt from fixed Git commits."""
from pathlib import Path
import hashlib,json,subprocess,sys,zipfile
if len(sys.argv)!=4:raise SystemExit("Usage: python build_review_kit.py <new.zip> <history-commit> <synthetic-translation-commit>")
archive=Path(sys.argv[1]).resolve()
here=Path(__file__).resolve().parent;repo=here.parent.parent
def git(*a):return subprocess.check_output(["git","-C",str(repo),*a],text=True).strip()
refs={k:git("rev-parse","--verify",x+"^{commit}") for k,x in zip(("history","translation"),sys.argv[2:])}
target=archive.with_suffix("")
if archive.exists() or target.exists() or archive.suffix.lower()!=".zip":raise SystemExit("Choose a new ZIP and expansion folder")
subprocess.run([sys.executable,str(here/"build_preview.py"),str(target)],check=True)
def extract(ref,source,out,allow):
 out.mkdir(parents=True)
 for n in allow:
  b=subprocess.check_output(["git","-C",str(repo),"show",ref+":"+source+"/"+n])
  (out/n).write_bytes(b)
extract(refs["history"],"prototype/yamanaka-source-notes-v3",target/"site"/"yamanaka",["index.html","LEDGER.md"])
extract(refs["translation"],"prototype/translation-study-v4",target/"research-docs"/"translation-synthetic",["AK-RESEARCH.md","ledger.py","test_ledger.py","synthetic-results.txt"])
p=target/"site"/"research"/"index.html";s=p.read_text(encoding="utf8")
marker="実機試験票</a>"
if s.count(marker)!=1:raise SystemExit("One test-sheet link expected")
p.write_text(s.replace(marker,marker+" · <a href='../yamanaka/'>山中城特別研究台帳</a>"),encoding="utf8")
m=target/"manifest.json";d=json.loads(m.read_text())
d["companion_commits"]={k:{"head":r,"tree":git("rev-parse",r+"^{tree}")} for k,r in refs.items()}
d["regeneration"]="Clean fixed checkout and fetch companion commits; python prototype/research-v4/build_review_kit.py NEW.zip "+" ".join(refs.values())
d["files"]={f.relative_to(target).as_posix():{"bytes":f.stat().st_size,"sha256":hashlib.sha256(f.read_bytes()).hexdigest()} for f in sorted(target.rglob("*")) if f.is_file() and f!=m}
m.write_text(json.dumps(d,indent=2,ensure_ascii=False)+"\n",encoding="utf8")
with zipfile.ZipFile(archive,"x") as z:
 for f in sorted(target.rglob("*")):
  if not f.is_file():continue
  i=zipfile.ZipInfo(f.relative_to(target).as_posix(),date_time=(2026,12,10,0,0,0));i.external_attr=0o100644<<16
  z.writestr(i,f.read_bytes(),compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
with zipfile.ZipFile(archive) as z:
 assert z.testzip() is None and set(z.namelist())==set(d["files"])|{"manifest.json"}
 for key,v in d["files"].items():
  b=z.read(key);assert (len(b),hashlib.sha256(b).hexdigest())==(v["bytes"],v["sha256"])
print(archive,archive.stat().st_size,hashlib.sha256(archive.read_bytes()).hexdigest(),len(d["files"]))
subprocess.run([sys.executable,str(here/"make-test-receipt.py"),str(archive)],check=True)
