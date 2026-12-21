(() => {
  "use strict";
  const data=JSON.parse(document.getElementById("atlas-data").textContent);
  const form=document.getElementById("filters"), out=document.getElementById("results");
  const el=(tag,value,cls)=>{const n=document.createElement(tag);if(value!=null)n.textContent=value;if(cls)n.className=cls;return n;};
  const option=(name,v,label=v)=>{const n=el("option",label);n.value=v;form.elements[name].append(n);};
  [...new Set(data.rows.map(r=>r.volume).filter(Boolean))].sort((a,b)=>+a-+b).forEach(v=>option("volume",v,"巻 "+v));
  [...new Set(data.rows.flatMap(r=>[...r.themes,...(r.sourceThemes??[])].map(t=>t.tag)))].sort().forEach(t=>option("theme",t));
  const keys=["q","work","volume","person","place","castle","source","from","to","certainty","theme","view","dateScope","themeScope","datePrecision","coverage"];
  const norm=(x)=>String(x??"").normalize("NFKC").toLocaleLowerCase("ja");
  const words=(x)=>norm(x).trim().split(/\s+/).filter(Boolean);
  const has=(text,match)=>words(match).every(s=>norm(text).includes(s));
  const map=new Map(data.people.mentions.map(m=>[m.article_id,m]));
  const byId = new Map(data.rows.map(r=>[r.id,r]));
  const compare = document.getElementById("compare");
  let chosen = [];
  const castleWords=/城郭|城主|築城|櫓|土塁|城跡|[一-龯]{1,15}城/;
  const sequence = new Map([["EK-0056", "原文の年代欄は「其後」。直前の採録記事は EK-0055 だが、指示先の比定は未確認。歴史上の発生順の認定には用いない。"]]);
  const sourceStatus=(r)=>r.source.includes("oldid=")||r.source.includes("/PermanentLink/")?"固定版への参照":"節URL（固定版未指定）";
  const urlFor=(r)=>r.slug ? `../${r.slug}/#${r.id}` : `../?ref=${r.id}#${r.id}`;
  const primary=(r)=>Number.isInteger(r.year)?[[r.year,r.year]]:[];
  const embedded=(r,role)=>r.dates.filter(p=>p.indexed!==false&&(!role||p.role===role)).map(p=>[p.from??-Infinity,p.to??Infinity]);
  const intervals=(r,scope="")=>scope==="article"?primary(r):scope==="embedded"?embedded(r):scope==="tradition"?embedded(r,"tradition"):[...primary(r),...embedded(r)];
  const records=(r,scope)=>[
    ...(scope==="embedded"||scope==="tradition"||!primary(r).length?[]:[{label:r.date,shape:r.precision,from:r.year,to:r.year,representative:true}]),
    ...(scope==="article"?[]:r.dates.filter(d=>scope!=="tradition"||d.role==="tradition"))
  ];
  const matches=(r,f,min,max)=>records(r,f.dateScope).filter(d=>{
    if(f.datePrecision && f.datePrecision!==d.shape)return false;
    if(min==null&&max==null)return true;
    if(d.indexed===false || (!Number.isInteger(d.from)&&!Number.isInteger(d.to)))return false;
    return (min==null||(d.to??Infinity)>=min)&&(max==null||(d.from??-Infinity)<=max);
  });
  const wordsThemes=r=>{
    const t=r.label+" "+r.summary, tags=[];
    if(castleWords.test(t))tags.push("城郭");
    if(/使者|和睦|盟約|講和|外交/.test(t))tags.push("外交（語による候補）");
    if(/合戦|戦い|戦闘|落城|挙兵|出陣|討伐/.test(t))tags.push("合戦・事件");
    if(/教訓|処世訓|家訓|倹約/.test(t))tags.push("教訓");
    if(/信仰|神事|神社|神仏|仏教|祈願|放生会/.test(t))tags.push("宗教・信仰");
    if(/仁義|徳政|年貢|統治|領民/.test(t))tags.push("政治・統治");
    return tags;
  };
  const themeMatches=(r,tag,scope,inThemeView)=>{
    if(scope==="auto")return false;
    const manual=r.themes.map(t=>t.tag), terms=wordsThemes(r);
    const tags=scope==="manual"?manual:scope==="words"?terms:scope==="sourceConfirmed"?(r.sourceThemes??[]).map(t=>t.tag):[...manual,...terms,...(r.sourceThemes??[]).map(t=>t.tag)];
    return tag ? tags.includes(tag) : (inThemeView||scope ? tags.length>0 : true);
  };
  const dateRole={event:"個別出来事",tradition:"伝承",retrospective:"回顧"};
  const dateEvidence=r=>r.dates.map(d=>d.label+(d.raw&&d.raw!==d.label?"（原表記："+d.raw+"）":"")+"【"+dateRole[d.role]+"】 "+d.scope+" ／ "+d.basis+" ／ "+d.certainty+" ／ "+d.conversion).join("；");
  const scopeLabel=r=>r.coverage==="PARTIAL"?"部分確認（本文全体・異本は未確認）":r.coverage==="VERIFIED"?"確認済み":"未確認／既存記事の年代欄を継承";
  const stance=r=>r.work==="HOJO-GODAIKI"?"後世の軍記。記述者の評価と登場人物の言葉は別。":"固定翻刻の採録。伝本・発言の事実認定は別。";
  const anchor=(href,label)=>{const a=el("a",label);a.href=href;return a;};
  function saveScroll() {
    history.replaceState({...history.state, atlasY:window.scrollY},"");
  }
  function restoreScroll() {
    const y=history.state?.atlasY;
    if(Number.isFinite(y) && y>=0) requestAnimationFrame(()=>window.scrollTo(0,y));
  }
  function syncComparison() {
    const u=new URL(location.href);
    u.searchParams.delete("compare");
    for(const id of chosen)u.searchParams.append("compare",id);
    history.replaceState(history.state,"",u);
  }
  function choose(id) {
    if(chosen.includes(id))chosen=chosen.filter(x=>x!==id);
    else if(chosen.length<2)chosen=[...chosen,id];
    else return;
    syncComparison();
    const focused=document.activeElement?.dataset;
    const picker=focused?.pick, remove=focused?.remove;
    render();
    const candidates=Array.from(document.querySelectorAll("[data-pick],[data-remove]"));
    (candidates.find(n=>picker ? n.dataset.pick===picker : n.dataset.remove===remove)
      || (remove ? compare.querySelector("h2") : null))?.focus({preventScroll:true});
  }
  function renderComparison(){
    compare.replaceChildren();
    const heading=el("h2","記事を並べる（最大2件）");
    heading.tabIndex=-1;
    compare.append(heading,el("p","選択するとURLに保存します。記事を並べても事件・人物の同一性は未確認です。"));
    const grid=el("div",null,"comparison-grid");
    for(const id of chosen) {
      const r=byId.get(id), box=el("div",null,"compare-card");
      const remove=el("button","比較から外す");remove.type="button";remove.dataset.remove=id;
      remove.setAttribute("aria-label",id+"を比較から外す");
      remove.addEventListener("click",()=>choose(id));
      box.append(el("p",r.id+" · "+r.workName,"meta"),el("h3",r.label),
        el("p","編集要約： "+r.summary),el("p","年代欄： "+r.date,"meta"),
        el("p","代表年代： "+(Number.isInteger(r.year)?r.year:"未付与")+" ／ 照合範囲： "+scopeLabel(r),"meta"),
        el("p",(map.has(r.id)?"照合範囲内の人物表記： ":"既存台帳の人物欄（原表記未照合）： ")+(map.get(r.id)?.surface_form||r.name||"未登録")+" ／ 既存台帳の地名欄（原表記未照合）： "+(r.place||"未登録"),"meta"),
        el("p","年代の根拠： "+(dateEvidence(r)||r.interpretation||"未登録"),"meta"),
        el("p","成立事情・記述者の立場： "+stance(r),"meta"),
        el("p","異説・並行記事： "+(map.has(r.id)?"人物比較の候補。原表記の違いを維持。":"未登録。比較で同一性は認定しない。"),"meta"),
        anchor(urlFor(r),"記事へ")," ・ ",anchor(r.fixedSource,"固定翻刻の該当節へ"),remove);
      grid.append(box);
    }
    compare.append(grid);
  }
  const dateKinds = {sequence:"記事の前後関係",day:"日付",month:"月の範囲",year:"年の範囲",season:"史料上の季節", "part-of-month":"月内の時期", "around-year":"前後の見当",range:"複数年の範囲",before:"上限のみ",after:"下限のみ",candidate:"年代候補"};
  function dateLine(panel, kind, text, basis) {
    const row=el("p",null,"dateLine date-"+kind);
    row.append(el("strong", dateKinds[kind] || "年代未確定","dateLabel"),el("span",text));
    if (basis) row.append(el("small",basis,"dateBasis"));
    panel.append(row);
  }
  function card(r, view, matched) {
    const item=el("article",null,view==="timeline"?(intervals(r).length?"timeline":"undated"):"");
    item.dataset.id=r.id;
    item.append(el("p",r.id+" · "+r.workName+(r.volume?" 巻 "+r.volume:""),"meta"));
    item.append(el("h2",r.label),el("p",r.summary));
    item.append(el("p","年代構造化： "+scopeLabel(r),"meta"));
    if(matched){
      const match=el("section",null,"date-matches");match.append(el("h3","条件に一致した年代表現"));
      for(const d of matched)dateLine(match,d.shape,(d.representative?"代表年代":"節内・"+dateRole[d.role])+"： "+(d.raw??d.label),d.representative?"既存年代欄・対応年 "+d.from:d.scope+" ／ "+d.conversion);
      item.append(match);
    }
    if(r.name || r.place) item.append(el("p",[r.name&&"人物表記："+r.name,r.place&&"地名表記："+r.place].filter(Boolean).join(" ／ "),"meta"));
    if(view==="timeline") {
      if(matched)item.append(el("p","以下は記事の登録年代一覧（一致しない表現も含む）","meta"));
      if(sequence.has(r.id))dateLine(item,"sequence",sequence.get(r.id),"編集上の相対的な順序の例。年範囲検索へ入れません。");
      if(Number.isInteger(r.year)) dateLine(item,r.precision,r.date,"対応年 "+r.year+"（和暦の年に対応する年。日付換算の状態: "+({provisional:"暫定",unresolved:"未確定",verified:"照合済み"}[r.status]||r.status)+"）");
      if(!primary(r).length)dateLine(item,"unknown","代表年代未付与",scopeLabel(r));
      for(const d of r.dates)dateLine(item,d.shape,d.label+(d.raw&&d.raw!==d.label?"（原表記："+d.raw+"）":"")+" 【"+dateRole[d.role]+"】 "+d.scope,d.certainty+" ／ "+(d.from??"未定")+"〜"+(d.to??"未定")+" ／ "+d.conversion);
      if(r.id==="HG-0040")item.append(anchor("https://ja.wikisource.org/wiki/北条五代記/巻第七#七-四","現行翻刻の参照先（判定は固定214091に拠る）"));
    }
    if(view==="person") {
      const m=map.get(r.id);
      item.append(el("p","史料上の表記："+m.surface_form+" ／ 対応は暫定・歴史上の同一性未確認","dateLine"));
      item.append(el("p",r.work==="HOJO-GODAIKI"?"後世の軍記。節見出し・節読取りの候補。":"当該固定翻刻の言及。後続章の伝本上の所属は未確定。","meta"));
      item.append(el("p","照合範囲："+(m.evidence_scope==="NDL_IMAGE_SURFACE_ONLY"?"底本画像で確認した表記のみ。記事全体や人物同定は未確認。":"固定翻刻の当該章と記事本文。異本・底本・人物の同一性は別確認。"),"meta"));
      item.append(anchor(m.evidence_url,"人物表記の照合先"));
    }
    if(view==="themes"){ const t=wordsThemes(r); if(t.length)item.append(el("p","見出し・要約の語による候補： "+t.join("、")+"（原文・自動分類とは別）","meta")); }
    for(const t of r.sourceThemes??[]){ const p=el("p","原文により確認した分類： "+t.tag+" ｜ "+t.voice+" ｜ "+t.basis+" ","meta");p.append(anchor(t.source,"固定翻刻の該当節"));item.append(p); }
    for(const t of r.themes) item.append(el("p","編集分類： "+t.tag+" ｜ 記述の立場： "+t.voice+" ｜ 根拠・制約： "+t.basis,"meta"));
    if(map.has(r.id)) {
      const others=data.people.mentions.filter(m=>m.article_id!==r.id && byId.get(m.article_id)?.work!==r.work).slice(0,2);
      if(others.length) {
        const links=el("p","別作品の表記比較候補（同定未確認）： ","meta");
        for(const m of others)links.append(anchor(urlFor(byId.get(m.article_id)),m.article_id+" "+m.surface_form)," ");
        item.append(links);
      }
    }
    const pick=el("button",chosen.includes(r.id)?"比較から外す":"比較に追加");
    pick.type="button";pick.dataset.pick=r.id;
    pick.setAttribute("aria-pressed",String(chosen.includes(r.id)));
    pick.setAttribute("aria-label",r.id+" "+pick.textContent);
    if(chosen.length===2&&!chosen.includes(r.id))pick.disabled=true;
    pick.addEventListener("click",()=>choose(r.id));item.append(pick);
    const nav=el("p");nav.append(anchor(urlFor(r),"記事へ")," ・ ",anchor(r.fixedSource,"固定翻刻の節へ"));
    if (r.source!==r.fixedSource) nav.append(" ・ ",anchor(r.source,"従来の出典リンク"));
    item.append(nav);
    return item;
  }
  function render(){
    const f=Object.fromEntries(keys.map(k=>[k,form.elements[k].value.trim()]));
    const parse=(x)=>x===""?null:/^\d{1,4}$/.test(x)&&+x>=1?+x:NaN;
    const min=parse(f.from),max=parse(f.to);
    out.replaceChildren();
    renderComparison();
    const count=document.getElementById("count");
    if(Number.isNaN(min)||Number.isNaN(max)||(min!=null&&max!=null&&min>max)){count.textContent="年の範囲を確認してください。";return;}
    const effective=data.rows.filter(r=>{
      if(f.work && r.work!==f.work || f.volume && r.volume!==f.volume) return false;
      if(!has([r.id,r.label,r.summary,r.name,r.place,r.date].join(" "),f.q)||!has(r.name,f.person)||!has(r.place,f.place)|| (f.castle&&!(castleWords.test(r.label+" "+r.summary+" "+r.place)&&has(r.label+" "+r.summary+" "+r.place,f.castle)))||!(has(decodeURI(r.source),f.source)||has(decodeURI(r.fixedSource),f.source))||!themeMatches(r,f.theme,f.themeScope,f.view==="themes"))return false;
      if(f.coverage && (["PARTIAL","VERIFIED"].includes(r.coverage)?r.coverage:"UNCHECKED")!==f.coverage)return false;
      if(f.certainty==="sequence"&&!sequence.has(r.id)&&!r.dates.some(d=>d.shape==="sequence"))return false;
      if(f.certainty==="known"&&!Number.isInteger(r.year)||f.certainty==="relative"&&!r.dates.length|| f.certainty==="unknown"&&primary(r).length) return false;
      if((min!=null||max!=null||f.datePrecision)&&!matches(r,f,min,max).length)return false;
      return f.view!=="person"||map.has(r.id);
    });
    if(f.view==="timeline") { const earliest=r=>Math.min(10000,...intervals(r,f.dateScope).map(x=>x[0]).filter(Number.isFinite)); effective.sort((a,b)=>earliest(a)-earliest(b)||a.order-b.order); }
    const filterActive=min!=null||max!=null||!!f.datePrecision;
    const page=effective.map(r=>card(r,f.view,filterActive?matches(r,f,min,max):null));
    count.textContent=`${effective.length}件 / 基準版 ${data.rows.length}件`;
    if(f.view==="person")out.append(el("p","両史料の原表記は統合しません。「氏茂」と「長氏」は一致を確認していない別表記です。"));
    if(!page.length)out.append(el("p","条件に合う記事がありません。"));
    else out.append(...page);
  }
  function read(){
    const u=new URL(location.href);
    chosen=[...new Set(u.searchParams.getAll("compare").filter(id=>byId.has(id)))].slice(0,2);
    for(const k of keys){const def=k==="view"?"search":"";const v=u.searchParams.get(k)??def;const e=form.elements[k];e.value=v;if(e instanceof HTMLSelectElement&&e.selectedIndex<0)e.value=def;}
    render();
  }
  form.addEventListener("submit",event=>{event.preventDefault();const next=new URL(location.href);
    for(const k of keys){const v=form.elements[k].value.trim();if(v&&!(k==="view"&&v==="search"))next.searchParams.set(k,v);else next.searchParams.delete(k);}
    if(next.href!==location.href){saveScroll();history.pushState(null,"",next);}render();
  });
  if("scrollRestoration" in history)history.scrollRestoration="manual";
  document.addEventListener("click",e=>{if(e.target.closest("a"))saveScroll();});
  window.addEventListener("pagehide",saveScroll);
  window.addEventListener("pageshow",restoreScroll);
  window.addEventListener("popstate",()=>{read();if(!Number.isFinite(history.state?.atlasY))window.scrollTo(0,0);else restoreScroll();});
  read();
})();
