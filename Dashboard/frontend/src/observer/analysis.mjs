// Spectrum of measured bin rates. No smoothing, interpolation or padding.
export function amplitudes(values, binUs) {
  const n=values.length;
  const mean=values.reduce((sum,v)=>sum+v,0)/n;
  const bins=[];
  for (let k=1; k<=Math.floor(n/2); k++) {
    const angle=2*Math.PI*k/n;
    const dx=Math.cos(angle), dy=Math.sin(angle);
    let x=1, y=0, real=0, imag=0;
    for (const v of values) {
      real+=(v-mean)*x;
      imag-=(v-mean)*y;
      const previous=x;
      x=x*dx-y*dy;
      y=previous*dy+y*dx;
    }
    const scale=(k*2===n?1:2)/n;
    bins.push([k*1e6/(n*binUs),Math.hypot(real,imag)*scale]);
  }
  return bins;
}

export function spectrum({history,header},group) {
  const ids=group<0 ? header.groups.map((_,i)=>i) : [group];
  const count=ids.reduce((sum,i)=>sum+header.groups[i],0);
  if (!count) return [];
  const values=history.flatMap(r=>r.regions[0][4].map((_,k)=>
    ids.reduce((sum,i)=>sum+r.regions[i][4][k],0)*1e6/(header.bin_us*count)));
  return amplitudes(values,header.bin_us);
}
