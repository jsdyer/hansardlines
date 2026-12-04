// Each row is [ISO date, mentions, words, parliament, session, sitting, example ID].
export function aggregate(rows) {
  const count=rows.reduce((n,r)=>n+r[1],0), words=rows.reduce((n,r)=>n+r[2],0);
  return {count,words,rate:words ? count*10000/words : null};
}

export function compare(rows,cut,windowSize) {
  const at=rows.findIndex(r=>r[0]>=cut);
  const n=Math.min(windowSize,at,rows.length-at);
  return n>0 ? [rows.slice(at-n,at),rows.slice(at,at+n)] : null;
}

export function timeline(rows,monthly) {
  const buckets=new Map();
  for(const row of rows){
    const key=row[0].slice(0,monthly?7:4);
    if(!buckets.has(key)) buckets.set(key,[]);
    buckets.get(key).push(row);
  }
  return [...buckets];
}
