import json
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path

from build_pages import build_pages


class Links(HTMLParser):
    def __init__(self, html: str):
        super().__init__()
        self.urls = []
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.urls.append(dict(attrs)["href"])


class PagesBuild(unittest.TestCase):
    def test_current_works_keep_urls_and_link_back_to_index(self):
        source = Path(__file__).resolve().parent
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "site"
            build_pages(source, output)
            index = output / "works" / "index.html"
            html = index.read_text(encoding="utf-8")
            urls = Links(html).urls
            self.assertIn("../", urls)
            self.assertIn("../hojo-godaiki/", urls)
            self.assertIn('<a href="../">永享記</a><p>主な年代 1436〜1488年（年号の対応年）</p>', html)
            self.assertIn('<a href="../hojo-godaiki/">北条五代記</a><p>主な年代 応永〜慶長を中心に</p>', html)
            for original, published, back_url in (
                ("eikyouki/index.html", "index.html", "./works/"),
                ("hojo-godaiki/index.html", "hojo-godaiki/index.html", "../works/"),
            ):
                viewer = output / published
                self.assertEqual(viewer.read_bytes(), (source / original).read_bytes())
                self.assertIn(back_url, Links(viewer.read_text(encoding="utf-8")).urls)
                self.assertEqual((viewer.parent / back_url / "index.html").resolve(), index)

    def test_another_registered_work_appears_without_build_changes(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "prototype"
            source.mkdir()
            works = []
            for slug in ("", "second", "third"):
                folder = slug or "first"
                viewer = source / folder / "index.html"
                viewer.parent.mkdir()
                viewer.write_text(folder, encoding="utf-8")
                works.append({
                    "published_slug": slug, "viewer_path": f"{folder}/index.html",
                    "title": folder, "article_count": 1, "status": "仮登録",
                })
            (source / "works.json").write_text(json.dumps({"works": works}), encoding="utf-8")
            output = Path(tmp) / "site"
            build_pages(source, output)
            page = (output / "works" / "index.html").read_text(encoding="utf-8")
            self.assertEqual(Links(page).urls, ["../", "../second/", "../third/"])
            self.assertNotIn("主な年代", page)
            self.assertEqual((output / "third" / "index.html").read_text(encoding="utf-8"), "third")


if __name__ == "__main__":
    unittest.main()
