(() => {
  "use strict";
  const checks = [
    ["基本 01","初期表示と複数条件","249件表示後、城郭名「古河城」で検索。該当記事が表示され、アドレスにも条件が残る。"],
    ["基本 02","記事と検索への復帰","記事を開きSafariの戻るを操作。条件・結果・元の閲覧位置に戻る。"],
    ["基本 03","比較と直接リンク","比較に2件を選び、見出し・編集要約・固定翻刻リンクが左右または上下に出る。URLを開き直すと選択を再現する。"],
    ["追加 04","年代と未確定","年表で天文六年夏は暦日に換算されず、年代未確定を独立して閲覧できる。"],
    ["追加 05","表示幅と拡大","縦横両向きで文章・比較欄の横はみ出しを確認。Safariで文字を拡大して操作。"],
    ["追加 06","固定翻刻と記録","固定翻刻のリンクを開き、戻れば条件を再現する。本票の控えを表示して記録を取り出す。"],
  ];
  const node=(tag, text)=>{const e=document.createElement(tag);if(text)e.textContent=text;return e;};
  const form=document.querySelector("#sheet"), state=document.querySelector("#state");
  const rows=checks.map(([id,title,expect])=>{
    const box=node("fieldset"), result=node("select"), note=node("textarea");
    box.className="test-row";
    for(const v of ["NOT_TESTED","PASS","FAIL","BLOCKED"]){const opt=node("option",v);result.append(opt);}
    result.setAttribute("aria-label",id+" 判定");
    note.setAttribute("aria-label",id+" 観察");note.maxLength=400;note.rows=2;
    box.append(node("legend",id+" · "+title),node("p",expect),result,note);
    form.append(box);return {id,result,note};
  });
  const device=document.querySelector("#device"), key="atlas-research-v2-249-test-sheet";
  const snapshot=()=>({schema:1,corpus:249,device:device.value,results:rows.map(({id,result,note})=>({id,status:result.value,note:note.value}))});
  try {
    const saved=JSON.parse(localStorage.getItem(key)??"null");
    if(saved?.schema===1&&saved.corpus===249&&Array.isArray(saved.results)){
      if(typeof saved.device==="string")device.value=saved.device.slice(0,150);
      for(const row of rows){
        const item=saved.results.find(entry=>entry?.id===row.id);if(!item)continue;
        if([...row.result.options].some(o=>o.value===item.status))row.result.value=item.status;
        if(typeof item.note==="string")row.note.value=item.note.slice(0,400);
      }
      state.textContent="このブラウザーの前回記録を読み戻しました。";
    }
  } catch {state.textContent="前回記録は取得できません。「控えを表示」で取り出せます。";}
  document.querySelector("#save").onclick=()=>{
    try{const json=JSON.stringify(snapshot());localStorage.setItem(key,json);
      if(localStorage.getItem(key)!==json)throw Error();
      state.textContent="このブラウザーへ保存し、同じ内容を読み戻しました。長期保全ではありません。";
    }catch{state.textContent="このブラウザーへの保存に失敗しました。「控えを表示」で取り出してください。";}
  };
  document.querySelector("#export").onclick=()=>{
    const out=document.querySelector("#record");
    out.value=JSON.stringify({...snapshot(),exportedAt:new Date().toISOString()},null,2);
    out.focus();out.select();
  };
})();
