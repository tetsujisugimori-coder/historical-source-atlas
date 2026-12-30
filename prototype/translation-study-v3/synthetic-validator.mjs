function restore(raw, previous=null){
  const p=JSON.parse(raw);
  function must(value,code){if(!value)throw Error(code)}
  const index=(arr)=>{must(Array.isArray(arr),"MISSING");const m=new Map();for(const r of arr){must(typeof r.id==="string"&&!m.has(r.id),"DUP");m.set(r.id,r)}return m};
  must(p?.schema===1,"SCHEMA");
  const es=index(p.editions),fs=index(p.fragments),rs=index(p.revisions);
  for(const f of fs.values()){const e=es.get(f.edition);must(e&&Number.isInteger(f.start)&&Number.isInteger(f.end)&&f.start>=0&&f.end>f.start&&f.end<=Array.from(e.leaf).length&&Array.from(e.leaf).slice(f.start,f.end).join("")===f.quote,"ANCHOR")}
  const seen=new Set();
  for(const r of rs.values()){
    must(["transcription","critical","annotation","literal","readable","context"].includes(r.layer)&&["draft","approved"].includes(r.status)&&typeof r.body==="string","RECORD");
    must(Array.isArray(r.parents)&&r.parents.every(id=>seen.has(id)&&rs.get(id).layer===r.layer),"LINEAGE");
    must(Array.isArray(r.fragments)&&r.fragments.length>0&&r.fragments.every(id=>fs.has(id)),"FRAGMENTS");
    if(r.restoredFrom){const q=rs.get(r.restoredFrom);must(seen.has(r.restoredFrom)&&q.body===r.body&&q.layer===r.layer&&JSON.stringify(q.fragments)===JSON.stringify(r.fragments),"RESTORE")}
    seen.add(r.id);
  }
  must(Array.isArray(p.reviews),"REVIEW");
  const approvals=new Set();
  for(const a of p.reviews){must(rs.has(a.revision)&&typeof a.reviewer==="string"&&a.reviewer&&rs.get(a.revision).author!==a.reviewer&&a.status==="approved","REVIEW");approvals.add(a.revision)}
  for(const r of rs.values())must(r.status!=="approved"||approvals.has(r.id),"APPROVAL");
  if(p.displayCandidate)must(rs.get(p.displayCandidate)?.status==="approved"&&approvals.has(p.displayCandidate),"DISPLAY");
  if(previous){
    for(const key of ["editions","fragments","revisions"]){
      for(const old of previous[key])must(p[key].some(r=>r.id===old.id&&JSON.stringify(r)===JSON.stringify(old)),"OVERWRITE");
    }
  }
  return p;
}
export {restore};
