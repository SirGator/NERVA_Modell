const test=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const os=require('node:os');
const path=require('node:path');
const {timeline}=require('./movie.cjs');

test('observations follow the last completed decision and preserve repeats', t=>{
  const dir=fs.mkdtempSync(path.join(os.tmpdir(),'nerva-timeline-'));
  t.after(()=>fs.rmSync(dir,{recursive:true,force:true}));
  const log=(name,rows)=>fs.writeFileSync(path.join(dir,name+'.jsonl'),
    rows.map(row=>JSON.stringify(row)+'\n').join(''));
  log('journal',[{decided:101000},{decided:300010}]);
  log('clock',[[0,1200,0],[1,101000,0],[3,300011,1]].map(([frame,captured,repeated])=>
    ({frame,captured,repeated,fps:10,start:1000})));
  log('actions',[{t:1180,type:'open',origin:'extern',values:['editor']},
    {t:101000,type:'keys',origin:'neuronal',values:['left']}]);
  const {frames}=timeline(dir);
  assert.deepEqual(frames.map(x=>x.i),[-1,0,0,1]);
  assert.equal(frames[0].external,'editor');
  assert.equal(frames[1].external,'');
  assert.equal(frames[1],frames[2]);
  log('journal',[{decided:101000},{decided:100999}]);
  assert.throws(()=>timeline(dir),/unordered/);
  log('journal',[{decided:101000},{decided:300000},{decided:300010}]);
  assert.throws(()=>timeline(dir),/camera missed/);
});

test('one-sided frequency amplitude, DC removal and Nyquist',async()=>{
  const {amplitudes}=await import('../../Dashboard/frontend/src/observer/analysis.mjs');
  const bins=amplitudes(Array.from({length:200},(_,i)=>
    13+4*Math.cos(2*Math.PI*20*i/200)+2*(-1)**i),5000);
  assert.equal(bins.length,100);
  for(const [hz,amp] of bins)
    assert.ok(Math.abs(amp-(hz===20?4:hz===100?2:0))<1e-8);
});
