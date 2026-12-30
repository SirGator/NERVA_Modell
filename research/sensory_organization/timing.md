# Wenn frühe und späte Empfänger in derselben Region liegen

**Das Mischen der Laufzeiten innerhalb beider Zusatzregionen
verschlechtert die gelernte Zuordnung.** Werden beide Zeiten
regional getrennt, bleiben nach der zweiten Übung 46,6 % richtige
Wechsel. Bei Mischung sind es 31,0 %. Die einheitliche Laufzeit
von 600 µs erreicht 46,7 %. Für diese Schaltung hat die Trennung
also einen Vorteil gegenüber der Mischung. Eine Beschleunigung
gegenüber einer einheitlichen Laufzeit lässt sich daraus nicht ableiten.

[Vorab veröffentlichter Plan][plan] · [Schaltung und Vorserie](regions.md) ·
[Rohantworten](results/timing.json.gz) · [Graphprüfung](results/timing-graphs.json.gz) ·
[Werte aller 40 Starts](results/timing-estimates.json.gz)

![Richtige Zuordnungswechsel bei vier Sperrbedingungen und gepaarte Unterschiede](figures/timing.svg)

## Was wurde geprüft?

Zwei Hemisphären reichen die visuellen Impulse an zwei zusätzliche
Regionen weiter. Nur diese beiden Regionen haben direkte Verbindungen
zu den Motorzellen. In der einen Aufteilung treffen die Signale in
einer Region nach 240 µs, in der anderen nach 960 µs ein. In der
anderen Aufteilung hat jede Region gleich viele schnelle und langsame
Empfänger. Für beide Varianten prüfen wir auch den Tausch aller
schnellen und langsamen Empfänger. Alle 640 Zellen und 11.520
Kontakte bleiben erhalten. Die [Graphprüfung](regional_survey.py)
vergleicht die fünf Zeitlagen vor dem Lernen für jeden Start.

Ein richtiger [Wechsel](development.md) erfordert bei demselben
Bild zwei eindeutige motorische Antworten unter zwei gegensätzlichen
erlernten Zuordnungen. Wir messen beide Zeichenpaare auf drei
neuen Darstellungen nach beiden Übungen. Ein einzelner Start geht
genau einmal in jeden Vergleich ein, einschließlich beider
Lernreihenfolgen, aller vier Zuordnungen und der beiden Zeitbelegungen.
Die 40 Netze sind neue Initialisierungen. Die Bilder stammen aus
denselben archivierten Aufnahmen wie in der Vorserie.

## Die beiden vorab festgelegten Vergleiche

| Größe | Unterschied in Prozentpunkten | 97,5-%-Intervall | Positive Starts |
|---|---:|---:|---:|
| Regional getrennt minus gemischt | +15,60 | +11,38 bis +19,97 | 37/40 |
| Abnahme dieses Abstands durch Sperre beim Lernen und beim Abruf | +15,34 | +11,09 bis +19,69 | 36/40 |

Beide Untergrenzen liegen über den vorher festgelegten fünf
Prozentpunkten. Die 99.999 Ziehungen verwenden immer ganze Starts.
Die weiteren Intervalle sind beschreibende 95-%-Intervalle.

Das Ergebnis bleibt beim Vertauschen der beiden Regionen ähnlich.
Je nach Orientierung ergeben sich 46,7 und 46,4 % bei Trennung sowie
30,2 und 31,8 % bei Mischung. Der Unterschied zur einheitlichen
Laufzeit beträgt bei Trennung −0,10 Punkte [−1,80 bis +1,64],
bei Mischung −15,70 Punkte [−19,71 bis −11,93].

## Wann tragen die lokalen Kontakte dazu bei?

Wir sperren auf einer eigenen Kopie die sechs lokalen Eingänge
jeder der 240 Zellen in beiden Zusatzregionen. Eine Sperre beim
Lernen hält diese 1.440 Kontakte auf Gewicht null und unterbindet ihre
Paarplastizität. Bei Freigabe zum Test erhalten sie ihre eigenen
Ausgangsgewichte. Eine Sperre allein beim Abruf benutzt das normal
gelernte Netz. Nach dem Lösen der Sperre müssen alle motorischen
Zeiten, die regionalen Zählwerte und die Gewichte wieder stimmen.

| Phase der Sperre | Getrennt | Gemischt | Einheitlich | Abstand in Punkten | Intervall |
|---|---:|---:|---:|---:|---:|
| Keine | 46,56 % | 30,96 % | 46,67 % | +15,60 | +11,38 bis +19,97¹ |
| Nur Abruf | 46,72 % | 42,53 % | 46,41 % | +4,19 | +2,11 bis +6,43 |
| Nur Lernen | 47,32 % | 43,67 % | 46,56 % | +3,65 | +1,33 bis +6,07 |
| Beide | 47,21 % | 46,95 % | 46,25 % | +0,26 | −1,15 bis +1,69 |

¹ 97,5-%-Intervall des Hauptvergleichs.

Bei der Sperre nur zum Abruf sinkt der Abstand um 11,41 Punkte
[8,46 bis 14,40], bei der Sperre nur beim Lernen um 11,95 Punkte
[8,83 bis 15,05]. Beide Eingriffe können dieselben Fälle
beeinflussen. Ihre Werte dürfen daher nicht addiert werden.

Bei der gemischten Anordnung hilft bereits die kurze Sperre am
fertig gelernten Netz um 11,57 Punkte. Dafür braucht es keine weitere
Übung. Die Verbesserung ist an die Sperre gebunden. Nach ihrer
Aufhebung kehrt die ursprüngliche Antwort zurück. Das belegt einen
reversiblen Anteil des beobachteten Leistungsunterschieds. Die
[Auswertung einzelner Lernverläufe](recovered.md) unterscheidet
die Rückkehr einer früher richtigen Antwort und einen erstmaligen
Erfolg bei einer anderen Zuordnung.

## Wo tritt der Unterschied auf?

| Ohne Sperre | Getrennt | Gemischt | Differenz und 95-%-Intervall |
|---|---:|---:|---:|
| Erstes Paar direkt nach Erwerb | 67,08 % | 57,71 % | +9,38 [5,63 bis 13,33] |
| Erstes Paar vorher und nachher richtig, bezogen auf alle Fälle | 42,76 % | 24,27 % | +18,49 [14,84 bis 22,24] |
| Zweites Paar nach seiner Übung | 48,23 % | 35,36 % | +12,86 [8,65 bis 17,19] |
| Gleichstände am Ausgang | 21,24 % | 35,76 % | −14,52 [−18,07 bis −11,18] |
| Stille am Ausgang | 1,09 % | 0,08 % | +1,02 [0,39 bis 1,74] |
| Aktive Zellen in beiden Hemisphären pro Probe | 84,03 | 84,10 | −0,07 [−0,13 bis −0,01] |
| Aktive Zellen in beiden Zusatzregionen pro Probe | 36,86 | 45,56 | −8,70 [−9,26 bis −8,15] |

In der gemischten Schaltung antworten mehr Zellen in den Zusatzregionen
und häufiger mehrere Motorgruppen gleich stark. Bei vollständiger
Sperre antworten dort noch 36,50 Zellen pro Probe. Der Abstand sinkt
also bei erhaltener Antwortfähigkeit. Die breite Sperre trifft
erregende und hemmende Kontakte gemeinsam. Eine engere Prüfung muss
frühe und späte Quellen bei gleichem Ziel, Vorzeichen, Gewicht und
vergleichbarer Aktivität gegeneinander testen.

## Wiederholung und unabhängige Kontrolle

Die [Hauptauswertung](timing.py) kontrolliert alle
3.200 Simulationen und die Abfolge der Unterrichtssignale.
Die [separate Auszählung](audit_timing.py) liest die einzelnen
Motorzeiten und berechnet die Häufigkeiten neu. Sie reproduziert
6.400 Kennzahlen, prüft 6.400 Freigaben an den archivierten
Antworten und rekonstruiert beide Hauptintervalle direkt aus
ganzzahligen Trefferzahlen. Die Live-Prüfung aller einzelnen
Gewichte liegt im [Rust-Versuch](../examples/sensory_organization/intervention.rs).

~~~sh
export OPENBLAS_NUM_THREADS=1
p=sensory_organization/results
python3 -B -m sensory_organization.timing "$p/timing.json.gz" --estimates "$p/timing-estimates.json.gz"
python3 -B -m sensory_organization.audit_timing "$p/timing.json.gz" "$p/timing-estimates.json.gz"
python3 -B -m sensory_organization.timing_figure
~~~

[plan]: https://github.com/SirGator/NERVA_Modell/blob/d1ded250b32015ef57f4c06138c232066a0608eb/research/sensory_organization/TIMING_PLAN.md
