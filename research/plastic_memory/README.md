# Wie lange sollte NERVA einer neuen Erfahrung widerstehen?

Wenn vier Mal dasselbe passiert und anschließend zweimal das Gegenteil,
ist offen, ob eine Störung oder eine neue Regel dahintersteckt. In
diesem Versuch entscheidet die Vorgeschichte jeder einzelnen Synapse,
wie stark sie sich beim nächsten Widerspruch ändern lässt.

**Der deutlichste Nutzen kam aus der Verteilung der Lernraten.**
Einzelne Merkmale langsam und ihre Kombinationen schneller zu lernen
hob die mittlere Trefferquote in der zweiten Messreihe von 80,03
auf 86,23 Prozent. Zusätzlicher lokaler Schutz verbesserte die
Erhaltung alter Antworten und erschwerte das Umlernen.

Die Versuche verwenden die echte Ereignissimulation von NERVA mit
34 oder 418 Zellen. Bei der aktiven Wahrnehmung kommt eine eigene
Schaltung zur Wahl des Feldes hinzu. Die Messwerte stammen aus
kontrollierten symbolischen Aufgaben. Die Übertragung auf das
100-Millionen-Modell und auf freie Sprache ist offen.

[Alle sechs Messreihen](RESULTS.md) · [Wiederholung](REPRODUCE.md) ·
[Paarplastizität und Zellen](../examples/fast_memory/plastic.rs) ·
[Blickwahl](../examples/fast_memory/focus.rs)

## Selbst ausprobieren

Im gemeinsamen Projektordner stehen zwei lokale Programme bereit.
Beide beginnen bei jedem Aufruf mit einem frischen Netz. Es wird
kein Sprachmodell benötigt.

```bash
./Messungen/Lernspeicher/plastik.sh AAAABBBBBB
./Messungen/Lernspeicher/plastik.sh AAAAbbbb --gemeinsam 2
./Messungen/Lernspeicher/blick.sh --kontext 6 --startwert 6701
./Messungen/Lernspeicher/blick.sh --kontext 6 --startwert 6701 --stoerung 25
./Messungen/Lernspeicher/blick.sh --erkunden --kontext 6 --startwert 6701
```

### Eine Erinnerung verändern

Große Buchstaben geben den folgenden Impuls für den ersten Reiz an,
kleine für den zweiten. Mit `--gemeinsam` kann man null bis vier
geteilte Merkmale festlegen. `--eingang direct` aktiviert nur die
einzelnen Kanäle. `--eingang duplicate` ergänzt Wiederholungen und
`--eingang coincidence` gemeinsame Merkmale. Die letzte Variante
ist voreingestellt. `--json` gibt Potenziale und Gewichte aus.

Bei `AAAABBBBBB` wechselt die normale Paarregel mit dem dritten B
zur neuen Antwort. Die langsame Regel benötigt vier B, die adaptive
Regel fünf. Die dauerhafte Sperre bleibt bei A. Der Dämpfungsfaktor
der adaptiven Regel erreicht schon beim dritten B wieder eins.
Es dauert länger, bis sich das angesammelte Gewicht so weit ändert,
dass der andere Ausgang gewinnt.

### Einen Blick auswählen

Das zweite Programm erzeugt drei verdeckte Felder und acht mögliche
Kontexte. Während des Lernens sind alle Felder offen. In der Prüfung
wählt das Netz zu einem Kontext das nächste Feld. Es bekommt bei
der folgenden Abfrage nur dessen sichtbaren Wert. Punkte in den
anderen Feldern kennzeichnen verdeckte Werte.

Die erste Tabelle zeigt die drei Aktivierungen vor der Wahl. Die
zweite zeigt acht Abfragen nach dem Öffnen des Feldes. Erst für
die Auswertung wird der erwartete Ausgang herangezogen.
Mit `--stoerung` lassen sich 0, 12,5, 25 oder 50 Prozent der
Impulsfolgen beim Einprägen umkehren. Die Kontrollantworten bleiben
unverändert. Die acht Fälle der Demo sind keine Leistungsschätzung.

Mit `--erkunden` ist auch beim Lernen nur ein Feld pro Erfahrung
zugänglich. Drei gleich große Schaltungen werden in derselben Umgebung
separat unterrichtet. Die erste folgt dem stärksten bisherigen
Zusammenhang, die zweite bevorzugt selten besuchte Felder, die
dritte verbindet beides. Die neun Ziffern zeigen die gewählte Position
je Lerndurchgang. Der anschließende Testblick beruht in allen
Fällen auf den gelernten Kontakten ohne Erkundungsantrieb.
Der [Versuchsplan](EXPLORATION.md) beschreibt die Trennung von
sichtbarem Inhalt, Lernimpulsen und Erfolgsmessung.

## Was im Netzwerk geschieht

1. **Zeitliche Zuordnung.** Die Umgebung löst einen Ausgangsimpuls
   aus. Eine Millisekunde später treffen die Reize an den Ausgängen
   ein, eine weitere Millisekunde später der andere Ausgangsimpuls.
   Die normale `PairStdp`-Regel schwächt und stärkt die zeitlich
   beteiligten Kontakte. Die Reihenfolge enthält die Lerninformation.
   Es gibt keinen globalen Reward und keine Gradientenberechnung.
   Die Abfrage auf einer Kopie mit pausiertem Lernen erhält nur den Reiz.
2. **Lokale Empfindlichkeit.** Die adaptive Variante merkt sich an
   jeder lernenden Synapse die Richtung der bisherigen Änderungen
   mit einem Zähler von −3 bis +3. Nach wiederholter Bestätigung
   reduziert sie entgegengesetzte Schritte zunächst auf ein Viertel.
   Der Zähler reagiert dabei weiter. Spätestens die dritte gleichgerichtete,
   von null verschiedene Änderung wird wieder voll übernommen.
3. **Nichtlineare Teilverarbeitung.** Zwei einzeln zu schwache Reize
   können gemeinsam eine Zwischenzelle auslösen. Das bildet einen
   funktionalen Aspekt nichtlinearer Integration ab. Ein anatomisches
   Mehrkompartimentmodell wäre eine weitergehende Untersuchung.
4. **Unterschiedliche Lernraten.** Die Kontakte von Einzelmerkmalen
   und von gemeinsamen Merkmalen erhalten getrennte Faktoren. Bei
   den kontrollierten Vergleichen bleibt die nominelle Summe pro
   Ausgang gleich. Beide Gruppen lernen gleichzeitig.
5. **Kontextabhängige Auswahl.** Das Programm bildet aus den
   eingeprägten Kontakten den Betrag der Gewichtsdifferenz zwischen
   den beiden Ausgängen. Je Kontext und Feld gibt es acht solcher
   Beiträge. Eine NERVA-Schaltung summiert sie pro Feld. Ihr stärkstes
   Potenzial steuert, welchen Wert die Umgebung als Nächstes durchlässt.
   Die Formel und der Wettbewerb sind vorgegeben. Der richtige Ort
   wird dem Netz während des Unterrichts nie mitgeteilt.
6. **Erkundung.** Im letzten Versuch steuert ein eigener
   [Simulationsprozess](../examples/fast_memory/exploration.rs) mit
   fortlaufendem Zustand die nächsten Beobachtungen. Ein zusätzlicher
   Antrieb pro Kontext und Feld sinkt mit der Zahl der Besuche. Er
   beeinflusst nur die Blickwahl. Als externe Unterrichtsinformation
   bleibt die zeitliche Abfolge der Ausgangsimpulse erhalten.

## Wissenschaftliche Einordnung

Die Frage nach der Vorgeschichte einer Synapse folgt
[Abraham und Bear](https://pubmed.ncbi.nlm.nih.gov/8658594/).
Verborgene Zustände pro Kontakt untersuchten auch
[Fusi, Drew und Abbott](https://pubmed.ncbi.nlm.nih.gov/15721245/).
Für die nichtlineare Teilverarbeitung ist die Untersuchung von
[Polsky, Mel und Schiller](https://pubmed.ncbi.nlm.nih.gov/15156147/)
eine biologische Motivation. Die Merkmalsgruppen sind technische
Schaltkreise. Eine Zuordnung zu Hippocampus, Neokortex oder anderen
Hirnregionen wäre durch die Messungen nicht gedeckt.

Die mathematische Untersuchung liegt im Nachbarprojekt unter
`NERVA_Math/research/investigations/PlasticMemory.md`. Sie trennt
Aussagen über die Regel von gemessenen Antworten des Netzes.
