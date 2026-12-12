# H129 · S und W lösten das gleiche Änderungsmuster aus

**Im Änderungszweig der Sensorik erzeugten die vorgeführten
Buchstaben S und W bei allen 64 Vorkommen exakt dieselben
Kanalraten.** Aus den Originalraten ordnete ein externer
Vergleich 26 von 160 Buchstaben der richtigen Taste zu. Aus den
tatsächlich empfangenen Impulszahlen gelangen ihm zehn Treffer.
Die Messung betrifft die Vorführungen von [H128](H128.md). Sie
misst keine vom Netz gelernte Buchstabenzuordnung.

[Plan](H129.md) · [Vergleich](binding_exposure.py) ·
[Alternative Raten](binding_cap.py) · [Sensorik](../examples/hundred/pool.rs)

## Wo die Beispiele fehlten

Alle 160 vorgeführten Buchstaben hatten ein früheres eigenes
Beispiel. Nur 90 hatten ein Beispiel an der richtigen Schreibspalte.
L und D fehlten dort sogar nach allen für die Anfragen verfügbaren
Übungen. Diese Lücke blieb bestehen, obwohl alle fünf Tasten im
Archiv vertreten waren. Der Vergleich über das ganze Bild fand
in jedem Fall dieselben nächsten Beispiele wie die Kontrolle mit
gleicher Spalte. Bei L lieferte der Ratenvergleich stets V.

| Taste | Anfragen | Gleiche Spalte verfügbar | Richtige Zuordnung aus Raten | Aus Impulszahlen |
|---|---:|---:|---:|---:|
| L | 32 | 0 | 0 | 0 |
| S | 32 | 32 | 0 | 7 |
| P | 32 | 26 | 26 | 3 |
| W | 32 | 32 | 0 | 0 |
| D | 32 | 0 | 0 | 0 |

Die vorgeführten Buchstaben S und W stehen jeweils
in der zweiten Spalte. Alle S und W führten beim Vergleich der
Raten zur Enthaltung wegen Gleichstand. Die Änderungsraten hatten
für fünf Tasten nur vier verschiedene Muster. Die Impulszahlen
ergaben 151 verschiedene Muster bei 160 Vorführungen. Davon
wurden 129 falsch zugeordnet und 21 blieben ohne Entscheidung.

| Fortsetzung | Verwertbare eigene Anschläge | Raten richtig je 20 in Hälfte 1 / 2 | Impulse richtig je 20 in Hälfte 1 / 2 |
|---|---:|---:|---:|
| Passend | 104 von 120 | 3 / 4 | 1 / 2 |
| Vertauscht | 106 von 122 | 3 / 4 | 1 / 1 |
| Fest passend | 137 von 153 | 3 / 4 | 0 / 2 |
| Fest vertauscht | 136 von 152 | 1 / 4 | 1 / 2 |

In H128 waren nur die letzten Anschläge vor Übungsende ohne
passendes Folgebild im selben Versuch. Für alle 710 verwertbaren
Ereignisse einschließlich Vorgeschichte und Vorführungen stimmten
bereits die rohen Nachbilder und nächsten Eingangsbilder überein.

Die gemeinsame Umbenennung der 29 Tasten über alle Vorhersagen
ergibt 14.250.600 mögliche Zuordnungen für fünf Zielbuchstaben.
Davon erreichen 965.250 mindestens 26 Ratentreffer und 1.840.518
mindestens zehn Impulstreffer. Die Mittelwerte liegen bei 3,31
und 4,79 Treffern. Diese Anteile von 6,77 und 12,92 Prozent
beschreiben die aufgezeichneten Folgen. Mit wiederholten Bildern
und gemeinsamem Start fehlen unabhängige Wiederholungen für eine
allgemeine Aussage über die Lernwirkung.

## Die Verstärkung vor der Begrenzung

Bei der Nachrechnung mit einem Viertel der Verstärkung wurden
S und W trennbar. Damit stieg die Zahl der richtigen Zuordnungen
**vor der Impulserzeugung** um 64. Alle 70 falschen Zuordnungen
blieben als Fehlerzahl bestehen. Bei jeder der fünf Einstellungen
blieben L und D ohne Treffer. Die Zahl der exakten Übereinstimmungen
mit einem früheren Muster sank von 90 auf 26. Zuvor waren darunter
64 mehrdeutige Fälle.

| Teiler | Muster in 67 früheren eigenen Beispielen | Mehrdeutige Beispiele | Muster der Vorführungen | Mittlere Summe in Hz | Richtige von 160 | Enthaltungen |
|---|---:|---:|---:|---:|---:|---:|
| 1 | 32 | 27 | 4 | 313,89 | 26 | 64 |
| 2 | 32 | 27 | 4 | 252,94 | 26 | 64 |
| 4 | 54 | 0 | 5 | 208,95 | 90 | 0 |
| 8 | 54 | 0 | 5 | 110,20 | 90 | 0 |
| 16 | 54 | 0 | 5 | 55,10 | 90 | 0 |

Für die erste Zeile reproduzierte eine zweite Rechnung die
ursprünglichen Mindestabstände und zugehörigen Tastengruppen
bei allen 160 Anfragen. Der Teiler wurde für beide Ebenen und
alle Positionen gemeinsam angewendet. Er geht auf die Sichtung
der früheren eigenen Beispiele zurück. Die Auswahl ist explorativ.

## Was der Beobachter vergleichen durfte

32 Trainingsübungen pro Verlauf, die ersten 16 gemeinsam. Aus H120
shift wurden 17 eigene Anschläge mit nachfolgendem Sensorbild
übernommen, aus H124 fast 50 von 58. Acht lagen am Übungsende.
Bei allen 67 verwertbaren Anschlägen stimmte bereits das rohe
Nachbild mit dem nächsten Eingabebild überein. Das Programm prüft
auch die Abdunklung, die tatsächlichen Tastendrücke und die Kopie
der eigenen Taste im ersten der 32 Folgetakte. Im gemeinsamen
Archiv standen L dreimal, S dreimal, P zweimal, W fünfmal und D
einmal zur Verfügung. L und P fehlten aber am Zeilenanfang und
D an dritter Stelle. In der zweiten Spalte gab es drei S und ein W.

Dann erweiterte jede der vier Fortsetzungen ihr eigenes Archiv.
Nur frühere Übungen im selben Verlauf waren zugelassen. Zu jeder
extern vorgeführten Buchstabentaste verglich ein Beobachter
die Änderung des gesamten Bildes mit den Folgen früherer eigener
Tasten. Sondertasten blieben im Archiv. Die Vorführung lieferte
ausschließlich Anfragen an den Auswerter. Prüfungen, künftige
Betätigungen und Tasten aus anderen Fortsetzungen blieben draußen.

Je Anfrage verglichen wir die 8.192 positiven und negativen
Änderungskanäle. Der Abstand war die Summe der Absolutdifferenzen.
Wir betrachteten zum einen die eingestellten Raten und zum anderen
die pro Kanal gezählten, tatsächlich ausgegebenen Impulse über
320 ms. Mehrere verschiedene Tasten am kleinsten Abstand führten
zur Enthaltung. Eine Zusatzrechnung verglich nur eigene Anschläge
mit derselben sichtbaren Schreibspalte. Dort nutzte der Auswerter
den Cursor als externe Ortsinformation. Das Netz erhielt sie nie.
Das Verfahren verwendet weder Helligkeitskanäle noch Impulszeiten
innerhalb des Fensters. Es ist kein allgemeiner Test dafür, welche
Informationen das Netzwerk besitzt.

## Was bereits vor der Fortsetzung verloren ging

Bei den 67 früheren eigenen Tasteneffekten ergaben sich 32
verschiedene Ratenmuster. 27 gehörten zu drei Mustern, die
jeweils bei mehreren verschiedenen Tasten vorkamen. Bei einer
festen Antwort pro Muster wären selbst bei nachträglich optimaler
Auswahl mindestens 19 der 67 Anschläge falsch zugeordnet worden.
In der zweiten Spalte erzeugten T, S, B, L, U, W, Q, Leertaste
und X exakt das gleiche Muster mit insgesamt 480 Hz. Trotzdem
waren alle 67 Impulsbilder verschieden. Unterschiedliche
Zufallsziehungen sind kein Beleg für unterscheidbare Zeichen.

[Lean zur Abdeckung](https://github.com/SirGator/NERVA_Math/blob/e9a2b46c64688c0601f0d6b2f60fc4dfb1f29ae1/research/validation/CheckOwnExposure.lean)
beweist für diesen Vergleich die notwendige frühere Abdeckung
und einen hinreichenden Abstand für eine stabile Zuordnung.
Ein separates Gedankenexperiment vertauscht zwei nie selbst
ausgelöste Tasten und die zugehörigen verborgenen Laborhandlungen.
Ohne zusätzliche Information über die Belegung sind die
Beobachtungen dann gleich. Im wirklichen Archiv waren alle
fünf Tasten mindestens einmal vorhanden.

[Lean zur Begrenzung](https://github.com/SirGator/NERVA_Math/blob/510cf49262857f8bb2801b44a5c7d14db1fd2af3/research/validation/CheckExposureCap.lean)
zeigt für exakte reelle Zahlen, wann ein Teiler k zwei verschiedene
Rohwerte im gleichen Kanal trennt. Der kleinere muss strikt unter
120 mal k liegen. Das Teilen muss vor der Begrenzung geschehen.
Die Rechnung kontrolliert zusätzlich die geschachtelten Muster
mit den tatsächlich verwendeten Gleitkommawerten. Dasselbe
Lean-Modul zeigt, dass eine bessere Trennung die Reihenfolge der
nächsten Beispiele auch zum Nachteil des Beobachters umkehren kann.

## Nach der Impulserzeugung blieb der Vorteil aus

Das Ergebnis für die idealen Raten hat sich im anschließenden
[Rezeptorvergleich](binding_resample.py) nicht bestätigt. Bei
einem Viertel der Verstärkung gelangen acht anstelle von zehn
Zuordnungen. Alle zehn ursprünglichen Treffer fielen weg, acht
andere kamen hinzu. Für S waren es erneut sieben Treffer, für
P einer und für W weiterhin keiner.

| Eingabe des externen Vergleichs | Richtig | Falsch | Enthaltung |
|---|---:|---:|---:|
| Gemessene Impulszahlen | 10 | 129 | 21 |
| Neu berechnete Impulszahlen bei einem Viertel der Verstärkung | 8 | 124 | 28 |

Diese Gegenprobe wurde nach Auswertung der Raten festgelegt.
Vom Start bei Takt 48 in H120 an liefen die Zufallsgeneratoren
und Rezeptoren für 8.192 Änderungskanäle mit Startwert 71 durch
H124 und in alle vier Fortsetzungen. Beide Varianten übernahmen
jeweils ihren eigenen vollständigen Zustand bei Takt 8.240. Die
Originalrechnung bestätigte bei 1.280 Fenstern alle 40.960
Takte mit Impulszahlen je Kanal, alle zwölf gespeicherten
Rezeptor- und Generatorzustände sowie sämtliche Zuordnungen.
Über die einmal gezählte gemeinsame Vorgeschichte und alle
Fortsetzungen sank die Impulszahl von 372.445 auf 193.718.

Die Bildfolge blieb fest, auch nachdem sich die ersten Impulse
unterschieden. Es gab in dieser Rechnung keinen motorischen
Rückweg, keine erneute Netzwerkentwicklung und keinen neuen
VM-Versuch. Die Zahlen erlauben bei einem Startwert und einem
einfachen Abstandsmaß keine allgemeine Rangfolge der Einstellungen.
Sie geben keinen Grund, die geringere Verstärkung allein wegen
der verbesserten Ratenwerte in das Netz zu übernehmen.

## Nachrechnung

Die Daten bleiben im privaten Archiv zu H128. Aus
`NERVA_Modell/research` mit DATA als H128 neben H120 und H124,
OUT als neuem Ausgabeordner außerhalb der Eingangsarchive.

```bash
umask 077
python3 -B -m unittest intrinsic.test_binding_exposure intrinsic.test_binding_cap
python3 -B -m intrinsic.binding_exposure "$DATA" "$OUT/exposure.json"
python3 -B -m intrinsic.binding_cap "$DATA" "$OUT/exposure.json" "$OUT/cap.json"
OPENBLAS_NUM_THREADS=1 python3 -B -m intrinsic.binding_resample "$DATA" "$OUT/exposure.json" "$OUT/resample.json"
```
