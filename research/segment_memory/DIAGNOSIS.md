# Welcher Teil der Hierarchie muss noch gelernt werden?

Zusatzanalyse nach Sichtung der Ergebnisse von [JOIN](JOIN.md).
Alle gelernten Gewichte und Entscheidungen bleiben eingefroren.

* Die gleiche Gruppierung der äußeren Angaben an den exakten Speicher
  und an den rekursiven Leser geben. Beim Leser die maximale Zahl
  der Absichtsebenen nacheinander auf eins, zwei, drei und das
  Trainingsmaximum setzen. Die größte Tiefe muss die bereits
  gespeicherten Bäume exakt wiedergeben.
* Gesondert zählen, wie häufig der Leser einen eingebetteten
  Auftrag vollständig trifft, wenn **mindestens ein direktes Kind**
  samt Wörtern im gesamten Unterricht an keiner inneren Stelle
  vorkommt. Der Speicher mit vollständigen Teilbäumen kann dort
  keinen Treffer liefern. Für eine strengere Teilmenge die
  übliche Trennung nach neuen Wortgruppen ergänzen.
* Neue Baumformen zusätzlich aufteilen. Bei einer neuen Kombination
  muss jede lokale Regel im Unterricht vorkommen. Eine Regel
  besteht aus einer Absicht und der Multimenge ihrer Rollen mit
  den unmittelbar folgenden Absichtsnamen oder einem Blattzeichen.
  Für die übrigen Fälle fehlt mindestens eine solche Regel.
  Wörter spielen bei diesem Vergleich keine Rolle.
* Diagnose mit vorgegebenen **äußeren** Zielmarkierungen.
  Nur Hauptabsicht und Wortbereiche aus der flachen Annotation
  einsetzen. Die Gruppierung und die innere Auswertung bleiben
  gelernt. Vergleichen, welche konkreten Erfolge dazukommen und
  welche verschwinden. Diese Intervention ist keine Anwendungsleistung
  und keine zwingende Obergrenze. Beide Annotationen können abweichen.

Der Vergleich verwendet denselben bekannten deutschen MTOP-Test.
Es werden weder Gewichte noch Schwellen daraus ausgewählt.

Nach diesem ersten Vergleich die Intervention in zwei Einzelschritte
aufteilen. Einmal nur die Hauptabsicht vorgeben, einmal nur die
äußeren Wortbereiche einschließlich ihrer Rollen. Das jeweils andere
Merkmal bleibt auf seiner ursprünglichen Vorhersage. Die äußeren
Leser werden dabei nicht neu aufgerufen. Beide Varianten verwenden
dieselbe gelernte Gruppierung und rekursive Verarbeitung. Die
Ergebnisänderungen können sich überschneiden oder voneinander
abhängen.
