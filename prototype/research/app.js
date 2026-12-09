(() => {
  "use strict";
  const data=JSON.parse(document.getElementById("atlas-data").textContent);
  const form=document.getElementById("filters"), out=document.getElementById("results");
  const el=(tag,value,cls)=>{const n=document.createElement(tag);if(value!=null)n.textContent=value;if(cls)n.className=cls;return n;};
  const option=(name,v,label=v)=>{const n=el("option",label);n.value=v;form.elements[name].append(n);};
  [...new Set(data.rows.map(r=>r.volume).filter(Boolean))].sort((a,b)=>+a-+b).forEach(v=>option("volume",v,"巻 "+v));
  [...new Set(data.rows.flatMap(r=>r.themes.map(t=>t.tag)))].sort().forEach(t=>option("theme",t));
  const keys=["q","work","volume","person","place","source","from","to","certainty","theme","view"];
  const norm=(x)=>String(x??"").normalize("NFKC").toLocaleLowerCase("ja");
  const words=(x)=>norm(x).trim().split(/\s+/).filter(Boolean);
  const has=(text,match)=>words(match).every(s=>norm(text).includes(s));
  const map=new Map(data.people.mentions.map(m=>[m.article_id,m]));
  const sourceStatus=(r)=>r.source.includes("oldid=")||r.source.includes("/PermanentLink/")?"固定版への参照":"節URL（固定版未指定）";
  const urlFor=(r)=>r.slug ? `../${r.slug}/#${r.id}` : `../?ref=${r.id}#${r.id}`;
  const intervals=(r)=>[...(Number.isInteger(r.year)?[[r.year,r.year]]:[]),...r.dates.map(p=>[p.from??-Infinity,p.to??Infinity])];
  const themeMatches=(r,tag)=>{
    if(!tag)return true;
    const texts=r.label+" "+r.summary;
    if(tag==="城郭")return /城郭|城の事|城主|築城|櫓|土塁|城跡|小田原城|山中城/.test(texts);
    if(tag==="合戦・事件")return /合戦|戦い|戦闘|落城|挙兵|出陣|討伐/.test(texts);
    return r.themes.some(t=>t.tag===tag);
  };
  const anchor=(href,label)=>{const a=el("a",label);a.href=href;return a;};
  function card(r, view) {
    const item=el("article",null,view==="timeline"?(intervals(r).length?"timeline":"undated"):"");
    item.dataset.id=r.id;
    item.append(el("p",r.id+" · "+r.workName+(r.volume?" 巻 "+r.volume:""),"meta"));
    item.append(el("h2",r.label),el("p",r.summary));
    if(r.name || r.place) item.append(el("p",[r.name&&"人物表記："+r.name,r.place&&"地名表記："+r.place].filter(Boolean).join(" ／ "),"meta"));
    if(view==="timeline") {
      if(Number.isInteger(r.year))item.append(el("p",r.date+"（対応年 "+r.year+"、精度: "+({day:"日",month:"月",year:"年"}[r.precision]||r.precision)+"、換算: "+({provisional:"暫定",unresolved:"未確定",verified:"照合済み"}[r.status]||r.status)+"）","dateLine"));
      if(!intervals(r).length)item.append(el("p","年代未確定："+r.date,"dateLine"));
      for(const d of r.dates)item.append(el("p",d.label+" ／ "+d.scope+" · "+(d.basis==="editorial-summary-era-years"?"編集要約と年号対応による検索範囲":"公開翻刻の表記。月日への換算なし"),"dateLine"));
    }
    if(view==="person") {
      const m=map.get(r.id);
      item.append(el("p","史料上の表記："+m.surface_form+" ／ 対応は暫定・歴史上の同一性未確認","dateLine"));
      item.append(el("p",r.work==="HOJO-GODAIKI"?"後世の軍記。節見出し・節読取りの候補。":"当該固定翻刻の言及。後続章の伝本上の所属は未確定。","meta"));
      item.append(anchor(m.evidence_url,"人物表記の照合先"));
    }
    for(const t of r.themes) item.append(el("p",t.tag+" ｜ "+t.voice+" ｜ "+t.basis,"meta"));
    const nav=el("p");nav.append(anchor(urlFor(r),"記事へ")," ・ ",anchor(r.source,sourceStatus(r)));
    item.append(nav);
    return item;
  }
  function render(){
    const f=Object.fromEntries(keys.map(k=>[k,form.elements[k].value.trim()]));
    const parse=(x)=>x===""?null:/^\d{1,4}$/.test(x)&&+x>=1?+x:NaN;
    const min=parse(f.from),max=parse(f.to);
    out.replaceChildren();
    const count=document.getElementById("count");
    if(Number.isNaN(min)||Number.isNaN(max)||(min!=null&&max!=null&&min>max)){count.textContent="年の範囲を確認してください。";return;}
    const effective=data.rows.filter(r=>{
      if(f.work && r.work!==f.work || f.volume && r.volume!==f.volume) return false;
      if(!has([r.id,r.label,r.summary,r.name,r.place,r.date].join(" "),f.q)||!has(r.name,f.person)||!has(r.place,f.place)||!has(decodeURI(r.source),f.source)||!themeMatches(r,f.theme))return false;
      if(f.certainty==="known"&&!Number.isInteger(r.year)||f.certainty==="relative"&&!r.dates.length|| f.certainty==="unknown"&&intervals(r).length) return false;
      if((min!=null||max!=null)&&!intervals(r).some(([a,b])=>(min==null||b>=min)&&(max==null||a<=max)))return false;
      return (f.view!=="person"||map.has(r.id))&&(f.view!=="themes"||r.themes.length);
    });
    if(f.view==="timeline") effective.sort((a,b)=>(intervals(a)[0]?.[0]??10000)-(intervals(b)[0]?.[0]??10000)||a.order-b.order);
    const page=effective.map(r=>card(r,f.view));
    count.textContent=`${effective.length}件 / 基準版 ${data.rows.length}件`;
    if(f.view==="person")out.append(el("p","両史料の原表記は統合しません。「氏茂」と「長氏」は一致を確認していない別表記です。"));
    if(!page.length)out.append(el("p","条件に合う記事がありません。"));
    else out.append(...page);
  }
  function read(){
    const u=new URL(location.href);
    for(const k of keys){const def=k==="view"?"search":"";const v=u.searchParams.get(k)??def;const e=form.elements[k];e.value=v;if(e instanceof HTMLSelectElement&&e.selectedIndex<0)e.value=def;}
    render();
  }
  form.addEventListener("submit",event=>{event.preventDefault();const next=new URL(location.href);
    for(const k of keys){const v=form.elements[k].value.trim();if(v&&!(k==="view"&&v==="search"))next.searchParams.set(k,v);else next.searchParams.delete(k);}
    if(next.href!==location.href)history.pushState(null,"",next);render();
  });
  window.addEventListener("popstate",read);
  read();
})();
