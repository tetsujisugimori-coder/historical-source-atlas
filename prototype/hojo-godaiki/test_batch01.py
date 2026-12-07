"""Hojo intake: preservation, source-state, person-link and SQLite checks."""
import copy
import hashlib
import json
import re
import sqlite3
import tempfile
import unittest
from html import unescape
from html.parser import HTMLParser
from pathlib import Path
from build import build, validate, read_json, DATA, PERSONS, EIK, HERE

# Fixed independently of build.py and the generated inputs, from the
# fixed Wikisource revisions recorded in the intake ledgers.
VOLUME_ONE_URL = "https://ja.wikisource.org/w/index.php?oldid=217784&title=北条五代記/巻第一"
VOLUME_TWO_URL = "https://ja.wikisource.org/w/index.php?oldid=214082&title=北条五代記/巻第二"
VOLUME_THREE_URL = "https://ja.wikisource.org/w/index.php?oldid=214086&title=北条五代記/巻第三"
VOLUME_FOUR_URL = "https://ja.wikisource.org/w/index.php?oldid=214581&title=北条五代記/巻第四"
VOLUME_FIVE_URL = "https://ja.wikisource.org/w/index.php?oldid=214088&title=北条五代記/巻第五"
VOLUME_SIX_URL = "https://ja.wikisource.org/w/index.php?oldid=214090&title=北条五代記/巻第六"
VOLUME_SEVEN_URL = "https://ja.wikisource.org/w/index.php?oldid=214091&title=北条五代記/巻第七"
VOLUME_EIGHT_URL = "https://ja.wikisource.org/w/index.php?oldid=214096&title=北条五代記/巻第八"
VOLUME_TEN_URL = "https://ja.wikisource.org/w/index.php?oldid=214098&title=北条五代記/巻第十"
VOLUME_NINE_URL = "https://ja.wikisource.org/w/index.php?oldid=214097&title=北条五代記/巻第九"
EXPECTED_FIXED_SOURCES = {
    f"HG-{number:04d}": url
    for numbers, url in (
        (range(1, 6), VOLUME_ONE_URL),
        (range(6, 13), VOLUME_TWO_URL),
        (range(13, 20), VOLUME_THREE_URL),
        (range(20, 24), VOLUME_FOUR_URL),
        (range(24, 32), VOLUME_FIVE_URL),
        (range(32, 37), VOLUME_SIX_URL),
        (range(37, 42), VOLUME_SEVEN_URL),
        (range(42, 48), VOLUME_EIGHT_URL),
        (range(48, 52), VOLUME_NINE_URL),
        (range(52, 58), VOLUME_TEN_URL),
    )
    for number in numbers
}
REVIEWED_TEXT = HERE / "batch02_reviewed_text.json"


def cards_in(html):
    return re.findall(r'<article id="([^"]+)">(.*?)</article>', html, re.DOTALL)


class VolumeSources(HTMLParser):
    """Read actual links and article IDs in each volume section."""

    def __init__(self, html):
        super().__init__()
        self.sections = []
        self.section = None
        self.link = None
        self.feed(html)
        self.close()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "section":
            self.section = ([], [])
            self.sections.append(self.section)
        elif self.section is not None:
            article_ids, _ = self.section
            if tag == "article":
                article_ids.append(attrs.get("id"))
            elif tag == "a" and not article_ids:
                self.link = (attrs.get("href"), [])

    def handle_data(self, data):
        if self.link is not None:
            self.link[1].append(data)

    def handle_endtag(self, tag):
        if tag == "a" and self.link is not None:
            href, label = self.link
            if "".join(label).strip() in {
                "採録時のWikisource固定版（巻第一）", "採録時のWikisource固定版（巻第二）",
                "採録時のWikisource固定版（巻第三）", "採録時のWikisource固定版（巻第四）",
                "採録時のWikisource固定版（巻第五）", "採録時のWikisource固定版（巻第六）",
                "採録時のWikisource固定版（巻第七）",
                "採録時のWikisource固定版（巻第八）",
                "採録時のWikisource固定版（巻第九）", "採録時のWikisource固定版（巻第十）",
            }:
                self.section[1].append(href)
            self.link = None
        elif tag == "section":
            self.section = None
            self.link = None


class HojoIntake(unittest.TestCase):
    def setUp(self):
        self.h=read_json(DATA)
        self.p=read_json(PERSONS)
        self.e=read_json(EIK/"eikyouki_records.json")
    def test_prior_239_articles_and_person_ledger_unchanged(self):
        # Digests fixed from the previous merged tree, not constructed by the builder.
        sha = lambda data: hashlib.sha256(data).hexdigest()
        canonical = lambda data: json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
        eik_html = (EIK / "index.html").read_bytes()
        # Compare the frozen viewer outside the two new navigation blocks.
        for block in (rb'<style id="work-navigation-style">[^<]*</style>\n',
                      rb'<nav class="work-navigation" aria-label="[^"\n]+">\n.*?</nav>\n'):
            eik_html, removed = re.subn(block, b"", eik_html, flags=re.DOTALL)
            self.assertEqual(removed, 1)
        self.assertEqual(sha(eik_html), "1bd38d9a737446c1050bf3f42c59af5bffdf74142122807cafdb75f7b1cb7161")
        for path, expected in (
            (EIK / "eikyouki_records.json", "f0edd8d239587d03ef5157267fc97c6761d14a3de6e8bc5902a7420f030ee9e5"),
            (PERSONS, "a87ffdce09e689f5504003f33580f86fc9130c0569cb7d9216c5e0715f05a6e4"),
        ):
            self.assertEqual(sha(path.read_bytes()), expected, path.name)
        self.assertEqual(sha(canonical(self.h["records"][:47])), "a1ca81a7ef3e219b85d1918eba114e90f30bfa0bdc8c3da7d466ede9349984a0")
        self.assertEqual(sha(canonical(cards_in((HERE / "index.html").read_text())[:47])), "21dac3646c689ad511e40a76bf1b46fe068c67e829934ffcf2eb73fc1b8ad475")

    def test_third_volume_headings_and_anchors_from_fixed_toc(self):
        # From the actual headings and anchors of the fixed Wikisource page (214086).
        headings = (
            "北条氏康と上杉憲政一戦の事", "房州里見家の事", "関八州に鉄炮はじまる事",
            "源義明公滅亡の事付首実検の事", "軍法昔にかはる事", "両上杉と平氏茂戦ひの事",
            "応永より慶長迄関東合戦の次第の事",
        )
        self.assertEqual(
            [(r["id"], r["chapter"], r["source_url"]) for r in self.h["records"][12:19]],
            [(f"HG-{n:04}", title, f"https://ja.wikisource.org/wiki/北条五代記/巻第三#三-{ordinal}")
             for n, (ordinal, title) in enumerate(zip("一二三四五六七", headings, strict=True), 13)],
        )

    def test_fourth_volume_headings_and_anchors_from_fixed_toc(self):
        # From the table of contents and destination headings in revision 214581.
        expected = (
            ("HG-0020", "北条氏政東西南北と戦の事", "四-一"),
            ("HG-0021", "関東長柄刀の事付かぎ鑓の事", "四-二"),
            ("HG-0022", "北条氏茂百姓憐愍の事", "四-三"),
            ("HG-0023", "神田神事能の事付江戸の城はじまる事", "四-四"),
        )
        self.assertEqual(
            [(r["id"], r["chapter"], r["source_url"]) for r in self.h["records"][19:23]],
            [(article_id, title, f"https://ja.wikisource.org/wiki/北条五代記/巻第四#{anchor}")
             for article_id, title, anchor in expected],
        )

    def test_fifth_volume_headings_and_anchors_from_fixed_toc(self):
        # From the fixed edition's table of contents and destination headings (214088).
        expected = (
            ("HG-0024", "北条氏直と滝川左近将監合戦の事", "五-一"),
            ("HG-0025", "関東昔侍形義異様なる事", "五-二"),
            ("HG-0026", "下総高野台合戦の事", "五-三"),
            ("HG-0027", "八丈島へ渡海の事", "五-四"),
            ("HG-0028", "江雪入道一興の事付男女別の事", "五-五"),
            ("HG-0029", "清水太郎左衛門大力の事", "五-六"),
            ("HG-0030", "昔矢軍の事", "五-七"),
            ("HG-0031", "前陣軍に討負二陣にて切返す事", "五-八"),
        )
        self.assertEqual(
            [(r["id"], r["chapter"], r["source_url"]) for r in self.h["records"][23:31]],
            [(article_id, title, f"https://ja.wikisource.org/wiki/北条五代記/巻第五#{anchor}")
             for article_id, title, anchor in expected],
        )

    def test_sixth_volume_headings_anchors_and_scoped_dates(self):
        # Fixed Wikisource revision 214090, from the TOC and target sections.
        expected = (
            ("HG-0032", "上杉輝虎武田信玄小田原へ働事", "六-一", ("天文十五年四月廿日（河越）", "永禄三年春（輝虎")),
            ("HG-0033", "嫠男とやもめ女うつたへの事", "六-二", ("北条氏直の時代（奉行衆の裁き）", "貞永元年・正応三年頃（江雪")),
            ("HG-0034", "百姓気なげをはたらく事", "六-三", ("元亀二年秋（北条氏政と佐竹義重の対陣",)),
            ("HG-0035", "北条氏康和歌の事", "六-四", ("和歌の年は不明", "卯月十二日（氏康による由井の浜の大鳥居建立）")),
            ("HG-0036", "欲心身をほろぼす事", "六-五", ("元亀二年辛未九月十三日（本文が記す比叡山焼亡）", "同六年春（輝虎の死）")),
        )
        records = self.h["records"][31:36]
        cards = dict(cards_in((HERE / "index.html").read_text(encoding="utf-8")))
        self.assertEqual(len(records), len(expected))
        for record, (article_id, heading, anchor, date_scopes) in zip(records, expected):
            with self.subTest(article=article_id):
                self.assertEqual(
                    (record["id"], record["chapter"], record["source_url"]),
                    (article_id, heading, f"https://ja.wikisource.org/wiki/北条五代記/巻第六#{anchor}"),
                )
                displayed = re.findall(r'<p class="source">節内の年代：(.*?)</p>', cards[article_id])
                self.assertEqual([unescape(value) for value in displayed], [record["original_date"]])
                for date_scope in date_scopes:
                    self.assertIn(date_scope, record["original_date"])
                self.assertIsNone(record["western_year"])
                self.assertIsNone(record["gregorian_start"])

    def test_sixth_volume_fixed_url_faults(self):
        self.assert_volume_fixed_url_faults("巻第六", VOLUME_SIX_URL, VOLUME_FIVE_URL, 214088, 31, 35)

    def test_seventh_volume_headings_anchors_summaries_and_scoped_dates(self):
        # Headings and anchors transcribed from the fixed TOC and section targets.
        expected = (
            ("HG-0037", "伊勢新九郎伊豆相摸を治る事", "七-一",
             ("延徳年中（老士の異説での清水浦出航）", "明応頃（小田原奪取）")),
            ("HG-0038", "駿河海にて船軍の事", "七-二",
             ("同年三月十五日（夜明け前に勝頼方の船が重須に来る場面）", "貞観十七年冬（後段で引く富士の伝承）")),
            ("HG-0039", "上杉三郎景虎滅亡の事", "七-三",
             ("天正六年三月十三日（本文が記す輝虎の死と同日の景勝の本城入り）", "景虎が害された年月日は本文に明記されない")),
            ("HG-0040", "東海にて魚貝取尽す事付人魚の事", "七-四",
             ("同月十五日（夜戦）", "建仁三年四月", "人魚漂着の伝承に付く")),
            ("HG-0041", "兵法勝負の事", "七-五",
             ("文緑二年癸巳九月吉日（泥之助の願書）", "文録二年癸巳九月十五日（小熊の立札）", "勝負の日は別に明記されない")),
        )
        records = self.h["records"][36:41]
        cards = dict(cards_in((HERE / "index.html").read_text(encoding="utf-8")))
        for record, (article_id, heading, anchor, date_scopes) in zip(records, expected, strict=True):
            with self.subTest(article=article_id):
                source_url = f"https://ja.wikisource.org/wiki/北条五代記/巻第七#{anchor}"
                self.assertEqual((record["id"], record["chapter"], record["source_url"]),
                                 (article_id, heading, source_url))
                card = cards[article_id]
                paragraphs = re.findall(r'<p>(.*?)</p>', card)
                displayed_dates = re.findall(r'<p class="source">節内の年代：(.*?)</p>', card)
                self.assertEqual([unescape(s) for s in paragraphs], [record["summary"]])
                self.assertEqual([unescape(s) for s in displayed_dates], [record["original_date"]])
                for date_scope in date_scopes:
                    self.assertIn(date_scope, record["original_date"])
                self.assertIsNone(record["western_year"])
                self.assertIsNone(record["gregorian_start"])

    def test_seventh_volume_fixed_url_faults(self):
        self.assert_volume_fixed_url_faults("巻第七", VOLUME_SEVEN_URL, VOLUME_SIX_URL, 214090, 36, 40)

    def test_eighth_volume_headings_anchors_and_display(self):
        # Independent expectations from the fixed TOC and target sections.
        expected = (
            ("HG-0042", "物見の武者はまれ有事", "八-一"),
            ("HG-0043", "北条氏康。智仁勇の徳有事付実朝公の事", "八-二"),
            ("HG-0044", "関東侍老て今誉をあらはす事", "八-三"),
            ("HG-0045", "東国山嶺に狼煙を立る事付大伴黒主が事", "八-四"),
            ("HG-0046", "北条家の軍に貝太皷を用る事", "八-五"),
            ("HG-0047", "大亀陸へあがる事", "八-六"),
        )
        cards = dict(cards_in((HERE / "index.html").read_text(encoding="utf-8")))
        for record, (aid, heading, anchor) in zip(self.h["records"][41:47], expected, strict=True):
            with self.subTest(article=aid):
                url = "https://ja.wikisource.org/wiki/北条五代記/巻第八#" + anchor
                self.assertEqual((record["id"], record["chapter"], record["source_url"]),
                                 (aid, heading, url))
                card = cards[aid]
                self.assertIn(f"<h3>{heading}</h3>", card)
                self.assertIn(f'href="{url}"', card)
                self.assertEqual([unescape(v) for v in re.findall(r"<p>(.*?)</p>", card)], [record["summary"]])
                self.assertEqual([unescape(v) for v in re.findall(r"節内の年代：(.*?)</p>", card)],
                                 [record["original_date"]])
                self.assertIsNone(record["western_year"])
                self.assertIsNone(record["gregorian_start"])

    def test_eighth_volume_fixed_url_faults(self):
        self.assert_volume_fixed_url_faults("巻第八", VOLUME_EIGHT_URL, VOLUME_SEVEN_URL, 214091, 41, 46)

    def test_ninth_volume_headings_anchors_and_display(self):
        # Independent expectations from the fixed TOC and target sections.
        expected = (
            ("HG-0048", "三浦介道寸父子滅亡の事", "九-一"),
            ("HG-0049", "関東侍天下に望みをかくる事", "九-二"),
            ("HG-0050", "関東の乱波智略の事", "九-三"),
            ("HG-0051", "戦船を海賊といひならはす事", "九-四"),
        )
        cards = dict(cards_in((HERE / "index.html").read_text(encoding="utf-8")))
        for record, (aid, heading, anchor) in zip(self.h["records"][47:51], expected, strict=True):
            with self.subTest(article=aid):
                url = "https://ja.wikisource.org/wiki/北条五代記/巻第九#" + anchor
                self.assertEqual((record["id"], record["chapter"], record["source_url"]),
                                 (aid, heading, url))
                card = cards[aid]
                self.assertIn(f"<h3>{heading}</h3>", card)
                self.assertIn(f'href="{url}"', card)
                self.assertEqual([unescape(v) for v in re.findall(r"<p>(.*?)</p>", card)], [record["summary"]])
                self.assertEqual([unescape(v) for v in re.findall(r"節内の年代：(.*?)</p>", card)],
                                 [record["original_date"]])
                self.assertIsNone(record["western_year"])
                self.assertIsNone(record["gregorian_start"])

    def test_ninth_volume_fixed_url_faults(self):
        self.assert_volume_fixed_url_faults("巻第九", VOLUME_NINE_URL, VOLUME_EIGHT_URL, 214096, 47, 50)

    def test_tenth_fixed_sources_and_transcript(self):
        previous = json.dumps(self.h["records"][:51], ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
        self.assertEqual(hashlib.sha256(previous).hexdigest(), "92ea999fed39bc1dc9adebd615c421c9a35f9e929003acce725d76cbedd81861")
        headings = ("三浦三崎宝蔵山旧跡の事", "秀吉公関東発向付豆州山中落城の事", "小田原籠城の事",
                    "小田原籠城捨曲輪へ攻入事", "笠原新六郎氏直へ逆心の事", "氏直没落の事")
        cards = dict(cards_in((HERE / "index.html").read_text(encoding="utf-8")))
        for r, title, ordinal, size in zip(self.h["records"][51:], headings, "一二三四五六",
                                          (3919, 7121, 5157, 1809, 1994, 4179), strict=True):
            self.assertEqual(r["chapter"], title)
            self.assertTrue(r["source_url"].endswith("/巻第十#十-" + ordinal))
            c = cards[r["id"]]
            self.assertIn('<h3>' + title + '</h3>', c)
            self.assertIn(unescape(r["original_date"]), unescape(c))
            self.assertIn("oldid=214098", c)
            raw = c.split('<div class="source-text" style="white-space:pre-wrap">', 1)[1].split("</div>", 1)[0]
            self.assertEqual(unescape(raw), r["full_original_text"])
            self.assertEqual(len(unescape(raw)), size)
        for mode in ("wrong-volume", "shared-typo", "missing", "date-propagation"):
            faulty = copy.deepcopy(self.h)
            if mode == "wrong-volume":
                faulty["metadata"]["additional_volumes"]["巻第十"]["base_url"] = VOLUME_NINE_URL
            elif mode == "shared-typo":
                faulty["records"][-1]["full_original_text"] = "誤記" + faulty["records"][-1]["full_original_text"][2:]
            elif mode == "missing":
                faulty["records"].pop()
            else:
                faulty["records"][52]["western_year"] = 1590
            with self.assertRaises(ValueError, msg=mode):
                validate(faulty, self.e, self.p)

    def test_third_volume_fixed_url_faults(self):
        self.assert_volume_fixed_url_faults("巻第三", VOLUME_THREE_URL, VOLUME_TWO_URL, 214082, 12, 18)

    def test_fourth_volume_fixed_url_faults(self):
        self.assert_volume_fixed_url_faults("巻第四", VOLUME_FOUR_URL, VOLUME_THREE_URL, 214086, 19, 22)

    def test_fifth_volume_fixed_url_faults(self):
        self.assert_volume_fixed_url_faults("巻第五", VOLUME_FIVE_URL, VOLUME_FOUR_URL, 214581, 23, 30)

    def assert_volume_fixed_url_faults(self, volume, fixed_url, wrong_url, wrong_revision, first, last):
        html = (HERE / "index.html").read_text()
        html_url = fixed_url.replace("&", "&amp;")
        first_id = self.h["records"][first]["id"]
        last_id = self.h["records"][last]["id"]
        with tempfile.TemporaryDirectory() as directory:
            with sqlite3.connect(build(Path(directory) / "multi.db")) as con:
                for sql, values in (
                    ("UPDATE article_fixed_sources SET fixed_source_url=? WHERE article_id=?", (wrong_url, first_id)),
                    ("DELETE FROM article_fixed_sources WHERE article_id=?", (last_id,)),
                ):
                    con.execute(sql, values)
                    with self.assertRaisesRegex(AssertionError, "SQLite fixed source by article ID"):
                        self.assert_fixed_sources(self.h, html, con)
                    con.rollback()

                with self.assertRaisesRegex(AssertionError, "HTML volume fixed link missing"):
                    self.assert_fixed_sources(self.h, re.sub(fr'<a href="{re.escape(html_url)}".*?</a>', "", html), con)

                broken = copy.deepcopy(self.h)
                source = broken["metadata"]["additional_volumes"][volume]
                source.pop("base_url")
                with self.assertRaisesRegex(AssertionError, "JSON fixed source by article ID"):
                    self.assert_fixed_sources(broken, html, con)

                source.update(revision_id=wrong_revision, base_url=wrong_url)
                con.execute("UPDATE article_fixed_sources SET fixed_source_url=? WHERE fixed_source_url=?",
                            (wrong_url, fixed_url))
                wrong_html = html.replace(html_url, wrong_url.replace("&", "&amp;"))
                with self.assertRaisesRegex(AssertionError, "JSON fixed source by article ID"):
                    self.assert_fixed_sources(broken, wrong_html, con)
                with self.assertRaisesRegex(ValueError, "fixed revision provenance required"):
                    validate(broken, self.e, self.p)

        wrong_anchor = copy.deepcopy(self.h)
        wrong_anchor["records"][first]["source_url"] = wrong_anchor["records"][first + 1]["source_url"]
        with self.assertRaisesRegex(ValueError, "wrong chapter navigation anchor"):
            validate(wrong_anchor, self.e, self.p)

    def test_ordered_articles_and_preserved_192(self):
        a,b=validate(self.h,self.e,self.p)
        self.assertEqual(len(a),192)
        self.assertEqual(len(b),57)
        self.assertEqual(len(set(x["id"] for x in a+b)),249)
        self.assertTrue(all(x["full_original_text"] is None for x in b[:51]))
    def test_catalog_and_static_view(self):
        c=read_json(HERE.parent/"works.json")
        counts = {work["work_id"]: work["article_count"] for work in c["works"]}
        self.assertEqual(counts["EIKYOUKI"], 192)
        self.assertEqual(counts["HOJO-GODAIKI"], 57)
        html=(HERE/"index.html").read_text(encoding="utf-8")
        cards = cards_in(html)
        self.assertEqual([article_id for article_id, _ in cards], [r["id"] for r in self.h["records"]])
        for (_, card), r in zip(cards, self.h["records"]):
            self.assertIn(r["chapter"], card)
            self.assertIn(r["summary"], card)
            self.assertIn(r["source_url"].replace("&", "&amp;"), card)
        self.assertIn('<a href="#volume-4">巻第四</a>', html)
        self.assertIn('<h2 id="volume-4">巻第四</h2>', html)
        self.assertIn('<a href="#volume-5">巻第五</a>', html)
        self.assertIn('<h2 id="volume-5">巻第五</h2>', html)
        self.assertIn('<a href="#volume-6">巻第六</a>', html)
        self.assertIn('<h2 id="volume-6">巻第六</h2>', html)
        self.assertIn('<a href="#volume-7">巻第七</a>', html)
        self.assertIn('<h2 id="volume-7">巻第七</h2>', html)
        self.assertIn("../index.html?ref=EK-0184#EK-0184",html)
        self.assertNotIn("<script",html)
        self.assertIn("指定2箇所のみ画像照合済み、全文未照合", html)
        self.assertIn("EDITORIAL_CORRESPONDENCE_PROVISIONAL", json.dumps(self.p,ensure_ascii=False))
        sources = (self.h["metadata"], *self.h["metadata"]["additional_volumes"].values())
        for source in sources:
            self.assertIn(source["base_url"].replace("&", "&amp;"), html)

    def assert_fixed_sources(self, hojo, html, con):
        metadata = hojo["metadata"]
        json_sources = {
            r["id"]: (
                metadata if r["chapter_id"].startswith("HG-V1-")
                else metadata["additional_volumes"].get(
                    {"HG-V2": "巻第二", "HG-V3": "巻第三", "HG-V4": "巻第四", "HG-V5": "巻第五", "HG-V6": "巻第六",
                     "HG-V7": "巻第七", "HG-V8": "巻第八", "HG-V9": "巻第九", "HG-V10": "巻第十"}
                    .get(r["chapter_id"].rsplit("-", 1)[0]), {})
            ).get("base_url")
            for r in hojo["records"]
        }
        self.assertEqual(json_sources, EXPECTED_FIXED_SOURCES, "JSON fixed source by article ID")

        html_sources = {}
        for article_ids, urls in VolumeSources(html).sections:
            self.assertEqual(len(urls), 1, "HTML volume fixed link missing or duplicated")
            for article_id in article_ids:
                self.assertNotIn(article_id, html_sources)
                html_sources[article_id] = urls[0]
        self.assertEqual(html_sources, EXPECTED_FIXED_SOURCES, "HTML fixed source by article ID")

        sqlite_sources = dict(con.execute("SELECT article_id, fixed_source_url FROM article_fixed_sources"))
        self.assertEqual(sqlite_sources, EXPECTED_FIXED_SOURCES, "SQLite fixed source by article ID")

    def test_fixed_sources_by_article_id(self):
        html = (HERE / "index.html").read_text(encoding="utf-8")
        with tempfile.TemporaryDirectory() as directory:
            with sqlite3.connect(build(Path(directory) / "multi.db")) as con:
                self.assert_fixed_sources(self.h, html, con)

    def test_fixed_source_negative_controls(self):
        html = (HERE / "index.html").read_text(encoding="utf-8")
        with tempfile.TemporaryDirectory() as directory:
            with sqlite3.connect(build(Path(directory) / "multi.db")) as con:
                con.execute(
                    "UPDATE article_fixed_sources SET fixed_source_url=? WHERE article_id='HG-0006'",
                    (VOLUME_ONE_URL,),
                )
                with self.assertRaisesRegex(AssertionError, "SQLite fixed source by article ID"):
                    self.assert_fixed_sources(self.h, html, con)
                con.rollback()

                con.execute("DELETE FROM article_fixed_sources WHERE article_id='HG-0012'")
                with self.assertRaisesRegex(AssertionError, "SQLite fixed source by article ID"):
                    self.assert_fixed_sources(self.h, html, con)
                con.rollback()

                with self.assertRaisesRegex(AssertionError, "HTML fixed source by article ID"):
                    self.assert_fixed_sources(self.h, html.replace("oldid=214082", "oldid=217784"), con)

                commented_html, count = re.subn(
                    r'(<a href="[^"]*oldid=214082[^"]*"[^>]*>[^<]+</a>)',
                    lambda match: f"<!-- {match[0]} -->",
                    html,
                )
                self.assertEqual(count, 1)
                with self.assertRaisesRegex(AssertionError, "HTML volume fixed link missing"):
                    self.assert_fixed_sources(self.h, commented_html, con)

                # All three outputs agree on the injected error. The checker
                # still rejects it using its independently fixed expectations.
                hojo = copy.deepcopy(self.h)
                hojo["metadata"]["additional_volumes"]["巻第二"].update(
                    revision_id=217784, base_url=VOLUME_ONE_URL
                )
                broken_html = html.replace(
                    VOLUME_TWO_URL.replace("&", "&amp;"), VOLUME_ONE_URL.replace("&", "&amp;")
                )
                con.execute(
                    "UPDATE article_fixed_sources SET fixed_source_url=? WHERE fixed_source_url=?",
                    (VOLUME_ONE_URL, VOLUME_TWO_URL),
                )
                with self.assertRaisesRegex(AssertionError, "JSON fixed source by article ID"):
                    self.assert_fixed_sources(hojo, broken_html, con)

    def assert_reviewed_text(self, records, html, reviewed):
        cards = dict(cards_in(html))
        by_id = {r["id"]: r for r in records}
        for ordinal, (article_id, article) in zip("一二三四五六七", reviewed["articles"].items(), strict=True):
            record = by_id[article_id]
            expected = {**reviewed["shared"], **article,
                        "short_locator": f"巻第二・{ordinal}「{article['chapter']}」"}
            self.assertEqual({field: record[field] for field in expected}, expected,
                             f"{article_id}: unreviewed editorial text or attribution")
            self.assertEqual(
                " ".join(unescape(re.sub(r"<[^>]+>", "", cards[article_id])).split()),
                f"{article_id} 巻第二・{ordinal} 本文未収録・仮登録"
                f"{article['chapter']}{article['summary']}"
                "Wikisource原節を読む | 原文日付：記事全体として未確定",
                f"{article_id}: unreviewed HTML article text",
            )

    def test_second_volume_reviewed_text(self):
        html = (HERE / "index.html").read_text(encoding="utf-8")
        self.assert_reviewed_text(self.h["records"], html, read_json(REVIEWED_TEXT))
        source = self.h["metadata"]["additional_volumes"]["巻第二"]
        self.assertEqual(source["date_conversion"], "UNRESOLVED")

    def test_unsupported_date_and_identification_negative_controls(self):
        html = (HERE / "index.html").read_text(encoding="utf-8")
        reviewed = read_json(REVIEWED_TEXT)
        cases = (
            ("HG-0006", "summary", "天文十年七月十九日をこの節の代表日付とする。"),
            ("HG-0008", "editorial_note", "この早雲は永享記の伊勢新九郎と同一人物である。"),
            ("HG-0009", "editorial_note", "福島伊賀守は福島正成に当たる。"),
            ("HG-0010", "date_conversion_note", "1608年4月3日とする。"),
        )
        for article_id, field, claim in cases:
            with self.subTest(article_id=article_id, field=field, claim=claim):
                records = copy.deepcopy(self.h["records"])
                record = next(r for r in records if r["id"] == article_id)
                text = record[field]
                record[field] += claim
                # For summaries the JSON and HTML can agree and still be wrong.
                altered_html = html.replace(text, text + claim) if field == "summary" else html
                with self.assertRaisesRegex(AssertionError, article_id + ": unreviewed editorial text"):
                    self.assert_reviewed_text(records, altered_html, reviewed)
        summary = reviewed["articles"]["HG-0008"]["summary"]
        with self.assertRaisesRegex(AssertionError, "HG-0008: unreviewed HTML article text"):
            self.assert_reviewed_text(self.h["records"], html.replace(summary, summary + cases[1][2]), reviewed)

    def test_reviewed_quote_and_uncertainty_are_allowed(self):
        html = (HERE / "index.html").read_text(encoding="utf-8")
        reviewed = read_json(REVIEWED_TEXT)
        records = copy.deepcopy(self.h["records"])
        summary = reviewed["articles"]["HG-0006"]["summary"]
        with_quote = summary + "史料に「天文十年七月十九日」とある。節全体の代表日付と人物比定は保留する。"
        # Model an independently approved revision of editorial wording.
        reviewed["articles"]["HG-0006"]["summary"] = with_quote
        records[5]["summary"] = with_quote
        self.assert_reviewed_text(records, html.replace(summary, with_quote), reviewed)

    def test_sqlite_round_trip_all_249_articles(self):
        with tempfile.TemporaryDirectory() as d:
            path=build(Path(d)/"multi.db")
            with sqlite3.connect(path) as con:
                con.row_factory=sqlite3.Row
                rows=[dict(x) for x in con.execute("SELECT * FROM articles ORDER BY CASE WHEN article_id LIKE 'EK-%' THEN 0 ELSE 1 END, article_id")]
                self.assertEqual(len(rows),249)
                for expected,actual in zip(self.e["records"]+self.h["records"],rows):
                    for k,v in expected.items():
                        if k in ("work_id","edition_id","chapter","source_url"):
                            continue  # normalized into works/editions/chapters or retained in immutable JSON
                        got=actual["article_id"] if k=="id" else actual[k]
                        if k=="lunar_is_leap" and v is not None:v=int(v)
                        self.assertEqual(got,v,(expected["id"],k))
                self.assertEqual(con.execute("PRAGMA foreign_key_check").fetchall(),[])
                stored_urls=dict(con.execute("SELECT article_id,source_url FROM article_source_urls"))
                expected_urls={r["id"]:r["source_url"] for r in self.e["records"]+self.h["records"]}
                self.assertEqual(len(stored_urls),249)
                self.assertEqual(stored_urls,expected_urls)
                chapter_rows = con.execute("""
                    SELECT a.article_id, c.heading, c.edition_id, e.work_id
                    FROM articles a JOIN chapters c USING (chapter_id)
                    JOIN editions e USING (edition_id)
                """)
                self.assertEqual(
                    {row[0]: tuple(row)[1:] for row in chapter_rows},
                    {r["id"]: (r["chapter"], r["edition_id"], r["work_id"])
                     for r in self.e["records"] + self.h["records"]},
                )
                stored_evidence=dict(con.execute("SELECT mention_id,evidence_url FROM person_mentions"))
                self.assertEqual(stored_evidence,{m["mention_id"]:m["evidence_url"] for m in self.p["mentions"]})
                self.assertEqual(con.execute("SELECT COUNT(*) FROM person_mentions").fetchone()[0],len(self.p["mentions"]))
                self.assertEqual([x[0] for x in con.execute("SELECT article_id FROM person_mentions WHERE article_id LIKE 'HG-%' ORDER BY article_id")],["HG-0001","HG-0002"])
    def test_ndl_spelling_negative_controls(self):
        persons = copy.deepcopy(self.p)
        persons["mentions"][1]["surface_form"] = "伊勢新九郎氏茂"
        with self.assertRaisesRegex(ValueError, "spelling does not match the NDL image"):
            validate(self.h, self.e, persons)

        hojo = copy.deepcopy(self.h)
        article = hojo["records"][1]
        article["people_in_text"] = article["people_in_text"].replace("九郡", "九郎")
        with self.assertRaisesRegex(ValueError, "spelling missing from article"):
            validate(hojo, self.e, self.p)
        with self.assertRaisesRegex(ValueError, "spelling does not match the NDL image"):
            validate(hojo, self.e, persons)

        persons = copy.deepcopy(self.p)
        first, second = persons["mentions"][:2]
        first["evidence_url"], second["evidence_url"] = second["evidence_url"], first["evidence_url"]
        with self.assertRaisesRegex(ValueError, "mismatched NDL image evidence"):
            validate(self.h, self.e, persons)

    def test_negative_controls(self):
        cases=[]
        h=copy.deepcopy(self.h);h["records"][0]["id"]="EK-0184";cases.append((h,self.p))
        h=copy.deepcopy(self.h);h["records"][0]["western_year"]=1492;cases.append((h,self.p))
        h=copy.deepcopy(self.h);h["records"][2]["full_original_text"]="uncertified";cases.append((h,self.p))
        h=copy.deepcopy(self.h);h["metadata"]["historical_recognition"]="VERIFIED";cases.append((h,self.p))
        h=copy.deepcopy(self.h);h["metadata"]["revision_id"]=None;cases.append((h,self.p))
        p=copy.deepcopy(self.p);p["mentions"][0]["article_id"]="HG-9999";cases.append((self.h,p))
        p=copy.deepcopy(self.p);p["mentions"].append(p["mentions"][0]);cases.append((self.h,p))
        p=copy.deepcopy(self.p);p["mentions"][2]["surface_form"]="nonexistent";cases.append((self.h,p))
        p=copy.deepcopy(self.p);p["people"][0]["historical_identity"]="VERIFIED";cases.append((self.h,p))
        p=copy.deepcopy(self.p);p["mentions"][0]["evidence_url"]=None;cases.append((self.h,p))
        p=copy.deepcopy(self.p);p["mentions"][1]["evidence_url"]=p["mentions"][0]["evidence_url"];cases.append((self.h,p))
        p=copy.deepcopy(self.p);p["mentions"][2]["evidence_url"]="https://invalid.example/source";cases.append((self.h,p))
        p=copy.deepcopy(self.p);p["mentions"][2].pop("evidence_scope");cases.append((self.h,p))
        h=copy.deepcopy(self.h);h["records"][0]["source_url"]=h["records"][1]["source_url"];cases.append((h,self.p))
        h=copy.deepcopy(self.h);h["metadata"]["base_url"]="https://ja.wikisource.org/wiki/北条五代記/巻第一";cases.append((h,self.p))
        for h,p in cases:
            with self.subTest(reason=str((h["records"][0]["id"],p["people"][0]["historical_identity"]))):
                with self.assertRaises(ValueError):
                    validate(h,self.e,p)

    def test_second_volume_negative_controls(self):
        data = copy.deepcopy(self.h)
        data["records"][5]["source_url"] = data["records"][0]["source_url"]
        with self.assertRaisesRegex(ValueError, "wrong chapter navigation anchor"):
            validate(data, self.e, self.p)

        data = copy.deepcopy(self.h)
        data["metadata"]["additional_volumes"]["巻第二"]["revision_id"] = 217784
        with self.assertRaisesRegex(ValueError, "fixed revision provenance required"):
            validate(data, self.e, self.p)

        data = copy.deepcopy(self.h)
        data["records"].pop()
        with self.assertRaisesRegex(ValueError, "ordered, non-colliding HG article IDs required"):
            validate(data, self.e, self.p)

if __name__=="__main__":unittest.main()
