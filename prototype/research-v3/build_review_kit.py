"""Run in a clean, fixed viewer checkout. Rebuild a deterministic private review ZIP."""
from pathlib import Path, PurePosixPath
import datetime,hashlib,io,json,shutil,subprocess,sys,zipfile
if len(sys.argv)!=4:
    raise SystemExit("Usage: python build_review_kit.py <new-output.zip> <history-commit> <translation-commit>")
archive=Path(sys.argv[1]).resolve()
if archive.exists() or archive.suffix.lower()!=".zip": raise SystemExit("Specify a new ZIP path")
here=Path(__file__).resolve().parent
head=lambda ref:subprocess.check_output(["git","rev-parse","--verify",ref],cwd=here,text=True).strip()
refs={k:head(x+"^{commit}") for k,x in zip(("history","translation"),sys.argv[2:])}
gold={k:{"head":r,"tree":head(r+"^{tree}")} for k,r in refs.items()}
target=archive.with_suffix("")
if target.exists(): raise SystemExit("Use a new file/folder pair")
subprocess.run([sys.executable,str(here/"build_preview.py"),str(target)],check=True)
def extract(ref,source,to,allow):
    pack=subprocess.check_output(["git","archive","--format=zip",ref,source],cwd=here.parent.parent)
    with zipfile.ZipFile(io.BytesIO(pack)) as z:
        for n in allow:
            (to/n).write_bytes(z.read(source+"/"+n))
yama=target/"site"/"yamanaka"
yama.mkdir()
extract(refs["history"],"prototype/yamanaka-source-notes-v2",yama,["index.html","LEDGER.md"])
trans=target/"research-docs"/"translation-synthetic"
trans.mkdir(parents=True)
extract(refs["translation"],"prototype/translation-study-v3",trans,["TRANSLATION-STUDY.md","synthetic-fixture.json","synthetic-validator.mjs","synthetic-check.mjs","synthetic-results-v8.json"])
index=target/"site"/"research"/"index.html"
s=index.read_text(encoding="utf8")
assert s.count("実機試験票</a>")==1
index.write_text(s.replace("実機試験票</a>","実機試験票</a> · <a href='../yamanaka/'>山中城特別研究台帳</a>"),encoding="utf8")
mfile=target/"manifest.json"
m=json.loads(mfile.read_text())
m["companion_commits"]=gold
m["regeneration"]="Check out head cleanly, fetch companion fixed commits, python prototype/research-v3/build_review_kit.py NEW.zip "+refs["history"]+" "+refs["translation"]
m["files"]={f.relative_to(target).as_posix():{"bytes":f.stat().st_size,"sha256":hashlib.sha256(f.read_bytes()).hexdigest()} for f in sorted(target.rglob("*")) if f.is_file() and f!=mfile}
mfile.write_text(json.dumps(m,indent=2,ensure_ascii=False)+"\n",encoding="utf8")
with zipfile.ZipFile(archive,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
    for f in sorted(target.rglob("*")):
        if not f.is_file():continue
        name=f.relative_to(target).as_posix()
        item=zipfile.ZipInfo(name,date_time=(2026,12,10,0,0,0))
        item.external_attr=0o100644<<16
        z.writestr(item,f.read_bytes(),compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
print(archive,archive.stat().st_size,hashlib.sha256(archive.read_bytes()).hexdigest())
