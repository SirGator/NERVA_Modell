# Bewegungsbündel aus lokaler Aktivität

Aus anfangs zufällig gemischten Eingängen entstehen bei **85,28 %**
der 128 Empfänger reine Bündel. Bei der anschließenden Vorhersage
der eigenen Handlungsfolge gelingen **370 von 768** neuen Fällen.
Das ist ähnlich häufig wie bei vorgegebener Bündelung. Die Regel
braucht dazu nur eine einzige unterscheidbare Bewegungsgruppe.
Damit lässt sich die Organisation der Kontakte durch Aktivität
erklären. Ob das Netz die Bildinhalte verstanden hat, bleibt offen.

![Verteilung der Eingänge und Vorhersage auf neuen Bildern](figures/formation.svg)

## Was ist vorgegeben, was entwickelt sich?

Die zwei motorischen Gruppen und je acht synchrone Kopien einer
Bewegung sind vorgegeben. Jeder Empfänger der Zusatzregion erhält
sechs verschiedene der 16 Quellen und 16 Bildkontakte. Die
[Entwicklungsregel][rule] bekommt nur die erste Spikezeit jeder
Quelle pro Beobachtung. Die sechs Bilder stammen aus der Übung der
Motorik. Wir messen sie auf eingefrorenen Kopien, **bevor** NERVA
eine der Lampenfolgen erlebt. Die Regel kennt weder die Zugehörigkeit
einer Quelle zu einer Bewegung noch ein gewünschtes Ergebnis.

Zufällig gepaarte Empfänger können einen Eingang tauschen, wenn
dadurch mehr ihrer Eingangspaare innerhalb von 200 µs gemeinsam
feuern. Jede Runde prüft alle 36 Möglichkeiten pro Paar. Doppelte
Quellen sind unzulässig. Quellgrade, Zielgrade, Stärken und
Leitungszeiten bleiben beim Tausch unverändert. Der abschließende
Umbau erfolgt durch Entfernen und Neuanlegen der 768 Kontakte am
ruhenden Graphen mit dem Entwicklungsmechanismus von NERVA.

In der [Vorserie](results/formation-estimates.json.gz) mit sechs Starts
und einer Motorbelegung stieg der Anteil vollständig reiner Empfänger
nach einer, drei, sechs, zwölf und 32 Runden auf 6,6 %, 32,3 %, 53,5 %,
70,3 % und 84,9 %. Die gemeinsamen Treffer auf neuen Bildern lagen
bei 5, 9, 22, 29 und 36 von 72. Aus sechs untersuchten Stärken für die
unveränderte Zufallsstruktur wählten wir 0,160 für die Gegenprobe.
Beim regulären Tausch bleibt die Stärke bei 0,115.

## 32 neue Starts mit zwei Motorbelegungen

Nach dem [vorab veröffentlichten Plan][plan] folgen auf die
Entwicklung 48 Übungen mit den jeweils echten Folgen der ausgelösten
Bewegungen in einer simulierten Umgebung. Im Test gibt es keine
Rückmeldung. Für jedes Bildpaar aus Handlungsbild und Zustand müssen
die richtige Handlung und die Vorhersage der richtigen Lampe unter
**beiden gegensätzlichen Belegungen** gelingen. Fehlende und
mehrdeutige Bewegungen bleiben im Nenner. Die letzte Spalte verlangt
alle vier Kombinationen pro neuer Ansicht.

| Variante | Reine Empfänger | Aktive Empfänger im Mittel | Geübt von 768 | Neu von 768 | Alle vier neu von 192 |
|---|---:|---:|---:|---:|---:|
| Unverändert wieder eingesetzt | 0,83 % | 6,66 | 31 | 1 | 0 |
| Stille Beobachtungen | 0,83 % | 6,66 | 31 | 1 | 0 |
| Zufällige zulässige Tausche | 0,61 % | 6,72 | 23 | 0 | 0 |
| Beobachtungen je Quelle gemischt | 2,14 % | 6,81 | 37 | 6 | 0 |
| Stärke auf 0,160 erhöht | 0,83 % | 20,59 | 559 | 256 | 2 |
| **Entwicklung mit beiden Zeichen** | **85,28 %** | **19,67** | **703** | **370** | **13** |
| Nur drei Ansichten von `i` | 85,28 % | 19,67 | 703 | 370 | 13 |
| 48 Rauschbilder | 77,34 % | 18,65 | 640 | 340 | 13 |
| Entwicklung, inkonsistente Lampenfolgen | 85,28 % | 19,67 | 100 | 63 | 0 |
| Bündel vorgegeben | 100 % | 21,38 | 693 | 377 | 12 |
| Entwicklung, ein Hauptteil | 85,28 % | 19,39 | 692 | 364 | 13 |
| Entwicklung, vier Hauptteile | 85,28 % | 18,99 | 707 | 375 | 16 |

Die ersten zehn Varianten haben dieselbe erste Bewegung in 610 von
768 Fällen richtig. Unterschiede der gemeinsamen Treffer entstehen
somit auf der Vorhersageseite. Die beiden Hauptvergleiche ergeben
folgende gepaarte Änderungen je Netzstart.

* Gegen unabhängig gemischte Beobachtungen beträgt der Vorteil
  **47,40 Prozentpunkte** (97,5-%-Intervall 42,71 bis 51,95),
  positiv in 32 von 32 Starts.
* Gegen die stärkeren Zufallskontakte sind es **14,84 Punkte**
  (9,77 bis 19,79), positiv in 26 von 32 Starts. Dabei werden im
  Mittel sogar 0,92 Zellen weniger aktiv. Die Gesamtzahl aktiver
  Zellen allein erklärt den Unterschied folglich schlecht. Ihre
  Verteilung und Aktivitätszeiten können weiterhin verschieden sein.

Gegenüber den vorgegebenen Bündeln beträgt der Unterschied −0,91
Punkte (beschreibendes 95-%-Intervall −5,73 bis +3,78). Das lässt
auch relevante Nachteile zu. Für zwei Hauptteile gegenüber einem
oder vier ergeben sich +0,78 (−1,82 bis +3,52) bzw. −0,65 Punkte
(−4,30 bis +2,86). Die Daten legen hier keine eindeutige Zahl von
Hemisphären nahe. Mit auf 10.400 µs verzögerter Bewegungskopie
gelingt in allen Bedingungen kein einziger neuer Fall bis 3.300 µs.

## Weshalb schon eine einzige aktive Gruppe genügt

Alle acht Kopien einer Bewegung feuern zugleich oder bleiben
gemeinsam still. Für einen Empfänger mit `k` Eingängen aus der
ersten Gruppe stammen `6 − k` aus der zweiten. Über die Beobachtungen
zählen wir, wie oft Gruppe eins feuert (`A`), wie oft Gruppe zwei
feuert (`B`) und wie oft beide innerhalb von 200 µs feuern (`C`).
Mit `P(k) = k(k − 1)/2` ist der Wert eines Empfängers

~~~text
A P(k) + B P(6 − k) + C k(6 − k).
~~~

Bei jedem Tausch bleibt die Summe der beiden k-Werte erhalten.
In der Wertdifferenz fallen deshalb alle konstanten und linearen
Terme weg. Übrig bleibt die Änderung der Summe von `P(k)` beider
Empfänger multipliziert mit **A + B − 2C**. Ist dieser Faktor
positiv, wählt die Regel bei gleicher Vorschlagsreihenfolge immer
denselben Tausch. Bereits eine einzige Aktivierung nur einer Gruppe
reicht. Bei Faktor null gibt es keinen positiven Tausch.

Der [unabhängige Prüfer](audit_formation.py) rekonstruiert die
ursprüngliche Zufallsverdrahtung, die gemischten Zeitreihen, die
Reihenfolge der Vorschläge und jede Entscheidung. In der Hauptserie
ergeben alle 378 unterscheidbaren Verläufe der gerichteten Regel
mit nur einem künstlichen Gruppenimpuls dieselben Endpunkte und
Tauschzahlen. Die anderen 70 Verläufe ändern keinen Kontakt.
Diese Nachrechnung betrifft die Erklärung der Entwicklung. Die
gemessenen Netze erhalten im Versuch ausschließlich die aufgezeichneten
Bildimpulse.

Die drei Ansichten von `i` liefern in allen 64 Vergleichen exakt
dieselbe Verschaltung und dieselben Testereignisse wie alle sechs
Bilder. Bei den Rauschbildern passiert das 58-mal. Die übrigen
sechs Verläufe enthalten keine einzeln erkennbare Gruppe und
behalten ihre Ausgangskontakte. Ein anspruchsvollerer Test sollte
die vorgegebene Synchronität der acht Kopien auflösen oder weitere
unabhängige Bewegungsgruppen einführen.

## Reproduktion

[264 Simulationen der Vorserie](results/formation.json.gz) ·
[1.536 Simulationen der Hauptserie](results/formed.json.gz) ·
[Einzelwerte und Intervalle](results/formed-estimates.json.gz) ·
[Entwicklung](formation.py) · [Prüflauf](formation_confirmation.py)

Die Nachrechnung umfasst in der Hauptserie 704 Entwicklungshistorien
mit 232.504 akzeptierten Tauschen, 3.072 Vergleiche der gemessenen
Bewegungskopien und 33.792 Verhaltenskennzahlen. Die beiden
Lampenbelegungen jeder Historie beginnen mit identischen Kontakten
und Beobachtungen. Die Intervalle verwenden 99.999 Ziehungen ganzer
Starts. Die folgenden Befehle laufen aus `research`.

~~~sh
export OPENBLAS_NUM_THREADS=1
p=sensory_organization/results
python3 -B -m sensory_organization.audit_formation "$p/formation.json.gz" "$p/formation-estimates.json.gz"
python3 -B -m sensory_organization.audit_formation "$p/formed.json.gz" "$p/formed-estimates.json.gz" --confirmation
python3 -B -m sensory_organization.formation_figure
~~~

[plan]: https://github.com/SirGator/NERVA_Modell/blob/536e200fd3e1328b8db7e98e5ee384d094d46d13/research/sensory_organization/FORMATION_PLAN.md
[rule]: https://github.com/SirGator/NERVA_Modell/blob/95d78c0c1961717c96debf8f058447dfeac83f0a/research/examples/sensory_organization/forecast/formation.rs
