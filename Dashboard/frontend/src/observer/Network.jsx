import React, {useMemo, useRef, useState} from 'react';
import {Blank, Canvas, Legend} from './Plots';
import {colors, film, hz, num, populations, role} from './data';
import Dialogue from './Dialogue';

const tabs = ['Aktivität','Struktur','Wege','Zelle'];
const cuts = ['Alle Tiefen','Hinten','Mitte','Vorne'];
const name = (g) => populations[g];

function useProjection(header, group, cut) {
  return useMemo(()=>{
    if(!header) return [];
    const families = [0,1,2,3];
    const limits = families.map(()=>[Infinity,-Infinity,Infinity,-Infinity]);
    const cloud = header.cells.map(cell=>{
      const [id,g,x,y,z,negative]=cell;
      const family=g===10?3:role(g);
      const u=x+z*0.36, v=y-z*0.28;
      const bounds=limits[family];
      bounds[0]=Math.min(bounds[0],u);bounds[1]=Math.max(bounds[1],u);
      bounds[2]=Math.min(bounds[2],v);bounds[3]=Math.max(bounds[3],v);
      return {id,g,z,u,v,negative,family};
    });
    const depth = Math.max(0.01,...cloud.filter(p=>p.family===1).map(p=>Math.abs(p.z)));
    const scale=(v,a,b)=>a===b ? 0.5 : (v-a)/(b-a);
    return cloud.filter(p=>{
      if(group>=0 && p.g!==group) return false;
      if(cut===0) return true;
      return (p.z < -depth/3 ? 1 : p.z <= depth/3 ? 2 : 3)===cut;
    }).map(p=>{
      const [u0,u1,v0,v1]=limits[p.family];
      const horizontal=group>=0 ? [0.07,0.86] : [[0.04,0.22],[0.33,0.40],[0.91,0],[0.815,0]][p.family];
      const row=p.family>=2 ? scale(p.u,u0,u1) : scale(p.v,v0,v1);
      return {...p,x:horizontal[0]+horizontal[1]*scale(p.u,u0,u1), y:0.1+0.78*row};
    });
  },[header,group,cut]);
}

function SpatialMap({data, group, cut, structural, pick}) {
  const {header,windowData,structure}=data;
  const points=useProjection(header,group,cut);
  const hits=useRef([]);
  const paint=(c,w,h)=>{
    const byId = new Map();
    for(const [,id] of windowData.events) byId.set(id,(byId.get(id)??0)+1);
    const positions=new Map();
    const base=Math.min(w/600,h/230);
    const scale=Math.max(0.7,Math.min(base,1.4));
    for (const p of points) positions.set(p.id,{...p,xx:w*p.x,yy:h*p.y});
    hits.current = [...positions.values()];
    const sampled=header.cells.length < header.groups.reduce((a,b)=>a+b,0);
    if (structural && !sampled) {
      c.lineWidth=0.6;
      for(const [,a,b,weight] of structure.edges) {
        const u=positions.get(a),v=positions.get(b);
        if (!u||!v)continue;
        c.globalAlpha=Math.min(.38,.035+weight*.18);
        c.strokeStyle=u.negative?'#fb5134':'#345283';
        c.beginPath();c.moveTo(u.xx,u.yy); c.lineTo(v.xx,v.yy); c.stroke();
      }
    } else if(group<0) {
      // In large samples almost no individual edges have two sampled endpoints.
      // Route aggregates keep every measured inter-regional pair visible.
      const centers=header.groups.map(()=>[0,0,0]);
      for(const p of positions.values()) {
        const r=centers[p.g]; r[0]+=p.xx;r[1]+=p.yy;r[2]++;
      }
      const routes = structural ? structure.routes.map(([count],key)=>[key,count]) : windowData.traffic;
      for(const [key,total] of routes) {
        if (!total) continue;
        const i=Math.floor(key/11), j=key%11, a=centers[i],b=centers[j];
        if(!a[2]||!b[2]||i===j)continue;
        const x=a[0]/a[2], y=a[1]/a[2], u=b[0]/b[2], v=b[1]/b[2];
        c.globalAlpha=0.12+Math.min(0.32,Math.log1p(total)/24);
        c.strokeStyle=colors[role(i)];c.lineWidth=0.45+Math.log1p(total)*.22;
        c.beginPath();c.moveTo(x,y);c.quadraticCurveTo((x+u)/2-(v-y)*.12,(y+v)/2+(u-x)*.12,u,v);c.stroke();
      }
    }
    for (const p of positions.values()) {
      const rate=byId.get(p.id)??0;
      const r=(p.family>=2?5:structural?2.45:rate?Math.min(4,2+rate*.32):1.8)*scale;
      c.globalAlpha=structural?.85:rate?Math.min(1,.55+rate*.12):.28;
      c.fillStyle=p.negative?colors[3]:p.family===3?'#657d96':colors[role(p.g)];
      c.beginPath();c.arc(p.xx,p.yy,r,0,2*Math.PI);c.fill();
    }
    c.globalAlpha=1;
    c.font='600 '+Math.max(10, Math.min(15, w/48))+'px system-ui'; c.fillStyle='#37465d';c.textAlign='center';
    if(group<0 && w>320) {
      for (const [label,x] of [['Sensorik',.15],['Intern',.53],['Kopie',.805],['Motorik',.935]]) c.fillText(label,w*x,h-4);
    }
    if(!points.length) c.fillText('Keine Zellen in diesem Schnitt',w/2,h/2);
  };
  function choose(e) {
    const rect=e.currentTarget.getBoundingClientRect();
    let distance=Infinity,id=null;
    for(const p of hits.current) {
      const d=(p.xx-e.clientX+rect.left)**2+(p.yy-e.clientY+rect.top)**2;
      if(d<distance) {distance=d;id=p.id;}
    }
    if(id!==null)pick(id);
  }
  return <div className="spatial">
    <div className="plot grid"><Canvas paint={paint} label="Projektion der Zellpositionen nach Population" onClick={choose}/></div>
    {structural ? <div className="caption">
      <span>Stand {data.structureAt} · {num(structure.synapses)} Synapsen</span>
      <span>{header.cells.length<header.groups.reduce((a,b)=>a+b,0)?
        'Zwischen Regionen · Kanten aggregiert':num(structure.edges.length)+' Kanten vor Filter'}</span>
    </div> : <Rates data={data} group={group}/>}
    <div className="caption data-note">
      <span>{num(points.length)} Zellen · Projektion je Population</span>
      <span>{structural?(header.cells.length<header.groups.reduce((a,b)=>a+b,0)?
        'Linien nach Kantenzahl':'Rot hemmt · Gewicht als Deckkraft'):windowData.omitted ? num(windowData.omitted)+' Spikes nur aggregiert':'Spikes · 10 × 5 ms · Linien nach Ankünften'}</span>
    </div>
  </div>;
}

function Rates({data,group}) {
  const {header,row}=data;
  const groups = group<0 ? [[0],[1,2,3,4,5,6,7,8],[9],[10]] : [[group]];
  return <div className="rates">{groups.map(ids=>{
    const i=ids[0], n=ids.reduce((sum,g)=>sum+header.groups[g],0);
    const rate=hz(ids.reduce((s,g)=>s+row.regions[g][0],0),n,header);
    const bins=row.regions[0][4].map((_,k)=>ids.reduce((s,g)=>s+row.regions[g][4][k],0));
    return <div className="rate" key={i}>
      <div>{ids.length>1?'Intern':name(i)} <b>{n?num(rate):'—'} Hz</b></div>
      <div className="bins" title="MEG-inspiriert · 10 × 5 ms, Spikes pro Zelle und Zeitfenster">
        {bins.map((v,k)=><i key={k} title={k*5+'–'+(k+1)*5+' ms · '+v+' Spikes'}
          style={{background:i===10?'#657d96':colors[role(i)],opacity:n ? Math.min(1,v/n):0}}/>)}
      </div>
    </div>;
  })}</div>;
}

function correlation(history, a,b) {
  const n=history.length;
  const pairs=history.map(r=>[r.regions[a][0],r.regions[b][0]]);
  const x=pairs.reduce((s,p)=>s+p[0],0)/n,y=pairs.reduce((s,p)=>s+p[1],0)/n;
  const cov=pairs.reduce((s,p)=>s+(p[0]-x)*(p[1]-y),0);
  const vx=pairs.reduce((s,p)=>s+(p[0]-x)**2,0),vy=pairs.reduce((s,p)=>s+(p[1]-y)**2,0);
  return vx && vy ? (cov/Math.sqrt(vx*vy)).toFixed(2):'—';
}

function Routes({data, group}) {
  const arrivals = new Map(data.windowData.traffic.map(([key,...details])=>[key,details]));
  const rows=data.structure.routes.map(([count,inhibitory,weight],key)=>({
    key,count,inhibitory,weight,a:Math.floor(key/11),b:key%11,
    change:count-data.header.initial.routes[key][0],traffic:arrivals.get(key)??[0,0,0],
  })).filter(p=>(p.count||p.change||p.traffic[0])&&(group<0||p.a===group||p.b===group)).sort((a,b)=>b.traffic[0]-a.traffic[0]);
  return <div className="scroll">
    <p>Struktur bei Schritt {data.structureAt} · Δ seit Schritt {data.header.structure_at??0} · Ankünfte und Amplituden im aktuellen Fenster · Korrelation über {data.history.length} Fenster, ohne Kausalaussage</p>
    <table><thead><tr>{['Von','Nach','Kanten','Δ','Hemmend','Σ w','Ankünfte','Σ +','Σ −','r'].map(x=><th key={x}>{x}</th>)}</tr></thead>
    <tbody>{rows.map(p=><tr key={p.key}><td>{name(p.a)}</td><td>{name(p.b)}</td>
      <td>{num(p.count)}</td><td>{num(p.change)}</td><td>{num(p.inhibitory)}</td><td>{num(p.weight)}</td>
      <td><b>{num(p.traffic[0])}</b></td><td>{num(p.traffic[1])}</td><td>{num(p.traffic[2])}</td>
      <td>{correlation(data.history,p.a,p.b)}</td></tr>)}</tbody></table>
  </div>;
}

function Cell({data, selected, group, setCell}) {
  const options=data.header.cells.filter(c=>group<0||c[1]===group);
  if(!options.length) return <p>Keine Stichprobe in dieser Region</p>;
  const cell=options.find(c=>c[0]===selected)??options[0];
  const i=data.header.cells.indexOf(cell);
  const [v,threshold,current,drive,spikes]=data.windowData.state[i];
  const events=data.windowData.events.filter(e=>e[1]===cell[0]).map(e=>num(e[0])+' µs');
  return <div className="scroll">
    <label>Zell-ID <select value={cell[0]} onChange={e=>setCell(+e.target.value)}>
      {options.map(c=><option key={c[0]} value={c[0]}>{c[0]} · {name(c[1])}</option>)}
    </select></label>
    <dl>{Object.entries({
      Polarität:cell[5]?'hemmend':'erregend', 'Position x / y / z':cell.slice(2,5).map(x=>x.toFixed(3)).join(' / '),
      Membranpotenzial:v, Schwelle:threshold, Eigenstrom:current, Strukturtrieb:drive, 'Spikes gesamt':spikes,
      'Emissionen im Fenster':events.join(', ')||(data.windowData.omitted?'unvollständig':'keine')
    }).map(([k,value])=><div key={k}><dt>{k}</dt><dd>{value}</dd></div>)}</dl>
  </div>;
}

export default function Network({data,status,group,setGroup}) {
  const [tab,setTab]=useState(0);
  const [cut,setCut]=useState(0);
  const [cell,setCell]=useState(0);
  const classroom = !film && status.social;
  const views = classroom ? [...tabs, 'Dialog'] : tabs;
  const dialog = classroom && tab===tabs.length;
  function pick(id) {setCell(id);setTab(3);}
  return <section className={classroom?'network classroom':'network'}>
    <div className="heading"><h2>{dialog?'Lernraum':'Netzwerk'}</h2>
      <nav aria-label="Messansicht">{views.map((label,i)=><button type="button" className={tab===i?'current':''}
        aria-pressed={tab===i} key={label} onClick={()=>setTab(i)}>{label}</button>)}</nav>
    </div>
    {!dialog && <div className="filters">
      <select aria-label="Region" value={group} onChange={e=>setGroup(+e.target.value)}>
        <option value="-1">Alle Regionen</option>
        {populations.map((label,i)=><option value={i} key={label}>{label}</option>)}
      </select>
      {tab===1 ? <select aria-label="Tiefenschnitt" value={cut} onChange={e=>setCut(+e.target.value)}>
        {cuts.map((label,i)=><option key={label} value={i}>{label}</option>)}</select>:<Legend/>}
    </div>}
    {!data?<Blank/>:dialog?<Dialogue row={data.row} status={status}/>:
      tab<2?<SpatialMap data={data} structural={tab===1} group={group} cut={tab===1?cut:0} pick={pick}/>:
      tab===2?<Routes data={data} group={group}/>:<Cell data={data} selected={cell} setCell={setCell} group={group}/>}
  </section>;
}
