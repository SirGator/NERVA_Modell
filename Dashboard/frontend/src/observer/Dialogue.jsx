import React, {useEffect, useState} from 'react';

const arms = {
  free: 'Freies Schreiben',
  static: 'Statische Bildtafel',
  interactive: 'Externer KI-Partner',
  mixed: 'Wechsel',
};

function elapsed(t, clock) {
  return ((t-clock)/1e6).toFixed(3).replace('.', ',')+' s';
}

function Turn({turn, clock, finished}) {
  const {request, reply, shown} = turn;
  const source = reply?.fallback ? 'Externer Ersatztext' :
    turn.mode==='external_ad_scaffold' ? 'Externe KI · Auswahl aus Vorgaben' : 'Externe KI · freie Antwort';
  const time = e => <span className={e.after?'late':''}>
    {elapsed(e.t,clock)}{e.after && ' · nach letztem Sensorbild'}
  </span>;
  return <li>
    <div className="speaker"><b>#{turn.id} · NERVA über die VM</b>{time(request)}</div>
    <div className="utterance" dir="auto">{request.text}</div>
    {reply ? <>
      <div className="speaker partner"><b>{source}</b>{time(reply)}</div>
      <div className="utterance" dir="auto">{reply.text}</div>
      <div className="receipt">{shown ? <>Vom Gast bestätigt · {time(shown)}</> :
        finished ? 'Keine Anzeigebestätigung protokolliert' : 'Anzeigebestätigung ausstehend'}</div>
    </> : <div className="receipt">{finished?'Keine Antwort protokolliert':'Antwort ausstehend'}</div>}
  </li>;
}

export default function Dialogue({row, status}) {
  const {arm, auto_send, midpoint} = status.social;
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
        <b>{arms[arm]}{arm==='mixed' && (solo?' · jetzt allein':' · externer KI-Partner')}</b>
        <span>Sensorbild · {elapsed(t,clock)}</span>
      </div>
      <div>{auto_send ? <>Die App gruppiert je {auto_send} Zeichen als Beitrag.</> :
        'Vollständige Tastatur · Die Versuchsleitung schaltet den automatischen Versand zu Beginn aus.'}</div>
      {partner && <div>Die Bestätigung belegt die Annahme zur Anzeige im Gast. Ob das Netz die Antwort wahrgenommen hat, bleibt offen.</div>}
      {solo && <div>Der Verlauf stammt aus der Zeit vor dem externen Wechsel.</div>}
    </div>
    {!partner ? <p>Kein externer Partner. Tastendrücke stehen im Geräteprotokoll und sind im Gast zu sehen.</p> :
      !data ? <p>Lade Dialog …</p> :
      data.error ? <p>Dialogprotokoll fehlt oder ist ungültig.</p> :
      !data.turns.length ? <p>Bis zu diesem Sensorbild wurde keine Nachricht protokolliert.</p> :
      <>
        <ol>{[...data.turns].reverse().map(turn=>
          <Turn key={turn.id} turn={turn} clock={clock} finished={data.end||solo}/>)}</ol>
        {data.truncated && <p>Nur die letzten {data.turns.length} Nachrichtenpaare. Für ältere Einträge zurückspulen.</p>}
      </>}
  </div>;
}
