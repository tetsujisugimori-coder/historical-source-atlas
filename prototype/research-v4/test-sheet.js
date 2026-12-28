(function(){
  "use strict";
  const A=globalThis.AtlasTestSheet, $=id=>document.getElementById(id), status=$("state");
  const make=(tag,text)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=text;return n;};
  let build=null, receipt=null, receiptEpoch=0;
  const fields=Object.fromEntries(Object.keys(A.FIELDS).map(k=>[k,$(k)]));
  const rows=A.CASES.map(([id,label,condition])=>{
    const box=make("fieldset");box.className="test-row";
    const statusBox=make("select"), note=make("textarea");
    A.STATUSES.forEach(s=>statusBox.add(make("option",s)));
    statusBox.setAttribute("aria-label",id+" 判定");
    note.setAttribute("aria-label",id+" 観察");
    note.rows=2;note.maxLength=1000;
    const l1=make("label","判定"), l2=make("label","観察");
    l1.append(statusBox);l2.append(note);
    box.append(make("legend",id+" · "+label),make("p",condition),l1,l2);
    $("sheet").append(box);return {id,statusBox,note};
  });
  function desc(k,v){
    const div=make("div");div.append(make("dt",k),make("dd",v));$("build-info").append(div);
  }
  try{
    build=A.checkBuild(A.strictParse($("atlas-build").textContent));
    Object.entries(build).forEach(([k,v])=>desc(k,v));
  }catch(e){
    desc("対象","未固定（開発用表示）");status.textContent=e.message+" 記録操作は無効です。";
    for(const k of ["receipt","save","restore","export","download","import"])$(k).disabled=true;
  }
  const fixed=()=>({...build,zipSha256:receipt?.zipSha256||""});
  const key=()=>["atlas-v4",fixed().head,fixed().tree,fixed().zipSha256||"draft"].join(":");
  const snapshot=()=>({schema:3,release:fixed(),metadata:Object.fromEntries(Object.entries(fields).map(([k,e])=>[k,e.value])),
    results:rows.map(r=>({id:r.id,status:r.statusBox.value,note:r.note.value}))});
  function apply(d){
    for(const [k,v] of Object.entries(d.metadata))fields[k].value=v;
    for(const r of rows){
      const x=d.results.find(v=>v.id===r.id);
      r.statusBox.value=x.status;r.note.value=x.note;
    }
  }
  function run(fn){
    try{fn();}catch(e){status.textContent="記録を変更しませんでした。 "+e.message;}
  }
  function applyReceipt(d){
    if(d.zipSha256!==receipt?.zipSha256&&rows.some(r=>r.statusBox.value!=="NOT_RUN")){
      if(!window.confirm("配布ZIPの情報が変わります。現在の判定をすべてNOT_RUNに戻し、観察だけ残しますか？"))return;
      rows.forEach(r=>{r.statusBox.value="NOT_RUN";});
    }
    receipt=d;
    $("receipt-state").textContent="外部受領票の固定版と一致。ZIP SHA-256: "+d.zipSha256+"（"+d.zipBytes+"バイト。ZIP本体はこのページで未照合）";
    status.textContent="保存済み記録は自動で上書きしません。必要なら「保存済みを読み戻す」を選んでください。";
  }
  $("receipt").addEventListener("change",async e=>{
    const f=e.currentTarget.files?.[0];if(!f)return;
    const epoch=++receiptEpoch;
    try{
      if(f.size>65536)throw Error("ファイルが大きすぎます。");
      const d=A.checkReceipt(await f.text(),build);
      if(epoch===receiptEpoch)applyReceipt(d);
    }catch(err){if(epoch===receiptEpoch)status.textContent="受領票を取り込みませんでした。 "+err.message;}
    finally{if(epoch===receiptEpoch)$("receipt").value="";}
  });
  $("now").onclick=()=>{fields.testedAt.value=new Date().toISOString();};
  if(build){
    $("restore").onclick=()=>run(()=>{
      if(!receipt)throw Error("再起動後は同じ配布ZIPの受領票を選んでから保存済みを読み戻してください。");
      const raw=localStorage.getItem(key());
      if(raw===null){status.textContent="このブラウザーに、この配布版の記録はありません。";return;}
      const d=A.importSheet(raw,fixed());
      if(!window.confirm("画面の入力をこの版の保存済み記録に置き換えますか？"))return;
      apply(d);status.textContent="この配布版の保存済み記録を読み戻しました。";
    });
    $("save").onclick=()=>run(()=>{
      if(!receipt)throw Error("外部受領票を選んでから保存してください。");
      const value=JSON.stringify(snapshot());
      A.importSheet(value,fixed());
      const old=localStorage.getItem(key());
      if(old!==null&&value!==old&&!window.confirm("この配布版の保存済み記録を置き換えますか？"))return;
      localStorage.setItem(key(),value);
      if(localStorage.getItem(key())!==value)throw Error("端末内の読戻しが一致しません。手元の控えを保全してください。");
      status.textContent="同じ配布版のキーで保存し読戻しました（長期保全ではありません）。";
    });
    const exported=()=>JSON.stringify(A.checkSheet(JSON.stringify(snapshot())),null,2);
    $("export").onclick=()=>run(()=>{$("record").value=exported();$("record").focus();$("record").select();});
    $("download").onclick=()=>run(()=>{
      const url=URL.createObjectURL(new Blob([exported()+"\n"],{type:"application/json"}));
      const a=make("a");a.href=url;a.download="atlas-device-sheet-"+fixed().head.slice(0,8)+".json";document.body.append(a);a.click();a.remove();
      setTimeout(()=>URL.revokeObjectURL(url),2000);
    });
    $("import").onclick=()=>run(()=>{
      const d=A.importSheet($("record").value,fixed());
      if(!window.confirm("画面の入力を同じ配布版の控えに置き換えますか？ 保存記録は変えません。"))return;
      apply(d);status.textContent="同じ配布版の控えを反映しました。保存記録は変更していません。";
    });
  }
  $("file-import").addEventListener("change",async e=>{
    const f=e.currentTarget.files?.[0];if(!f)return;
    try{
      if(f.size>65536)throw Error("ファイルが大きすぎます。");
      const raw=await f.text();
      A.strictParse(raw);
      $("record").value=raw;
      status.textContent="JSONを控え欄に表示しました。まだ反映・保存していません。";
    }catch(err){status.textContent="取り込みませんでした。 "+err.message;}
    finally{$("file-import").value="";}
  });
  $("notes-only").onclick=()=>run(()=>{
    const d=A.notesOnly($("record").value);
    $("old-notes").value=[d.from,d.context,...d.notes].filter(Boolean).join("\n").slice(0,14500);
    status.textContent="観察だけを参照欄に表示しました。判定・フォーム・保存記録は変更していません。";
  });
})();
