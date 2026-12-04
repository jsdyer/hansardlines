import {aggregate,compare,timeline} from './history-model.mjs';
const el=id=>document.getElementById(id);
const rows=JSON.parse(el('history-data').textContent);
const fmt=n=>n.toLocaleString('en-CA');
const tag=(name,text='')=>{const e=document.createElement(name);e.textContent=text;return e;};
const cut=el('cut'), size=el('window'), form=el('compare-history');
const original=cut.value, originalSize=size.value;
const first=new Date(rows[0][0]+'T00:00:00Z');
first.setUTCDate(first.getUTCDate()+1);
cut.min=first.toISOString().slice(0,10);
function transcript([,,,p,s,n,anchor]){
  return 'https://www.ourcommons.ca/DocumentViewer/en/'+p+'-'+s+'/house/sitting-'+n+'/hansard'+(anchor?'#Int-'+anchor:'');
}
function download(pair){
  const topic=el('topic').value;
  const lines=['period,cutoff,topic,sitting_date,mentions,words,per_10000,transcript'];
  pair.forEach((rows,i)=>rows.forEach(row=>lines.push([
    i?'from':'before',cut.value,topic,row[0],row[1],row[2],aggregate([row]).rate.toFixed(6),transcript(row)
  ].join(','))));
  const link=el('download');
  if(link.href)URL.revokeObjectURL(link.href);
  link.href=URL.createObjectURL(new Blob([lines.join('\r\n')+'\r\n'],{type:'text/csv'}));
  link.download='hansard-'+topic+'-'+cut.value+'.csv';
  link.hidden=false;
}
function draw(id,groups){
  const parent=el(id);
  parent.replaceChildren();
  const max=Math.max(...groups.map(([,days])=>aggregate(days).rate))||1;
  for(const [label,days] of groups){
    const {count,words,rate}=aggregate(days);
    const line=tag('div'),track=tag('span'),bar=tag('i');
    line.className='era';track.className='track';bar.style.width=100*rate/max+'%';
    track.append(bar);
    const detail=days[0][0]+' to '+days.at(-1)[0];
    line.append(tag('b',label+' · '+rate.toFixed(3)+' per 10,000'),track,
      tag('small',detail+' · '+days.length+' sittings · '+fmt(count)+' mentions in '+fmt(words)+' words'));
    if(id==='comparison' && count){
      const peak=days.reduce((best,row)=>row[1]>best[1]?row:best);
      const link=tag('a',peak[0]+' · '+fmt(peak[1])+' mentions');
      link.href=transcript(peak);
      const source=tag('div','Most mentions in one sitting · ');
      source.append(link);
      line.append(source);
    }
    parent.append(line);
  }
}
function update(){
  if(!form.reportValidity())return;
  const pair=compare(rows,cut.value,Number(size.value));
  if(!pair)return;
  const [a,b]=pair.map(aggregate),n=pair[0].length;
  const sign=b.rate>a.rate?'higher':b.rate<a.rate?'lower':'unchanged';
  const topic=el('topic').selectedOptions[0].textContent;
  el('historical-summary').textContent='For “'+topic+'” across '+n+' sittings on each side of '+cut.value+', the mention rate was '+sign+
    ' in the later period. It went from '+a.rate.toFixed(3)+' to '+b.rate.toFixed(3)+' mentions per 10,000 words.'+
    (a.rate && b.rate/a.rate>=1.05 ? ' That is '+(b.rate/a.rate).toFixed(1)+' times the earlier rate.' : '');
  el('comparison-note').textContent=(n<Number(size.value)?'Only '+n+' sittings are available on the shorter side. Both sides use '+n+'. ':'')+
    'Each bar divides the total mentions by all indexed words in those sittings and multiplies by 10,000.';
  draw('comparison',[['Before '+cut.value,pair[0]],['From '+cut.value,pair[1]]]);
  download(pair);
  history.replaceState(null,'',location.pathname+location.search+'#'+new URLSearchParams({date:cut.value,n:size.value}));
  el('permalink').href=location.href;
  el('permalink').hidden=false;
}
function restore(){
  const q=new URLSearchParams(location.hash.slice(1));
  cut.value=q.get('date')||original;
  if(!cut.validity.valid)cut.value=original;
  size.value=q.get('n');
  if(!size.value)size.value=originalSize;
  update();
}
form.hidden=false;
form.addEventListener('submit',event=>{event.preventDefault();update();});
el('topic').addEventListener('change',event=>{
  location.href='../'+event.target.value+'/'+location.hash;
});
window.addEventListener('hashchange',restore);
restore();
el('granularity').hidden=false;
el('timeline').before(el('granularity'));
for(const id of ['year','month']){
  el(id).onclick=()=>{
    const monthly=id==='month';
    el('year').setAttribute('aria-pressed',String(!monthly));
    el('month').setAttribute('aria-pressed',String(monthly));
    draw('timeline',timeline(rows,monthly));
    el('period-note').textContent=monthly?'Only months with indexed sittings appear. A missing month has no rate.':'Years include only indexed sittings. The first and latest years may be partial.';
  };
}
