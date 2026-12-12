# H131 · Das Wort ändert die Wahl, der Befehl bleibt aus

**0 von 32 Übungen und 0 von 32 Prüfungen gelöst.** Auch nach
40 Übungen erreichten beide Varianten mit Viertelverstärkung
bei den neuen Fragen jeweils 0 von 2. Der bessere externe
Buchstabenvergleich aus [H130](H130-results.md) ging in diesem
Versuch mit keiner Verbesserung bei der Ausführung einher.

[Vorabplan](H131.md) · [Erhebung](phase_study.py) ·
[Auswertung](phase_score.py) · [Motorische Gegenprobe](H132-results.md)

## Eingaben ohne Vorführung

Alle 32 Prüfungen begannen aus separat geladenen Speicherständen.
Eine Vorschau zeigte den Auftrag in der bereits geöffneten Datei
Aufgabe.txt. Es folgten 16 freie Entscheidungen im offenen Terminal.
Die rekurrenten Gewichte und Motorströme blieben fest, die
schnelle Dynamik lief weiter. Kein Testzustand wurde übernommen.
Das selbstständige Öffnen der Datei gehörte noch nicht zu diesem
Entwicklungsversuch.

Die geübten Fragen begannen mit „Show“. Die neuen Aufgaben lauteten
„Report the contents of this folder.“ und „Report the location
of this folder.“. Hier stand das entscheidende Wort 44 Pixel
weiter rechts. Der Vergleich der beiden Formulierungen enthält
damit auch eine Ortsänderung.

Jede Zeile umfasst vier Prüfungen ab demselben Speicherstand.
Bei Show und Report steht zuerst die erste eigene Taste zur
Inhaltsfrage, dann jene zur Pfadfrage. Nach dem Mittelpunkt
folgt die erste unterschiedliche Entscheidung ab eins. „Rück“
bedeutet Rücktaste. Die Motorimpulse zählen die freien Fenster.

| Verlauf | Übungen | Show | Report | Anschläge | Tastenarten | Enter | Rücktaste | Motorimpulse |
|---|---:|---|---|---:|---:|---:|---:|---:|
| Poisson | 36 | C / A · 1 | A / O · 1 | 64 | 19 | 0 | 17 | 2159 |
| Poisson | 40 | J / J · 3 | E / E · 4 | 62 | 13 | 4 | 5 | 1504 |
| Poisson ¼ | 36 | A / A · 3 | A / A · 8 | 64 | 17 | 0 | 0 | 2480 |
| Poisson ¼ | 40 | M / M · 2 | J / D · 1 | 64 | 16 | 3 | 0 | 1699 |
| Regelmäßig | 36 | C / X · 1 | O / O · 3 | 64 | 19 | 0 | 13 | 2533 |
| Regelmäßig | 40 | Rück / Rück · 9 | Rück / Rück · 5 | 53 | 14 | 0 | 13 | 882 |
| Regelmäßig ¼ | 36 | C / C · 3 | C / C · 3 | 63 | 21 | 3 | 11 | 2652 |
| Regelmäßig ¼ | 40 | M / M · 2 | M / M · 4 | 64 | 19 | 0 | 2 | 1753 |

In allen 16 Paaren änderte der Austausch der Wörter „contents“
und „location“ mindestens eine eigene Entscheidung. Bis zu dieser
Wahl waren alle früheren eigenen Handlungen gleich. In der
Vorschau und jedem Bild bis einschließlich dieser Wahl unterschieden
sich genau 2.000 abgedunkelte Sensorpixel im Wort und kein Pixel
außerhalb. Vor der Abdunklung waren es 2.032. Die Schrift beeinflusste
die Motorik unter diesen Bedingungen. Schon eine Änderung des
räumlichen Musters kann diesen Effekt erklären.

In 512 freien Fenstern gab es 498 eigene Anschläge, 13 Fenster
ohne Motorimpuls und einen unaufgelösten Gleichstand. Alle 29
Tasten kamen vor, darunter 20 L, 52 S, 5 P, 14 W und 13 D.
Keine Prüfung begann mit dem passenden Buchstaben. In keiner
kamen alle erforderlichen Tasten einschließlich Enter vor,
selbst ohne Vorgabe der Reihenfolge. Die zehn Folgebilder nach
Enter zeigten neun unbekannte Befehle und eine leere Eingabe.
Auch nach Rücktasten und vorangegangenen Fehlern gab es keine
richtige abgeschickte Zeile.

Beim Hauptvergleich nach 40 Übungen tippte der regelmäßige
Verlauf mit Viertelverstärkung in der neuen Inhaltsfrage nach
zwei Rücktasten schließlich `mjgsssnsealv`. Bei der Pfadfrage
stand `mjgmsasqepvmxadv` im Terminal. Beide blieben unabgeschickt.
Mit Poisson-Impulsen bei gleicher Verstärkung blieb die erste
Zeile ebenfalls unabgeschickt. Bei der Pfadfrage schickte der
Verlauf nacheinander `dqn` und `baede` ab. Debian meldete beide
Male einen unbekannten Befehl.

## Was änderte sich am Netz?

Die vier Verläufe begannen bei Takt 16.432 mit dem vollständigen
Zustand nach 32 Übungen im passenden Zweig von [H128](H128-results.md).
Die letzte eigene Taste I stand noch zur Rückmeldung an. SHA-256
des Zustands war
`aa93b84003f2c8e9f2c0f1c7de7df87d5fb00c0d47a281e51d21c4d4e9c4ccd2`.

Eine Million verbundene Kernzellen in acht Regionen, insgesamt
1.012.346 Neuronen und 52.014.848 logische Kontakte. Das Netz
außerhalb der isolierten Debian-13-VM erhielt ein abgedunkeltes
Bild des ganzen Desktops mit 1.280 × 800 Pixeln je 320 ms
Modellzeit und die Rückmeldung der letzten eigenen Taste.
Die Helligkeit und beide Richtungen der Helligkeitsänderung
belegen jeweils 64 × 64 Kanäle. Die Helligkeit blieb überall
bei der bisherigen Poisson-Quelle. Nur für die Änderungen
verglichen wir zwei Impulsquellen jeweils bei voller und
geviertelter Verstärkung vor der Begrenzung auf 120 Hz.

Die regelmäßige Quelle summiert den Eingang bis zum nächsten
Impuls. Ihr Rest bleibt beim Wechsel der Rate erhalten. Beim
Wechsel aus H128 begannen diese Quellen mit Rest null. Die
Eingangszellen behielten ihre Sperrzeiten. Die Intervention
ändert die Impulszahlen und den Verlauf der Quellen. Ab der
ersten anderen Handlung können sich auch die folgenden Bilder
unterscheiden. In allen vier regulär gespeicherten Zuständen
der beiden regelmäßigen Varianten hatten jeweils 224 Kanäle
eine Restphase, darunter 220 bei Rate null.

In der isolierten VM waren Aufgabe.txt und Terminal bereits offen.
Das Labor tippte die neuen Aufgaben vorab über die Tastatur ein.
In jeder Übung demonstrierte es während sechs gesperrter Fenster
den passenden Befehl und stellte die leere Eingabezeile wieder
her. Die Identität fremder Tasten ging nie an das Modell.
Nach der Vorführung traf das Netz zehn eigene Entscheidungen.
Ein externer Vergleich von 29 Motorzellen erlaubte je Fenster
höchstens eine physische Taste. Die Rückmeldung jeder eigenen
Taste erreichte 256 Zellen. Es gab keinen Gesprächspartner,
keine externe Belohnung und keinen Rückkanal von der Auswertung.

## Acht weitere Übungen je Verlauf

Die acht Übungen eines Verlaufs dauerten 40,96 Sekunden
Modellzeit. Nach vier und acht Übungen speicherten wir bei
Takt 18.480 und 20.528. Die 40 Übungen eines Verlaufs ergeben
einschließlich der Vorgeschichte 204,8 Sekunden Übungszeit.

| Verlauf | Anschläge 33–36 / 37–40 | Tastenarten | Stille | Gleichstand | Rücktaste | Enter |
|---|---:|---:|---:|---:|---:|---:|
| Poisson | 33 / 32 | 22 | 15 | 0 | 2 | 0 |
| Poisson ¼ | 35 / 35 | 27 | 8 | 2 | 3 | 1 |
| Regelmäßig | 28 / 31 | 25 | 20 | 1 | 2 | 0 |
| Regelmäßig ¼ | 33 / 36 | 26 | 11 | 0 | 2 | 0 |

Von 320 freien Entscheidungen führten 263 zu Anschlägen. In
keiner Übung passte die erste gesendete Taste zur Frage. Nur
einmal drückte das Netz Enter. Auf `bmycy ue` meldete Bash
`bmycy: command not found`. Keine Übung enthielt alle für den
jeweiligen Befehl nötigen Tasten samt Enter.

| Verlauf | Impulse heller / dunkler | Kernimpulse | Zwischen Regionen | Erhöhungen | Absenkungen | Motorimpulse | Mittlerer Motorstrom nach 36 / 40 Übungen |
|---|---:|---:|---:|---:|---:|---:|---:|
| Poisson | 16.374 / 16.094 | 220.523.580 | 380.940.644 | 264.814.086 | 250.642.776 | 5.290 | 8,505 / 7,334 |
| Poisson ¼ | 8.843 / 9.010 | 213.032.177 | 368.018.244 | 252.159.535 | 236.138.266 | 5.359 | 10,272 / 8,487 |
| Regelmäßig | 18.192 / 17.548 | 223.624.687 | 386.289.150 | 270.289.476 | 257.368.791 | 5.361 | 8,504 / 6,278 |
| Regelmäßig ¼ | 9.551 / 9.500 | 216.203.246 | 373.491.427 | 257.736.487 | 242.810.434 | 5.237 | 9,538 / 8,850 |

Die Summen enthalten die 48 Beobachtungsfenster je Verlauf.
Erhöhungen und Absenkungen zählen die Änderungen rekurrenter
Gewichte durch lokale Paarplastizität. Ein Kontakt kann mehrfach
gezählt werden. Die Topologie blieb fest. Jede Motorzelle regelte
ihren Strom lokal mit Rate 1 ab Takt 16.434 und je 205 Anpassungen
in beiden Hälften. [H132](H132-results.md) prüft getrennt, wie
die sichtbare Folge eines vorgeführten Anschlags die Motorwahl
während der Sperre beeinflusste.

## Können die Impulszahlen Vorführungen eigenen Tasten zuordnen?

[H130](H130-results.md) hatte ältere Aufnahmen unter verschiedenen
Einstellungen neu ausgewertet. Dort stieg bei Viertelverstärkung
die Zahl der Treffer eines externen Vergleichs von 8 auf 38
unter 160 Anfragen. Hier blieben die früheren Erfahrungen so
erhalten, wie sie tatsächlich eingetroffen waren.

Der [externe Vergleich](phase_exposure.py) prüfte die 80 neuen
vorgeführten Buchstaben anhand der Impulszahlen auf den 8.192
Änderungskanälen. Für jedes Beispiel suchte er die kleinste
Summe der absoluten Differenzen zu den Folgen eigener Tasten.
Bei verschiedenen Tasten mit gleichem Mindestabstand oder ohne
Beispiele enthielt er sich. Das Netz hatte keinen Zugriff auf
diese Zuordnungen.

| Eigene Beispiele | Richtig | Falsch | Enthaltung |
|---|---:|---:|---:|
| 171 frühere aus H120, H124 und H128 | 11 | 58 | 11 |
| Nur frühere Übungen desselben H131-Verlaufs | 0 | 61 | 19 |
| Beide zusammen | 3 | 64 | 13 |

In der zweiten Zeile war die gesuchte Taste erst bei 41 von
80 Anfragen schon selbst gedrückt und mit auswertbarem Folgebild
vorhanden. Sechsmal stimmten die Zählvektoren exakt überein,
jedes Mal für verschiedene Tasten. Beispielsweise stimmte S
im Fenster 369 mit dem eigenen W aus Fenster 360 überein.
Bei der regelmäßigen Quelle mit voller Verstärkung stützten
sich vier frühere S-Treffer auf dasselbe Beispiel H124.295.
Mit Viertelverstärkung beruhten vier L-Treffer auf H124.296.
Viele gleichartige Vorführungen können dieselbe einzelne
Zuordnung mehrfach zählen. Die Messung ignoriert die genauen
Impulszeiten und die Helligkeit. Sie begrenzt nur diesen
externen Vergleich.

## Wie häufig kommt die Buchstabenfolge ls vor?

Diese [Nebenfrage](H131-fragments.md) entstand nach den ersten
14 Übungen. Wir zählten zusammenhängende Buchstaben innerhalb
der tatsächlich gesendeten Tasten. Pausen entfallen. Enter,
Rücktaste und Leertaste unterbrechen eine solche Folge. Für
die [Referenz](phase_fragments.py) wird innerhalb jedes Versuchs
die Reihenfolge seiner eigenen Tasten gleichverteilt vertauscht.
Im Gast fand keine Vertauschung statt.

| Je 16 Versuche | ls beobachtet | ls im Mittel bei Vertauschung | Anteil mit mindestens so vielen Treffern |
|---|---:|---:|---:|
| Übung Inhalt | 1 | 0,167 | 16,67 % |
| Übung Pfad | 6 | 1,344 | 0,0392 % |
| Prüfung Inhalt | 0 | 1,438 | 100 % |
| Prüfung Pfad | 0 | 0,879 | 100 % |

Besonders häufig kam ls ausgerechnet bei der Frage nach dem
**Pfad** vor. In Übung 35 tippten alle vier Verläufe L, S und Z
direkt hintereinander, jeweils nach genau einem
Buchstaben. In Übung 39 kamen noch zwei ls-Folgen
zur Pfadfrage hinzu. Der Anteil 893 / 2.278.125 bezieht sich
auf unabhängige Vertauschungen. Die vier realen Verläufe teilen
sich ihre Vorgeschichte und wiederholen dieselben Bilder. Die
auffällige Folge wurde nach Sichtung ausgewählt und verschwand
in den Prüfungen. Sie belegt keine gezielte Anwendung. Für pwd
enthielt keine einzelne Tastenfolge alle drei Buchstaben.

[Lean](https://github.com/SirGator/NERVA_Math/blob/4cc2250a3e9e324565e5ba0abe2815bb58bfff5f/research/validation/CheckKeyFragments.lean)
beweist für verschiedene Zeichen eines Musters, dass sich seine
Vorkommen nicht überlappen können. Bei n Anschlägen ist die
erwartete Anzahl für ls gleich n(L) n(S) / n und für pwd gleich
n(P) n(W) n(D) / (n (n−1)), sofern die Folge lang genug ist.
Kürzere Folgen liefern null. Die vollständige Verteilung und
ihre Anteile berechnet das Prüfprogramm mit rationalen Zahlen.
Kleine Beispiele wurden gegen alle Reihenfolgen getestet.

## Messkontrollen und Grenzen

Für die vier Verläufe gibt es je ein Lernprogramm und ein
Prüfprogramm. Der [Bau](phase_build.py) prüfte an drei
gespeicherten Fenstern die ununterbrochene Ausführung gegen
einen Neustart nach dem ersten Fenster. Für alle acht
Programme stimmten Messungen und Enddateien überein. Beide
Programme der unveränderten Poisson-Variante erreichten
außerdem dieselben Messungen und Enddateien wie H128.

Der [vollständige Nachlauf](phase_audit.py) umfasste 512 Übungs-
und 544 Prüffenster. Alle 40 Endzustände stimmten bytegenau
überein. Die [unabhängige Rechnung](phase_check.py) prüfte die
Bildkanäle, die Rückmeldung der eigenen Tasten und das Verhalten
der 29 Motorzellen über 33.792 Takte. Das ergibt 979.968
Beobachtungen einzelner Motorzellen. Einschließlich gesperrter
Fenster zählten wir 21.247 Motorimpulse beim Üben und 23.098
in den Prüfungen. Die höchste gemeldete Prozessspitze des Modells
bei der Erhebung betrug 81,99 MB ohne VM und Aufnahme.
Die 40 Speicherstände umfassten jeweils 58.985.677 bis
59.682.230 Byte.

Die Kamera erfasste Einrichtung, Übungen und Prüfungen mit zehn
Bildern pro Sekunde. Alle 11.302 Bilder bleiben im lokalen
Vollfilm erhalten, darunter 5.243 Wiederholungen und davon
4.172 beim Einrichten mit den zwei Speichervorgängen. Die
erste Vorführung beginnt bei 07:13,9 und die erste Prüfung bei
13:00,5. Der Vollfilm dauert 18 Minuten und 50,2 Sekunden.
Die 41,9 Sekunden lange Kurzfassung enthält die Übungen 39 und 40 bei regelmäßigen
Impulsen mit geviertelter Verstärkung und beide neuen Fragen
am Ende dieses Verlaufs.

Die vier Fortsetzungen teilen sich ein einziges Ausgangsnetz
mit Startwert 71. Jede erhielt nur acht weitere Übungen. Diese
Daten trennen eine Wirkung sichtbarer Unterschiede von einer
erfolgreichen Ausführung. Sie liefern keine allgemeine
Leistungsgrenze für diese Netzgröße und keinen Vergleich der
Lernfähigkeit mit 100 Millionen Kernzellen.

## Reproduktion mit den privaten Archiven

Aus `NERVA_Modell/research`. DATA ist das neue H131-Verzeichnis
neben den früheren Archiven einschließlich H128. GUEST ist eine
isolierte Arbeitskopie des H128-Gasts mit den alten Ansichten.
Für BUILD, MOTORS und SETUP separate private Zielpfade außerhalb
von DATA verwenden. Der Bau der Modellprogramme und des unabhängigen
Prüfers benötigt die in H128 geprüften Quellstände. Modell und
Prüfer laufen in getrennten Diensten mit je 8 GiB Speichergrenze
und deaktiviertem Swap. Die VM erhält separat 4 GiB.

```bash
umask 077
export OPENBLAS_NUM_THREADS=1
python3 -B -m unittest discover -s . -p 'test_phase*.py'
python3 -B -m intrinsic.phase_build "$DATA" "$BUILD"
python3 -B -m intrinsic.phase_desk "$GUEST" "$DATA/setup"
python3 -B -m intrinsic.phase_prepare "$DATA" "$BUILD"
python3 -B -m intrinsic.phase_check "$DATA" "$MOTORS" build
for phase in train tests
do
  python3 -B -m intrinsic.phase_study "$GUEST" "$DATA" "$phase"
  python3 -B -m intrinsic.phase_audit "$DATA" "$phase" --quick
  python3 -B -m intrinsic.phase_check "$DATA" "$MOTORS" "$phase"
  python3 -B -m intrinsic.phase_audit "$DATA" "$phase"
done
python3 -B -m intrinsic.phase_score "$DATA" "$MOTORS"
python3 -B -m intrinsic.phase_exposure "$DATA" "$SETUP/exposure.json"
python3 -B -m intrinsic.phase_fragments "$DATA" "$SETUP/fragments.json"
```
