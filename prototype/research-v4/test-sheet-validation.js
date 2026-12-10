(function(global){
  "use strict";
  const CASES = [
    ["T01","起動","START-ATLAS.cmd または家庭内 LAN の専用 URL で起動し、公開済み記事243件を確認。"],
    ["T02","作品横断と複合検索","作品、主題、地名などを組み合わせ、一致結果と条件を確認。"],
    ["T03","代表年代と節内年代","HG-0040 を1537年の節内年代で検索し、代表年代未確定でも節内の一致箇所が表示されることを確認。"],
    ["T04","年代範囲と年代不明","開始・終了年を指定し、前後・期間・精度の異なる表示と年代不明欄を確認。"],
    ["T05","人物比較と主題","人物比較と、思想・教訓・宗教の主題を選び、手動分類と語候補を区別できるか確認。"],
    ["T06","記事比較と出典","2記事を比較し、固定出典リンクと直接開いた比較URLで同じ2件が表示されるか確認。"],
    ["T07","記事展開と戻る","記事を開いて本文展開後、戻るで条件・結果・閲覧位置が戻るか確認。"],
    ["T08","縦画面と横画面","実端末で回転し、各向きで操作。携帯幅エミュレーションは条件欄に明記。"],
    ["T09","文字拡大","ブラウザーの文字拡大で操作し、本文や比較欄の横はみ出しを確認。"],
    ["T10","JSON 保存と復元","JSONを保存し、同じ固定版で読み込み、入力・判定・観察の一致を確認。"],
    ["T11","ブラウザー再起動","このブラウザーへ保存した後に終了・再起動し、同一配布版の記録のみ戻るか確認。"]
  ];
  const STATUSES = ["NOT_RUN","PASS","FAIL","BLOCKED"];
  const FIELDS={testedAt:30,tester:150,device:200,os:150,browser:120,browserVersion:150,orientation:30,conditions:2500,observation:2500};
  const BUILD_FIELDS=["repository","head","tree","version"];
  const RELEASE_FIELDS=[...BUILD_FIELDS,"zipSha256"];
  const REPOSITORY="tetsujisugimori-coder/historical-source-atlas";
  const VERSION="4";
  const hex=(v,n)=>typeof v==="string"&&v.length===n&&v.match(/^[a-f0-9]+$/)!==null;
  const exact=(o,n)=>o&&typeof o==="object"&&!Array.isArray(o)&&Object.keys(o).length===n.length&&n.every(k=>Object.hasOwn(o,k));
  function abort(s){throw new Error(s);}
  // JSON.parse alone discards earlier duplicate keys. Validate the token order, decoding field names
  // (including Unicode escapes) before checking repetitions separately for every object.
  function strictParse(raw) {
    if(typeof raw!=="string"||new TextEncoder().encode(raw).length>65536)abort("JSONは64 KiB以下にしてください。");
    let value;
    try{value=JSON.parse(raw);}catch{abort("JSONの構文を確認してください。");}
    let p=0, n=raw.length;
    const ws=()=>{while(p<n&&/[ \r\n\t]/.test(raw[p]))p++;};
    function takeString(){
      const start=p++;
      for(;p<n;p++){
        if(raw[p]==="\\"){p++;continue;}
        if(raw[p]==='"'){p++;break;}
      }
      return JSON.parse(raw.slice(start,p));
    }
    function scan(depth) {
      if(depth>32)abort("JSONの階層が深すぎます。");
      ws();
      if(raw[p]==="{"){
        p++;ws(); const seen=new Set();
        while(raw[p]!=="}"){
          ws();const k=takeString();
          if(seen.has(k))abort("JSONのキーが重複しています。");
          seen.add(k);ws();p++;scan(depth+1);ws();
          if(raw[p]!==",")break;
          p++;
        }
        p++;
      }else if(raw[p]==="["){
        p++;ws();while(raw[p]!=="]"){scan(depth+1);ws();if(raw[p]!==",")break;p++;}
        p++;
      }else if(raw[p]==='"'){takeString();}
      else{while(p<n&&/[\w.+-]/.test(raw[p]))p++;}
    }
    scan(0);return value;
  }
  function checkBuild(d){
    if(!exact(d,BUILD_FIELDS)||d.repository!==REPOSITORY||!hex(d.head,40)||!hex(d.tree,40)||d.version!==VERSION)
      abort("固定版情報が未設定、またはこの試作版の情報ではありません。");
    return d;
  }
  function checkRelease(d){
    if(!exact(d,RELEASE_FIELDS)||d.repository!==REPOSITORY||!hex(d.head,40)||!hex(d.tree,40)||
        !/^\d+(?:\.\d+){0,2}$/.test(d.version)||typeof d.version!=="string"||!(d.zipSha256===""||hex(d.zipSha256,64)))abort("固定版またはZIP SHA-256の形式が不正です。");
    return d;
  }
  function checkReceipt(raw, build){
    checkBuild(build);
    const d=strictParse(raw);
    if(!exact(d,["schema","kind","build","zipSha256","zipBytes"])||d.schema!==1||d.kind!=="atlas-review-kit-receipt"||
        !Number.isSafeInteger(d.zipBytes)||d.zipBytes<1||!hex(d.zipSha256,64))abort("配布ZIPの外部受領票ではありません。");
    checkBuild(d.build);
    if(!BUILD_FIELDS.every(k=>d.build[k]===build[k]))abort("受領票は別の固定版です： "+d.build.head+" / "+d.build.tree);
    return d;
  }
  function checkSheet(raw){
    const d=strictParse(raw);
    if(!exact(d,["schema","release","metadata","results"])||d.schema!==3)abort("この試験票形式ではありません。旧版判定は取り込めません。");
    checkRelease(d.release);
    if(!exact(d.metadata,Object.keys(FIELDS))||Object.entries(FIELDS).some(([k,n])=>typeof d.metadata[k]!=="string"||d.metadata[k].length>n))
      abort("日時、担当者、端末や試験条件などの項目を確認してください。");
    const at=d.metadata.testedAt;
    if(at!==""&&(!/^\d{4}-\d{2}-\d{2}T\d\d:\d\d:\d\d\.\d{3}Z$/.test(at)||!Number.isFinite(Date.parse(at))||new Date(at).toISOString()!==at))abort("日時はミリ秒までのUTC ISO形式です。「現在時刻を入力」を使えます。");
    if(!["","PORTRAIT","LANDSCAPE","BOTH","OTHER"].includes(d.metadata.orientation))abort("画面方向が不正です。");
    if(!Array.isArray(d.results)||d.results.length!==CASES.length)abort("試験項目が不足しています。");
    const seen=new Set();
    for(const r of d.results){
      if(!exact(r,["id","status","note"])||!CASES.some(c=>c[0]===r.id)||seen.has(r.id)||!STATUSES.includes(r.status)||
          typeof r.note!=="string"||r.note.length>1000)abort("試験IDの欠損、重複、または判定・観察の形式違反です。");
      seen.add(r.id);
    }
    if(d.results.some(r=>r.status!=="NOT_RUN")&&(!d.release.zipSha256||Object.entries(d.metadata).some(([k,v])=>k!=="observation"&&!v.trim())))
      abort("結果の記録には外部受領票と、全体の観察事項以外の全条件が必要です。");
    return d;
  }
  function compareRelease(a,b){
    return RELEASE_FIELDS.filter(k=>a[k]!==b[k]);
  }
  function importSheet(raw, current){
    checkRelease(current);
    const d=checkSheet(raw), differences=compareRelease(d.release,current);
    if(differences.length)abort("別の配布版です（"+differences.join(", ")+"）。判定は取り込みません。入力: "+d.release.head+" / "+d.release.tree+" / v"+d.release.version+" / "+(d.release.zipSha256||"ハッシュ未照合"));
    return d;
  }
  function notesOnly(raw){
    const d=strictParse(raw);
    if(d?.schema===3){
      const s=checkSheet(raw);
      return {from:"旧版の参考（v"+s.release.version+" "+s.release.head+"、判定は未継承）", notes:s.results.filter(r=>r.note.trim()).map(r=>r.id+"："+r.note), context:s.metadata.observation};
    }
    // v2/v3 prototypes used the same legacy format; no version inference from field values.
    const legacy=["基本 01","基本 02","基本 03","追加 04","追加 05","追加 06"];
    if(![1,2].includes(d?.schema)||!Array.isArray(d.results)||d.results.length!==legacy.length||
        !(exact(d,["schema","device","results"])||exact(d,["schema","device","results","exportedAt"]))||typeof d.device!=="string"||d.device.length>150)
      abort("旧版の試験票としても解析できません。");
    const seen=new Set(), notes=[];
    for(const r of d.results){
      if(!exact(r,["id","status","note"])||!legacy.includes(r.id)||seen.has(r.id)||!["NOT_TESTED","PASS","FAIL","BLOCKED"].includes(r.status)||
        typeof r.note!=="string"||r.note.length>400)abort("旧版試験項目の形式が不正です。");
      seen.add(r.id);if(r.note.trim())notes.push(r.id+"："+r.note);
    }
    return {from:"旧版の参考（schema "+d.schema+"・固定版不明、判定は未継承）", notes, context:""};
  }
  const api={REPOSITORY,VERSION,CASES,STATUSES,FIELDS,BUILD_FIELDS,RELEASE_FIELDS,strictParse,checkBuild,checkReceipt,checkSheet,compareRelease,importSheet,notesOnly};
  if(typeof module!=="undefined"&&module.exports)module.exports=api;
  else global.AtlasTestSheet=api;
})(typeof globalThis!=="undefined"?globalThis:this);
