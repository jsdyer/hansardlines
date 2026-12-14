import {excerpt} from './model.mjs';
const id = key=>document.getElementById(key);
const node = (name,text)=>Object.assign(document.createElement(name),{textContent:text});
const link = (text,href)=>Object.assign(node('a',text),{href});
const talk = (mp,bill,session)=>'#'+new URLSearchParams({mp,...(bill?{bill,session}:{})});
export function votes(mp,bill,session){
  const params = new URLSearchParams({mp});
  if(bill){params.set('q',bill);params.set('session',session);params.set('all','1');}
  return 'https://coolcode.ca/voterecord/#'+params;
}
export function identified(index,turn,url){
  if(!url.includes('/'+index.session+'/house/')) return null;
  const data = index.turns[turn.id];
  if(!data || index.members[data[0]]?.[0]!==turn.speaker)return null;
  return {mp:String(data[0]),bills:data.slice(1)};
}
let request;
async function attribution(){
  if(!request)request=fetch('./data/attributions.json').then(r=>{
    if(!r.ok)throw Error('MP index');
    return r.json();
  }).catch(e=>{request=undefined;throw e});
  return request;
}
export async function addVoteLinks(li,item){
  try{
    const index=await attribution();
    const match=identified(index,{id:item.url.split('#Int-')[1],speaker:item.speaker},item.url);
    if(!match)return;
    li.append(link('More by this MP',talk(match.mp)), ' · ',link('House votes',votes(match.mp)));
    for(const bill of match.bills)li.append(' · ',link(bill+' votes',votes(match.mp,bill,index.session)));
  }catch{/* Official transcript links remain available without the optional index. */}
}

export async function memberView(params,days,active){
  const mp=params.get('mp'),bill=params.get('bill'),session=params.get('session');
  const area=id('member-view'),results=id('member-talks');
  const title=id('member-title'),info=id('member-info'),choose=id('member-choose');
  area.hidden=false;
  area.scrollIntoView({block:'start'});title.textContent='Looking up this member…';info.replaceChildren();results.replaceChildren();choose.replaceChildren();
  id('member-more').hidden=true;
  const index=await attribution();
  if(!active())return;
  if(!/^\d+$/.test(mp)||!Object.hasOwn(index.members,mp)){
    title.textContent='This MP is outside the saved directory';
    info.append('Try the speaker filter below or find a different MP in ',link('Civic Lookup','https://coolcode.ca/civiclookup/'),'.'); return;
  }
  const [name,riding]=index.members[mp];
  title.textContent=name+' · '+riding;
  info.append(link('Official MP profile','https://www.ourcommons.ca/members/en/'+mp),' · ',link('All House votes',votes(mp)));
  const rows=[];
  for(const day of days)for(const turn of day.turns){
    const match=identified(index,turn,day.url);
    if(match?.mp===mp)rows.push({day,turn,bills:match.bills});
  }
  rows.reverse();
  const numbers=[...new Set(rows.flatMap(r=>r.bills))].sort((a,b)=>a.localeCompare(b,'en',{numeric:true}));
  const pick=(label,number)=>{
    const a=link(label,talk(mp,number,index.session));if((bill||'')===(number||''))a.setAttribute('aria-current','true');choose.append(a);
  };
  pick('All interventions ('+rows.length+')');
  for(const n of numbers)pick(n,n);
  if(bill&&(!/^[CS]-\d{1,4}$/.test(bill)||session!==index.session)){
    info.append(node('p','This bill link is outside the current session. Choose all interventions to see this member’s recent remarks.'));return;
  }
  const display=bill?rows.filter(r=>r.bills.includes(bill)):rows;
  if(bill)info.append(' · ',link('How this MP voted on '+bill,votes(mp,bill,index.session)));
  const scope=days[0].date+' to '+days.at(-1).date+' · Session '+index.session;
  info.append(node('p',(display.length?display.length+' linked intervention'+(display.length===1?'':'s'):'No linked interventions')+(bill?' with a House tag for '+bill:'')+' · '+scope));
  const more=id('member-more');let offset=0;
  function next(){
    for(const {day,turn,bills} of display.slice(offset,offset+6)){
      const li=node('li',''),first=bill||bills[0];
      const text=first&&turn.paragraphs.find(p=>p.includes(first));
      const sample=text?excerpt(text,first):turn.paragraphs[0].slice(0,320)+(turn.paragraphs[0].length>320?'…':'');
      li.append(link(day.date+' · Sitting '+day.number+' · Read the full intervention',day.url+'#Int-'+turn.id),node('blockquote',sample));
      for(const n of bills)li.append(link('Compare '+n+' votes',votes(mp,n,index.session)),' ');
      results.append(li);
    }
    offset+=6;more.hidden=offset>=display.length;
  }
  more.onclick=next;next();
}
