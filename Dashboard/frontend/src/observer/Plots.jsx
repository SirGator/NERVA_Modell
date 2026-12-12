import React, {useLayoutEffect, useRef} from 'react';
import {Activity} from 'lucide-react';
import {colors, hz, num, series} from './data';

export function Legend({learning=false}) {
  return <div className="legend">{series.slice(0,learning?5:4).map((text,i) =>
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

function stats(entry, header) {
  const size=header.groups;
  const core=size.slice(1,9).reduce((a,b)=>a+b,0);
  const pulses=entry.regions.slice(1,9).reduce((a,b)=>a+b[0],0);
  return [hz(entry.regions[0][0],size[0],header),hz(pulses,core,header),
          hz(entry.regions[9][0],size[9],header),hz(entry.inhibitory,header.inhibitory,header),
          entry.movement];
}

export function Timeline({data}) {
  const paint=(c,w,h)=>{
    const {header,history}=data;
    const values=history.map(r=>stats(r,header));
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
    const marks = Math.min(Math.floor(full/90),6,len);
    for(let i=0; i<=marks; ++i) {
      const j = Math.min(values.length-1,Math.round(len*i/marks));
      const xx=x(j);
      c.beginPath(); c.moveTo(xx,y0); c.lineTo(xx,bottom);c.stroke();
      c.fillStyle='#57687b';c.textAlign='center';
      c.fillText(num(history[j].end/1e6)+' s',xx,h-5);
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
    <div className="heading"><h2><Activity/>Aktivitätsverlauf</h2><Legend learning/></div>
    {data ? <>
      <div className="plot"><Canvas label="Regionale Feuerrate pro Zelle und Summe der absoluten Gewichtsänderungen" paint={paint}/></div>
      <div className="caption"><span>Hz pro Zelle · 50 ms · Simulationszeit</span><span>Σ |Δw| rechts · ungemittelt</span></div>
    </> : <Blank/>}
  </section>;
}
