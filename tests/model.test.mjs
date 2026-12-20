import test from "node:test";
import assert from "node:assert/strict";
import {words, mentions, prepare, search, rate, excerpt} from "../web/model.mjs";
const corpus = prepare([{date:"2026-02-01", number:7, url:"https://www.ourcommons.ca/example",turns:[
  {id:"21",speaker:"A",party:"Liberal",paragraphs:["Housing and housing.","Rent."]},
  {id:"22",speaker:"B",party:"Party not stated",paragraphs:["Other words. No match."]}
]}]);
test("whole words, apostrophes, punctuation, overlap and exact order",()=>{
  assert.deepEqual(words("l’été, cost-of-living!"),["l'été","cost","of","living"]);
  assert.equal(mentions(words("us usa us"),["us"]),2);
  assert.equal(mentions(words("go go go"),["go","go"]),2);
  assert.equal(mentions(["a"],[]),0);
  assert.equal(mentions(words("costs of living"),words("cost of living")),0);
});
test("denominator includes nonmatching speech only within the selected scope",()=>{
  let r = search(corpus,"housing");
  assert.deepEqual([r.count,r.words,r.matches.length],[2,8,1]);
  r = search(corpus,"housing",{speaker:"A",party:"Liberal",sitting:"7"});
  assert.deepEqual([r.count,r.words,r.matches[0].url],[2,4,"https://www.ourcommons.ca/example#Int-21"]);
  assert.equal(search(corpus,"housing rent").count,0);
  assert.equal(rate(2,4),"5000.00");
  assert.equal(rate(0,0),"—");
});
test("excerpts include late mentions and retain curly apostrophes",()=>{
  const context=excerpt("older ".repeat(50)+"Canada’s supply-management policy matters.","Canada's supply management");
  assert.match(context,/Canada’s supply-management/);
  assert.ok(context.startsWith("…"));
});

import {plotValues,leadingSpeakers} from "../web/model.mjs";
test("two phrases share a zero baseline, rates distinguish silence and absent words",()=>{
  const a={days:[{hits:4,words:200},{hits:2,words:20},{hits:0,words:0}]};
  const b={days:[{hits:9,words:200},{hits:0,words:20},{hits:0,words:0}]};
  assert.equal(plotValues([a,b],false).best,0);
  const normalized=plotValues([a,b],true);
  assert.equal(normalized.best,1);
  assert.deepEqual(normalized.rows.map(r=>r.values),[[200,450],[1000,0],[null,null]]);
  assert.equal(normalized.top,1000);
  assert.equal(plotValues([{days:[{hits:0,words:1}]}],false).top,1);
});
test("speaker totals count repeated mentions and break ties by name",()=>{
  assert.deepEqual(leadingSpeakers([{speaker:"Z",hits:1},{speaker:"A",hits:4},{speaker:"Z",hits:3}]),[["A",4],["Z",4]]);
});

import {identified, votes} from "../web/member.mjs";
test("member links require matching session and speaker against the intervention ID",()=>{
  const index={session:"45-1",members:{"7":["A","Riding"]},turns:{"8":[7,"C-39"]}};
  const turn={id:"8",speaker:"A"};
  assert.deepEqual(identified(index,turn,"/45-1/house/sitting-1/hansard"),{mp:"7",bills:["C-39"]});
  assert.equal(identified(index,turn,"/44-1/house/sitting-1/hansard"),null);
  assert.equal(identified(index,{...turn,speaker:"B"},"/45-1/house/sitting-1/hansard"),null);
  assert.equal(votes(7,"C-39","45-1"),"https://coolcode.ca/voterecord/#mp=7&q=C-39&session=45-1&all=1");
});

import {sharedInterventions,highlightParts} from "../web/model.mjs";
test("pair within a turn even in different paragraphs, counting each turn once",()=>{
  const a = search(corpus,"housing"), b = search(corpus,"rent");
  const both=sharedInterventions(a,b);
  assert.equal(both.days[0].hits,1);
  assert.equal(both.matches[0].hits,1);
  assert.deepEqual(both.matches[0].samples,["Housing and housing.", "Rent."]);
  assert.equal(a.days[0].hits,2);
  assert.equal(sharedInterventions(a,search(corpus,"Other")).matches.length,0);
  assert.equal(sharedInterventions(a,{matches:[{...b.matches[0],url:"https://other.example/#Int-21"}]}).matches.length,0);
});
test("mark the original words in a long passage without exposing markup",()=>{
  const [a,b,c]=highlightParts("house ".repeat(25)+"Canada’s supply-management <b>policy","Canada's supply management");
  assert.ok(a.startsWith("…"));
  assert.equal(b,"Canada’s supply-management");
  assert.ok(c.includes("<b>"));
  assert.deepEqual(highlightParts("household","house"),["household","",""]);
});
