// Render one real dashboard observation per new time cursor. The guest video
// remains continuous. No interpolation or overlays representing invented events.
const fs = require('node:fs');
const path = require('node:path');
const os = require('node:os');
const {execFileSync} = require('node:child_process');
const assert = require('node:assert/strict');

function readLines(folder,file) {
  const raw=fs.readFileSync(path.join(folder,file),'utf8').trim();
  return raw ? raw.split('\n').map(line=>JSON.parse(line)) : [];
}

function timeline(folder) {
  const rows=readLines(folder,'journal.jsonl');
  const clock=readLines(folder,'clock.jsonl');
  const actions=readLines(folder,'actions.jsonl');
  for (const [stream,field] of [[rows,'decided'],[clock,'captured'],[actions,'t']]) {
    for (const [j,entry] of stream.entries()) {
      assert(Number.isSafeInteger(entry[field]) && (!j || entry[field]>=stream[j-1][field]),'unordered timestamp');
    }
  }
  const fps=clock[0].fps, start=clock[0].start;
  const frames=[], seen=new Set();
  let i=-1, k=-1, last=-1, app='', external='';
  for(const sample of clock) {
    assert.equal(sample.start,start);
    assert.equal(sample.fps,fps);
    assert.equal(sample.frame,frames.length+sample.repeated);
    for(let n=0;n<sample.repeated;n++) frames.push(frames.at(-1));
    while(i+1<rows.length && rows[i+1].decided<=sample.captured) ++i;
    while(k+1<actions.length && actions[k+1].t<=sample.captured) {
      const action=actions[++k];
      if(action.type==='open') app=action.values[0];
      external=action.origin==='extern' ? (action.type==='open' ? app :
        [app,action.values.join(' + ')].filter(Boolean).join(' · ') || 'Freigabe') : '';
    }
    const next=rows[i+1];
    const computing=next && next.decided-next.t>=1000000 && sample.captured>=next.t ? i+2 : 0;
    const label=computing ? '' : external || (i<0 ? 'Vorbereitung' : '');
    if(i>=0)seen.add(i);
    const prev=frames.at(-1);
    if(!prev || prev.i!==i || prev.external!==label || prev.computing!==computing ||
       (!computing && sample.captured-last>500000)) {
      last=sample.captured;
      frames.push({i,id:sample.frame,external:label,computing,elapsed:sample.captured-start});
    } else {
      frames.push(prev);
    }
  }
  assert.equal(seen.size,rows.length,'camera missed an entire model window; use a faster camera');
  return {frames,fps,rows};
}

async function render(folder, tmp, url, timing) {
  const {chromium} = require('playwright');
  const browser=await chromium.launch();
  try {
    const page=await browser.newPage({viewport:{width:1672,height:940}});
    const errors=[];
    page.on('pageerror',err=>errors.push(err.message));
    page.on('console',msg=>{if(msg.type()==='error')errors.push(msg.text())});
    await page.goto(url+'?film=1');
    await page.waitForFunction(()=>typeof window.nervaFrame==='function');
    const remote=await page.evaluate(()=>fetch('/api/status').then(r=>r.json()));
    const meta=JSON.parse(fs.readFileSync(path.join(folder,'meta.json'),'utf8'));
    assert(meta.completed,'the recorder is still running or stopped early');
    assert.equal(remote.clock,meta.clock);
    assert.equal(remote.count,timing.rows.length);
    let box;
    for(const [j,mark] of timing.frames.entries()) {
      const output=path.join(tmp,j+'.jpg');
      if(mark.id!==j) {
        fs.linkSync(path.join(tmp,mark.id+'.jpg'),output);
        continue;
      }
      await page.evaluate(async mark=>{
        await window.nervaFrame(mark.i,mark);
        const limit=performance.now()+8000;
        while(document.querySelector('main').dataset.export!==String(mark.id)) {
          if(performance.now()>limit) throw Error('viewer failed to settle');
          await new Promise(resolve=>requestAnimationFrame(resolve));
        }
      },mark);
      assert.deepEqual(errors,[]);
      if(!box || (mark.i>=0 && timing.frames[j-1]?.i<0)) box=await page.locator('.screen').boundingBox();
      await page.screenshot({path:output,type:'jpeg',quality:96});
      if(j%100===0) console.log('frame',j,'/',timing.frames.length);
    }
    return box;
  } finally {await browser.close();}
}

function video(folder,tmp,box,timing,speed) {
  const {fps,frames}=timing;
  const source=path.join(folder,'guest.mp4');
  const n=Number(execFileSync('ffprobe',['-v','error','-select_streams','v:0','-count_frames','-show_entries','stream=nb_read_frames','-of','csv=p=0',source]));
  assert.equal(n,frames.length);
  const height=Math.floor(box.height/2)*2;
  const width=Math.floor(box.width/2)*2;
  const x=Math.round(box.x), y=Math.round(box.y);
  const output=path.join(folder,speed===1?'Messfilm.mp4':'Kurzfilm.mp4');
  const rate=String(fps*speed);
  const align='settb=1/'+rate+',setpts=N';
  let chain='[0:v]'+align+'[dashboard];[1:v]'+align+',scale='+width+':'+height+':force_original_aspect_ratio=decrease:force_divisible_by=2,pad='+width+':'+height+':(ow-iw)/2:(oh-ih)/2:black,setsar=1[vm];[dashboard][vm]overlay='+x+':'+y+':shortest=1';
  chain+=",drawtext=font=monospace:fontsize=19:fontcolor=0x172a43:x=w-tw-25:y=28:text='%{pts\\:hms} "+speed+"×'";
  if(speed!==1){
    const labels=[
      timing.rows.some(r=>r.decided-r.t>=1000000)
        ? 'Der Gast läuft weiter. Die Messwerte ändern sich erst nach Abschluss eines Rechenschritts.'
        : 'Das Netz erhält Bilddaten. Externe Eingaben der Versuchsleitung sind gesondert gekennzeichnet.',
      'Die Punkte zeigen gemessene Spikes. Die Linien stehen für eingetroffene Signale zwischen Zellgruppen.',
      'Ruhe bedeutet, dass der Decoder keine Aktion ausgibt. Auch dann können Motorzellen feuern.',
      'Die Balken zeigen, wann welche Zellgruppe im letzten Messfenster aktiv war.',
      'Die violette Kurve misst Gewichtsänderungen. Die übrigen Kurven zeigen Spikes pro Zelle und Sekunde.',
      'Eine hohe Aktivität allein belegt keinen Lernerfolg. Dafür braucht es unabhängige Kontrollversuche.'
    ];
    chain+=',pad=iw:ih+76:0:0:white';
    labels.forEach((text,i)=>{
      const first=Math.floor(n*i/labels.length),last=Math.floor(n*(i+1)/labels.length)-1;
      const file=path.join(tmp,'caption'+i+'.txt');
      fs.writeFileSync(file,text);
      chain+=",drawtext=font=sans:fontsize=23:fontcolor=0x172a43:x=(w-tw)/2:y=959:textfile='"+file+"':enable='between(n,"+first+","+last+")'";
    });
  }
  // Both streams are decoded in camera order. Raise output FPS to condense
  // the demonstration without dropping observations or negative outcomes.
  const args=['-nostdin','-v','error','-n','-framerate',rate,'-i',path.join(tmp,'%d.jpg'),
    '-i',source,'-filter_complex_threads','2','-filter_complex',chain,
    '-c:v','libx264','-threads','6','-pix_fmt','yuv420p','-preset','veryfast','-crf','16',
    '-fps_mode','passthrough','-enc_time_base','1:'+rate,
    '-frames:v',String(n),'-movflags','+faststart',output];
  execFileSync('ffmpeg',args,{stdio:'inherit'});
  const count=Number(execFileSync('ffprobe',['-v','error','-select_streams','v:0','-show_entries','stream=nb_frames','-of','csv=p=0',output]));
  assert.equal(count,n);
  const actual=execFileSync('ffprobe',['-v','error','-select_streams','v:0','-show_entries','stream=avg_frame_rate','-of','csv=p=0',output]).toString().trim();
  assert.equal(actual,rate+'/1');
  console.log(output,count);
}

async function main() {
  process.umask(0o077);
  const folder=path.resolve(process.argv[2]);
  const port=Number(process.argv[3]||8767);
  const tmp=fs.mkdtempSync(path.join(os.tmpdir(),'nerva-observer-'));
  const timing=timeline(folder);
  try {
    const box=await render(folder,tmp,'http://127.0.0.1:'+port+'/',timing);
    console.log('guest area',box);
    fs.writeFileSync(path.join(folder,'render.json'),JSON.stringify({box,frames:timing.frames}));
    video(folder,tmp,box,timing,1);
    video(folder,tmp,box,timing,3);
  } finally {fs.rmSync(tmp,{recursive:true,force:true});}
}

module.exports={timeline};
if(require.main===module)main().catch(e=>{console.error(e);process.exit(1);});
