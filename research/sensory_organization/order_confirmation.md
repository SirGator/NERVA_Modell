# Wann erkennt NERVA die Reihenfolge zweier Bilder?

**Zwei verschiedene Laufzeiten an derselben Zelle helfen vor allem
bei genau den Bildfolgen und Zeitabständen, die das Netz geübt hat.**
Auf bekannten Bildern steigt die Zahl vollständig richtiger
Entscheidungsgruppen von 110 auf 413. Auf anderen Darstellungen
derselben Zeichen steigt sie von zwei auf sechs. Jeweils 960 Gruppen
wurden geprüft. Die 40 unabhängigen Einheiten sind die Netzstarts.

[Vorab veröffentlichter Plan][plan] · [Entwicklung](full_frames.md) ·
[Motorzeiten](results/order-confirm.json.gz) · [Graphen](results/order-graphs.json.gz) ·
[Einzelwerte und Intervalle](results/order-estimates.json.gz)

## Zwei Fragen an dasselbe Netz

Das Netz sieht je zwei vollständige Bilder auf einem Kreis mit vier
Zeichen. Es lernt die beiden Richtungen unter zwei entgegengesetzten
motorischen Zuordnungen auf separaten Netzständen. Eine vollständige
Gruppe umfasst zwei benachbarte Zeichenpaare in beiden Richtungen und
beiden Zuordnungen. Alle acht Antworten müssen stimmen. Weder das
erste Bild noch das letzte Bild noch die ungeordnete Menge der Impulse
allein kann eine solche Gruppe lösen.

Eine Eingangszelle erhält entweder acht schnelle und acht langsame
Kontakte oder 16 Kontakte derselben Laufzeit. Jede Elektrode besitzt
in beiden Fällen 15 schnelle und 15 langsame Kontakte. Das Netz hat
zwei Hemisphären und zwei weitere Regionen. Die gesamte innere
Schaltung hat feste Gewichte. Die Kontakte zu den Motorzellen lernen
mit der vorhandenen Paarplastizität. Die [Graphprüfung](order_confirmation.py)
findet die gleichen Endpunkte, Vorzeichen und regionalen Laufzeiten
für alle 80 Vergleiche der sensorischen Laufzeitverteilung.

| Bilder | Zwei Zeiten je Zelle | Eine Zeit je Zelle | Differenz in Punkten | 97,5-%-Intervall |
|---|---:|---:|---:|---:|
| Aus der Übung | **413/960** | 110/960 | +31,56 | +25,00 bis +38,23 |
| Neue Darstellungen | **6/960** | 2/960 | +0,42 | −0,10 bis +1,15 |

Auf Übungsbildern fällt der Unterschied bei 38 Starts positiv aus,
einmal negativ und einmal gleich. Auf neuen Ansichten fällt er
viermal positiv aus, einmal negativ und 35-mal gleich. Das erste
Intervall liegt vollständig über dem festgelegten Mindestvorteil
von fünf Punkten. Das zweite liegt vollständig innerhalb von ±5
Punkten. Die fast durchgehend niedrige Leistung auf den neuen Bildern
begrenzt die Aussage über die Gleichwertigkeit beider Schaltungen.

## Welche Antworten bleiben übrig?

| Maß | Zwei Zeiten, geübt | Eine Zeit, geübt | Zwei Zeiten, neu | Eine Zeit, neu |
|---|---:|---:|---:|---:|
| Einzelwahlen | 82,84 % | 62,66 % | 40,08 % | 31,09 % |
| Paar in beiden Richtungen und beiden Zuordnungen | 64,69 % | 32,50 % | 11,56 % | 4,90 % |
| Benachbarte Paare vollständig | 43,02 % | 11,46 % | 0,63 % | 0,21 % |
| Vollständiger Kreis | 20,42 % | 1,67 % | 0 % | 0 % |
| Stille | 3,05 % | 9,97 % | 10,05 % | 22,32 % |
| Gleichstand | 9,22 % | 16,59 % | 18,05 % | 18,26 % |
| Mindestens zwei vollständig aktive Gruppen | 0,05 % | 0,08 % | 0,08 % | 0 % |
| Aktive Motorzellen je Wahl | 5,70 | 4,60 | 4,27 | 2,95 |
| Aktive innere Zellen je Wahl | 129,06 | 167,76 | 128,89 | 167,04 |

Die motorischen Gruppen sind selten gemeinsam voll aktiv. Die Zahl
der aktivierten Zellen unterscheidet sich aber deutlich. Ob der
Zeitunterschied durch das Zusammentreffen einzelner Impulse wirkt
oder über eine andere Aktivitätsverteilung, ist damit noch offen.

## Eingriffe und Gegenproben

- Bei 0,6 ms und bei 2,4 ms Bildabstand erreicht die Schaltung mit
  zwei Laufzeiten pro Zelle **keine einzige vollständige Gruppe**,
  auch auf Übungsbildern. Geübt wurde mit 1,2 ms Abstand. Die
  Verzögerungen der Sensorwege betragen 0,35 und 1,55 ms.
- Ein einzelnes Bild, die gleichzeitige Vereinigung und die
  richtungsblinde Aufteilung derselben 48 Impulse auf zwei Zeitpunkte
  liefern wie verlangt jeweils null vollständige Gruppen.
- Eingefrorene Gewichte und eine Übung mit richtungsblinden Bildern
  liefern ebenfalls null vollständige Gruppen.
- Bei der leichteren [Identitätsaufgabe](full_frames.md) schafft das
  Netz auf neuen Bildern 52,50 % vollständige Gruppen. Es kann einen
  Teil der visuellen Information dieser Bilder für eine andere
  motorische Zuordnung nutzen.

Die Messung stützt damit das Lernen zeitlich spezifischer Bildfolgen.
Für ein übertragbares Verständnis der Reihenfolge fehlt bislang der
Nachweis. Der Befund sagt noch nichts über die Einordnung neuer
Zeichen aus. Auch die neuen Ansichten betreffen dieselben vier
Zeichen und denselben Kreis.

## Kontrolle und Wiederholung

Die [unabhängige Auszählung](audit_order.py) rekonstruiert aus den 32
Motorzeiten die richtigen Kanten, zählt benachbarte Kantenpaare
und berechnet beide Intervalle aus ganzzahligen Häufigkeiten neu.
Alle 8.160 geprüften Einzelwerte und beide Intervalle stimmen mit
der Hauptauswertung überein. Das Archiv enthält 560 Simulationen.

~~~sh
export OPENBLAS_NUM_THREADS=1
p=sensory_organization/results
python3 -B -m sensory_organization.order_confirmation "$p/order-confirm.json.gz" --estimates "$p/order-estimates.json.gz"
python3 -B -m sensory_organization.audit_order "$p/order-confirm.json.gz" "$p/order-estimates.json.gz"
~~~

[plan]: https://github.com/SirGator/NERVA_Modell/blob/839553c55bb3b238526fa56264335895166d5530/research/sensory_organization/ORDER_PLAN.md
