import React, {useLayoutEffect, useRef, useState} from 'react';
import {Activity} from 'lucide-react';
import {colors, film, hz, num, populations, series} from './data';
import {DetailPlots} from './DetailPlots';

export function Legend({learning=false,entries=series}) {
  return <div className="legend">{entries.slice(0,learning?5:4).map((text,i) =>
    <span key={text}><i style={{background:colors[i]}}/>{text}</span>)}</div>;
}

export function Blank() {
  return <div className="blank"><span>Hz</span>Warte auf Messdaten</div>;
}

export function Canvas({paint, label, onClick}) {
  const ref = useRef(null);
  useLayoutEffect(() => {
    const canvas=ref.current;
    const draw=()=>{
      const {width:w, height:h} = canvas.getBoundingClientRect();
      if (w < 1 || h < 1) return;
      const scale = Math.min(2,window.devicePixelRatio || 1);
      canvas.width = Math.round(w * scale);
      canvas.height = Math.round(h * scale);
      const c = canvas.getContext('2d');
      c.scale(scale,scale);
      c.font = Math.max(10,Math.min(15, w/65)) + 'px system-ui, sans-serif';
      c.lineJoin='round';
      c.lineCap='round';
      paint(c,w,h);
    };
    draw();
    const observer = new ResizeObserver(draw);
    observer.observe(canvas);
    return () => observer.disconnect();
  },[paint]);
  return <canvas aria-label={label} ref={ref} onClick={onClick}/>;
}

function stats(entry, header, types, group) {
  const size=header.groups;
  if(types) {
    const total=size.reduce((a,b)=>a+b,0);
    return [hz(entry.spikes,total,header),hz(entry.spikes-entry.inhibitory,total-header.inhibitory,header),
      hz(entry.regions[group][0],size[group],header),hz(entry.inhibitory,header.inhibitory,header),
      entry.movement];
  }
  const core=size.slice(1,9).reduce((a,b)=>a+b,0);
  const pulses=entry.regions.slice(1,9).reduce((a,b)=>a+b[0],0);
  return [hz(entry.regions[0][0],size[0],header),hz(pulses,core,header),
          hz(entry.regions[9][0],size[9],header),hz(entry.inhibitory,header.inhibitory,header),
          entry.movement];
}

export function Timeline({data,group}) {
  const [mode,setMode]=useState('rates');
  const focus=group<0?9:group;
  const types=mode==='types';
  const detail=mode==='raster'||mode==='frequency';
  const entries=types?['Gesamt','Erregend',populations[focus],'Hemmend','Plastizität']:series;
  const paint=(c,w,h)=>{
    const {header,history}=data;
    const values=history.map(r=>stats(r,header,types,focus));
    const max=Math.max(10,Math.ceil(Math.max(...values.flatMap(v=>v.slice(0,4))) / 10)*10);
    const change=Math.max(0.01,...values.map(v=>v[4]));
    const x0=50, y0=12, full=w-106, bottom=h-25, intervals=4;
    const len=Math.max(1,values.length-1);
    const x=i=>x0+i*full/len;
    c.lineWidth=1;
    c.textAlign='right';
    for(let i=0;i<=intervals;i++) {
      const y=bottom-i*(bottom-y0)/intervals;
      c.strokeStyle='#d2dbe4';
      c.beginPath();c.moveTo(x0,y);c.lineTo(x0+full,y);c.stroke();
      c.fillStyle='#44556b';c.fillText(num(max*i/intervals),x0-6,y+4);
      c.textAlign='left'; c.fillStyle='#99349b';
      c.fillText(num(change*i/intervals),x0+full+6,y+4);
      c.textAlign='right';
    }
    const marks = values.length===1 ? 0 : Math.max(1,Math.min(Math.floor(full/104),6,len));
    for(let i=0; i<=marks; ++i) {
      const j = Math.min(values.length-1,Math.round(len*i/Math.max(1,marks)));
      const xx=x(j);
      c.beginPath(); c.moveTo(xx,y0); c.lineTo(xx,bottom);c.stroke();
      c.fillStyle='#57687b';c.textAlign='center';
      c.fillText((history[j].end/1e6).toFixed(2).replace('.',',')+' s',xx,h-5);
    }
    history.forEach((v,i)=>{
      if(i && v.phase!==history[i-1].phase) {
        c.fillStyle='#df6a36';c.fillRect(x(i)-1,y0,2,bottom-y0);
        c.textAlign='right';c.fillText(v.app,x(i)-4,y0+10);
      }
    });
    for(let k=4;k>=0;k--) {
      c.beginPath();c.strokeStyle=colors[k];c.lineWidth=k===4?1.5:2;
      if(k===4)c.setLineDash([4,3]);
      values.forEach((v,i)=>{
        const y=bottom-v[k]/(k===4?change:max)*(bottom-y0);
        c.lineTo(x(i),y);
        if(i===values.length-1) {
          c.save(); c.fillStyle=colors[k]; c.fillRect(x(i)-2,y-2,4,4); c.restore();
        }
      });
      c.stroke(); c.setLineDash([]);
    }
  };
  return <section className="timeline">
    <div className="heading"><h2><Activity/>Aktivitätsverlauf</h2>
      {data && !film && <select aria-label="Zeitdiagramm" value={mode} onChange={e=>setMode(e.target.value)}>
        <option value="rates">Populationen</option><option value="types">Zelltypen</option>
        <option value="raster">Spikeraster</option><option value="frequency">Spektrum</option>
      </select>}
      {mode!=='frequency' && <Legend learning={mode!=='raster'} entries={entries}/>}
    </div>
    {data ? detail ? <DetailPlots data={data} group={group} mode={mode} Canvas={Canvas}/> : <>
      <div className="plot"><Canvas label="Regionale Feuerrate pro Zelle und Summe der absoluten Gewichtsänderungen" paint={paint}/></div>
      <div className="caption"><span>Hz pro Zelle · 50 ms · Simulationszeit</span><span>Σ |Δw| rechts · ungemittelt</span></div>
    </> : <Blank/>}
  </section>;
}
