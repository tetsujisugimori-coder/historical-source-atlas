const {test}=require("node:test"), assert=require("node:assert/strict"), A=require("./test-sheet-validation.js");
const build={repository:A.REPOSITORY,head:"a".repeat(40),tree:"f".repeat(40),version:"4"};
const release={...build,zipSha256:"1".repeat(64)};
const receipt={schema:1,kind:"atlas-review-kit-receipt",build,zipSha256:release.zipSha256,zipBytes:8470};
const d=()=>({
  schema:3,release:{...release},metadata:{testedAt:"2026-12-10T03:36:00.000Z",tester:"確認A",device:"iPhone",os:"iOS",browser:"Safari",browserVersion:"未確認",orientation:"BOTH",conditions:"家庭内LAN・実機",observation:""},
  results:A.CASES.map(([id],i)=>({id,status:i===0?"PASS":"NOT_RUN",note:i===0?"起動を確認":""}))
});
const j=JSON.stringify;
test("exact test result round-trips with receipt; does not normalize distinct identities",()=>{
  assert.deepEqual(A.checkReceipt(j(receipt),build),receipt);
  assert.deepEqual(A.importSheet(j(d()),release),d());
});
for(const [field,bad] of [["head","b".repeat(40)],["tree","0".repeat(40)],["version","3"],["zipSha256","2".repeat(64)]]){
 test("reject different "+field,()=>{
  const x=d();x.release[field]=bad;assert.throws(()=>A.importSheet(j(x),release),new RegExp(field));
  const notes=A.notesOnly(j(x));
  assert.match(notes.from,/判定は未継承/);
  assert.deepEqual(notes.notes,["T01：起動を確認"]);
 });
}
test("reject incorrect repository",()=>{const x=d();x.release.repository="someone/else";assert.throws(()=>A.importSheet(j(x),release));});
test("receipt from another fixed version refused",()=>assert.throws(()=>A.checkReceipt(j({...receipt,build:{...build,tree:"0".repeat(40)}}),build),/別の固定版/));
test("reject duplicate decoded keys anywhere",()=>{
 for(const s of ['{"x":0,"x":1}','{"x":[{"a":4,"\\u0061":4}]}','{"x":1,"\\u0078":2}','{"a":{"__proto__":1,"__proto__":2}}'])assert.throws(()=>A.strictParse(s),/重複/);
 assert.deepEqual(A.strictParse('{"x":{"k":4},"k":"\\\"\\\""}'),{x:{k:4},k:'""'});
});
test("reject malformed, oversized, and nested JSON",()=>{
 for(const x of ['{"x":}',"["+ "0,".repeat(32768)+"1]","[".repeat(80)+"0"+"]".repeat(80)])assert.throws(()=>A.strictParse(x));
});
test("reject duplicate test ids, missing flags, unknown schema/status, invalid timestamp",()=>{
 for(const mutate of [x=>x.results[1].id=x.results[0].id,x=>delete x.metadata.tester,x=>x.schema=5,x=>x.results[0].status="PASSED",x=>x.metadata.testedAt="2026-02-30T03:15:00.000Z"]){
   const x=d();mutate(x);assert.throws(()=>A.checkSheet(j(x)));
 }
});
test("never accept a judgment without complete conditions and hash",()=>{
 const x=d();x.release.zipSha256="";assert.throws(()=>A.checkSheet(j(x)),/受領票/);
 x.results.forEach(r=>r.status="NOT_RUN");assert.deepEqual(A.checkSheet(j(x)),x);
 const y=d();y.metadata.browserVersion="";assert.throws(()=>A.checkSheet(j(y)),/全条件/);
});
test("legacy notes may be examined but no status import",()=>{
 const old={schema:2,device:"Win",results:["基本 01","基本 02","基本 03","追加 04","追加 05","追加 06"].map(id=>({id,status:"PASS",note:"参照"}))};
 assert.throws(()=>A.importSheet(j(old),release),/旧版/);
 assert.equal(A.notesOnly(j(old)).notes.length,6);
 assert.equal(A.notesOnly(j(old)).notes.join(" ").includes("PASS"),false);
});
