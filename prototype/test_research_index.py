import json, re, shutil, tempfile, unittest
from pathlib import Path
from research.build_index import build_research

class ResearchIndex(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.source=Path(self.tmp.name)/'source'
        shutil.copytree(Path(__file__).resolve().parent,self.source)
        self.out=Path(self.tmp.name)/'dist'
        self.out.mkdir()
    def alter(self,path,fn):
        path=self.source/path
        d=json.loads(path.read_text());fn(d);path.write_text(json.dumps(d,ensure_ascii=False))
    def test_output_and_protected_fields(self):
        build_research(self.source,self.out)
        p=(self.out/'research/index.html').read_text()
        idx=json.loads(re.search(r'<script id="atlas-data" type="application/json">(.*?)</script>',p)[1])
        assert len(idx['rows'])==sum(w['article_count'] for w in json.loads((self.source/'works.json').read_text())['works'])
        assert len(idx['people']['mentions'])==8
        for work in json.loads((self.source/'works.json').read_text())['works']:
            rows=[r for r in idx['rows'] if r['work']==work['work_id']]
            raw=json.loads((self.source/work['records_path']).read_text())['records']
            assert [(r['id'],r['source'],r['summary'],r['date'],r['name']) for r in rows]==[(r['id'],r['source_url'],r['summary'],r['original_date'],r['people_in_text']) for r in raw]
    def test_false_date_rejected(self):
        self.alter('research/annotations.json',lambda x:x['dates']['HG-0040'][0].update(label='架空の年月日'))
        with self.assertRaisesRegex(ValueError,'lacks source context'):build_research(self.source,self.out)
    def test_false_source_rejected(self):
        self.alter('hojo-godaiki/hojo_godaiki_records.json',lambda x:x['records'][0].update(source_url='http://invalid.example'))
        with self.assertRaisesRegex(ValueError,'source URL'):build_research(self.source,self.out)
    def test_false_person_article_rejected(self):
        self.alter('hojo-godaiki/person_links.json',lambda x:x['mentions'][0].update(article_id='HG-9999'))
        with self.assertRaisesRegex(ValueError,'person reference'):build_research(self.source,self.out)
    def test_reversed_range_rejected(self):
        self.alter('research/annotations.json',lambda x:x['dates']['HG-0040'][0].update(**{'from':1538,'to':1537}))
        with self.assertRaisesRegex(ValueError,'invalid temporal range'):build_research(self.source,self.out)

    def test_wrong_same_host_source_rejected(self):
        self.alter('hojo-godaiki/hojo_godaiki_records.json',lambda x:x['records'][0].update(source_url='https://ja.wikisource.org/wiki/永享記#wrong-book'))
        with self.assertRaisesRegex(ValueError,'source URL'):build_research(self.source,self.out)
    def test_wrong_real_article_for_person_rejected(self):
        self.alter('hojo-godaiki/person_links.json',lambda x:x['mentions'][0].update(article_id='HG-0044',mention_id='M-HG-0044'))
        with self.assertRaisesRegex(ValueError,'person reference'):build_research(self.source,self.out)
    def test_wrong_but_ordered_era_rejected(self):
        self.alter('research/annotations.json',lambda x:x['dates']['HG-0040'][0].update(**{'from':1500,'to':1500}))
        with self.assertRaisesRegex(ValueError,'era and date bounds'):build_research(self.source,self.out)
