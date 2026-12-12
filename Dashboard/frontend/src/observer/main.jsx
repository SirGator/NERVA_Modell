import React from 'react';
import {createRoot} from 'react-dom/client';
import {Activity, Monitor, Pause, Play, RotateCw} from 'lucide-react';
import Network from './Network';
import {Timeline} from './Plots';
import {film, hz, num, seconds, stamp, useSession} from './data';
import './observer.css';

function Controls({session}) {
  const {status,index,playing,toggle,mode,speed,setSpeed,follow,jump} = session;
  const active = status.count > 0;
  const live = active && !status.completed;
  const state = !active ? 'Offline' : (live && mode==='follow') ? 'Live' : 'Archiv';
  if (film) return <div className="filmLabel">
    <strong>{status.name}</strong> · {session.event?.external?'Externe Steuerung':
      session.event?.computing?'Berechnung '+session.event.computing+'/'+status.count:'Neuronale Ausgabe'}
    <span>Wiedergabe</span>
  </div>;
  return <div className="controls">
    <button className="square" onClick={()=>jump(0)} disabled={!active} aria-label="Zum Anfang"><RotateCw/></button>
    <button className="square primary" onClick={toggle} disabled={!active}
       aria-label={active&&playing?'Pause':'Abspielen'}>{active&&playing?<Pause/>:<Play/>}</button>
    <input type="range" aria-label="Schritt" min="0" max={Math.max(1,status.count-1)} value={Math.max(index,0)}
      onChange={e=>jump(Math.min(+e.target.value,status.count-1))} disabled={!active} title={index<0?'':(index+1)+' / '+status.count}/>
    <select aria-label="Geschwindigkeit" value={speed} onChange={e=>setSpeed(+e.target.value)}>
      {[.25,.5,1,2,4].map(v=><option key={v} value={v}>{String(v).replace(".",",")}×</option>)}
    </select>
    <button type="button" className={'status '+(state==='Live'?'live':'')} disabled={!live}
      onClick={follow} title={live?'Aktuellen Zeitpunkt anzeigen':'Wiedergabestatus'}><i/>{state}</button>
  </div>;
}

function Summary({data,status,event}) {
  const {row,header} = data??{};
  const values = {
    Neuronen:header?num(header.groups.reduce((a,b)=>a+b,0)):'—',
    Synapsen:num(row?.synapses), Aktiv:num(row?.active),
    'Spikes/s':row?num(hz(row.spikes,1,header)):'—',
    Simulation:seconds(row?.end),
    [event?.computing?'Letzte Messung':'Laufzeit']:seconds(event?.computing?
      (row?row.decided-status.clock:null):event?.elapsed??(row?row.decided-status.clock:null)),
    Seed:num(status.config?.seed),
  };
  return <section aria-label="Messwerte" className="summary">
    {Object.entries(values).map(([label,v])=><div key={label}><strong>{v}</strong><span>{label}</span></div>)}
  </section>;
}

const labels = {up:'Hoch',down:'Runter',left:'Links',right:'Rechts',ret:'Enter',esc:'Esc',backspace:'Rücktaste',spc:'Leerzeichen'};
const pointer = {up:'Maus ↑',down:'Maus ↓',left:'Maus ←',right:'Maus →',ret:'Linksklick',esc:'Rechtsklick',backspace:'Scrollen ↓'};
const desktop = {...labels,kp_4:pointer.left,kp_6:pointer.right,kp_8:pointer.up,kp_2:pointer.down,
  kp_5:pointer.ret,kp_decimal:pointer.esc,kp_7:'Scrollen ↑',kp_1:'Scrollen ↓'};
function Camera({data,event,status}) {
  const row = data?.row;
  const keys = event?.codes??row?.sent??row?.keys??[];
  const mapping = status.mode==='pointer' ? pointer : status.mode?.startsWith('desktop') ? desktop : labels;
  const name = keys.map(k=>mapping[k]??k).join(' + ') || 'Ruhe';
  const origin = status.mode==='desktop-peak'?'Neuronal mit Gerätefilter':'Neuronal';
  const action = event?.external ? 'Extern · '+event.external :
    event?.computing?(row?'Letzte Ausgabe · '+name:'Erste Messung läuft'):row?origin+' · '+name:'Aktion —';
  return <section className="camera">
    <div className="heading"><h2><Monitor/>Debian 13</h2><strong title={action}>{action}</strong></div>
    <div className="screen">
      {!film && row && <img alt="Letzte tatsächliche Eingabe aus QEMU" src={stamp(row)}/>}
      {!film && !row && <div><Monitor/>Warte auf Messdaten</div>}
    </div>
    {row && <div className="caption">
      <span>{event?.external?'Netz pausiert · letzter Messwert':(status.social&&!film?'Lernraum':status.task??row.app)+' · '+(row.i+1)+'/'+status.count}</span>
      <span>{status.config.resolution}² {status.config.rgb?'RGB':'Grau'} · {status.mode} · {status.config.coding} · {status.config.plastic?'plastisch':'fixiert'}</span>
    </div>}
  </section>;
}

function Footer({data,event}) {
  const r=data?.row;
  const s=r?.system;
  const value=(k, unit)=>s?.[k]==null?'—':num(s[k])+' '+unit;
  return <footer>
    <div className="resources">
      <span title="Modellprozess, 100 % pro Kern">CPU <b>{value('cpu','%')}</b></span>
      <span title={s?.source??'Gerät'}>GPU <b>{value('gpu','%')}</b></span>
      <span title="Modellprozess, RSS">RAM <b>{value('ram','MiB')}</b></span>
      <span title="Gesamtes Gerät">VRAM <b>{value('vram','MiB')}</b></span>
    </div>
    <div className="note">{event?.note??(r?
      <>Synapsen <b>+{num(r.formed)} / −{num(r.removed)}</b> · stärker {num(r.increase)} · schwächer {num(r.decrease)} · Homöostase {num(r.homeostasis)}</>:
      <><b>Messhinweise</b> · Warte auf Messdaten</>)}</div>
  </footer>;
}

function App() {
  const s=useSession();
  const [group,setGroup]=React.useState(-1);
  return <main className={s.data||s.event?'loaded':''} data-step={s.index} data-export={s.event?.id??''}>
    <header>
      <h1><span><Activity aria-hidden/>NERVA</span>Netzbeobachtung</h1>
      <Controls session={s}/>
    </header>
    {s.error && <div role="alert">{s.error}</div>}
    <Summary {...s}/>
    <div className="mainGrid">
      <Camera {...s}/>
      <Network data={s.data} status={s.status} group={group} setGroup={setGroup}/>
    </div>
    <Timeline data={s.data} group={group}/>
    <Footer {...s}/>
  </main>;
}

createRoot(document.getElementById('root')).render(<App/>);
