import {prepare, search, words, rate, excerpt} from "./model.mjs";
const el = id => document.getElementById(id);
const create = (tag, text) => Object.assign(document.createElement(tag), {textContent:text});
const number = n => n.toLocaleString("en-CA");
let corpus, result, shown, activePhrase;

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
    corpus = prepare(await response.json());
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
    li.append(link,create("small",item.party+" · "+item.hits+" "+(item.hits === 1 ? "mention" : "mentions")),create("blockquote",excerpt(item.sample,activePhrase)));
    el("matches").append(li);
  }
  shown = Math.min(shown+15,result.matches.length);
  el("more").hidden = shown >= result.matches.length;
}

async function run(initial = new URLSearchParams()) {
  const query = el("phrase").value.trim();
  if (!words(query).length) {
    el("status").textContent = "Enter a word or phrase containing letters or numbers.";
    el("results").hidden = true;
    return;
  }
  el("status").textContent = "Reading the English Hansard index…";
  try {
    await load(initial);
    const filter = Object.fromEntries(["party","speaker","sitting"].map(id=>[id,el(id).value]));
    // Read the latest value after an in-flight download.
    activePhrase = el("phrase").value.trim();
    if (!words(activePhrase).length) {el("status").textContent="Enter a word or phrase."; return;}
    result = search(corpus,activePhrase,filter);
    result.matches.sort((a,b)=>b.date.localeCompare(a.date));
    const share = new URLSearchParams({q:activePhrase});
    for (const [key,value] of Object.entries(filter)) if (value) share.set(key,value);
    // Fragment links keep the search and selections off the site's request logs.
    history.replaceState(null,"","#"+share.toString());
    el("status").textContent = result.count ? "Search complete." : "No matches. Try a shorter phrase or widen the filters.";
    el("results").hidden = false;
    el("result-title").textContent = "“"+activePhrase+"” in debate";
    el("summary").textContent = number(result.count)+" mentions in "+number(result.matches.length)+" interventions · "+rate(result.count,result.words)+" mentions per 10,000 words ("+number(result.words)+" words searched).";
    const table = document.createElement("table");
    const header = table.createTHead().insertRow();
    for (const label of ["Sitting","Mentions","Words","Per 10,000"]) header.append(create("th",label));
    const tbody = table.createTBody();
    for (const day of [...result.days].reverse()) {
      const row = tbody.insertRow();
      for (const value of [day.date,number(day.hits),number(day.words),rate(day.hits,day.words)]) row.append(create("td",value));
    }
    el("by-day").replaceChildren(table); el("matches").replaceChildren(); shown = 0; appendMatches();
  } catch {
    el("status").textContent = "The speech index could not be loaded. Try again or open one of the phrase reports below.";
    el("results").hidden = true;
  }
}
el("search").addEventListener("submit",e=>{ e.preventDefault(); run(); });
el("party").addEventListener("change",()=>{speakers(el("speaker").value);run();});
for (const field of ["speaker","sitting"]) el(field).addEventListener("change",()=>run());
el("more").addEventListener("click",appendMatches);
const initial = new URLSearchParams(location.hash.slice(1));
if (initial.get("q")) {el("phrase").value=initial.get("q").slice(0,180);run(initial);}
