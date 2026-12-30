# Welche motorischen Gewichte sollte NERVA schützen?

Nach dem Üben zweier Zeichenpaare A und B schwächt eine weitere
A-Übung viele [gerade gelernte Antworten auf B](interference.md).
Werden während B abgeschwächte motorische Gewichte anschließend
festgehalten, bleiben mehr dieser Antworten bestehen. **Das kostet
Lernfähigkeit bei einer neuen Aufgabe D.** Der Zeitpunkt für die
Auswahl und die Dauer des Schutzes sind im Versuch vorgegeben.

![Erhalt von B, Wiederholung von A und neues Lernen von D](figures/guards.svg)

## Vorserie mit acht Netzstarts

In [896 Simulationen](results/guards.json.gz) folgten auf 36
A-Übungen 36 B-Übungen und 36 weitere A-Übungen. Die Paare wechseln
zwischen den Rollen. Für einen Erfolg muss das Netz auf dasselbe
neue Bild je nach erlernter Belegung **beide** verschiedenen
richtigen Handlungen zeigen. Zwei Reihenfolgen, drei neue Ansichten,
zwei Zeichen und zwei Hintergrundbelegungen ergeben 24 Fälle je
Aufgabe und Start.

Bei freiem Weiterlernen beider Bereiche gingen 52 von 62 zuvor
gelösten B-Fällen verloren. Auf einer eingefrorenen Kopie ersetzten
wir nach dem letzten A-Block ausgewählte Gewichte durch ihren
Wert direkt vor diesem Block. Die vollständige Ersetzung stellte alle
Ausgangsantworten exakt wieder her. Allein an den Motorzellen kehrten
41 der 52 Verluste zurück, allein im inneren Netz keiner.
Beschränkt man den Eingriff auf **während des letzten A-Blocks
gestiegene** motorische Gewichte, kehren 36 Fälle zurück. Bei den
gesunkenen sind es null. Diese Diagnose benötigt eine gespeicherte
Vorgeschichte.

Lässt sich der Verlust bereits **vor** der Wiederholung verhindern?
Dafür verwendeten wir ausschließlich die Änderung im vorausgegangenen
B-Block. Die Tabelle zeigt den Mittelwert von A und B auf den
jeweils 192 Fällen je Aufgabe. Die Kontrollvariante wählt je
Empfängerzelle und Vorzeichen dieselbe Anzahl von Eingängen zufällig.

| Während B verändert | Kontakte von 1.920 im Mittel | Nur Motorik lernt weiter | Zufall | Beide Bereiche lernen weiter | Zufall |
|---|---:|---:|---:|---:|---:|
| Kein Schutz | 0 | 16,4 % | — | 16,1 % | — |
| Verstärkt | 264 | 15,9 % | 16,1 % | 15,6 % | 16,1 % |
| Abgeschwächt | 539 | **31,5 %** | 23,7 % | **25,3 %** | 21,4 % |
| Jede Änderung | 803 | 29,7 % | 22,9 % | 23,7 % | 20,3 % |

## Prüfung auf 32 weiteren Starts

Der [vor dem Lauf veröffentlichte Plan][plan] wählt die abgeschwächten
Kontakte. Sie übertragen weiter Spikes, im letzten Block bleiben ihre
Gewichte konstant. Im Schnitt sind 515,94 von 1.920 Eingängen
betroffen. Die jeweils sechs Versuchsarme innerhalb eines Zweigs
teilen sich dieselben bisherigen Antworten. Die Auswahl der Kontakte
ist unabhängig davon, welche Aufgabe als Nächstes kommt.

Vor der Wiederholung gelingen A 154-mal und B 223-mal in je 768
Fällen. Das sind zusammen 377/1.536. Welche Fälle richtig bleiben,
lässt sich nur durch einen Vergleich desselben Bildes in denselben
Belegungen bestimmen.

| Weiterlernen | Schutz | A nach Wiederholung | Davon erhalten | B danach | Davon erhalten | Zusammen von 1.536 |
|---|---|---:|---:|---:|---:|---:|
| Motorik | Keiner | 226 | 83 | 23 | 22 | 249 |
| Motorik | Zufall | 248 | 106 | 72 | 65 | 320 |
| Motorik | Abgeschwächt | 265 | 143 | 174 | 162 | **439** |
| Beide | Keiner | 183 | 65 | 17 | 17 | 200 |
| Beide | Zufall | 216 | 96 | 54 | 51 | 270 |
| Beide | Abgeschwächt | 229 | 131 | 148 | 136 | **377** |

Gegenüber dem gleich großen Zufallsschutz steigt die gemeinsame
Quote bei festem innerem Netz um **7,75 Prozentpunkte** (97,5-%-Intervall
4,56 bis 11,39) und bei weiterlernendem innerem Netz um **6,97**
(3,84 bis 10,61). Beide Untergrenzen liegen über den vorab gewählten
drei Punkten. Der Effekt ist in 25 bzw. 26 von 32 Starts positiv.
Für A allein reichen die beschreibenden 95-%-Intervalle von −1,82
bis +6,51 und von −2,60 bis +6,25 Punkten. Besonders aufschlussreich
sind die 377 Treffer bei weiterlernenden Bereichen. Die Summe wirkt
stabil, obwohl nur 267 der früheren 377 Fälle erhalten blieben.

## Wie viel neues Lernen geht verloren?

Im zweiten Zweig übt das Netz ein erstmalig gezeigtes Paar D mit
denselben motorischen Ausgängen wie A. Hier bleibt die frühere
A-Belegung über die beiden künftigen D-Belegungen hinweg gleich.
Deshalb liegt B vor diesem Block bei 220/768 und D bei 0/768.
Die Versuchsarme werden jeweils innerhalb ihres Zweigs verglichen.

| Weiterlernen | Schutz | D von 768 | B von 768 | Davon bei B erhalten |
|---|---|---:|---:|---:|
| Motorik | Keiner | 122 | 20 | 20 |
| Motorik | Zufall | 82 | 71 | 67 |
| Motorik | Abgeschwächt | 45 | 173 | 163 |
| Beide | Keiner | 94 | 13 | 11 |
| Beide | Zufall | 82 | 62 | 57 |
| Beide | Abgeschwächt | 40 | 149 | 135 |

Gegenüber Zufall sinkt die Quote bei D um **4,82 Punkte**
(95-%-Intervall −7,55 bis −2,08) bzw. **5,47** (−9,90 bis −1,56).
Gegenüber freiem Lernen fehlen 77 bzw. 54 richtige Wechsel.
Eine gemeinsame Quote allein würde diesen Nachteil verdecken.
Der Eingriff belegt auch keine dauerhafte
Speicherung einer Regel.

## Wenn nur stärker abgeschwächte Eingänge geschützt werden

Wir kehren für eine [offene Suche](guard_strength.py) zu den acht
Starts der Vorserie zurück. Nach Schritt 72 lernt nur die Motorik.
Ein Kontakt wird festgehalten, wenn sein Gewicht während B um mehr
als die angegebene Schwelle gefallen ist. Jede Zeile vergleicht
die regelbasierte Auswahl mit einer Zufallsauswahl gleicher Größe
je Zielzelle und Vorzeichen. Jede Zahl bezieht sich auf 192 Fälle.

| Schwelle | Geschützt im Mittel | A nach Wiederholung | B nach Wiederholung von A | D nach Erwerb | B nach Erwerb von D |
|---|---:|---:|---:|---:|---:|
| Kein Schutz | 0 | 52 | 11 | 39 | 3 |
| 0 | 539,0 | 70 / 62 | 51 / 29 | 13 / 18 | 56 / 20 |
| 2/256 | 412,5 | 58 / 62 | 41 / 25 | 15 / 24 | 42 / 18 |
| 3/256 | 283,2 | 67 / 68 | 37 / 19 | 19 / 31 | 39 / 10 |
| 4/256 | 203,4 | 69 / 66 | 30 / 15 | 25 / 32 | 31 / 7 |
| 5/256 | 130,5 | 66 / 66 | 27 / 14 | 25 / 37 | 25 / 5 |
| 6/256 | 84,1 | 64 / 63 | 18 / 14 | 30 / 38 | 18 / 5 |
| 8/256 | 26,4 | 58 / 58 | 13 / 12 | 39 / 38 | 8 / 3 |

Die Schwelle 4/256 erhält fast dieselbe Gesamtzahl an A-Antworten
wie der volle Schutz. Bei B nach der Wiederholung gehen gegenüber
vollem Schutz 21 Treffer verloren, beim neuen D kommen zwölf hinzu.
Erst die höchste geprüfte Schwelle erreicht bei D die 39 Treffer
des freien Lernens. Dabei bleibt nur noch ein kleiner Vorteil für
B. Auf diesen acht Starts lässt sich der Zielkonflikt durch eine
einzige feste Schwelle verschieben. Ein allgemeines Optimum lässt
sich daraus nicht bestimmen.

Die [1.920 Simulationen](results/protection.json.gz) ergeben
[Einzelwerte für jede Schwelle](results/protection-estimates.json.gz).
Der Prüfer rekonstruiert 429.856 ausgewählte Kontakte, 11.520
Wechsel und 2.640 Kennzahlen.

## Belege und Nachrechnung

[Vorserie](guards.py) und [Auswertung](results/guards-estimates.json.gz) ·
[Prüflauf](guard_confirmation.py) mit [3.072 Simulationen](results/held.json.gz)
und [Intervallen](results/held-estimates.json.gz) · [Native Auswahl][native] ·
[Unabhängige Zählung](audit_guards.py)

Der Prüfer rekonstruiert aus den 32 motorischen Zeiten die gewählte
Handlung, aus der Gewichtsgeschichte die Auswahl und aus dem Start
jede Kontrollpermutation. In der Hauptserie stimmen 1.056.640
ausgewählte Kontakte, 18.432 Wechselprüfungen, 4.224 Kennzahlen je
Start und Bedingung zusammen sowie beide Hauptintervalle überein.
Für die Intervalle werden 99.999-mal vollständige Starts gezogen.
Alle Befehle laufen aus `research`.

~~~sh
export OPENBLAS_NUM_THREADS=1
p=sensory_organization/results
python3 -B -m sensory_organization.audit_guards "$p/guards.json.gz" "$p/guards-estimates.json.gz" --pilot
python3 -B -m sensory_organization.audit_guards "$p/held.json.gz" "$p/held-estimates.json.gz"
python3 -B -m sensory_organization.audit_guards "$p/protection.json.gz" "$p/protection-estimates.json.gz" --strength
python3 -B -m sensory_organization.guard_figure
~~~

[plan]: https://github.com/SirGator/NERVA_Modell/blob/f772d1bef3f9b5c5c3647d15860bb16f64140219/research/sensory_organization/GUARD_PLAN.md
[native]: https://github.com/SirGator/NERVA_Modell/blob/5bb4bfb9c1d3d2ae7c7edec2f8f6c9b8b21cbaea/research/examples/sensory_organization/partition/guard.rs
