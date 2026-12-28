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
  const device=document.querySelector("#device"), key="atlas-research-v3-249-test-sheet";
  const current=2;
  const statuses=new Set(["NOT_TESTED","PASS","FAIL","BLOCKED"]);
  const ids=new Set(rows.map(x=>x.id));
  const snapshot=()=>({schema:current,corpus:249,device:device.value,results:rows.map(({id,result,note})=>({id,status:result.value,note:note.value}))});
  function validated(raw){
    if(typeof raw!=="string"||raw.length>65536)throw Error("サイズまたは形式が不正です。");
    let d;
    try {d=JSON.parse(raw);} catch {throw Error("JSONとして読み込めません。");}
    if(d?.corpus!==249||(d?.schema!==current&&d?.schema!==1))throw Error("対応していない版です。");
    if(typeof d.device!=="string"||d.device.length>150||!Array.isArray(d.results)||d.results.length!==ids.size)throw Error("端末または項目に欠損があります。");
    const seen=new Set();
    for(const x of d.results){
      if(!x||!ids.has(x.id)||seen.has(x.id)||!statuses.has(x.status)||typeof x.note!=="string"||x.note.length>400)throw Error("欠損・重複ID、または不正な判定があります。");
      seen.add(x.id);
    }
    return d;
  }
  function apply(d){
    const map=new Map(d.results.map(x=>[x.id,x]));
    device.value=d.device;
    for(const r of rows){const x=map.get(r.id);r.result.value=x.status;r.note.value=x.note;}
  }
  try{
    const previous=localStorage.getItem(key);
    if(previous!==null){apply(validated(previous));state.textContent="このブラウザーの保存記録を読み戻しました。";}
    else if(localStorage.getItem("atlas-research-v3-test-sheet")!==null||localStorage.getItem("atlas-research-v2-test-sheet")!==null)state.textContent="旧243件の記録はそのままです。この版（249件）の判定には引き継ぎません。";
  }catch{state.textContent="保存済み記録は読めません。自動上書きはしません。";}
  document.querySelector("#save").onclick=()=>{
    try{
      const json=JSON.stringify(snapshot()), old=localStorage.getItem(key);
      validated(json);
      if(old!==null&&old!==json&&!window.confirm("このブラウザーに保存済みの第3次記録を置き換えますか。先に控えを取っておくことをおすすめします。")){state.textContent="保存済み記録を変更しませんでした。";return;}
      localStorage.setItem(key,json);
      if(localStorage.getItem(key)!==json)throw Error("読戻し不一致");
      state.textContent="保存し、内容を読み戻しました（長期保全ではありません）。";
    }catch{state.textContent="保存できません。控えを表示して取り出せます。";}
  };
  const exportText=()=>JSON.stringify({...snapshot(),exportedAt:new Date().toISOString()},null,2);
  document.querySelector("#download").onclick=()=>{
    const a=document.createElement("a"), u=URL.createObjectURL(new Blob([exportText()],{type:"application/json"}));
    a.href=u;a.download="atlas-device-sheet-v3-249.json";document.body.append(a);a.click();a.remove();
    setTimeout(()=>URL.revokeObjectURL(u),1500);
  };
  const file=document.querySelector("#file-import");
  file.onchange=async()=>{
    const selected=file.files?.[0]; if(!selected)return;
    try{
      if(selected.size>65536)throw Error("サイズが不正です。");
      const text=await selected.text(); validated(text);
      document.querySelector("#record").value=text;
      state.textContent="ファイルを確認しました。「控えから読み込む」で入力に反映できます。";
    }catch(e){state.textContent="ファイルを取り込みませんでした。 "+e.message;}
    finally{file.value="";}
  };
  document.querySelector("#export").onclick=()=>{
    const out=document.querySelector("#record");
    out.value=exportText();
    out.focus();out.select();
  };
  document.querySelector("#import").onclick=()=>{
    try{
      const d=validated(document.querySelector("#record").value);
      if(JSON.stringify(snapshot())!==JSON.stringify({schema:current,corpus:249,device:d.device,results:d.results})&&!window.confirm("画面上の入力をこの控えに置き換えますか。保存済み記録は変更しません。")){state.textContent="読込みを取り消しました。";return;}
      apply(d);
      state.textContent=(d.schema===1?"旧版の控えを確認して復元しました。原記録は不変です。":"控えを画面に復元しました。保存済み記録は不変です。");
    }catch(e){state.textContent="読込みを中止しました。 "+e.message;}
  };
})();
