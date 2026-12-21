"""Check an AJ observation receipt as a consumer, without executing browser code."""
import itertools,json,sys
from pathlib import Path
want=set(itertools.product(('Chromium','WPE-WebKit'),('3e31b98422b035d793462959ae279e895f3f4b64','04bd3ae4eaa07e46ae604071f51ee5262df23d3a'),(375,1280),('no-preference','reduce'),('normal','late-chunk','wrong-body','missing-id','deadline')))
expected={'normal':1,'late-chunk':1,'wrong-body':0,'missing-id':0,'deadline':0}
positive={'document-script-start','embedded-data-ready','article-filter','article-visible','details-open','visible-body-exact','layout-double-raf'}
def audit(rows):
 keys=[(r['engine'],r['head'],r['width'],r['motion'],r['case']) for r in rows]
 assert len(keys)==80 and set(keys)==want
 for r in rows:
  d={x['phase']:x for x in r['target_document']['events']}
  m={x['phase']:x for x in r['driver']}
  assert r['strong']==bool(expected[r['case']]) and r['weak'] is True
  assert m['http-response']['status']==200 and 'main-frame-url-commit' in m
  assert d['document-script-start']['id']=='EK-0130'
  assert any(x['phase']=='layout-double-raf' for x in r['back_document']['events'])
  if r['strong']:
   assert set(d)>=positive and m['body-verifier-result']['pass_'] is True
   assert d['embedded-data-ready']['records']==192 and d['article-filter']['count']=='1'
  else:
   assert 'layout-double-raf' not in d and 'deadline-timeout' in m
   if r['case']=='missing-id':
    assert d['embedded-data-ready']['records']==191 and d['embedded-data-ready']['hasExpectedId'] is False
   if r['case']=='wrong-body':
    assert d['visible-body-observed']['exact'] is False
 rows[0]['pass_'] # only raw assertions' conclusion matters
r=json.loads(Path(sys.argv[1]).read_text()); rows=r['cases'];audit(rows)
for n,command in [('missing row',lambda t:t.pop()),('mislabelled verdict',lambda t:t[0].update(strong=False)),('invalid return',lambda t:t[0]['back_document'].update(events=[]))]:
 sample=json.loads(json.dumps(rows));command(sample)
 try:audit(sample)
 except AssertionError: pass
 else:raise AssertionError('failed control: '+n)
print('AJ consumer receipts 80/80 and 3 malformed record controls')
