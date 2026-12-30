# Derselbe Reiz an zwei Zeitpunkten

**Die Übungsbilder verraten die Reihenfolge jetzt nur gemeinsam.**
Beide Bilder erzeugen je 24 Impulse, auch wenn sie sich Elektroden
teilen. Die Zuordnung lässt sich für einige Bildfolgen lernen.
Auf neuen Darstellungen derselben Zeichen gelingt der strenge
Test selten.

[Frühere Abkürzung](order.md) · [Stimuli und Auswertung](order_task.py) ·
[Simulator mit kontrollierten Wiederholungen][engine]

## Was sich am Eingang und an der Messung ändert

Nur die Refraktärzeit der visuellen Zellen sinkt auf 300 µs.
Jede aktive Elektrode muss zu den angegebenen Zeitpunkten feuern.
Bei Umkehrung tauschen die beiden vollständigen Bilder die Plätze.
Sowohl das erste als auch das zweite allein lässt für jede Ansicht
genau zwei gleich häufige Richtungen zu. Das gilt auch für die
Vereinigung und die Anzahl der Impulse jeder Elektrode.
Die gleichzeitige Kontrollprobe zeigt die Vereinigung einmal.
Eine weitere Kontrollprobe kann die gemeinsamen Elektroden zweimal
zeigen und die übrigen Adressen unabhängig von der Richtung nach
aufsteigender Nummer abwechselnd auf beide Bilder verteilen.

Ein einzelnes umgekehrtes Paar lässt sich noch durch die Identität
seines ersten Zeichens lösen. Der strengere Test prüft deshalb zwei
**benachbarte Paare** gemeinsam. Bei `i → m` und `m → c` muss das
Netz `m → i` von `m → c` unterscheiden. Ebenso muss es `i → m` von
`c → m` unterscheiden. Das Gleiche gilt nach dem Vertauschen der
motorischen Zuordnung. Alle **acht** Entscheidungen müssen richtig
sein. Pro Ansicht gibt es vier solcher Gruppen. Sie überschneiden
sich und sind keine unabhängigen Versuche.

## Erste Suche mit zwei vollständigen Bildern

[52 Einstellungen](full_frames.py) × 6 Starts von 29068 bis 29073
× 2 Zuordnungen ergeben [624 Läufe](results/full-frames.json.gz).

| Einstellung | Richtige Einzelwahlen auf Übungsbildern | Acht richtige auf Übungsbildern | Acht richtige auf neuen Bildern |
|---|---:|---:|---:|
| Frühere Kodierung mit Abzug gemeinsamer Elektroden | 72,9 % | 31,9 % | 2,8 % |
| Beide Bilder vollständig, sonst identisch | 47,2 % | 2,8 % | 0 % |
| Beide vollständig, Zeitkonstante 800 µs und angepasste Gewichte | 74,0 %¹ | 29,2 % | 1,4 % |
| Zwei Hemisphären und zwei lernende Zusatzregionen, getrennte Laufzeiten | 75,0 % | 30,6 % | 4,2 % |
| Leichtere Aufgabe zur Zeichenidentität | 92,4 % | 76,4 % | 44,4 % |

¹ Einstellung `tau800-eye38`. Die leichtere Aufgabe lässt sich
per Definition mit einem Bild lösen. Ihr Erfolg belegt die
Lesbarkeit des Signals für diese andere Zuordnung.

Die Teilreize der früheren Kodierung sind für eine Nachschlagetabelle
eindeutig. Beim Weglassen des ersten Bildes schafft das tatsächlich
trainierte Netz damit nur 0,7 % Einzelwahlen auf Übungsbildern.
Das spricht gegen eine alleinige Nutzung der späten Restmenge
durch diese Schaltung. Die neue Kodierung verändert auch die
Anregungsstärke. Die mittlere Zahl antwortender Motorzellen steigt
von 7,8 auf 14,3. Bei 19,8 % der Antworten sind mindestens zwei
Gruppen vollständig aktiv und können keine eindeutige Wahl bilden.

## Wie lassen sich Verzögerungen fairer vergleichen?

Die [nächsten 960 Läufe](results/order-balance.json.gz) variieren
Anregung, Plastizität und Zeitkonstanten in [30 Paaren von
Einstellungen](order_balance.py) auf acht weiteren Starts 29074
bis 29081. Jede Elektrode hat immer 15 schnelle und 15 langsame
Kontakte. Entweder gelangen beide Laufzeiten an jede Empfängerzelle
oder jede Zelle bekommt nur eine Laufzeit.

Für den anschließenden Bestätigungstest wählen wir gezielt das
Paar `relay30-split` mit festen inneren Kontakten. Je zwei
Hemisphären und Zusatzregionen sind beteiligt. Nur die getrennten
Synapsen zu den vier motorischen Gruppen lernen. In den beiden
Varianten ist die Zahl antwortender Motorzellen auf Übungsbildern
ähnlich und keine Probe hat zwei vollständig aktive Gruppen.

| Laufzeiten an einer Eingangszelle | Motorzellen | Innere Zellen | Einzelwahlen | Benachbarte Paare | Benachbarte Paare auf neuen Bildern |
|---|---:|---:|---:|---:|---:|
| Je acht schnelle und langsame Wege | 4,82 | 127,59 | 78,1 % | 33,3 % | 0 % |
| Alle 16 Wege gleich schnell | 4,70 | 166,34 | 65,1 % | 7,3 % | 0 % |

Die innere Aktivität ist weiterhin unterschiedlich. Die Auswahl
erfolgt nach Sichtung der Ergebnisse. In keiner der 60 Bedingungen
gelingt ein vollständiger Kreis auf einer neuen Darstellung.
Ein Test auf neuen Starts muss den Erwerb und die Übertragung
deshalb getrennt prüfen.

~~~sh
p=sensory_organization/results
python3 -B -m sensory_organization.full_frames "$p/full-frames.json.gz"
python3 -B -m sensory_organization.order_balance "$p/order-balance.json.gz"
~~~

[engine]: https://github.com/SirGator/NERVA_Modell/tree/d7fb4666ff769900344d741f158f70d14408933c/research/examples/sensory_organization
