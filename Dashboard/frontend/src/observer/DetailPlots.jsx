import React, {useMemo} from 'react';
import {colors, num, populations, role} from './data';
import {spectrum} from './analysis.mjs';

export function DetailPlots({data,group,mode,Canvas}) {
  const {header,windowData,row}=data;
  const cells=useMemo(()=>header.cells.filter(cell=>group<0||cell[1]===group),[header,group]);
  const raster=mode==='raster';
  const bins=useMemo(()=>raster?[]:spectrum(data,group),[data,raster,group]);
  const max=raster ? cells.length : Math.max(1,...bins.map(b=>b[1]));
  const name=group<0?'Gesamtnetz':populations[group];
  const info=raster
    ? num(cells.length)+' Zellzeilen · '+num(windowData.omitted)+' Spikes nur aggregiert'
    : '5-ms-Bins · Mittelwert abgezogen · Δf '+num(bins[0]?.[0])+' Hz';
  const label=raster?'Einzelspikes nach Zell-ID im aktuellen Fenster':'Einseitiges Amplitudenspektrum der Feuerrate';
  const paint=(c,w,h)=>{
    const x0=50, top=12, full=w-84, bottom=h-25;
    const xmax=raster ? header.window_us/1000 : 5e5/header.bin_us;
    const x=v=>x0+full*v/xmax;
    const y=v=>bottom-(bottom-top)*v/max;
    if(!max || (!raster && !bins.length)) {
      c.fillStyle='#44556b';c.textAlign='center';c.fillText('Keine Messwerte',w/2,h/2);
      return;
    }
    c.strokeStyle='#d2dbe4';c.fillStyle='#44556b';
    const steps=w>490 ? 10 : 2;
    for(let i=0;i<=steps;i++) {
      const t=xmax*i/steps;
      c.beginPath();c.moveTo(x(t),top);c.lineTo(x(t),bottom);c.stroke();
      c.textAlign='center';c.fillText(num(t)+(raster?' ms':' Hz'),x(t),h-5);
    }
    const marks=raster?Math.min(4,cells.length-1):4;
    for(let i=0;i<=marks;i++) {
      const index=Math.round((cells.length-1)*i/Math.max(1,marks));
      const v=raster?index+.5:max*i/marks;
      c.beginPath();c.moveTo(x0,y(v));c.lineTo(x0+full,y(v));c.stroke();
      c.textAlign='right';c.fillText(raster?String(cells[index][0]):num(v),x0-6,y(v)+4);
    }
    if (raster) {
      const order=new Map(cells.map((cell,i)=>[cell[0],i]));
      for(const [t,id] of windowData.events) {
        const i=order.get(id);
        if(i==null)continue;
        const cell=cells[i];
        c.fillStyle=cell[5]?colors[3]:cell[1]===10?'#657d96':colors[role(cell[1])];
        const size=Math.max(1,Math.min(9,(bottom-top)/max*.7));
        c.fillRect(x((t-row.start)/1000),y(i+.5)-size/2,1.8,size);
      }
    } else {
      c.fillStyle=colors[group<0?1:role(group)];
      for (const [frequency,value] of bins) {
        const width=Math.max(1,Math.min(10,full/bins.length*.72));
        c.fillRect(x(frequency)-width/2,y(value),width,bottom-y(value));
      }
    }
  };
  return <>
    <div className="plot"><Canvas label={label} paint={paint}/></div>
    <div className="caption"><span>{name} · {raster?'Zell-ID · seit Fensterbeginn':'Amplitude in Hz je Zelle'}</span><span>{info}</span></div>
  </>;
}
