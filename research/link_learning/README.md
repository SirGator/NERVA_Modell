# LR-0080 · Verkettung gelernter Reizpaare

**Ein einzelner Reiz X löste im Gewebe nacheinander die zugehörigen
Muster Y, Z und W aus.** Die Umgebung hatte nur einzelne Zweierfolgen
gezeigt. Bei getrennten Gruppen erfüllten 76/128 und 90/128 Zuordnungen
auch die strenge Erwerbsprüfung mit fehlenden Eingängen. Mit einer
Überlappung von vier Stellen je 16er-Gruppe verfehlten beide
Nachprüfungen das gemeinsame Ziel.

[Pilot](PILOT.md) · [Vorabplan](PLAN.md) · [Überlappung](OVERLAP.md) ·
[Eingriff an gemeinsamen Orten](COMMON.md) · [Alle Arme](results/summary.csv) ·
[Unsicherheit](results/effects.csv) · [Entscheidungen](results/gates.json)

## Was das Gewebe erlebt

Der [Rust-Host](../examples/link_learning.rs) zieht für jede der
256 Zellen 64 verschiedene zufällige Eingänge, insgesamt 16.384
gerichtete Kontakte. Er kennt keine Reizidentitäten. Die 3D-Orte
bleiben fest und haben hier keinen Einfluss auf die Kontaktwahl.
Die [externe Belegung](schedule.py) definiert zufällige Reizgruppen
und drei unabhängige Permutationen erst getrennt von dieser Konstruktion.
An jedem Ort gilt dieselbe Dynamik. Eingangsgruppen sind hier durch
die physikalische Reizdarbietung vorgegeben.

| Lernblock | Extern gezeigte Paare | Probe mit nur X | Erforderliche interne Folge |
|---|---|---|---|
| 1 | X und danach Y | kein Y, Z oder W | Y |
| 2 | Y und danach Z | kein Y, Z oder W | Y, Z |
| 3 | Z und danach W | kein Y, Z oder W | Y, Z, W |

Es gibt vier Zuordnungen je Stufe. Die Reihenfolge der vier Paare
wechselt pro Durchgang. Jedes Paar wird 16-mal gezeigt. Auf den
fortgesetzten Lernzustand wirken nur physische Ereignisse und
lokale Paar-STDP. Die Proben erfolgen auf Kopien. Y, Z und W werden
während des Abrufs aus X zu keinem Zeitpunkt nachgeliefert.
Die Auswertung erfolgt nach Ende des Rust-Prozesses. Eine Antwort
löst die nächste durch die gewöhnlichen Synapsen des Graphen aus.

Ein Zeitschritt der Auswertung entspricht einer einheitlichen
Leitungszeit von 1,5 ms. Die externen Lernimpulse lagen 2 ms
auseinander. Für jede erwartete Antwort müssen mindestens vier
verschiedene Zellen der zugehörigen Gruppe feuern, mehr als in
jeder Alternativgruppe. Jeder Gleichstand scheitert. Eine richtige
Endgruppe allein genügt nie. Die gesonderte Prüfung gegen alle
16 Gruppen an allen Prüfzeitpunkten ergibt dieselben strengen
Ergebnisse wie die Prüfung der vier Alternativen der jeweiligen Stufe.

## Hauptversuch

Je Serie acht Netzstarts × vier Belegungen, pro Sitzung vier Ketten.
Die Intervalle ziehen Netzstarts und Belegungen jeweils gemeinsam
über alle Bedingungen. Sie berücksichtigen die Abhängigkeit der vier
Ketten. Je Spalte 128 Zuordnungen in 32 Sitzungen.

| Erforderliche Reaktion im lernenden Arm | Serie 1 | Serie 2 |
|---|---:|---:|
| Y nach X nach erstem Block | 127 | 128 |
| Y und Z nach X nach zweitem Block | 121 | 123 |
| Y, Z und W nach X nach drittem Block | 102 | 115 |
| Dasselbe nach acht weiteren Leerfenstern | 102 | 115 |
| Nach Ruhe bei einem Viertel fehlender X-Eingänge | 81 | 98 |
| Streng, erster Übergang | 123 | 123 |
| Streng, beide Übergänge | 100 | 103 |
| Streng, alle drei und nach Ruhe | **76** | **90** |

Die strenge Bedingung fordert für jede zur Kette gehörende
Direktverbindung zunächst einen Fehlschlag auf beiden Eingangsvarianten.
Vom Erwerbsblock an müssen der Direktabruf aus jedem einzelnen
Hinweis und die bisherige Folge aus X in allen späteren Prüfungen
gelingen, sauber und bei Ausfall eines Viertels der Hinweisstellen.
Das zusätzliche Verlangen eines Fehlschlags direkt vor dem jeweiligen
Erwerbsblock änderte die Ergebnisse nicht. Geprüft wird die Reaktion
der Population, kein durchgehender Erhalt jeder einzelnen Zellkennung.

Die Anteile sind 59,4 % [45,3 bis 70,3] und 70,3 % [58,6 bis 81,3].
Die vorab gesetzte Mindestquote von 50 % gilt dem beobachteten Anteil.
Die Untergrenze der ersten Serie liegt darunter. Die Differenzen zu
allen fünf Kontrollen überschreiten 25 Prozentpunkte mit jeweils
positiver unterer Intervallgrenze.

| Streng nach Ruhe | Serie 1 | Serie 2 |
|---|---:|---:|
| Gewichte eingefroren | 0 | 0 |
| Alle Zuordnungen gleich häufig durchmischt | 0 | 0 |
| Nur Zuordnung X→Y durchmischt | 0 | 1 |
| Nur Zuordnung Y→Z durchmischt | 0 | 0 |
| Nur Zuordnung Z→W durchmischt | 1 | 0 |

Jeder durchmischte Block behält die Häufigkeiten der Einzelreize.
Jede der vier möglichen Folgen je Eingang kommt viermal vor. Eine
Kontrolle mit konsistent vertauschtem zweitem Übergang ergab nach
Ruhe 109 / 115 vollständige saubere Folgen für die neue Zuordnung.
Beim Tausch im dritten Block waren es 106 / 115. Bei Prüfung gegen
die ursprüngliche Folge waren es jeweils null. Es handelt sich um
anders gepaarte Lernerfahrungen auf identischen Starts. Umlernen
einer bereits etablierten Kette wurde hier nicht untersucht.

## Unterbrechung und Alternativerklärungen

Unterbrechen der Ausgänge des passenden Y auf der Prüfkopie erhielt
die erste Antwort exakt. Vollständige Folgen fielen von 102 / 115 auf
0 / 0. Die Sperre einer anderen Y-Gruppe erhielt 102 / 115. Beide
Eingriffe betrafen je 16 Quellen, über alle Prüfungen je Serie genau
130.967 / 131.118 Kontakte, davon 105.004 / 107.512 erregend. Die
summierten Gewichtsbeträge betrugen für beide Eingriffe je 11.579,7 /
11.651,9. Die intakten Quellaktivitäten waren dagegen sehr verschieden.
Im ersten Zeitfenster feuerten 1356 / 1426 von je 2048 möglichen
Y-Quellfällen, in den jeweiligen Kontrollgruppen null.
Die Sperre belegt die Wirkung dieser aktiven Ausgänge auf die spätere
Antwort. Die Kontrollsperre ist nicht aktivitätsgleich. Weitere
beteiligte Pfade bleiben möglich.

## Überlappende Reizgruppen

Die [neuen Serien](OVERLAP.md) verwenden je sechs Netzstarts und
drei Belegungen, 72 Zuordnungen je Arm. Jede präsentierte Gruppe hat
weiterhin 16 Stellen. Die Bewertung entfernt gemeinsame Stellen aus
allen Kandidatenzählungen. Vier notwendige eindeutige Zellen sind
bei kleineren exklusiven Gruppen ein relativ höherer Anspruch.

| Gemeinsame Stellen | Y streng | Y und Z streng | Vollständig streng nach Ruhe |
|---|---:|---:|---:|
| Keine | 71 / 68 | 61 / 51 | 58 / 41 |
| Vier nur bei X | 69 / 61 | 62 / 48 | 56 / 32 |
| Vier auf allen Stufen | 67 / 55 | 41 / 27 | 20 / 13 |
| Acht nur bei X | 35 / 31 | 22 / 19 | 6 / 13 |
| Acht auf allen Stufen | 24 / 22 | 4 / 4 | 0 / 0 |

Das vorbereitete Kriterium für vier gemeinsame Stellen auf allen
Stufen scheiterte. Die starke Abnahme über die Folge kann verschiedene
Ursachen haben. Neben der gemeinsam ausgelösten Aktivität ändern sich
die Zahl eindeutiger Signale und die Verteilung der Reizdosis.

### Hilft Weglassen der gemeinsamen Reizanteile?

Ein [weiterer Eingriff](COMMON.md) hält alle zwölf exklusiven
Stellen konstant. Die vollständige Testdarstellung enthält weiterhin
die vier gemeinsamen Stellen. Bei vollständigem Training gelangen
20 / 20 strenge Erfolge je 72, beim Weglassen des gemeinsamen
Anteils im Training noch 4 / 8. Das entspricht −22,2 [−37,5 bis −11,1]
und −16,7 [−27,8 bis −1,4] Prozentpunkten. Bei gleich vielen Impulsen,
aber Weglassen von vier exklusiven anstelle der gemeinsamen Stellen
waren es 3 / 0. Der Unterschied der zwei reduzierten Varianten bleibt
in Serie eins unsicher. Bei Weglassen gemeinsamer Anteile sowohl beim
Erwerb als auch beim Abruf gelangen 3 / 2. Die Probe ändert auch die
physische Ladung. Aus diesem Versuch folgt keine Regel, die gemeinsame
Merkmale pauschal unterdrücken sollte.

[Einzelreihen](results/common.csv) · [Kontraste](results/common_effects.csv) ·
[Entscheidung](results/common_gates.json)

## Grenzen und Folgeversuch

Die Verkettung funktioniert unter synchronen, getrennt adressierbaren
Eingängen in einem dichten Zufallsgraphen mit festen Leitungszeiten.
Die Testdauer beträgt 6,592 s simulierter Entwicklung, davon 256 ms
zusätzliche Ruhe nach der letzten Blockpause. Das belegt keine
langfristige Speicherung, Wahrnehmung aus Rohbildern, logische
Schlussfolgerung, freie Planung oder Verwendung eines Werkzeugs.
Die Eigenschaft ist vereinbar mit lokaler assoziativer Reaktivierung.
Einzelne Zellen können mehreren Messrollen dienen. Der Graph erhält
weder eine globale Zielfunktion noch eine Rückmeldung aus der Prüfung.

Als Nächstes zeitliche Streuung der Eingänge und Leitungen getrennt
erhöhen. Ein vorab festgelegtes breiteres Zeitfenster auch auf der
bisherigen Referenz anwenden. Bei konstanter Anzahl von zwölf exklusiven
Stellen die fehlende Ladung entweder auf dieselben Stellen verteilen
oder durch gleich starke wechselnde Hintergrundimpulse ergänzen.
So lassen sich reine Untererregung und stabile gemeinsame Hinweise
besser unterscheiden.

## Reproduzieren

Ab `NERVA_Modell/research` mit benachbartem NERVA, lokalem Cargo-Cache,
Python und NumPy. `verify.sh` prüft Simulation, Eingriffe, Zeitmessung,
alle Auftrags- und Ausgabehashes sowie sämtliche deterministischen
Tabellen. Optional einen neuen Ordner zum Aufheben der Rohdaten angeben.

```bash
python3 -m link_learning.audit
PYTHON=python3 WORKERS=8 bash link_learning/verify.sh
```

* [Studiensteuerung](study.py), [Auswertung](analysis.py),
  [Intervalle und Kriterien](effects.py), [unabhängiger Maskenvergleich](audit.py).
* `results/{one,two,overlap1,overlap2,common1,common2}` enthält je
  ein Manifest mit Ausgangsrevisionen, Quell- und Binärhashes,
  Rechenumgebung und Aufträgen. Der technische Pilot ist ausgeschlossen.
  Nachmessungen erweiterten die Steuerung um die zusätzlichen Arme.
* `runs.csv.gz` hält Hashes von Graph, Anfrage, Antwort, Präfixen und
  Endgewichten fest. `windows.csv.gz` enthält die 206 fortgesetzten
  Fenster, `probes.csv.gz` die 133 Diagnosefenster je Sitzung samt
  Spike-Masken und Eingriffsgrößen. Bit i bedeutet Zellkennung i.
  `cases.csv.gz` enthält pro Zuordnung die einzelnen Stufen und
  Gesamterfolge. `resources.csv.gz` enthält CPU- und Wandzeit in µs
  und Spitzen-RSS in KiB je Prozess. Die Referenz ist das CPU-Backend.
