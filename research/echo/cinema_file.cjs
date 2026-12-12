// Offline English observatory panels for the audited F1 protocol.
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const {gunzipSync} = require('node:zlib');
const {createCanvas} = require('@napi-rs/canvas');
const {timeline} = require('../observatory/movie.cjs');
const [run, work] = process.argv.slice(2);
const cv = createCanvas(2560,1440), g = cv.getContext('2d');
const ink='#0b2031', gray='#446174', bg='#f6f7f4', line='#b9cacd', orange='#fa6c3e';
const violet='#9046ae', teal='#007985', blue='#4559c9', motor='#b96013';
const num = n=>n.toLocaleString('en-US',{maximumFractionDigits:0});
const gz = file=>JSON.parse(gunzipSync(fs.readFileSync(path.join(run,file))));

function rect(x,y,w,h,color) {
  g.fillStyle=color;
  g.fillRect(x,y,w,h);
}

function text(value,x,y,size,color=ink,bold=false,width=3000,align='left') {
  const font = n=>(bold?'700 ':'400 ')+n+'px "'+(bold?'Liberation Sans':'Inter')+'"';
  g.font=font(size);
  const measured=g.measureText(value).width;
  if(measured>width) {
    const actual=Math.floor(size*width/measured);
    assert(actual>=Math.min(23,size-1),'Label exceeds panel width: '+value);
    g.font=font(actual);
  }
  g.fillStyle=color;
  g.textAlign=align;
  g.fillText(value,x,y);
}

function curve(points,color,width=4) {
  g.beginPath();
  g.strokeStyle=color;
  g.lineWidth=width;
  g.lineCap='round';
  g.lineJoin='round';
  points.forEach(([x,y],j)=>j?g.lineTo(x,y):g.moveTo(x,y));
  g.stroke();
  const [x,y]=points.at(-1);
  g.beginPath();
  g.fillStyle=color;
  g.arc(x,y,width*0.85,0,Math.PI*2);
  g.fill();
}

const plan = JSON.parse(fs.readFileSync(path.join(work,'edit.json')));
const {frames,events,cues} = plan;
const {config}=JSON.parse(fs.readFileSync(path.join(run,'meta.json')));
const d = timeline(run);
assert.equal(d.fps,10);
assert.equal(d.frames.length,frames.length);
const header=gz('header.json.gz');
const sum=values=>values.reduce((a,b)=>a+b,0);
const cells=sum(header.groups);
const population=[header.groups[0],sum(header.groups.slice(1,9)),header.groups[9]];
const regions = ['I','1','2','3','4','5','6','7','8','M','C'];
let step = 0, snapshot = header.initial.routes;
// Compute rates from counted spikes in each 50 ms window. Keep the date of
// the last complete route census when only sampled edge changes are known.
const topology = d.rows.map((r,i)=>{
  const window=gz('windows/'+i+'.json.gz');
  r.traffic=window.traffic;
  const counts=r.regions.map(region=>region[0]);
  r.population=[counts[0],sum(counts.slice(1,9)),counts[9]].map((n,j)=>20*n/population[j]);
  r.rates=counts.map((n,j)=>20*n/header.groups[j]);
  if (r.structure) {
    snapshot = window.structure.routes;
    step = i+1;
    assert.equal(snapshot.reduce((n,route)=>n+route[0],0),r.synapses);
  }
  return {step,counts:snapshot.map(route=>route[0])};
});
const ceiling=Math.ceil(Math.max(100,...d.rows.flatMap(r=>r.population))/20)*20;
const matrixMax=Math.max(1,...d.rows.flatMap(r=>r.traffic.map(([key,n])=>n)));
const rateMax=Math.max(1,...d.rows.flatMap(r=>r.rates));
const gainMax=Math.max(1,...d.rows.map(r=>r.movement));
const maxLinks = Math.max(...topology.flatMap(t=>t.counts));
const maxBin = Math.max(...d.rows.flatMap(row=>row.regions.flatMap(g=>g[4])));
const ocean = ['#e3ecec','#c3e6e1','#89d1c9','#62b9b9','#3198a5','#216c87','#113c5d'];
const plum = ['#e7e9ef','#e1d5ed','#cfb0e2','#b883c6','#a85bb8','#893d97','#562669'];
function level(n,maximum) { return n ? Math.ceil(6*Math.log1p(n)/Math.log1p(maximum)) : 0; }

function matrix(x,values,maximum,title,colors) {
  text(title,x,451,24,ink,true,260);
  regions.forEach((name,j)=>{
    text(name,x+26+j*21,479,18,gray,true,18,'center');
    text(name,x+10,502+j*21,18,gray,true,18,'right');
    regions.forEach((_,k)=>rect(x+16+21*k,486+21*j,19,19,colors[level(values[j*11+k],maximum)]));
  });
  colors.forEach((color,k)=>rect(x+16+18*k,727,18,13,color));
  text(num(maximum),x+240,741,19,gray,false,90,'right');
}

function structures(i) {
  const r = d.rows[i], network = topology[i], traffic = Array(121).fill(0);
  for(const [k,n] of r.traffic) traffic[k] = n;
  text('Connectivity',1384,381,42,ink,true);
  text('Source rows → destination columns   /   log scales',1384,413,23,gray);
  matrix(1384,traffic,matrixMax,'Arrivals · 50 ms',ocean);
  matrix(1670,network.counts,maxLinks,'Synapses · step '+network.step,plum);
  text('Spikes in ten 5 ms bins',1384,780,25,ink,true);
  text('0 – '+num(maxBin)+'  /  log',1927,780,21,gray,false,216,'right');
  for(const [j,g] of r.regions.entries()) {
    text(regions[j],1407,806+17*j,17,gray,true,18,'right');
    g[4].forEach((n,k)=>rect(1420+51*k,793+17*j,49,15,ocean[level(n,maxBin)]));
  }
  text('Homeostasis events   '+num(r.homeostasis),1384,1013,23,gray,true);
}

function measurements(i) {
  const r=d.rows[i];
  const totals=[['NEURONS',cells],['SYNAPSES',r.synapses],['ACTIVE',r.active],['SPIKES / S',r.spikes*20]];
  totals.forEach(([title,value],j)=>{
    const x=1384+j*288;
    text(title,x,243,24,gray,true);
    text(num(value),x,296,49,ink,true,262);
  });
  rect(1384,326,1128,2,line);
  structures(i);
  text('Firing rate by region',1977,381,42,ink,true);
  text('Spikes per cell per second',1977,426,26,gray);
  r.rates.forEach((rate,j)=>{
    const y=494+j*39;
    const name=j===0?'Input':j===9?'Motor':j===10?'Copy':'Core '+j;
    text(name,1977,y+27,27,ink,true);
    rect(2092,y+8,306,19,'#e3eaea');
    rect(2092,y+8,306*rate/rateMax,19,j===0?teal:j===9?motor:j===10?violet:blue);
    text(rate.toFixed(1),2510,y+27,26,ink,true,95,'right');
  });
  text('8 spatial core regions  /  50 ms window',1977,982,24,gray);
  text('Copy = feedback from sent actions',1977,1013,23,gray);

  const history=d.rows.slice(0,i+1);
  text('SYNAPTIC PLASTICITY',1384,1084,28,ink,true);
  text('Formed  +'+num(r.formed)+'    Removed  '+num(r.removed),2512,1084,26,gray,true,715,'right');
  rect(1384,1114,1128,2,line);
  rect(1384,1198,1128,2,line);
  curve(history.map((row,j)=>[1384+1128*j/Math.max(1,i),1198-82*row.movement/gainMax]),violet);
  text('Σ |Δw|  '+r.movement.toFixed(2)+'    /    scale 0–'+gainMax.toFixed(2),1384,1248,26,violet,true,515);
  text('Stronger '+num(r.increase)+'   Weaker '+num(r.decrease),2512,1248,25,gray,false,606,'right');
  text('FIRING RATE',48,1084,28,ink,true);
  text('Hz per cell',248,1084,26,gray);
  text((history.length*0.05).toFixed(2)+' s shown',1328,1084,25,gray,false,275,'right');
  for(let k=0;k<3;k++){
    rect(104,1114+k*65,1204,2,line);
    text(String(ceiling*(2-k)/2),92,1122+k*65,22,gray,false,68,'right');
  }
  ['Input','Core','Motor'].forEach((name,k)=>{
    const color=[teal,blue,motor][k];
    rect(485+k*178,1062,23,23,color);
    text(name,521+k*178,1084,27,ink,true);
    curve(history.map((row,j)=>[104+1204*j/Math.max(1,i),1244-130*row.population[k]/ceiling]),color);
  });
}

// These are display labels for the audited device adapter. The ribbon
// separately shows each actual pointer event and press/release transition.
const labels={
  shift:'Shift',shift_r:'R Shift',ctrl:'Ctrl',ctrl_r:'R Ctrl',alt:'Alt',alt_r:'AltGr',
  meta_l:'Super',meta_r:'R Super',left:'Left',right:'Right',up:'Up',down:'Down',
  esc:'Esc',ret:'Enter',backspace:'Backspace',spc:'Space',kp_4:'Mouse left',
  kp_6:'Mouse right',kp_8:'Mouse up',kp_2:'Mouse down',kp_5:'Left click',
  kp_decimal:'Right click',kp_7:'Scroll up',kp_1:'Scroll down'
};

function panel(mark,computing) {
  const external=mark.action<plan.handover;
  const r=d.rows[mark.sample];
  const state=external?'EXTERNAL SETUP':computing?'COMPUTING  '+computing+'/'+d.rows.length:
              'NEURAL  /  DEVICE FILTER';
  const action=r?.sent.map(key=>labels[key]||key.toUpperCase()).join(' + ')||'Idle';
  const sub=external?'Facilitator controls the VM':r?'Last action    '+action:'Before first action';
  rect(0,0,2560,1440,bg);
  g.save();
  g.translate(48,64);
  curve([[2,0],[17,0],[27,-26],[42,25],[54,0],[69,0]],orange,7);
  text('NERVA',86,19,55,ink,true);
  g.restore();
  rect(368,30,2,65,line);
  const condition=plan.open?'PREOPENED FILE   •   DEVELOPMENT':'CLOSED FILE   •   NAVIGATION TEST';
  text('EXPERIMENT   F1   /   '+condition,410,52,24,gray,true);
  text(plan.task,410,96,44,ink,true,1305);
  text(state,2140,80,30,external?'#b84921':teal,true,405,'right');
  rect(2182,30,2,65,line);
  rect(48,125,2464,2,ink);
  text('DEBIAN 13',48,182,32,gray,true);
  text(sub,1328,182,34,ink,true,1050,'right');
  rect(46,210,1284,804,ink);
  text(config.resolution+' × '+config.resolution+' gray   /   Seed '+config.seed,1384,182,28,gray,true);
  const clock=r?(r.end/1e6).toFixed(2):'—';
  text('Model  '+clock+' s     /     Step  '+(mark.sample+1)+' of '+d.rows.length,2512,182,28,ink,true,710,'right');
  if(r) measurements(mark.sample);
  else {
    text(external?'External preparation':'First observation',1384,355,58,ink,true);
    text('The first measured window has yet to finish.',1384,414,32,gray);
    const setup=[
      'An experimenter creates Aufgabe.txt in Debian.',
      plan.open?'The file stays open for this developmental test.':'The file closes before NERVA receives any images.',
      'Only screen pixels and action feedback reach the network.'
    ];
    setup.forEach((phrase,k)=>{
      text('0'+(k+1),1384,561+k*134,34,teal,true);
      text(phrase,1460,561+k*134,33,ink,true,1030);
    });
    text('Each chart updates only after a completed measurement.',1384,992,31,gray,false,1120);
    text('Waiting for measured spikes and synaptic changes',48,1149,48,gray,true);
  }
  rect(1354,150,2,1107,line);
  rect(48,1040,2464,2,line);
}

function ribbon(mark, caption) {
  rect(0,1283,2560,157,ink);
  const recent = events.slice(Math.max(0,mark.action-4),mark.action+1);
  recent.forEach((event,j)=>{
    const x = 48+375*j, color = event.external?'#ffb184':'#77e7c7';
    rect(x,1297,4,71,color);
    text(event.external?'EXTERNAL':'NEURAL',x+14,1320,21,color,true);
    text(event.time,x+348,1320,20,'#b7d0de',false,120,'right');
    text(event.label,x+14,1358,25,'#ffffff',true,335);
  });
  if (mark.resource>=0) {
    const r = d.rows[mark.resource].system;
    const value = (n,unit)=>n==null?'—':n.toFixed(1)+unit;
    text('Model     '+value(r.cpu,'% CPU')+'    '+value(r.ram,' MiB RAM'),1941,1323,24,'#cadaee',false,565);
    text('Device   '+value(r.gpu,'% GPU')+'    '+value(r.vram,' MiB VRAM'),1941,1359,24,'#cadaee',false,565);
  }
  text(caption,48,1416,31,'#ffffff',true,2460);
}

const segments = [];
for (const [j,mark] of frames.entries()) {
  assert.equal(d.frames[j].i,mark.sample);
  const caption = cues.findLast(c=>c[0]<=j)[1];
  const key = [mark.sample,mark.resource,mark.action,caption].join('|');
  if (segments.length && key===segments.at(-1).key) { segments.at(-1).length++; continue; }
  const file = 'panel'+segments.length+'.jpg';
  segments.push({key,file,length:1});
  panel(mark,d.frames[j].computing);
  ribbon(mark,caption);
  fs.writeFileSync(path.join(work,file),cv.toBuffer('image/jpeg',97));
}
// The sentinel gives the last interval its duration. FFmpeg caps both films
// at the number of real camera frames.
const source = 'ffconcat version 1.0\n'+segments.map(s=>
  'file '+s.file+'\noption framerate 10\nduration '+(s.length/10).toFixed(1)+'\n').join('')+
  'file '+segments.at(-1).file+'\noption framerate 10\n';
fs.writeFileSync(path.join(work,'panels.ffconcat'),source);
