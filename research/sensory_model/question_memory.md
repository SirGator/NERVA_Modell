# Wenn eine zweite Frage die entgegengesetzte Auswahl verlangt

Mit der bisherigen Begrenzung der Eingänge lernt NERVA zunächst
alle 54 Fälle. Nach weiteren 192 Übungen mit anderen Fragebildern
gelingen 51 Fälle für die neue Regel. Von der alten bleibt kein
vollständiger Fall übrig. Bei einer **Begrenzung der Ausgänge**
und veränderten Schwellen gelingen in der Vorserie **33 von 54
Fällen für beide Regeln**.

[Übungsfolgen](question_memory.py) · [Schwellenversuch](question_scale.py) ·
[Unabhängige Nachrechnung](audit_question_memory.py) ·
[Plan für 24 neue Starts](QUESTION_PLAN.md) · [Ergebnisse](question_confirmation.md)

## Die beiden Zuordnungen

In der ersten Phase zeigen wir 96 Übungen mit w und g. Die zweite
Phase vertauscht für 192 Übungen die Bedeutung der beiden Fragen
und kann andere Fragebilder einführen. Die Motoradressen und
die übrigen Bilder bleiben gleich. Nach 96, 192 und 288 Übungen
prüfen wir beide Regeln ohne weitere Gewichtsänderungen.

Jeder der drei Starts 31300 bis 31302 liefert sechs Zeichenpaare
in drei neuen Ansichten. Ein vollständiger Fall verlangt alle
acht Entscheidungen zu einem Paar und 16 Entscheidungen mit einer
leeren Position. Bei leerem Ziel muss die Motorik still bleiben.
Zwei Netze pro Start lernen bei denselben Bildern die jeweils
andere Bedeutung. Für einen **gemeinsamen Erfolg** muss derselbe
Fall nach der ersten Phase und am Ende für die erste Regel sowie
am Ende für die zweite Regel gelingen. Bei h, r und y prüfen wir
die entsprechende innere Auswahl ohne gelernte Zielbewegung.

Vier Varianten unterscheiden die Überschneidung der Eingänge.

- **Gleich** verwendet weiterhin w und g. Bei identischen
  Prüfungen sollen gleichzeitig entgegengesetzte Antworten
  erfolgen. Das ist die Kontrolle für einen unlösbaren Konflikt.
- **Unverändert** verwendet die neu gerasterten u und f mit
  derselben lokalen Messung wie bei w und g. Von den 62 in der ersten
  Phase durch Fragen aktivierten Elektroden werden 36 auch von
  den 58 der zweiten Phase verwendet.
- **Zufällig** ordnet die 128 Elektroden des zweiten Fragepaars
  einmal pro Start um. In der Übung bleiben 31, 24 und 24
  gemeinsame Adressen. Die Überlappungen innerhalb dieses
  Fragepaars bleiben gleich.
- **Getrennt** legt die in der zweiten Übungsreihe aktiven
  Adressen in den freien Bereich der ersten. Nur Übungsbilder
  bestimmen diese Zuordnung. Neue Ansichten dürfen trotzdem
  gemeinsame Adressen benutzen. Die Trennung ist eine
  experimentelle Vorgabe.

## Was die örtliche Begrenzung verändert

Nach jeder Übung begrenzt das Netz die Gewichte. Ursprünglich
hat jede der 32 Auswahlzellen eine Eingangsgrenze von 1,075
und jede der 32 Vorhersagezellen eine von 1,0. Ihre Summe
beträgt 66,4. Im Versuch hat jede der 128 Quellzellen eine
gemeinsame Grenze für die 64 lernenden Ausgänge in beide
Regionen. Bei 0,51875 ist die Gesamtsumme ebenfalls 66,4.
Bei 0,85 beträgt sie 108,8 und bei 1,3 beträgt sie 166,4.
Eine weitere Kontrolle mit Grenze 64 lässt jede mögliche
Summe zu. Die Eingangsgrenze der Motorzellen bleibt bei 0,5.

| Fragebilder | Grenze | Erste anfangs | Erste am Ende | Zweite am Ende | Gemeinsam | Geänderte Gewichte an Quellen der ersten Fragegruppe allein |
|---|---|---:|---:|---:|---:|---:|
| Gleich | Ziel | 54 | 0 | 51 | 0 | keine solchen Quellen |
| Unverändert | Ziel | 54 | 0 | 51 | 0 | 5.952 |
| Zufällig | Ziel | 54 | 0 | 48 | 0 | 8.704 |
| Getrennt | Ziel | 54 | 0 | 48 | 0 | 15.744 |
| Unverändert | Quelle 0,51875 | 0 | 0 | 0 | 0 | 0 |
| Unverändert | Quelle 1,3 | 21 | 24 | 48 | 12 | 0 |
| Getrennt | Quelle 1,3 | 21 | 45 | 43 | 13 | 0 |
| Unverändert | Quelle 64 | 54 | 0 | 0 | 0 | 14 |

Die letzte Spalte zählt Gewichte, die am Ende der zweiten Phase
einen anderen Wert als nach Phase eins haben. Ihre Quellzellen
feuern bei Fragen in der ersten Übung, bei Fragen in der zweiten
Übung bleiben sie still. Auch die späteren Zeichen können solche
Zellen anregen. Eine Änderung ist daher für sich genommen kein
Beweis für einen bestimmten Verursacher. Unveränderte Kontakte
reichen allein ebenfalls nicht aus. Besonders deutlich wird das
bei der kleinsten Quellgrenze, bei der schon die erste Phase
scheitert.

## Schwellen an die veränderten Gewichte anpassen

Die folgende Auswahl stammt aus einer zweiten offenen Suche
mit denselben Starts. Die ursprüngliche Auswahlschwelle ist
1,08 und die Schwellen der Vorhersage liegen zwischen 0,26
und 0,54. Wir ändern beide Bereiche und behalten die 12.288
lernenden Kontakte bei.

| Fragen | Quellgrenze | Auswahl | Vorhersage | Erste anfangs | Erste am Ende | Zweite am Ende | Gemeinsam / 54 | Transfer / 27 |
|---|---:|---:|---|---:|---:|---:|---:|---:|
| Unverändert | 0,51875 | 0,925 | 0,10 bis 0,235 | 30 | 18 | 24 | 9 | 6 |
| Unverändert | 0,85 | 0,985 | 0,15 bis 0,35 | 42 | 18 | 45 | 18 | 9 |
| Unverändert | 1,3 | 1,025 | 0,21 bis 0,45 | 54 | 33 | 51 | **33** | 18 |
| Getrennt | 0,51875 | 0,925 | 0,10 bis 0,235 | 30 | 51 | 36 | 21 | 12 |
| Getrennt | 0,85 | 0,985 | 0,15 bis 0,35 | 42 | 51 | 42 | 30 | 15 |
| Getrennt | 1,3 | 1,025 | 0,21 bis 0,45 | 54 | 51 | 51 | **51** | 27 |

Bei unveränderten u und f gelingen mit 1,3 nach den ersten 96
Gegenübungen noch alle 54 alten und 36 neue Fälle. Nach 192
Gegenübungen sind es 33 alte und 51 neue. Die 33 gemeinsamen
Erfolge verteilen sich als 9, 12 und 12 auf die drei Starts.
Die größere Summe und die geänderten Schwellen können zu diesem
Befund beitragen. Die [Folgeprüfung](QUESTION_PLAN.md) vergleicht
unter anderem Quellgrenzen und Zielgrenzen bei gleicher erlaubter
Gesamtsumme und gleichen Schwellen. Ein
[Tausch der beiden Fragebilder bei fünf Messungen](question_layout.md)
zeigt außerdem, wie viel von der konkreten Zuordnung abhängt.

## Belege und Nachrechnung

Die beiden Archive enthalten die vollständigen Prüfungen
und Gewichtszustände. Die unabhängige Rekonstruktion kontrolliert
insgesamt 264 Netze, 323.928 Folgen, 65.000.848 Impulse und
38.563.072 synaptische Aktualisierungen.

- [Grenzen](results/question-memory.jsonl.xz) und [Fallmasken](results/question-memory-estimates.json.gz)
- [Schwellen](results/question-scale.jsonl.xz) und [Fallmasken](results/question-scale-estimates.json.gz)

~~~sh
cd research
export OPENBLAS_NUM_THREADS=1
p=sensory_model/results/question-memory
python3 -B -m sensory_model.question_memory "$p.jsonl.xz" --estimates "$p-estimates.json.gz"
python3 -B -m sensory_model.audit_question_memory "$p.jsonl.xz" "$p-estimates.json.gz"
p=sensory_model/results/question-scale
python3 -B -m sensory_model.question_scale "$p.jsonl.xz" --estimates "$p-estimates.json.gz"
python3 -B -m sensory_model.audit_question_memory "$p.jsonl.xz" "$p-estimates.json.gz" --scale
~~~
