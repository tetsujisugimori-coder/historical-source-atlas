"""Stage the published viewers and generate the work index from works.json."""

import argparse
import json
import re
from html import escape
from pathlib import Path
from shutil import copyfile


def build_pages(source: Path, output: Path) -> None:
    works = json.loads((source / "works.json").read_text(encoding="utf-8"))["works"]
    used_slugs = {"works"}
    viewers = []
    entries = []
    for work in works:
        slug = work["published_slug"]
        if (slug and not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug)) or slug in used_slugs:
            raise ValueError(f"Invalid or duplicate published slug: {slug!r}")
        used_slugs.add(slug)

        viewer = (source / work["viewer_path"]).resolve(strict=True)
        if not viewer.is_relative_to(source.resolve()) or viewer.name != "index.html":
            raise ValueError(f"Invalid viewer path: {work['viewer_path']!r}")
        viewers.append((viewer, output / slug / "index.html"))

        url = f"../{slug}/" if slug else "../"
        period_label = work.get("period_label")
        period = f"<p>主な年代 {escape(period_label)}</p>" if period_label else ""
        entries.append(
            f'<li><a href="{url}">{escape(work["title"])}</a>'
            f"{period}"
            f'<p>{escape(str(work["article_count"]))}記事 · {escape(work["status"])}</p></li>'
        )

    output.mkdir(parents=True)
    for viewer, published in viewers:
        published.parent.mkdir(exist_ok=True)
        copyfile(viewer, published)
    index = output / "works"
    index.mkdir()
    if (source / "research" / "build_index.py").exists():
        from research.build_index import build_research
        build_research(source, output)
        entries.append('<li><a href="../research/">史料横断閲覧</a><p>記事検索・年表・主題・人物比較（試作）</p></li>')
    (index / "index.html").write_text(render_index(entries), encoding="utf-8")
    (output / ".nojekyll").touch()


def render_index(entries: list[str]) -> str:
    items = "\n".join(entries)
    return f"""<!doctype html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>作品目次 | Historical Source Atlas</title>
<style>
:root {{ color-scheme: light; }}
body {{ margin: 0; background: #f3f0e9; color: #263a39; font-family: system-ui, sans-serif; line-height: 1.7; }}
header {{ background: #173d34; color: #fffdf8; }}
header div, main {{ max-width: 800px; margin: auto; padding: 20px; }}
header p, h1 {{ margin: 0; }}
header p {{ color: #c3e0ce; }}
h1 {{ font-family: "Yu Mincho", serif; }}
ul {{ padding: 0; margin: 0; list-style: none; }}
li {{ background: #fffdf8; border: 1px solid #d9dcd1; border-radius: 8px; margin-bottom: 12px; padding: 6px 16px 12px; }}
li p {{ margin: 0; overflow-wrap: anywhere; }}
a {{ color: #24594b; display: inline-flex; align-items: center; min-height: 44px; font-weight: 700; }}
a:focus-visible {{ outline: 2px solid #24594b; outline-offset: 2px; }}
</style>
</head>
<body>
<header><div><p>史料基点の資料</p><h1>作品目次</h1></div></header>
<main><ul>
{items}
</ul></main>
</body>
</html>
"""


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    build_pages(Path(__file__).resolve().parent, args.output)
