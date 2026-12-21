/* Real engines against local HTTP; no external hosting or source-site navigation. */
const {chromium,webkit}=require(process.env.PLAYWRIGHT_MODULE||'playwright');
const {recorder, observeDocuments, observePage}=require('../navigation_trace.cjs');
const fs=require('node:fs'),path=require('node:path'),http=require('node:http'),crypto=require('node:crypto'),cp=require('node:child_process'),assert=require('node:assert/strict');
const out=path.resolve(process.argv[2]||'evidence/browser');fs.mkdirSync(out,{recursive:true});
const html=fs.readFileSync(path.join(__dirname,'index.html'));
const hojoHtml=fs.readFileSync(path.join(__dirname,'../hojo-godaiki/index.html'));
const records=JSON.parse(fs.readFileSync(path.join(__dirname,'eikyouki_records.json'),'utf8')).records;
const expected=records.slice(0,12).map(r=>r.id).concat('EK-0015','EK-0016','EK-0019','EK-0017','EK-0018','EK-0013','EK-0014','EK-0025','EK-0026','EK-0027','EK-0030','EK-0031','EK-0032','EK-0040','EK-0042','EK-0046','EK-0049','EK-0050','EK-0051','EK-0052','EK-0054','EK-0060','EK-0062','EK-0067','EK-0063','EK-0066','EK-0064','EK-0065','EK-0068','EK-0069','EK-0070','EK-0071','EK-0074','EK-0073','EK-0082','EK-0075','EK-0091','EK-0092','EK-0097','EK-0098','EK-0099','EK-0100','EK-0105','EK-0111','EK-0146','EK-0147','EK-0150','EK-0120','EK-0130','EK-0132','EK-0156','EK-0134','EK-0153','EK-0157','EK-0158','EK-0159','EK-0163','EK-0168','EK-0173','EK-0177','EK-0188','EK-0020','EK-0021','EK-0022','EK-0023','EK-0024','EK-0028','EK-0029','EK-0033','EK-0034','EK-0035','EK-0036','EK-0037','EK-0038','EK-0039','EK-0041','EK-0043','EK-0044','EK-0045','EK-0047','EK-0048','EK-0053','EK-0055','EK-0056','EK-0057','EK-0058','EK-0059','EK-0061','EK-0072','EK-0076','EK-0077','EK-0078','EK-0079','EK-0080','EK-0081','EK-0083','EK-0084','EK-0085','EK-0086','EK-0087','EK-0088','EK-0089','EK-0090','EK-0093','EK-0094','EK-0095','EK-0096','EK-0101','EK-0102','EK-0103','EK-0104','EK-0106','EK-0107','EK-0108','EK-0109','EK-0110','EK-0112','EK-0113','EK-0114','EK-0115','EK-0116','EK-0117','EK-0118','EK-0119','EK-0121','EK-0122','EK-0123','EK-0124','EK-0125','EK-0126','EK-0127','EK-0128','EK-0129','EK-0131','EK-0133','EK-0135','EK-0136','EK-0137','EK-0138','EK-0139','EK-0140','EK-0141','EK-0142','EK-0143','EK-0144','EK-0145','EK-0148','EK-0149','EK-0151','EK-0152','EK-0154','EK-0155','EK-0160','EK-0161','EK-0162','EK-0164','EK-0165','EK-0166','EK-0167','EK-0169','EK-0170','EK-0171','EK-0172','EK-0174','EK-0175','EK-0176','EK-0178','EK-0179','EK-0180','EK-0181','EK-0182','EK-0183','EK-0184','EK-0185','EK-0186','EK-0187','EK-0189','EK-0190','EK-0191','EK-0192');
const ids=p=>p.locator('.article .topline').evaluateAll(xs=>xs.map(x=>x.textContent.match(/EK-\d{4}/)[0]));
async function waitForFragmentArticle(page, id) {
 // A same-document goto can resolve before the hashchange handler rebuilds and opens the article.
 const ready = await page.waitForFunction(articleId => {
  return location.hash === '#' + articleId &&
   document.getElementById('search')?.value === articleId &&
   document.getElementById(articleId)?.open === true;
 }, id, { timeout: 5000 });
 await ready.dispose();
}
async function waitForReferenceArticle(page, id, timeout = 5000) {
 const ready = await page.waitForFunction(articleId => {
  const url = new URL(location.href);
  if (url.searchParams.get('ref') !== articleId || url.hash !== '#' + articleId) return false;
  const articles = document.querySelectorAll('.article');
  if (articles.length !== 1) return false;
  const article = articles[0];
  return article.id === articleId && article.open === true &&
   article.querySelector('.topline')?.textContent.match(/EK-\d{4}/)?.[0] === articleId;
 }, id, { timeout });
 await ready.dispose();
}
const result={classification:'new execution',started:new Date().toISOString(),head:cp.execFileSync('git',['rev-parse','HEAD'],{cwd:__dirname,encoding:'utf8'}).trim(),tree:cp.execFileSync('git',['rev-parse','HEAD^{tree}'],{cwd:__dirname,encoding:'utf8'}).trim(),inputMethod:'Playwright delivered keyboard/click/selectOption and fill; no physical device claim',dirty:cp.execFileSync('git',['status','--porcelain'],{cwd:__dirname,encoding:'utf8'}).trim(),sourceSha256:crypto.createHash('sha256').update(html).digest('hex'),node:process.version,os:process.platform,cases:[]};
const pagesPath='/historical-source-atlas/';
const hojoPaths=new Set(['/hojo-godaiki/index.html',`${pagesPath}hojo-godaiki/`]);
const server=http.createServer((req,res)=>{if(req.url==='/favicon.ico'){res.writeHead(204);return res.end()}res.writeHead(200,{'Content-Type':'text/html; charset=utf-8'});res.end(hojoPaths.has(req.url)?hojoHtml:html)});
async function main(){
 await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));const url=`http://127.0.0.1:${server.address().port}`;
 try{for(const [name,engine] of Object.entries({chromium,webkit})){
  const browser=await engine.launch({headless:true});
  try{for(const width of [375,390,765,1280]){for(const motion of ['no-preference','reduce']){
   const c={browser:name,width,motion,height:1000,version:browser.version(),checks:[],inputEvents:[],consoleErrors:[],pageerrors:[]};result.cases.push(c);
   const context=await browser.newContext({viewport:{width,height:1000},reducedMotion:motion,acceptDownloads:true});const p=await context.newPage();
   p.on('pageerror',e=>c.pageerrors.push({time:new Date().toISOString(),message:e.message}));p.on('console',m=>{if(m.type()==='error')c.consoleErrors.push(m.text())});
   const check=(name,actual,expectedValue)=>{assert.deepEqual(actual,expectedValue,name);c.checks.push({name,actual,expected:expectedValue})};
   let activeReference;
   const observeReference=async(operation, ref, task)=>{
    const trace=recorder(operation);
    const {observe}=trace;
    const report={operation,events:trace.events,applicationInitialization:"UNKNOWN"};
    activeReference={ref, report, observe};
    (c.referenceNavigations??=[]).push(report);
    observe('popup-not-applicable',{reason:'same-tab reference'});
    const detachPage=observePage(p,observe);
    const docs=observeDocuments(context,observe);
    const trackedClick=(target, expectedId)=>{
     observe('click-started',{expectedId,actualUrl:p.url()});
     return target.click().then(
      ()=>observe('click-finished',{outcome:'SUCCESS',actualUrl:p.url()}),
      error=>{observe('click-finished',{outcome:'FAIL',error:error.message});throw error;}
     );
    };
    try{
     await task(observe,trackedClick);
     report.outcome='PASS';
    }catch(e){
     report.outcome='FAIL';
     observe('operation-error',{actualUrl:p.url(),error:e.message});
     // Passive bounded snapshot after FAIL, never a retry or success conversion.
     let timer;
     const late=await Promise.race([
      p.evaluate(()=>({href:location.href,readyState:document.readyState,
       visibleIds:[...document.querySelectorAll('.article .topline')].map(x=>x.textContent.match(/EK-\d{4}/)?.[0]??null),
      })).catch(error=>({error:error.message})),
      new Promise(resolve=>{timer=setTimeout(()=>resolve({status:'NOT_OBSERVED'}),250)}),
     ]);
     clearTimeout(timer);
     observe('post-failure-dom-observation',late);
     throw e;
    }finally{
     activeReference=undefined;
     report.documentRequests=docs.requestsFor(p);
     docs.detach();detachPage();
    }
   };
   try{
    await p.exposeFunction('recordInput',e=>c.inputEvents.push(e));await p.addInitScript(()=>{for(const type of ['keydown','keyup','click','input','change','focusin'])document.addEventListener(type,e=>window.recordInput({type,key:e.key||null,trusted:e.isTrusted,target:e.target.id||e.target.tagName,time:performance.now()}),true)});
    await p.exposeFunction('recordAtlasRenderProxy', event=>{
     if(activeReference?.ref!==event.ref)return;
     activeReference.report.applicationInitialization='RENDER_PROXY_OBSERVED';
     activeReference.observe('render-proxy-observed',event);
    });
    await p.addInitScript(()=>{
     const ref=new URL(location.href).searchParams.get('ref');
     if(ref!=='EK-0130' && ref!=='EK-0120')return;
     const monitor=new MutationObserver(()=>{
      if(!document.querySelector('.article .topline') || !document.querySelector('#total')?.textContent.trim())return;
      monitor.disconnect();
      // First rendered list marker, not a product-defined completion signal.
      window.recordAtlasRenderProxy({ref,href:location.href,readyState:document.readyState,
       documentTimeOriginMs:performance.timeOrigin,documentElapsedMs:performance.now()}).catch(()=>{});
     });
     monitor.observe(document,{childList:true,subtree:true});
    });
    await p.goto(url);check('192 articles',await p.locator('.article').count(),192);check('total KPI',await p.locator('#total').innerText(),'192');check('chapter KPI',await p.locator('.stat b').nth(1).innerText(),'20');check('target year KPI',await p.locator('.stat b').nth(2).innerText(),'1436–1488');check('intro count', (await p.locator('.intro').innerText()).includes('この192件'),true);
    check('chronological order actual display',await ids(p),expected);
    await p.screenshot({path:path.join(out,`${name}-${width}-${motion}-date.png`),fullPage:false});
    await p.locator('#chapter').selectOption('kamakura_return');check('new chapter chronological display',await ids(p),['EK-0019','EK-0018','EK-0025','EK-0026','EK-0027','EK-0020','EK-0021','EK-0022','EK-0023','EK-0024','EK-0028','EK-0029']);
    await p.locator('#chapter').selectOption('all');
    await p.locator('#chapter').selectOption('mochiuji_tonsure');check('batch06 chapter chronological display',await ids(p),['EK-0030','EK-0031','EK-0032','EK-0040','EK-0033','EK-0034','EK-0035','EK-0036','EK-0037','EK-0038','EK-0039']);await p.locator('#chapter').selectOption('all');
    await p.locator('#chapter').selectOption('mochiuji_death');check('batch07 chapter chronology',await ids(p),['EK-0042','EK-0046','EK-0041','EK-0043','EK-0044','EK-0045']);await p.locator('#chapter').selectOption('all');
    await p.locator('#chapter').selectOption('norizane_tonsure');check('batch08 chapter chronology',await ids(p),['EK-0049','EK-0050','EK-0051','EK-0047','EK-0048']);await p.locator('#chapter').selectOption('all');
    await p.locator('#chapter').selectOption('yuki_siege');check('batch09 chronology',await ids(p),['EK-0052','EK-0054','EK-0060','EK-0062','EK-0067','EK-0063','EK-0066','EK-0064','EK-0065','EK-0068','EK-0053','EK-0055','EK-0056','EK-0057','EK-0058','EK-0059','EK-0061']);await p.locator('#chapter').selectOption('all');
    await p.locator('#chapter').selectOption('muraoka_battle');check('muraoka chronology',await ids(p),['EK-0069','EK-0070','EK-0071','EK-0074','EK-0073','EK-0082','EK-0075','EK-0072','EK-0076','EK-0077','EK-0078','EK-0079','EK-0080','EK-0081']);await p.locator('#chapter').selectOption('all');
    await p.locator('#chapter').selectOption('yuki_fall');check('batch10 chronology',await ids(p),['EK-0091','EK-0092','EK-0097','EK-0098','EK-0099','EK-0100','EK-0083','EK-0084','EK-0085','EK-0086','EK-0087','EK-0088','EK-0089','EK-0090','EK-0093','EK-0094','EK-0095','EK-0096','EK-0101','EK-0102']);await p.locator('#chapter').selectOption('all');
    await p.locator('#year').selectOption('1441');check('batch10 year filter',await ids(p),['EK-0091','EK-0092','EK-0097','EK-0098','EK-0099','EK-0100','EK-0105']);await p.locator('#year').selectOption('all');
    await p.locator('#year').selectOption('1454');check('batch11 era-year filter',await ids(p),['EK-0111']);await p.locator('#year').selectOption('all');
    await p.locator('#chapter').selectOption('shigeuji');check('batch11 chapter',await ids(p),['EK-0105','EK-0111','EK-0103','EK-0104','EK-0106','EK-0107','EK-0108','EK-0109','EK-0110','EK-0112','EK-0113','EK-0114','EK-0115','EK-0116','EK-0117']);await p.locator('#chapter').selectOption('all');
    await p.locator('#year').selectOption('1439');check('batch07 year filter',await ids(p),['EK-0042','EK-0046','EK-0049','EK-0050','EK-0051']);await p.locator('#year').selectOption('all');
    const allDownloadEvent=p.waitForEvent('download');await p.locator('#export').click();const allDownload=await allDownloadEvent;const allFile=path.join(out,`${name}-${width}-${motion}-all-download.json`);await allDownload.saveAs(allFile);check('all 192 full records exported',JSON.parse(fs.readFileSync(allFile,'utf8')).records,expected.map(id=>records.find(r=>r.id===id)));
    await p.locator('#sort').click();check('source order',await ids(p),records.map(r=>r.id));check('source aria',await p.locator('#sort').getAttribute('aria-pressed'),'false');
    await p.locator('#sort').click();check('date order toggle',await ids(p),expected);
    const unknownDateIds=['EK-0020','EK-0021','EK-0022','EK-0023','EK-0024','EK-0028','EK-0029','EK-0033','EK-0034','EK-0035','EK-0036','EK-0037','EK-0038','EK-0039','EK-0041','EK-0043','EK-0044','EK-0045','EK-0047','EK-0048','EK-0053','EK-0055','EK-0056','EK-0057','EK-0058','EK-0059','EK-0061','EK-0072','EK-0076','EK-0077','EK-0078','EK-0079','EK-0080','EK-0081','EK-0083','EK-0084','EK-0085','EK-0086','EK-0087','EK-0088','EK-0089','EK-0090','EK-0093','EK-0094','EK-0095','EK-0096','EK-0101','EK-0102','EK-0103','EK-0104','EK-0106','EK-0107','EK-0108','EK-0109','EK-0110','EK-0112','EK-0113','EK-0114','EK-0115','EK-0116','EK-0117','EK-0118','EK-0119','EK-0121','EK-0122','EK-0123','EK-0124','EK-0125','EK-0126','EK-0127','EK-0128','EK-0129','EK-0131','EK-0133','EK-0135','EK-0136','EK-0137','EK-0138','EK-0139','EK-0140','EK-0141','EK-0142','EK-0143','EK-0144','EK-0145','EK-0148','EK-0149','EK-0151','EK-0152','EK-0154','EK-0155','EK-0160','EK-0161','EK-0162','EK-0164','EK-0165','EK-0166','EK-0167','EK-0169','EK-0170','EK-0171','EK-0172','EK-0174','EK-0175','EK-0176','EK-0178','EK-0179','EK-0180','EK-0181','EK-0182','EK-0183','EK-0184','EK-0185','EK-0186','EK-0187','EK-0189','EK-0190','EK-0191','EK-0192'];
    await p.locator('#year').selectOption('null');check('unknown-date filter',await ids(p),unknownDateIds);
    check('unknown date captions',await p.locator('.date').allTextContents(),unknownDateIds.map(()=> '日付不明'));
    check('unknown converted captions',await p.locator('.cal-modern').allTextContents(),unknownDateIds.map(()=> '未換算'));
    await p.screenshot({path:path.join(out,`${name}-${width}-${motion}-unknown.png`),fullPage:false});
    await p.locator('#year').selectOption('all');
    for(const id of ['EK-0027','EK-0028','EK-0029',...Array.from({length:109},(_,i)=>`EK-${String(i+30).padStart(4,'0')}`)]){
     await p.locator('#search').fill(id);check(id+' unique search',await ids(p),[id]);
     await p.locator('.article summary').click();
     const r=records.find(r=>r.id===id),text=await p.locator('.article').innerText();
     check(id+' original date visible',text.includes(r.original_date),true);
     check(id+' provisional source status visible',text.includes('底本未照合'),true);
     check(id+' fixed source',await p.locator('.details a').first().getAttribute('href'),r.source_url);
     check(id+' explicit calendar distinction',await p.locator('.cal-modern').innerText(),r.gregorian_start?(r.gregorian_start===r.gregorian_end?r.gregorian_start.replace(/^(\d{4})-(\d{2})-(\d{2})$/,'$1年$2月$3日'):`${r.gregorian_start.replace(/^(\d{4})-(\d{2})-(\d{2})$/,'$1年$2月$3日')}〜${r.gregorian_end.replace(/^(\d{4})-(\d{2})-(\d{2})$/,'$1年$2月$3日')}（期間）`):'未換算');
     check(id+' interpretation visible',text.includes(r.date_interpretation),true);
     if(r.source_order>=52){check(id+' exact original visible',(await p.locator('.source-text').textContent()),r.full_original_text);check(id+' historical unassessed',text.includes('史実認定：未認定'),true);check(id+' geography unplaced',text.includes('現代所在地：未比定'),true);}
     if(r.source_order>=83){const provenance=JSON.parse(fs.readFileSync(path.join(__dirname,'eikyouki_records.json'),'utf8')).publication.articles[id];check(id+' separated narrative',await p.locator('.narrative-text').textContent(),provenance.narrative_text);check(id+' annotations separate',await p.locator('.editorial-annotations').count(),1);check(id+' source reuse',text.includes(r.source_order<=131?'再取得は403':'第8便保存の固定版原HTML'),true);}
     if(id==='EK-0106'||id==='EK-0107'){check(id+' narrative counterpart',text.includes(id==='EK-0106'?'EK-0107':'EK-0106'),true);check(id+' noncausal note',text.includes('因果関係・同一事件・史実の認定ではない'),true);}
     await p.screenshot({path:path.join(out,`${name}-${width}-${motion}-${id}.png`),fullPage:false});
    }
    await p.locator('#search').fill('');await p.locator('#year').selectOption('1467');check('batch13 date confined to opening',await ids(p),['EK-0130']);await p.locator('#year').selectOption('all');
    await p.locator('#chapter').selectOption('kyoto_battle');check('batch13 chapter',await ids(p),['EK-0130','EK-0131']);await p.locator('#chapter').selectOption('all');
    await p.locator('#search').fill('其由来を伝聞くに');check('batch13 hearsay search',await ids(p),['EK-0131']);
    await p.goto(url+'#EK-0131');
    await waitForFragmentArticle(p,'EK-0131');
    check('batch13 direct fragment opens',await p.locator('#EK-0131').getAttribute('open'),'');
    check('batch13 hearsay summary',(await p.locator('#EK-0131').innerText()).includes('伝聞として'),true);
    await observeReference('batch13 EK-0131 → EK-0130 opening','EK-0130',async(observe,click)=>{
     await click(p.locator('.narrative-reference').filter({hasText:'EK-0130'}),'EK-0130');
     await waitForReferenceArticle(p,'EK-0130');
     const visibleIds=await ids(p);
     observe('expected-id-check-observed',{expectedId:'EK-0130',visibleIds,actualUrl:p.url()});
     check('batch13 reference opens opening',visibleIds,['EK-0130']);
     check('batch13 reference fragment',new URL(p.url()).hash,'#EK-0130');
     const open=await p.locator('#EK-0130').getAttribute('open');
     observe('expected-detail-observed',{expectedId:'EK-0130',open});
     check('batch13 reference opening detail open',open,'');
    });
    await p.reload();check('batch13 fragment reload',await p.locator('#EK-0130').getAttribute('open'),'');
    await p.locator('#search').fill('');await p.locator('#year').selectOption('1471');check('batch14 year3 original date',await ids(p),['EK-0132']);await p.locator('#year').selectOption('1477');check('batch14 year9 original date',await ids(p),['EK-0134']);await p.locator('#year').selectOption('all');
     await p.locator('#chapter').selectOption('koga_castle');check('batch14 chapter chronological order',await ids(p),['EK-0132','EK-0134','EK-0133','EK-0135','EK-0136','EK-0137','EK-0138']);await p.locator('#chapter').selectOption('all');
     await p.locator('#search').fill('菩提樹');check('batch14 legend search',await ids(p),['EK-0138']);
     await p.goto(url+'#EK-0138');
     await waitForFragmentArticle(p,'EK-0138');
     check('batch14 fragment opens',await p.locator('#EK-0138').getAttribute('open'),'');
     await p.reload();check('batch14 fragment reloads',await p.locator('#EK-0138').getAttribute('open'),'');
     await p.locator('#search').fill('');await p.locator('#year').selectOption('1461');check('batch12 year only document',await ids(p),['EK-0120']);await p.locator('#year').selectOption('all');
    await p.locator('#chapter').selectOption('horikoshi');check('batch12 chapter chronology',await ids(p),['EK-0120','EK-0118','EK-0119','EK-0121','EK-0122','EK-0123','EK-0124','EK-0125','EK-0126','EK-0127','EK-0128','EK-0129']);await p.locator('#chapter').selectOption('all');
    const doc=JSON.parse(fs.readFileSync(path.join(__dirname,'eikyouki_records.json'),'utf8')).document_structures[0];
    for (const clause of doc.clauses) {
     const id=clause.clause_id;
     await p.locator('#search').fill(id);
     check(id+' searchable',await ids(p),['EK-0120']);
     await p.locator('.article summary').click();
     check(id+' exact text',await p.locator('#'+id+' .clause-original').textContent(),clause.original_text);
     check(id+' independent summary',await p.locator('#'+id+' .clause-summary').textContent(),clause.summary);
     await p.locator('#'+id+' a').click();
     check(id+' fragment',new URL(p.url()).hash,'#'+id);
     // A committed URL can precede the inline script that restores focus.
     await p.waitForLoadState('domcontentloaded');
     check(id+' focus',await p.evaluate(()=>document.activeElement.id),id);
     check(id+' no overflow',await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);
    }
    await p.reload();check('clause reload opens parent',await p.locator('#EK-0120').getAttribute('open'),'');check('clause reload target',await p.evaluate(()=>document.activeElement.id),'EK-0120-C05');
    await p.goBack();
    check('clause Back target',new URL(p.url()).hash,'#EK-0120-C04');
    check('clause Back restores focus',await p.evaluate(()=>document.activeElement.id),'EK-0120-C04');
    await p.goForward();
    check('clause Forward target',new URL(p.url()).hash,'#EK-0120-C05');
    check('clause Forward restores focus',await p.evaluate(()=>document.activeElement.id),'EK-0120-C05');
    await p.screenshot({path:path.join(out,`${name}-${width}-${motion}-document-clause.png`),fullPage:false});
    await p.locator('#search').fill('分限に応じた忠節');check('clause summary search',await ids(p),['EK-0120']);
    const docDownloadEvent=p.waitForEvent('download');await p.locator('#export').click();const docDownload=await docDownloadEvent;const docFile=path.join(out,`${name}-${width}-${motion}-document-download.json`);await docDownload.saveAs(docFile);check('document export includes 5 clauses',JSON.parse(fs.readFileSync(docFile,'utf8')).document_structures,[doc]);
    await p.locator('#search').fill('定政');check('person-name search includes new evaluation',(await ids(p)).includes('EK-0126'),true);
    await observeReference('EK-0119 → EK-0120 quote reference','EK-0120',async(observe,click)=>{
     observe('origin-navigation-started',{expectedUrl:url+'#EK-0119'});
     await p.goto(url+'#EK-0119');
     observe('origin-navigation-finished',{actualUrl:p.url()});
     await Promise.all([
       p.waitForURL(u=>u.searchParams.get('ref')==='EK-0120'&&u.hash==='#EK-0120',{waitUntil:'domcontentloaded'}),
       click(p.locator('.narrative-reference').filter({hasText:'EK-0120'}),'EK-0120'),
     ]);
     observe('domcontentloaded-observed',{actualUrl:p.url()});
     await waitForReferenceArticle(p,'EK-0120');
     const visibleIds=await ids(p);
     observe('expected-id-check-observed',{expectedId:'EK-0120',visibleIds,actualUrl:p.url()});
     check('quote reference opens independent document',visibleIds,['EK-0120']);
     const open=await p.locator('#EK-0120').getAttribute('open');
     observe('expected-detail-observed',{expectedId:'EK-0120',open});
     check('quote reference document open',open,'');
    });
    await p.locator('#search').fill('EK-0057');await p.locator('.article summary').click();await p.locator('.related-link').filter({hasText:'EK-0058'}).click();check('related separate Koga article',await ids(p),['EK-0058']);check('related detail opens',await p.locator('.article').getAttribute('open'),'');
    await p.locator('#search').fill('');
    await p.locator('#year').selectOption('1437');check('year filter',await ids(p),records.filter(r=>r.western_year===1437).map(r=>r.id));
    await p.locator('#year').selectOption('all');await p.locator('#chapter').selectOption('hakone');check('chapter filter',await ids(p),['EK-0015','EK-0016','EK-0017']);
    await p.locator('#chapter').selectOption('all');await p.locator('#search').fill('EK-0015');check('search',await ids(p),['EK-0015']);
    const summary=p.locator('.article summary');await summary.focus();await p.keyboard.press('Enter');check('keyboard detail open',await p.locator('.article').getAttribute('open'),'');
    check('focus after Enter',await p.evaluate(()=>document.activeElement.tagName),'SUMMARY');
    c.focus=await summary.evaluate(e=>({outline:getComputedStyle(e).outline,rect:e.getBoundingClientRect().toJSON(),focusVisible:e.matches(':focus-visible')}));
    check('keyboard focus indicator',c.focus.focusVisible&& !c.focus.outline.startsWith('0px') && !c.focus.outline.includes('none'),true);
    check('provisional notice',(await p.locator('.article').innerText()).includes('仮登録'),true);
    check('source href',await p.locator('.details a').first().getAttribute('href'),records[14].source_url);
    check('source safety rel',await p.locator('.details a').first().getAttribute('rel'),'noopener noreferrer');
    await p.keyboard.press('Tab');check('Tab to source link',await p.evaluate(()=>document.activeElement.tagName),'A');
    await p.keyboard.press('Shift+Tab');check('Shift Tab to opener',await p.evaluate(()=>document.activeElement.tagName),'SUMMARY');
    await p.screenshot({path:path.join(out,`${name}-${width}-${motion}-detail-focus.png`),fullPage:false});
    const downloadEvent=p.waitForEvent('download');await p.locator('#export').click();const download=await downloadEvent;const file=path.join(out,`${name}-${width}-${motion}-download.json`);await download.saveAs(file);
    const exported=JSON.parse(fs.readFileSync(file,'utf8'));check('download full record',exported.records,[records[14]]);
    await p.locator('#search').fill('NO_MATCH_987654321');check('no result count',await p.locator('#count').innerText(),'0');check('empty visible',await p.locator('.empty').isVisible(),true);
    await p.locator('#search').fill('');await p.locator('.article summary').first().focus();await p.keyboard.press('Space');check('Space detail toggle',await p.locator('.article').first().getAttribute('open'),'');
    c.geometry=await p.evaluate(()=>({width:innerWidth,scrollWidth:document.documentElement.scrollWidth,overflow:[...document.querySelectorAll('.article,.toolbar,button,input,select')].filter(e=>{const r=e.getBoundingClientRect();return r.left<0||r.right>innerWidth+1}).map(e=>e.tagName)}));
    check('no horizontal overflow',c.geometry.scrollWidth<=width&&c.geometry.overflow.length===0,true);
    await p.goto(url+'?ref=EK-0130#EK-0130');
    await p.reload();
    const editedReference = new URL(p.url());
    editedReference.hash = 'EK-0138';
    await p.goto(editedReference.href);
    await p.waitForURL(value => value.searchParams.get('ref') === 'EK-0138' && value.hash === '#EK-0138');
    await p.locator('#EK-0138[open]').waitFor({state:'visible'});
    await p.reload();
    check('edited reference reload opens batch14 article',await p.locator('#EK-0138').getAttribute('open'),'');
    await p.locator('#search').fill('');
    await p.locator('#chapter').selectOption('ota_dokan');
    check('batch15 chronology',await ids(p),['EK-0146','EK-0147','EK-0150','EK-0156','EK-0153','EK-0157','EK-0158','EK-0159','EK-0139','EK-0140','EK-0141','EK-0142','EK-0143','EK-0144','EK-0145','EK-0148','EK-0149','EK-0151','EK-0152','EK-0154','EK-0155']);
    await p.locator('#year').selectOption('1457');
    check('batch15 year filter keeps distinct castles',await ids(p),['EK-0147','EK-0150']);
    await p.locator('#year').selectOption('all');
    await p.locator('#search').fill('富士見亭');
    check('batch15 Fuji viewing pavilion search',await ids(p),['EK-0149']);
    await p.locator('#search').fill('我庵は松原遠く海近し');
    check('batch15 waka text search',await ids(p),['EK-0149']);
    await p.locator('#search').fill('兵鼓声中築');
    check('batch15 Chinese poem text search',await ids(p),['EK-0148']);
    await p.goto(url+'?ref=EK-0147#EK-0147');
    await p.reload();
    check('batch15 fixed reference reloads',await p.locator('#EK-0147').getAttribute('open'),'');
    check('batch15 disputed date displayed',(await p.locator('#EK-0147').innerText()).includes('長禄元年〈丁丑〉四月八日'),true);
    check('batch15 modern date remains unresolved',await p.locator('#EK-0147 .cal-modern').innerText(),'未換算');
    await p.locator('#search').fill('');
    await p.locator('#chapter').selectOption('ota_death');
    const batch16 = ['EK-0160','EK-0161','EK-0162','EK-0163','EK-0164','EK-0165','EK-0166','EK-0167'];
    check('batch16 chapter chronology',await ids(p),['EK-0163',...batch16.filter(id=>id!=='EK-0163')]);
    await p.locator('#sort').click();
    check('batch16 chapter source order',await ids(p),batch16);
    await p.locator('#sort').click();
    await p.locator('#year').selectOption('1486');
    check('batch16 only explicitly dated article',await ids(p),['EK-0163']);
    await p.locator('#EK-0163 summary').click();
    const dated=await p.locator('#EK-0163').innerText();
    check('batch16 lunar date preserved',dated.includes('文明十八年丙午七月廿六日'),true);
    check('batch16 modern date remains unresolved',await p.locator('#EK-0163 .cal-modern').innerText(),'未換算');
    check('batch16 transmission note visible',dated.includes('東乱記')&&dated.includes('未照合'),true);
    await p.locator('#year').selectOption('all');
    await p.locator('#search').fill('兼てなき身と思ひしらすは');
    check('batch16 waka text search',await ids(p),['EK-0164']);
    await p.locator('#search').fill('EK-0160');
    await p.locator('#EK-0160 summary').click();
    check('batch16 page marker shown separately',(await p.locator('.editorial-annotations').innerText()).includes('NDLJP:384'),true);
    check('batch16 page marker absent from narrative',(await p.locator('.narrative-text').innerText()).includes('NDLJP:384'),false);
    await p.locator('#search').fill('');await p.locator('#chapter').selectOption('yamanouchi_ogigayatsu_discord');
    const batch17=['EK-0168','EK-0169','EK-0170','EK-0171','EK-0172','EK-0173','EK-0174','EK-0175'];
    check('batch17 chapter chronology',await ids(p),['EK-0168','EK-0173',...batch17.filter(id=>!['EK-0168','EK-0173'].includes(id))]);
    await p.locator('#sort').click();check('batch17 chapter source order',await ids(p),batch17);await p.locator('#sort').click();
    await p.locator('#year').selectOption('1487');check('batch17 1487 year',await ids(p),['EK-0168']);
    await p.locator('#year').selectOption('1488');check('batch17 1488 year',await ids(p),['EK-0173']);
    await p.locator('#EK-0173 summary').click();check('batch17 original lunar date',(await p.locator('#EK-0173').innerText()).includes('長亨二年戊申二月五日'),true);check('batch17 converted date unresolved',await p.locator('#EK-0173 .cal-modern').innerText(),'未換算');
    await p.locator('#year').selectOption('all');await p.locator('#search').fill('御動座');check('batch17 prose search beyond the locator',await ids(p),['EK-0171']);
    await p.locator('#search').fill('EK-0175');await p.locator('#EK-0175 summary').click();check('batch17 page marker separate',(await p.locator('#EK-0175 .editorial-annotations').innerText()).includes('NDLJP:385'),true);check('batch17 page marker absent from narrative',(await p.locator('#EK-0175 .narrative-text').innerText()).includes('NDLJP:385'),false);
    await p.locator('#search').fill('');await p.locator('#chapter').selectOption('all');
    await p.locator('#year').selectOption('1488');check('all 1488 corresponding year',await ids(p),['EK-0173','EK-0177','EK-0188']);
    await p.locator('#year').selectOption('all');await p.locator('#chapter').selectOption('takami_hara_battle');
    const batch18=['EK-0176','EK-0177','EK-0178','EK-0179','EK-0180','EK-0181','EK-0182','EK-0183'];
    check('batch18 chapter chronology',await ids(p),['EK-0177',...batch18.filter(id=>id!=='EK-0177')]);
    await p.locator('#sort').click();check('batch18 chapter source order',await ids(p),batch18);await p.locator('#sort').click();
    await p.locator('#year').selectOption('1488');check('batch18 1488 year',await ids(p),['EK-0177']);
    await p.locator('#EK-0177 summary').click();
    check('batch18 original lunar date',(await p.locator('#EK-0177').innerText()).includes('長亨二年戊申六月八日'),true);
    check('batch18 converted date unresolved',await p.locator('#EK-0177 .cal-modern').innerText(),'未換算');
    check('batch18 missing character retained',(await p.locator('#EK-0177 .narrative-text').innerText()).includes('鳥□の陣'),true);
    await p.locator('#year').selectOption('null');check('batch18 unknown dates',await ids(p),batch18.filter(id=>id!=='EK-0177'));
    await p.locator('#year').selectOption('all');await p.locator('#search').fill('最容易るへし');
    check('batch18 prose search beyond the locator',await ids(p),['EK-0183']);
    await p.locator('#EK-0183 summary').click();
    check('batch18 variant in source',(await p.locator('#EK-0183 .source-text').innerText()).includes('んイし　に'),true);
    check('batch18 variant annotation',await p.locator('#EK-0183 .editorial-annotations').innerText(),'variant_note：んイ');
    check('batch18 narrative retains base reading',(await p.locator('#EK-0183 .narrative-text').innerText()).includes('退治せしに'),true);
    check('batch18 variant absent from narrative',(await p.locator('#EK-0183 .narrative-text').innerText()).includes('んイ'),false);

    await p.locator('#search').fill('');await p.locator('#year').selectOption('all');await p.locator('#chapter').selectOption('soun_chapter');
    const batch19=['EK-0184','EK-0185','EK-0186','EK-0187','EK-0188','EK-0189','EK-0190','EK-0191','EK-0192'];
    check('batch19 chapter chronology',await ids(p),['EK-0188',...batch19.filter(id=>id!=='EK-0188')]);
    await p.locator('#sort').click();check('batch19 chapter source order',await ids(p),batch19);await p.locator('#sort').click();
    await p.locator('#year').selectOption('1488');check('batch19 1488 restricted to Nirayama',await ids(p),['EK-0188']);
    await p.locator('#EK-0188 summary').click();
    check('batch19 date original', (await p.locator('#EK-0188').innerText()).includes('長亨二年戊申十月'),true);
    check('batch19 lunar date unresolved',await p.locator('#EK-0188 .cal-modern').innerText(),'未換算');
    await p.locator('#year').selectOption('null');check('batch19 unknown-date scope',await ids(p),batch19.filter(id=>id!=='EK-0188'));
    await p.locator('#year').selectOption('all');await p.locator('#search').fill('伊豆へ急発向せり');
    check('batch19 invasion prose search',await ids(p),['EK-0190']);
    await p.locator('#search').fill('EK-0189');await p.locator('#EK-0189 summary').click();
    check('batch19 page marker separate',(await p.locator('#EK-0189 .editorial-annotations').innerText()).includes('NDLJP:386'),true);
    check('batch19 page marker absent from narrative',(await p.locator('#EK-0189 .narrative-text').innerText()).includes('NDLJP:386'),false);
    await p.locator('#search').fill('');await p.locator('#chapter').selectOption('all');
    for (const id of ['HG-0001','HG-0002']) {
     await p.goto(url+'/hojo-godaiki/index.html');
     const article=p.locator('#'+id);
     check(id+' provisional person label',
      await article.locator('aside strong').textContent(),'人物リンク：伊勢新九郎（暫定）');
     await Promise.all([
      p.waitForURL(u=>u.pathname==='/index.html'&&u.searchParams.get('ref')==='EK-0184'&&u.hash==='#EK-0184',
       {waitUntil:'domcontentloaded'}),
      article.getByRole('link',{name:'『永享記』EK-0184の関連記述'}).click()
     ]);
     check(id+' linked Eikyouki article is selected',await ids(p),['EK-0184']);
     check(id+' linked detail opens',await p.locator('#EK-0184').getAttribute('open'),'');
    }
    const fresh = await context.newPage();
    try {
     const response = await fresh.goto(url+'#EK-0131');
     check('batch13 fresh fragment document response',response?.status(),200);
     await waitForFragmentArticle(fresh,'EK-0131');
     check('batch13 fresh fragment selects article',await ids(fresh),['EK-0131']);
     check('batch13 fresh fragment shows details',await fresh.locator('#EK-0131 .details').isVisible(),true);
    } finally {
     await fresh.close();
    }
    const works=p.getByRole('navigation',{name:'作品目次',exact:true});
    const eikLink=works.getByRole('link',{name:'永享記',exact:true});
    const hojoLink=works.getByRole('link',{name:'北条五代記',exact:true});
    await p.goto(url+pagesPath+'#EK-0131');
    await waitForFragmentArticle(p,'EK-0131');
    check('work navigation preserves a direct Eikyouki article',await ids(p),['EK-0131']);
    check('work navigation marks Eikyouki current',await eikLink.getAttribute('aria-current'),'page');
    check('work navigation Hojo link is visible',await hojoLink.isVisible(),true);
    await Promise.all([p.waitForURL(url+pagesPath+'hojo-godaiki/'),hojoLink.click()]);
    check('work navigation opens Hojo',await p.locator('h1').innerText(),'北条五代記');
    check('work navigation marks Hojo current',await hojoLink.getAttribute('aria-current'),'page');
    const volumeMenu=p.getByRole('navigation',{name:'巻目次'});
    check('Hojo volume links remain available in source order',
     await volumeMenu.getByRole('link').evaluateAll(links=>links.map(link=>link.getAttribute('href'))),
     ['#volume-1','#volume-2','#volume-3','#volume-4','#volume-5','#volume-6','#volume-7','#volume-8','#volume-9','#volume-10']);
    await Promise.all([p.waitForURL(url+pagesPath+'hojo-godaiki/#volume-4'),
     volumeMenu.getByRole('link',{name:'巻第四',exact:true}).click()]);
    const fourthVolume=p.getByRole('region',{name:'巻第四',exact:true});
    check('Hojo volume four opens with all four sections',
     await fourthVolume.getByRole('article').evaluateAll(articles=>articles.map(article=>article.id)),
     ['HG-0020','HG-0021','HG-0022','HG-0023']);
    await Promise.all([p.waitForURL(url+pagesPath+'hojo-godaiki/#volume-5'),
     volumeMenu.getByRole('link',{name:'巻第五',exact:true}).click()]);
    const fifthVolume=p.getByRole('region',{name:'巻第五',exact:true});
    check('Hojo volume five opens with all eight sections',
     await fifthVolume.getByRole('article').evaluateAll(articles=>articles.map(article=>article.id)),
     ['HG-0024','HG-0025','HG-0026','HG-0027','HG-0028','HG-0029','HG-0030','HG-0031']);
    await Promise.all([p.waitForURL(url+pagesPath+'hojo-godaiki/#volume-6'),
     volumeMenu.getByRole('link',{name:'巻第六',exact:true}).click()]);
    const sixthVolume=p.getByRole('region',{name:'巻第六',exact:true});
    check('Hojo volume six opens with all five sections',
     await sixthVolume.getByRole('article').evaluateAll(articles=>articles.map(article=>article.id)),
     ['HG-0032','HG-0033','HG-0034','HG-0035','HG-0036']);
    await Promise.all([p.waitForURL(url+pagesPath+'hojo-godaiki/#volume-7'),
     volumeMenu.getByRole('link',{name:'巻第七',exact:true}).click()]);
    const seventhVolume=p.getByRole('region',{name:'巻第七',exact:true});
    check('Hojo volume seven opens with all five sections',
     await seventhVolume.getByRole('article').evaluateAll(articles=>articles.map(article=>article.id)),
     ['HG-0037','HG-0038','HG-0039','HG-0040','HG-0041']);
    await Promise.all([p.waitForURL(url+pagesPath+'hojo-godaiki/#volume-8'),
     volumeMenu.getByRole('link',{name:'巻第八',exact:true}).click()]);
    const eighthVolume=p.getByRole('region',{name:'巻第八',exact:true});
    check('Hojo volume eight opens with all six sections',
     await eighthVolume.getByRole('article').evaluateAll(articles=>articles.map(article=>article.id)),
     ['HG-0042','HG-0043','HG-0044','HG-0045','HG-0046','HG-0047']);
    await Promise.all([p.waitForURL(url+pagesPath+'hojo-godaiki/#volume-9'),
     volumeMenu.getByRole('link',{name:'巻第九',exact:true}).click()]);
    const ninthVolume=p.getByRole('region',{name:'巻第九',exact:true});
    check('Hojo volume nine opens with all four sections',
     await ninthVolume.getByRole('article').evaluateAll(articles=>articles.map(article=>article.id)),
     ['HG-0048','HG-0049','HG-0050','HG-0051']);
    await Promise.all([p.waitForURL(url+pagesPath+'hojo-godaiki/#volume-10'),
     volumeMenu.getByRole('link',{name:'巻第十',exact:true}).click()]);
    const tenth = p.getByRole('region',{name:'巻第十',exact:true});
    check('volume ten order', await tenth.getByRole('article').evaluateAll(xs=>xs.map(x=>x.id)),
      ['HG-0052','HG-0053','HG-0054','HG-0055','HG-0056','HG-0057']);
    const yamanaka = tenth.locator('#HG-0053');
    await yamanaka.getByText('固定翻刻の本文',{exact:true}).click();
    check('volume ten original opens', await yamanaka.locator('.source-text').isVisible(), true);
    await Promise.all([p.waitForURL(url+pagesPath),eikLink.click()]);
    check('work navigation returns to Eikyouki',await p.locator('h1').innerText(),'永享記');
    check('work navigation returns to the full index',(await ids(p)).length,192);
    check('pageerror',c.pageerrors,[]);check('console errors',c.consoleErrors,[]);c.status='PASS';
   }catch(e){c.status='FAIL';c.error=e.stack;await p.screenshot({path:path.join(out,`${name}-${width}-${motion}-failure.png`),fullPage:false}).catch(()=>{});}
   finally{await context.close()}
  }}}finally{await browser.close()}
 }}finally{server.close();result.finished=new Date().toISOString();result.status=result.cases.length===16&&result.cases.every(c=>c.status==='PASS')?'PASS':'FAIL';fs.writeFileSync(path.join(out,'results.json'),JSON.stringify(result,null,2));}
 assert.equal(result.status,'PASS');console.log(`PASS: 16 real-engine conditions; ${result.cases.reduce((n,c)=>n+c.checks.length,0)} operation checks`);
}
main().catch(e=>{result.status='FAIL';result.fatal=e.stack;fs.writeFileSync(path.join(out,'results.json'),JSON.stringify(result,null,2));console.error(e);process.exitCode=1;server.close()});
