import test from 'node:test';
import assert from 'node:assert/strict';
import {aggregate,compare,timeline} from '../web/history-model.mjs';

const rows=[['2024-11-01',0,900],['2024-12-17',2,100],['2025-05-26',4,100],['2025-05-27',0,900]];
test('compare pooled rates across equal numbers of sittings despite the calendar gap',()=>{
  const pair=compare(rows,'2025-03-04',50);
  assert.deepEqual(pair.map(aggregate).map(s=>s.rate),[20,40]);
  assert.deepEqual(compare(rows,'2025-05-26',1),[[rows[1]],[rows[2]]]);
  assert.equal(compare(rows,'2026-01-01',20),null);
});
test('no invented zeros for recesses',()=>{
  assert.deepEqual(timeline(rows,true).map(([key])=>key),['2024-11','2024-12','2025-05']);
  assert.equal(timeline(rows,false).length,2);
});
