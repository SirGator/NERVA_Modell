# H199 · Weniger Wiederholungen und mehr untersuchte Tasten

[Versuchsplan](H199.md) · [Durchführung](damped_feedback.py) · [Nachlauf](damped_audit.py) · [Kontakte](damped_contacts.py) · [Vier Verläufe](feedback_exploration.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/87932ccc229fd45eb5ffef2c656494784512d62d/research/validation/CheckDampedFeedback.lean)

**Mit lokaler Eigenhemmung sank die Zahl unmittelbarer
Tastenwiederholungen in den Prüfungen von 311/360 auf 46/355.
Die Netze erlebten mehr verschiedene Buchstaben mit der dazu
passenden Bildänderung. Keiner der 24 Aufträge gelang.**

## Was änderte sich?

Wie in [H197](H197-results.md) starteten beide Lernverläufe am
identischen H131-Zustand nach vierzig Übungen. Eine Million verbundene
Kernzellen in acht Regionen, insgesamt 1 012 375 Zellen und 52 044 805
Modellkontakte. Das Labor öffnete Aufgabe.txt und Terminal in der
isolierten Debian-13-VM. Bei view blieb die letzte Tastenwirkung
bis zum Abschlussbild sichtbar. Bei reset sah das Netz dann bereits
die leere Zeile. Die acht externen Vorführungen pro Verlauf wurden
über Einzelanschläge ausgeführt. Das Netz außerhalb der VM erhielt nur
gedämpfte Bilder und Rückmeldung über die eigene ausgeführte Taste.
Es gab keinen Chat, keinen Zugriff auf die Datei und keine Bewertung
als Eingabe.

Die vorhandene [H136-Hemmung](H136-results.md) wirkte in allen
Übungen und Prüfungen. Bei der nächsten Beobachtung nach einer
eigenen Taste sinkt der Antrieb der zugehörigen lokalen Zelle um
128. Die Taste bleibt verfügbar. Die Größe des Abzugs ist konstruiert.
Weder der Inhalt der Aufgabe noch das Urteil über einen Buchstaben
beeinflussen diese Regel. Die zusätzliche Festigung aus H195 war aus.

Im ersten Übungsdurchgang waren die ersten neun freien Entscheidungen
identisch mit H197. Vor der zehnten Wahl lag in beiden Fällen die
Kopie von u vor. Die Hemmung unterdrückte den lokalen Impuls für u.
Bei bis dahin gleichen Eingaben wechselte der Motor von u auf z.
Das war Fenster 15 mit Zählung ab null. Alle folgenden Eingaben
konnten sich dadurch unterscheiden.

## Welche Erfahrungen kamen tatsächlich an?

Jede gesendete Buchstabentaste wurde mit dem Bildwechsel in der
darauffolgenden Beobachtung gepaart. Für das Hauptmaß musste dieser
exakt zum jeweiligen H136-Muster passen. Der Vergleich erfolgte
außerhalb des Modells. Die noch aus H131 ankommende Kopie zählt
beim Lernen mit, bei der Erkundung neuer Tasten bleibt sie außen vor.

| Reihe | Schluss | Eigene Tasten / Pausen | Verschiedene Buchstaben | Davon mit passendem Folgebild | Direkte Wiederholungen | Lokale Treffer nach 4 → 8 |
|---|---|---:|---:|---:|---:|---:|
| H197 | view | 73 / 7 | 10 | 10 | 52/65 | 10 → 10 |
| H197 | reset | 73 / 7 | 17 | 17 | 46/65 | 7 → 11 |
| H199 | view | 66 / 14 | 21 | 21 | 2/58 | 13 → 21 |
| H199 | reset | 68 / 12 | 22 | 19 | 4/60 | 15 → 18 |

Bei H199 reset fehlte für d, g und k die passende Bildänderung.
Die 21 unterschiedlichen passenden Buchstaben in view entstanden
aus 58 passenden Einzelbeobachtungen, die 19 in reset aus 54.
Beim erneuten Prüfen der 26 lokalen Zuordnungen ohne Kopie
reagierten nach acht Übungen beide Varianten unter den fünf
Befehlsbuchstaben eindeutig auf l, s, p und w. Beiden fehlte d.
Eine größere Vielfalt von Anschlägen allein belegt keine gezielte
Suche nach Informationen.

Ein isolierter Tausch der Schlussbilder bei unveränderten Tasten
senkte die lokalen Treffer in view nach vier Übungen von 13 auf 11,
nach acht von 21 auf 19. Am Ende fehlten a und t. In reset stieg
die Zahl von 15 auf 17 und von 18 auf 22. Am Ende kamen d, g, k
und t hinzu. Diese Rechnung verändert keine spätere Handlung.

## Was geschah in den Prüfungen?

Ab jedem Zwischenstand liefen sechs getrennte Aufgaben mit
eingefrorenem Lernen. Auf eine Vorschau folgten sechzehn freie
Entscheidungen. Die beiden neuen Fragen mit Print nach acht Übungen
blieben bei view und reset jeweils bei 0/2. Über alle Prüfungen
war schon der erste gesendete Anschlag falsch. Die 24 Enter-Eingaben
schickten auch leere Zeilen ab. Keine Zeile enthielt den gesuchten
Befehl. In der Tabelle stehen E für Enter, B für Rücktaste, _ für
Leerzeichen und - für Pause. Jede Folge zeigt alle 16 Fenster.

| Stand | Aufgabe | Inhalt | Ort | Erste unterschiedliche Wahl ab 1 |
|---|---|---|---|---:|
| view4 | Show | `gljiisisblBctvBt` | `gjjiisisbojvjwwb` | 2 |
| view4 | Report | `gjsiifisg-rvbv_d` | `gjciifisg-rvbv_d` | 3 |
| view4 | Print | `gjwiisisgljvj_mt` | `gjcizs_ogljvjmmt` | 3 |
| view8 | Show | `EnyEExjEwhuhBaBq` | `EvpEeuovpvEtapha` | 2 |
| view8 | Report | `nwppiy-EEpEEaEwv` | `xnppiyhlpfuxaaee` | 1 |
| view8 | Print | `Eyapjyjebdreaete` | `Eyapjyjyptrezete` | 8 |
| reset4 | Show | `gllih_z_gl_tt_dd` | `glwih_z_zo_tv__t` | 3 |
| reset4 | Report | `gllihf__gt_vo_dd` | `glcihf__gl_vo_dd` | 3 |
| reset4 | Print | `gllih-EE_zjoz___` | `gzlih-EE_z_cz__t` | 2 |
| reset8 | Show | `EvaouyoEedqqvlqc` | `nnkzholdddddlddd` | 1 |
| reset8 | Report | `hnaniluldduxaddq` | `nnqziluddduxaddq` | 1 |
| reset8 | Print | `hjyzhEtqddqEaehc` | `hqyzhExqddqEadhc` | 2 |

Bei jedem Fragepaar unterschieden sich die Sensorbilder von der
Vorschau bis einschließlich der ersten unterschiedlichen Wahl an
genau 2 000 Pixeln im Aufgabenwort und sonst nirgends. Die eigenen
Tastenkopien waren bis dahin gleich. In H199 unterschieden sich die
Folgen bei allen zwölf Paaren, in H197 bei vier von zwölf. Ein
Einfluss der Schrift auf eine Entscheidung reicht für eine Deutung
von „contents“ und „location“ noch nicht aus.

| Zustand | Wiederholungen H197 | Wiederholungen H199 | Lokale Schwellenwechsel H199 |
|---|---:|---:|---:|
| view 4 | 72/90 | 8/88 | 43 |
| reset 4 | 82/90 | 15/88 | 71 |
| view 8 | 81/90 | 7/89 | 70 |
| reset 8 | 90/90 | 16/90 | 47 |

Eine Gelegenheit ist ein freies Fenster direkt nach einer eigenen
Taste. Bei der Schwellenprüfung halten wir die jeweilige Erfahrung
in H199 fest und entfernen rechnerisch nur den Abzug im aktuellen
Fenster. Sie zählt lokale Impulse, die dadurch zusätzlich entstünden.
Die Motorentscheidung hängt auch von anderen Bahnen ab.
[H198](H198-results.md) prüft diese Unterscheidung an der Kontrolle.

## Lernverlauf und Reichweite

| Während der 136 Lernfenster | view | reset |
|---|---:|---:|
| Kernimpulse | 239 993 884 | 238 839 938 |
| Übertragungen zwischen Regionen | 414 579 030 | 412 579 149 |
| Motorimpulse | 5 542 | 5 660 |
| Rekurrente Gewichte erhöht | 292 417 479 | 290 267 240 |
| Rekurrente Gewichte abgesenkt | 277 750 675 | 275 454 366 |
| Verschiedene bereits leitend benutzte Musterkontakte | 2 354 | 3 187 |
| Davon am Ende noch leitend | 2 353 | 2 903 |
| Alle am Ende leitenden Musterkontakte aus 29 696 | 2 381 | 3 098 |

Lean zeigt für die lokale Regel den genauen Ausfallbereich bei Kopie
und Grundantrieb von 8 bis einschließlich 135. Bei derselben Folge
von Eingaben und Lernfreigaben bleiben die Gewichte gleich. Eine
andere eigene Kopie kann diese Gleichheit aufheben. Das erklärt die
Grenze der isolierten Rechnung. H199 kombiniert andere Lernerfahrungen
und laufende Eigenhemmung im Test. Es gibt nur einen gemeinsamen
Startzustand. Die Anzahl der Fenster ist keine Stichprobengröße
unabhängiger Netze.

## Nachprüfung

Die erzeugten Modellquellen stimmten mit der H136-Variante überein.
Der Neustart während der ersten 16 Beobachtungen stimmte mit dem
durchgängigen Lauf überein. Das vollständige Netz reproduzierte
272 Lernfenster, 408 Prüffenster und alle 28 Endzustände.
Die synchronen Aufnahmen umfassen 1 754 und 2 194 Bilder bei 10 Hz,
darunter 275 und 191 gehaltene Kamerabilder. Ab `research/` mit
privaten Messarchiven und freien Ausgabezielen

```sh
python -B -m unittest intrinsic.test_damped_contacts intrinsic.test_feedback_exploration
python -B -m intrinsic.damped_audit "$INTR/H199" train
python -B -m intrinsic.damped_audit "$INTR/H199" tests
python -B -m intrinsic.damped_contacts "$INTR/H199" "$INTR/check-H199/contacts.json"
python -B -m intrinsic.feedback_exploration "$INTR" "$INTR/setup-H199/check.json"
```

SHA-256 von Kontaktprüfung und Vergleich der vier Verläufe

- `f84845d639ea9babbf33ecf1e378f8ae4f3b9c038d887870170c143e3ba0ac24`
- `cc0f4484c5ae73ce16eb7b74d3f8c19978713d214896ff7aeaf0bacbe90f433a`
