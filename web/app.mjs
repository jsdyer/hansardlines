import {memberView,addVoteLinks} from './member.mjs';
import {prepare, search, words, rate, sharedInterventions, highlightParts, plotValues, leadingSpeakers} from "./model.mjs";
const el = id => document.getElementById(id);
const create = (tag, text) => Object.assign(document.createElement(tag), {textContent:text});
const number = n => n.toLocaleString("en-CA");
const units = (n,unit) => number(n)+" "+unit+(n===1?"":"s");
let corpus, result, shown, activePhrase, shared;
const BOTH=2;

function options(id, entries, requested) {
  const select = el(id);
  while (select.options.length > 1) select.remove(1);
  for (const [value,label] of entries) select.add(new Option(label,value));
  if ([...select.options].some(o => o.value === requested)) select.value = requested;
}

function speakers(requested) {
  const names = new Set(corpus.flatMap(d => d.turns.filter(t => !el("party").value || t.party === el("party").value).map(t => t.speaker)));
  options("speaker", [...names].sort((a,b)=>a.localeCompare(b,"en-CA")).map(s=>[s,s]), requested);
}

let loading;
async function load(initial) {
  if (!loading) loading = (async () => {
    const response = await fetch("./data/corpus.json");
    if (!response.ok) throw Error("data");
    const raw = await response.json();
    if (raw.length !== preview.days.length || raw.some((d,i)=>d.url!==preview.days[i].url)) throw Error("Edition changed");
    corpus = prepare(raw);
    const parties = [...new Set(corpus.flatMap(d=>d.turns.map(t=>t.party)))].sort();
    options("party",parties.map(p=>[p,p]),initial.get("party"));
    speakers(initial.get("speaker"));
    options("sitting",corpus.map(d=>[String(d.number),d.date+" · No. "+d.number]).reverse(),initial.get("sitting"));
    el("filters").hidden = false;
  })().catch(err => {loading=undefined; throw err;});
  return loading;
}

function appendMatches() {
  for (const item of result.matches.slice(shown,shown+15)) {
    const li = document.createElement("li");
    const link = create("a",item.speaker + " · " + item.date);
    link.href = item.url;
    li.append(link,create("small",active===BOTH ? item.party+" · Both phrases in this turn" : item.party+" · "+units(item.hits,"mention")));
    for(const [i,sample] of (item.samples||[item.sample]).entries()){
      const k=active===BOTH ? i : active;
      const [before,match,after]=highlightParts(sample,phrases[k]);
      const quote=create("blockquote","");
      quote.className="k"+k;
      quote.append(before,create("mark",match),after);
      li.append(quote);
    }
    el("matches").append(li);
    addVoteLinks(li,item);
  }
  shown = Math.min(shown+15,result.matches.length);
  el("more").hidden = shown >= result.matches.length;
}

const preview = JSON.parse(el("preview").textContent);
let phrases=[], series=[], selected="", active=0, detailed=false, revision=0;
const fmtDate = date => new Date(date+"T12:00:00Z").toLocaleDateString("en-CA",{month:"short",day:"numeric",year:"numeric",timeZone:"UTC"});
const button = (text,fn) => {
  const b=create("button",text); b.type="button"; b.onclick=fn; return b;
};
const link = (text,url) => Object.assign(create("a",text),{href:url});
const focus = node => {node.tabIndex=-1;node.focus();};
const normalized = () => el("measure").value==="rate";
const valueText = n => n===null ? "No words" : normalized() ? n.toFixed(2) : number(n);
function fields(qs) {
  el("phrase").value=qs[0];
  el("other").value=qs[1]||"";
}
function state() {
  const params=new URLSearchParams({q:phrases[0]});
  if (phrases[1]) params.set("with",phrases[1]);
  if (!detailed) params.set("preview","1");
  if (normalized()) params.set("rate","1");
  if (active) params.set("show",active===BOTH?"both":"2");
  if (selected) params.set("sitting",selected);
  if (detailed) for(const id of ["party","speaker"]) if(el(id).value)params.set(id,el(id).value);
  return params;
}
function updateURL() {
  el("member-view").hidden=true;
  history.replaceState(null,"","#"+state());
}
function draw(save=true) {
  const {rows,top,best}=plotValues(series,normalized());
  const picked=rows.findIndex(d=>String(d.number)===selected);
  const i=picked<0?best:picked;
  const d=rows[i];
  if(picked<0)selected="";
  el("plot").hidden=false;
  const older=el("older");
  older.replaceChildren();
  for(const phrase of phrases){
    const entry=Object.entries(preview.history||{}).find(([name])=>name.toLowerCase()===phrase.toLowerCase());
    if(!entry)continue;
    older.append(older.childElementCount?" · ":"Earlier years across all speakers · ",link(entry[0],"history/"+entry[1]+"/"));
  }
  older.hidden=!older.childElementCount;
  el("filters").hidden=!detailed;
  el("results").hidden=!detailed;
  el("sitting").value=selected;
  const scope=el("scope");
  const filters=detailed?[el("party").value,el("speaker").value].filter(Boolean):[];
  scope.hidden=!filters.length;
  scope.replaceChildren();
  if(filters.length)scope.append("Chart filtered to "+filters.join(" · ")+" ",button("Clear speaker and party",()=>{
    el("party").value="";speakers("");recompute();focus(el("legend"));
  }));
  el("legend").replaceChildren(...series.map((s,k)=>{
    const total=s.days.reduce((n,t)=>n+t.hits,0);
    const all=s.days.reduce((n,t)=>n+t.words,0);
    const present=s.days.filter(t=>t.hits>0).length;
    const item=create("span",phrases[k]+" · "+units(total,"mention")+" in "+present+" of "+s.days.length+" sittings"+(normalized()?" · "+rate(total,all)+" per 10,000":""));
    item.className="key k"+k;
    return item;
  }));
  el("scale").replaceChildren(create("span",number(top)),create("span",number(top/2)),create("span","0"));
  el("dates").replaceChildren(create("span",fmtDate(rows[0].date)),create("span",fmtDate(rows.at(-1).date)));
  const hadFocus=el("bars").contains(document.activeElement);
  const bars=rows.map((row,j)=>{
    const b=button("",()=>{selected=String(row.number);draw();});
    const units=normalized()?" per 10,000 words":" mentions";
    b.title=fmtDate(row.date)+" · "+phrases.map((q,k)=>q+" "+valueText(row.values[k])).join(" · ")+(row.words?units:"");
    b.setAttribute("aria-label",b.title);
    b.setAttribute("aria-pressed",String(j===i));
    b.tabIndex=j===i?0:-1;
    b.onkeydown=e=>{
      const target={ArrowRight:j+1,ArrowLeft:j-1,Home:0,End:rows.length-1}[e.key];
      if(target===undefined)return;
      e.preventDefault();
      const next=bars[Math.min(rows.length-1,Math.max(0,target))];
      next.focus();next.click();
    };
    for(const [k,value] of row.values.entries()){
      const mark=create("span","");
      mark.className="k"+k;
      mark.style.height=((value||0)/top*100)+"%";
      if(value)mark.style.minHeight="2px";
      b.append(mark);
    }
    return b;
  });
  el("bars").replaceChildren(...bars);
  if(hadFocus)bars[i].focus({preventScroll:true});
  el("pick-date").value=String(d.number);
  const firstMention = r => r.values.some(v=>v>0);
  const previous = rows.slice(0,i).reverse().find(firstMention);
  const next = rows.slice(i+1).find(firstMention);
  for(const [id,target] of [["prev-mention",previous],["next-mention",next]]){
    const step=el(id);
    step.disabled=!target;
    step.title=target ? fmtDate(target.date) : "No further matching sitting";
    step.onclick=()=>{
      if(!target)return;
      selected=String(target.number);
      draw();
      if(step.disabled)el("pick-date").focus({preventScroll:true});
    };
  }
  const day=el("day");
  const heading=(!selected&&d.values.some(v=>v>0)?"Highest bar · ":"")+"Open Hansard for "+fmtDate(d.date);
  day.replaceChildren(link(heading,preview.days[i].url),create("small"," · Sitting "+d.number+" · "+units(d.words,"word")+(filters.length?" after filters":"")));
  for(const [k,s] of series.entries()){
    const point=s.days[i];
    const line=create("p",phrases[k]+" · "+units(point.hits,"mention")+" · "+rate(point.hits,d.words)+" per 10,000");
    line.className="key k"+k;
    const first=point.first;
    if(first)line.append(" · ",link("Read "+first[0]+" in Hansard",first[1]));
    day.append(line);
  }
  const choices=el("choices");
  choices.replaceChildren();
  if(!detailed){
    choices.append(button("Read this sitting",()=>openFull(String(d.number),d.hits||series.length===1?0:1)),
      button("All speeches and filters",()=>openFull("",0)));
  } else {
    for(const [k,q] of phrases.entries()){
      const b=button("Read “"+q+"”",()=>{active=k;draw();focus(el("result-title"));});
      b.setAttribute("aria-pressed",String(k===active));choices.append(b);
    }
    if(selected)choices.append(button("All sittings",()=>{selected="";draw();focus(el("day"));}));
    extra();
  }
  if(phrases.length===2){
    const both=button("Both in one turn",()=>{
      if(!detailed){openFull(selected,BOTH);return;}
      active=BOTH;
      draw();
      focus(el("result-title"));
    });
    both.setAttribute("aria-pressed",String(active===BOTH));
    both.title="Read interventions that contain both phrases";
    choices.append(both);
  }
  for (const b of el("pairs").children)b.setAttribute("aria-pressed",String(b.dataset.pair===JSON.stringify(phrases)));
  if(save)updateURL();
}
function extra() {
  const joint=active===BOTH;
  const all=joint?shared:series[active];
  activePhrase=joint?phrases.join("” and “"):phrases[active];
  const days=all.days.filter(d=>!selected||String(d.number)===selected);
  const matches=all.matches.filter(m=>!selected||String(m.number)===selected).sort((a,b)=>b.date.localeCompare(a.date));
  result={days,matches,count:days.reduce((n,d)=>n+d.hits,0),words:days.reduce((n,d)=>n+d.words,0)};
  el("status").textContent=result.count?"Search complete.":"No matches. Try a shorter phrase or widen the filters.";
  if(result.count)el("status").append(" ",button("Jump to speeches ↓",()=>focus(el("result-title"))));
  el("result-title").textContent="“"+activePhrase+"” · "+(selected?fmtDate(days[0].date):"All sittings");
  el("summary").textContent=joint ?
    units(result.count,"intervention")+" containing both phrases. Each turn counts once, including matches in separate paragraphs. The chart above counts each phrase independently." :
    units(result.count,"mention")+" in "+units(matches.length,"intervention")+" · "+rate(result.count,result.words)+" mentions per 10,000 words ("+number(result.words)+" words searched).";
  const options=el("reading-mode");
  options.replaceChildren();
  if(phrases.length===2){
    for(const [i,name] of [...phrases,"Both in one turn"].entries()){
      const choice=button(name,()=>{
        active=i;
        draw();
        focus(el("result-title"));
      });
      choice.setAttribute("aria-pressed",String(i===active));
      options.append(choice);
    }
  }
  if(selected)options.append(button("Read all sittings",()=>{selected="";draw();focus(el("result-title"));}));
  const table=document.createElement("table");
  const header=table.createTHead().insertRow();
  for(const label of ["Sitting",joint?"Turns with both":"Mentions","Words","Per 10,000 words"])header.append(create("th",label));
  const tbody=table.createTBody();
  for(const d of [...days].reverse()){
    const row=tbody.insertRow();
    row.insertCell().append(link(d.date,preview.days.find(p=>p.number===d.number).url));
    for(const value of [number(d.hits),number(d.words),rate(d.hits,d.words)])row.append(create("td",value));
  }
  el("by-day").replaceChildren(table);
  el("matches").replaceChildren();shown=0;appendMatches();
  const leaders=el("leaders");leaders.replaceChildren();
  if(el("speaker").value){
    leaders.append(button("Show all speakers",()=>{el("speaker").value="";recompute();focus(el("result-title"));}));
  } else if(matches.length){
    leaders.append(create("h3",joint?"Turns with both phrases by speaker":"Most mentions by speaker"),
      create("p",joint?"Choose a speaker to read their matching turns.":"Select a speaker to filter the results. Repeated mentions count each time."));
    const ranks=leadingSpeakers(matches).slice(0,5);
    for(const [speaker,hits] of ranks){
      const b=button("",()=>{el("speaker").value=speaker;recompute();focus(el("result-title"));});
      b.append(create("span",speaker),create("strong",number(hits)));
      b.style.setProperty("--fill",hits/ranks[0][1]*100+"%");
      leaders.append(b);
    }
  }
}
function recompute(){
  const filters={party:el("party").value,speaker:el("speaker").value};
  series=phrases.map(q=>{
    const s=search(corpus,q,filters);
    for(const d of s.days){
      const m=s.matches.find(m=>m.number===d.number);
      if(m)d.first=[m.speaker,m.url];
    }
    return s;
  });
  shared=series.length===2 ? sharedInterventions(...series) : null;
  draw();
}
async function openFull(day,idx,initial=null,scroll=true){
  const seq=++revision;
  const qs=initial?[initial.get("q"),initial.get("with")].filter(Boolean):phrases.slice();
  el("status").textContent="Reading the English Hansard index…";
  try {
    await load(initial||new URLSearchParams());
    if(seq!==revision)return;
    if(initial||!detailed){
      el("party").value=initial?.get("party")||"";
      if(el("party").selectedIndex<0)el("party").value="";
      speakers(initial?.get("speaker")||"");
    }
    phrases=qs;fields(qs);selected=day;active=qs.length>1?idx:0;detailed=true;
    recompute();
    if(scroll)focus(el("result-title"));
  } catch {
    if(seq===revision)el("status").textContent="Could not load the speeches. Reload this page or open a phrase report below.";
  }
}
function pick(qs,day="",save=true){
  revision++;
  phrases=qs;fields(qs);selected=day;active=0;detailed=false;
  series=qs.map(q=>({days:preview.days.map((d,i)=>{
    const [hits,source]=preview.series[q][i];
    return {...d,hits,first:source&&[source[0],d.url+"#Int-"+source[1]]};
  })}));
  el("status").textContent="";
  draw(save);
}
for(const d of preview.days)el("pick-date").add(new Option(fmtDate(d.date)+" · No. "+d.number,String(d.number)));
el("pick-date").onchange=()=>{selected=el("pick-date").value;draw();};
el("expand").hidden=preview.pairs.length<=2;
el("expand").onclick=()=>{
  const expanded=el("pairs").classList.toggle("expanded");
  el("expand").textContent=expanded?"Fewer pairs":"More pairs";
  el("expand").setAttribute("aria-expanded",String(expanded));
};
for(const pair of preview.pairs){
  const b=button(pair.join(" / "),()=>pick(pair));
  b.dataset.pair=JSON.stringify(pair);el("pairs").append(b);
}
for(const q of Object.keys(preview.series))el("suggestions").append(new Option(q,q));
el("explore").hidden=false;
el("jump-search").hidden=false;
el("jump-search").onclick=()=>el("phrase").focus();
el("search").addEventListener("submit",e=>{
  e.preventDefault();
  const qs=[el("phrase").value.trim(),el("other").value.trim()].filter(Boolean);
  if(!words(el("phrase").value).length||qs.some(q=>!words(q).length)){
    el("status").textContent="Enter words or numbers in each phrase, or leave the second box empty.";return;
  }
  const joint=e.submitter===el("joint-search");
  if(joint&&qs.length!==2){
    el("status").textContent="Enter a second phrase to find both in the same turn.";
    el("other").focus();
    return;
  }
  const params=new URLSearchParams({q:qs[0],with:qs[1]||""});
  if(detailed)for(const id of ["speaker","party"])params.set(id,el(id).value);
  openFull("",joint ? BOTH : 0,params,joint);
});
el("party").onchange=()=>{speakers(el("speaker").value);recompute();};
el("speaker").onchange=recompute;
el("sitting").onchange=()=>{selected=el("sitting").value;draw();};
el("more").onclick=appendMatches;
el("measure").onchange=()=>draw();
function restore(){
  const p=new URLSearchParams(location.hash.slice(1));
  el("member-view").hidden=!p.has("mp");
  if(p.has("mp")){
    pick(preview.pairs[0],"",false);
    const rev=revision;
    el("member-title").textContent="Looking up this member…";
    load(new URLSearchParams()).then(()=>{
      if(rev!==revision)return;
      el("filters").hidden=true;
      return memberView(p,corpus,()=>rev===revision);
    }).catch(()=>{if(rev===revision)el("member-title").textContent="Member records are unavailable. Try the linked source or reload.";});
    return;
  }
  el("measure").value=p.has("rate")?"rate":"count";
  const qs=[p.get("q"),p.get("with")].filter(Boolean);
  if(!p.get("q")||qs.some(q=>q.length>180||!words(q).length)){pick(preview.pairs[0],"",false);return;}
  if(p.has("preview")&&qs.every(q=>Object.hasOwn(preview.series,q)))pick(qs,p.get("sitting")||"",false);
  else {fields(qs);openFull(p.get("sitting")||"",p.get("show")==="both"?BOTH:p.get("show")==="2"?1:0,p,false);}
}
document.querySelector(".skip").addEventListener("click",event=>{
  event.preventDefault();
  focus(el("main"));
});
window.addEventListener("hashchange",restore);
restore();
