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
