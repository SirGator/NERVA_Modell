import React, {useEffect, useState} from 'react';

const stages = {
  demo: 'Das Beispiel folgt einer festen Reihenfolge, unabhängig vom Beitrag.',
  compare: 'Das Labor vergleicht die Anzahl der A und D im Beitrag.',
  repeat: 'Wieder ungleiche Mengen. Das Labor hebt die größere Gruppe hervor.',
  vary: 'Wieder gleiche Mengen. Das Labor fragt nach einer anderen Anordnung.',
  contradiction: 'Absichtliche Falschaussage des Labors. Die Mengen stimmen, das Urteil zur Gleichheit ist umgekehrt.',
  revision: 'Das Labor kehrt zum richtigen Vergleich zurück und bittet um Prüfung früherer Aussagen.',
};

function roomLabel(arm, teaching, solo, model) {
  if (arm==='free') return 'Freies Schreiben';
  if (arm==='static') return 'Statische Bildtafel';
  if (solo) return 'Wechsel · jetzt allein';
  if (teaching==='demo') return 'Vorbereitete Bildkarten · ohne KI';
  if (teaching==='human') return 'Menschliche Lehrkraft';
  if (['correct','combined','conflict'].includes(teaching)) return 'Das Labor gibt Texte vor · '+model+' wählt';
  return arm==='mixed'?'Wechsel · externer KI-Partner':'Externer KI-Partner';
}

function elapsed(t, clock) {
  return ((t-clock)/1e6).toFixed(3).replace('.', ',')+' s';
}

function Turn({turn, clock, finished, model}) {
  const {request, reply, shown, display} = turn;
  const sources = {
    demo:'Bildkarte aus dem Labor · ohne KI',
    human:'Menschliche Lehrkraft',
    selection:model+' · Auswahl aus Labortexten',
    free:model+' · freie Antwort',
    fallback:'Externer Ersatztext',
  };
  const time = e => <span className={e.after?'late':''}>
    {elapsed(e.t,clock)}{e.after && ' · nach letztem Sensorbild'}
  </span>;
  return <li>
    <div className="speaker"><b>#{turn.id} · NERVA über die VM</b>{time(request)}</div>
    <div className="utterance" dir="auto">{request.text}</div>
    {reply ? <>
      <div className="speaker partner"><b>{sources[reply.source]}</b>{time(reply)}</div>
      {stages[reply.stage] && <div className="receipt">
        <span className={reply.stage==='contradiction'?'late':''}>{stages[reply.stage]}</span>
      </div>}
      <div className="utterance" dir="auto">{reply.text}</div>
      <div className="receipt">{shown ? <>Vom Gast bestätigt · {time(shown)}</> :
        finished ? 'Keine Anzeigebestätigung protokolliert' : 'Anzeigebestätigung ausstehend'}</div>
      {display && <div className="receipt">Antwortfeld erstmals im Sensorbild · Schritt {display.step+1} · {time(display)}</div>}
      {display===null && <div className="receipt">Kein eindeutiger Bildnachweis bis zum Ende.</div>}
    </> : <div className="receipt">{finished?'Keine Antwort protokolliert':'Antwort ausstehend'}</div>}
  </li>;
}

export default function Dialogue({row, status}) {
  const {arm, auto_send, midpoint, teaching} = status.social;
  const model = /^qwen/i.test(status.social.model)?'Qwen':'Externe KI';
  const {clock, completed} = status;
  const {i, t} = row;
  const partner = arm==='interactive' || arm==='mixed';
  const solo = arm==='mixed' && i>=midpoint;
  const [snapshot, setSnapshot] = useState(null);
  useEffect(()=>{
    if (!partner) return;
    const controller = new AbortController();
    async function read() {
      try {
        const response = await fetch('/api/dialogue/'+i, {signal:controller.signal});
        if (!response.ok) throw Error();
        const data = await response.json();
        if (data.step!==i || data.at!==t || !Array.isArray(data.turns)) throw Error();
        if (!controller.signal.aborted) setSnapshot(data);
      } catch {
        if (!controller.signal.aborted) setSnapshot({step:i, at:t, error:true});
      }
    }
    read();
    return ()=>controller.abort();
  }, [partner, i, t, completed]);
  // A backwards seek must hide later messages even before the next fetch resolves.
  const data = snapshot?.step===i && snapshot.at===t ? snapshot : null;
  return <div className="scroll dialogue" role="region" aria-label="Dialogprotokoll" tabIndex={0}>
    <div className="dialogueInfo">
      <div className="speaker">
        <b>{roomLabel(arm,teaching,solo,model)}</b>
        <span>Sensorbild · {elapsed(t,clock)}</span>
      </div>
      <div>{auto_send ? <>Die App gruppiert je {auto_send} Zeichen als Beitrag.</> :
        'Vollständige Tastatur · Die Versuchsleitung schaltet den automatischen Versand zu Beginn aus.'}</div>
      {partner && <div>Der Gast bestätigt die Annahme zur Anzeige. Ob das Netz die Antwort wahrgenommen oder verstanden hat, bleibt offen.</div>}
      {solo && <div>Der Verlauf stammt aus der Zeit vor dem externen Wechsel.</div>}
    </div>
    {!partner ? <p>Kein externer Partner. Tastendrücke stehen im Geräteprotokoll und sind im Gast zu sehen.</p> :
      !data ? <p>Lade Dialog …</p> :
      data.error ? <p>Dialogprotokoll fehlt oder ist ungültig.</p> :
      !data.turns.length ? <p>Bis zu diesem Sensorbild wurde keine Nachricht protokolliert.</p> :
      <>
        <ol>{[...data.turns].reverse().map(turn=>
          <Turn key={turn.id} turn={turn} clock={clock} finished={data.end||solo} model={model}/>)}</ol>
        {data.truncated && <p>Nur die letzten {data.turns.length} Nachrichtenpaare. Für ältere Einträge zurückspulen.</p>}
      </>}
  </div>;
}
