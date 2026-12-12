import {useCallback, useEffect, useRef, useState} from 'react';

const query = new URLSearchParams(location.search);
export const film = query.has('film');
const empty = query.has('empty');
export const colors = ['#09a9c2', '#5159df', '#ec9c06', '#e96045', '#b347b4'];
export const series = ['Sensorik', 'Intern', 'Motorik', 'Hemmend', 'Plastizität'];
export const populations = ['Sensorik', ...Array.from({length: 8}, (_, i) => 'Oktant ' + (i+1)), 'Motorik', 'Aktionskopien'];
export const role = group => group === 0 ? 0 : group === 9 ? 2 : 1;
export const num = n => n == null ? '—' : n.toLocaleString('de-DE', {maximumFractionDigits: 1});
export const seconds = t => t == null ? '—' : (t/1e6).toFixed(2).replace('.', ',') + ' s';
export const stamp = row => row == null ? '' : '/api/frame/' + row.image;
export const spikes = row => row.regions.reduce((a,r) => a+r[0],0);
export const hz = (count, n, header) => n ? count*1e6/(n*header.window_us) : 0;
const indexCache = new Map();
const detailCache = new Map();

async function get(path) {
  const res = await fetch('/api/' + path);
  if (!res.ok) throw Error('Messdaten konnten nicht geladen werden (' + res.status + ')');
  return res.json();
}

function detail(i) {
  if (!detailCache.has(i)) {
    if (detailCache.size >= 24) detailCache.delete(detailCache.keys().next().value);
    detailCache.set(i, get('window/' + i).catch(e => {detailCache.delete(i); throw e;}));
  }
  return detailCache.get(i);
}

let original;
async function load(i, status) {
  const first = Math.max(0, i - 119);
  const ahead = Math.min(status.count - 1, i + 40);
  if (indexCache.size > 420) indexCache.clear();
  let missing = first;
  while (missing <= i && indexCache.has(missing)) missing++;
  const rows = missing > i ? [] : get('range/' + missing + '/' + ahead);
  original ??= get('header').catch(e=>{original=undefined;throw e;});
  const [base, windowData, extra] = await Promise.all([original, detail(i), rows]);
  for (const row of extra) indexCache.set(row.i, row);
  const history = [];
  for (let j = first; j <= i; ++j) history.push(indexCache.get(j));
  const period = base.groups.reduce((a,b) => a+b,0)>10000 ? 200 : 20;
  const offset = base.offset ?? 0;
  const last = i - (offset+i+1)%period;
  const structure = last < 0 ? base.initial : (await detail(last)).structure;
  const structureAt = last < 0 ? (base.structure_at ?? 0) : offset+last+1;
  return {header:base, row:history.at(-1), history, windowData, structure, structureAt};
}

export function useSession() {
  const [status,setStatus] = useState({count:0});
  const [data, setData] = useState(null);
  const [error,setError] = useState('');
  const [mode,setMode] = useState('follow');
  const [speed, setSpeed] = useState(1);
  const [event, setEvent] = useState(null);
  const token = useRef(0);
  const current = useRef(null);
  const latest = useRef(status);
  const seek = useCallback(async (i, state, action = null) => {
    const id = ++token.current;
    try {
      const loaded = i >= 0 ? await load(i,state) : null;
      if (id === token.current) {
        setData(loaded);
        current.current = i;
        setEvent(action);
        setError('');
      }
    } catch (e) {
      if (id === token.current) setError(e.message);
    }
  }, []);
  useEffect(() => {
    if (empty) return;
    let active = true;
    let timer;
    async function poll() {
      try {
        const next = await get('status');
        if (!active) return;
        latest.current=next;
        setStatus(next);
        if (next.count && !film && mode==='follow' && current.current !== next.count-1) {
          await seek(next.count-1, next);
        }
        if (next.completed) return;
      } catch (e) { if (active) setError(e.message); }
      if (active) timer = setTimeout(poll, 350);
    }
    poll();
    return () => {active = false; clearTimeout(timer);};
  }, [seek,mode]);
  const index = data?.row.i ?? -1;
  useEffect(() => {
    if (mode!=='play') return;
    const snapshot=latest.current;
    if (index >= snapshot.count - 1) {
      setMode(snapshot.completed ? 'pause' : 'follow');
      return;
    }
    const next = indexCache.get(index + 1);
    const delay = next ? (next.decided - data.row.decided) / 1000 : snapshot.delay * 1000;
    const h = setTimeout(() => seek(index+1,latest.current), Math.max(1, delay/speed));
    return () => clearTimeout(h);
  }, [mode, index, speed, seek, data]);
  useEffect(() => {
    if (!film || !status.count) return;
    // This export surface changes only the viewer's time cursor.
    window.nervaFrame = (i, annotation) => seek(i, status, annotation);
    return () => {delete window.nervaFrame;};
  }, [status,seek]);
  const playing = mode==='play' || (mode==='follow' && !status.completed);
  function jump(i, autoplay=false) {
    setMode(autoplay ? 'play' : 'pause');
    seek(i,status);
  }
  function toggle() {
    if (playing) {++token.current; setMode('pause');}
    else if (index >= status.count-1 && status.completed) jump(0,true);
    else setMode('play');
  }
  return {status,data,event,error,index,jump,toggle,playing,speed,setSpeed,mode,follow:()=>setMode('follow')};
}
