"""Stamp an unpacked review-kit HTML. Run after copying from the immutable Git source."""
import json, re, sys
from pathlib import Path

if len(sys.argv) != 4:
    raise SystemExit("Use: stamp-test-sheet.py STAGED_HTML HEAD TREE")
staged = Path(sys.argv[1])
head, tree = sys.argv[2:]
if not all(re.fullmatch(r"[a-f0-9]{40}", h) for h in (head, tree)):
    raise SystemExit("HEAD and tree must be full lowercase Git object IDs")
identity = dict(repository="tetsujisugimori-coder/historical-source-atlas", head=head, tree=tree, version="4")
marker = '<script type="application/json" id="atlas-build">null</script>'
page = staged.read_text(encoding="utf-8")
if page.count(marker) != 1:
    raise SystemExit("Missing, duplicated, or already populated marker")
staged.write_text(page.replace(marker, marker.replace("null", json.dumps(identity, separators=(",", ":")))), encoding="utf-8")
