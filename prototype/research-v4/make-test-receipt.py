"""After ZIP bytes are final, generate the separate test-sheet receipt (not inside the ZIP)."""
import hashlib, json, re, sys, zipfile
from pathlib import Path

if len(sys.argv) != 2:
    raise SystemExit("Use: make-test-receipt.py KIT.zip")
archive = Path(sys.argv[1])
destination = archive.with_name(archive.name + ".test-receipt.json")
with archive.open("rb") as original:
    h = hashlib.sha256()
    size = 0
    for chunk in iter(lambda: original.read(1 << 20), b""):
        h.update(chunk)
        size += len(chunk)
    digest = h.hexdigest()
    original.seek(0)
    with zipfile.ZipFile(original) as z:
        for expected in ("manifest.json", "site/research/test-sheet.html"):
            if z.namelist().count(expected) != 1 or z.getinfo(expected).file_size > 2**20:
                raise SystemExit("Invalid review-kit member: " + expected)
        m = json.loads(z.read("manifest.json"))
        staged = z.read("site/research/test-sheet.html")
        entry = m.get("files", {}).get("site/research/test-sheet.html", {})
        if entry.get("sha256") != hashlib.sha256(staged).hexdigest() or entry.get("bytes") != len(staged):
            raise SystemExit("Test sheet does not match manifest")
        [payload] = re.findall(r'<script type="application/json" id="atlas-build">(.*?)</script>', staged.decode("utf-8"), re.S)
        identity = json.loads(payload)
        if not isinstance(identity, dict) or set(identity) != {"repository", "head", "tree", "version"} or identity["repository"] != "tetsujisugimori-coder/historical-source-atlas" or identity["version"] != "4" or not all(re.fullmatch(r"[a-f0-9]{40}", identity[k]) and identity[k] == m.get(k) for k in ("head", "tree")):
            raise SystemExit("Identity mismatch between staged HTML and manifest")
receipt = dict(schema=1, kind="atlas-review-kit-receipt", build=identity, zipSha256=digest, zipBytes=size)
with destination.open("x", encoding="utf-8", newline="\n") as f:
    f.write(json.dumps(receipt, indent=2) + "\n")
print(destination, size, digest)
