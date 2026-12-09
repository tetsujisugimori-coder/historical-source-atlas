"""Build a derived research browser; source records remain read-only."""
import json, re, shutil
from pathlib import Path
from urllib.parse import unquote, urlparse, parse_qs

HOJO_VOLUMES = "一 二 三 四 五 六 七 八 九 十".split()
ERA_BOUNDS = {"天文六年": (1537,1537), "延徳年中": (1489,1492)}

def check_original_url(url, slug, volume):
    p=urlparse(url)
    if p.scheme!='https' or p.netloc!='ja.wikisource.org' or not p.fragment:
        return False
    path=unquote(p.path)
    q=parse_qs(p.query)
    if slug=='hojo-godaiki':
        return (volume is not None and 1<=int(volume)<=len(HOJO_VOLUMES) and
                path=="/wiki/北条五代記/巻第"+HOJO_VOLUMES[int(volume)-1])
    if slug=='':
        return path=="/wiki/永享記" or (path=="/w/index.php" and q.get("title")==["永享記"] and
                                        bool(re.fullmatch(r"[0-9]+",q.get("oldid",[""])[0])))
    return True

def build_research(source, output):
    assets=source/"research"
    config = json.loads((assets/"annotations.json").read_text())
    works = json.loads((source/"works.json").read_text())["works"]
    rows=[]
    for work in works:
        data=json.loads((source/work["records_path"]).read_text())["records"]
        if len(data)!=work["article_count"]: raise ValueError("article count")
        for row in data:
            key=row["id"]
            if not re.fullmatch(r"[A-Z]{2}-[0-9]{4}",key): raise ValueError("unsafe id")
            url=row["source_url"]
            volume=(re.fullmatch(r"HG-V(\d+)-\d+",row["chapter_id"]) or [None,None])[1]
            if not check_original_url(url,work["published_slug"],volume): raise ValueError("incorrect work/volume source URL")
            rows.append(dict(id=key,work=work["work_id"],workName=work["title"],order=row["source_order"],slug=work["published_slug"],
                label=row["chapter"], volume=volume, summary=row["summary"], name=row["people_in_text"], place=row["location_in_text"],
                date=row["original_date"], year=row["western_year"], precision=row["date_precision"], status=row["date_conversion_status"],
                interpretation=row["date_interpretation"], source=url, full=bool(row["full_original_text"]),
                dates=config["dates"].get(key,[]), themes=config["themes"].get(key,[])))
    ids={r["id"] for r in rows}
    if len(ids)!=len(rows) or not (set(config["dates"]) | set(config["themes"]))<=ids: raise ValueError("dangling or duplicate id")
    records={r['id']:r for r in rows}
    kinds={'day','month','year','season','part-of-month','around-year','range','before','after','candidate'}
    for key, periods in config['dates'].items():
        last_era=None
        for p in periods:
            bounds=[p.get('from'),p.get('to')]
            if (p['shape'] not in kinds or all(x is None for x in bounds) or
                    any(type(x) is not int or not 1 <= x <= 9999 for x in bounds if x is not None)
                    or (all(x is not None for x in bounds) and bounds[0] > bounds[1])):
                raise ValueError('invalid temporal range: '+key)
            if p['label'] not in (records[key]['date'] + records[key]['summary']) or not p['scope']:
                raise ValueError('date lacks source context: '+key)
            prefix=next((e for e in ERA_BOUNDS if p['label'].startswith(e)),None)
            if prefix:
                last_era=prefix
            elif p['label'].startswith("同年"):
                prefix=last_era
            if prefix and tuple(bounds)!=ERA_BOUNDS[prefix]:
                raise ValueError('era and date bounds disagree: '+key)
    links=json.loads((source/"hojo-godaiki/person_links.json").read_text())
    if any(p["article_id"] not in ids or p["mention_id"] != "M-"+p["article_id"]
           or not p["surface_form"] or p["surface_form"] not in (records[p["article_id"]]["name"] or "")
           or p["person_id"] not in {item["person_id"] for item in links["people"]}
           or not p['evidence_url'].startswith(('https://dl.ndl.go.jp/', 'https://ja.wikisource.org/')) for p in links["mentions"]):
        raise ValueError("person reference missing")
    folder=output/"research"; folder.mkdir()
    text=(assets/"index.html").read_text()
    payload=json.dumps(dict(rows=rows, people=links),ensure_ascii=False,separators=(',',':')).replace("<","\\u003c")
    (folder/"index.html").write_text(text.replace("%%RESEARCH_DATA%%",payload),encoding="utf-8")
    for name in ['app.js','research.css']: shutil.copyfile(assets/name,folder/name)
