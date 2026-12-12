# H119 · Löst ein größerer Kern das Anschlussproblem?

**Bei 100 Millionen Kernzellen sind je Taste und Änderungsebene
1.557 bis 1.743 der 4.096 Kanäle direkt erreichbar.** Die Größe
des Kerns ändert die Identität der Empfänger. Solange jede Taste
nur 128 davon hat, bleibt die obere Grenze bei 2.048 Kanälen.

Diese [Nachrechnung](pool_sizes.py) untersucht die Verschaltung
bei allen sieben Größen. Sie wertet dieselben 17 Handlungen aus
[H114](H114-results.md) mit ihren gemessenen Sensorimpulsen an
unterschiedlichen Adressen aus. Die großen Zustände werden dabei
weder geladen noch fortgesetzt. Die tatsächlichen Debian-13-Versuche
aller Größen mit dem früheren 16 × 16-Eingang stehen in
[H106](H106-results.md).

## Von der Zelle zum Bildeingang

Die bisherige Tastenkopie geht an 16 Zellen jeder der acht Regionen.
Ihre IDs werden für die jeweilige Größe neu berechnet. Jede erhält
ein zyklisches 4 × 4-Feld je Änderungsebene nach H114 mit Startwert
71. Die erste Zahlenspalte zeigt die Spannweite über 29 Tasten und
jeweils ON und OFF. In den beiden folgenden Spalten zählt eine eigene
Taste, wenn die Gruppe mindestens einen Änderungsimpuls erhält.
Nur im ersten Takt kommt die Kopie an. In der letzten Spalte steht,
ob sich das versetzte Muster aus H116 auf den existierenden
Bildanschlüssen vollständig konstruieren ließ.

| Kernzellen | Kanäle bei 128 Empfängern | Erster Takt | Ganzes Fenster | 256 versetzte Empfänger |
|---:|---:|---:|---:|---|
| 100.000 | 1.531–1.689 | 4/17 | 5/17 | 3.121 Plätze fehlen |
| 1 Mio. | 1.564–1.688 | 6/17 | 7/17 | vollständig |
| 5 Mio. | 1.547–1.696 | 12/17 | 14/17 | vollständig |
| 10 Mio. | 1.530–1.718 | 8/17 | 8/17 | vollständig nach erweiterter Suche |
| 25 Mio. | 1.490–1.701 | 15/17 | 15/17 | vollständig |
| 50 Mio. | 1.496–1.707 | 15/17 | 15/17 | vollständig |
| 100 Mio. | 1.557–1.743 | 14/17 | 14/17 | vollständig |

Das 100-Millionen-Netz besitzt also genügend Auswahl für die
untersuchte Änderung der Anschlüsse. Die bisherige Zuordnung
lässt auch bei diesem Umfang mindestens 2.353 Kanäle je Gruppe
und Ebene aus. Bei vollständigen Tabellen kommt jeder ON/OFF-Impuls
genau einmal je Tastengruppe an. Alle 17 Anschläge erreichen damit
auch jede andere Gruppe. Die Auswahl der passenden Taste, ihre
Zellaktivierung und die Bedeutung des Bilds bleiben eigene Fragen.

### Warum bei 100.000 Plätze fehlen

Wir lassen die bisherigen Kopieempfänger und Motorquellen aus.
Bei einer Million verwenden wir die tatsächlichen Motorquellen
von H114. Die übrigen Größen behalten die Motorquellen aus H106.
Jede der 29 Tasten benötigt pro grober Kachel eine andere Zelle
mit der festgelegten ON-Phase und der um zwei Positionen je
Achse verschobenen OFF-Phase. Die 88.864 verfügbaren Zellen der
kleinsten Größe enthalten für diese ganz bestimmte Vorgabe zu
wenige passende Phasenpaare. Über alle Kombinationen aus Kachel
und Phase fehlen bereits vor Berücksichtigung der Regionen 3.121
der 7.424 benötigten Plätze. Dies schließt andere Feldanordnungen
oder eine Änderung der visuellen Anschlüsse nicht aus.

Für die größeren Kerne prüfen wir zunächst bis zu 125.000 Zellen
je Region. Bei zehn Millionen fehlte darin ein Platz. Daraufhin
wurde die Suche auf die ersten 250.000 je Region erweitert.
Innerhalb der vollständigen Tabellen sind alle IDs verschieden.
Die regionale Verteilung und die Anteile erregender und hemmender
Ausgänge entsprechen den verdoppelten ursprünglichen Anzahlen.
Bei einer Million wurden beide betreffenden H116-Tabellen samt
Prüfsummen exakt reproduziert. Die sechs erfolgreichen Konstruktionen
sind Existenzbeispiele. Die Änderungen der Trefferzahlen bei
wiederholten B-Anschlägen und denselben Bildern liefern keine
Evidenz für eine kognitive Kapazitätsschwelle.

[Lean zur Untergrenze und Abdeckung](https://github.com/SirGator/NERVA_Math/blob/5d6181fc3beeca22ea1355f75061c6cfaf6407a3/research/validation/CheckTerminalCoverage.lean) ·
[Auswahl bei einer Million](H116-coverage.md) ·
[Messung der Zellreaktion](H117-results.md)

### Reproduktion

Aus `NERVA_Modell/research` mit H114 samt privaten Vorgängerarchiven
einschließlich H106, setup-H114 und setup-H116. Die Prüfung benötigt
keinen Gast. Der Ausgabepfad liegt in einem eigenen privaten Ordner.

```bash
umask 077
python3 -B -m intrinsic.pool_sizes "$ARC" "$L/expanded.json"
```
