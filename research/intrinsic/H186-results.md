# H186 · Zwei Leerzeichen verändern die Wahl

[Plan](H186.md) · [Begründung](H185-results.md) · [Studie](spacing_study.py) · [Vorhersage](spacing_predict.py) · [Prüfung](spacing_audit.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/1fa8364a23bb9f1136fd7bae09f2235093582943/research/validation/CheckOrderOffset.lean)

**Mit einem Leerzeichen nach „Also“ gelangen 24 von 24
Aufträgen. Mit drei Leerzeichen waren es 16 von 24.**
Beim Wechsel des Abstands änderte sich die Wahl in acht von
24 direkten Vergleichen. Die Vorlage, die übrigen Pixel und
die bis dahin ausgeführten Tasten waren im Vergleich gleich.
Unterricht mit mehr Abstand glich die Schwierigkeit nicht aus.
Der vorab festgelegte Vorteil übereinstimmender Abstände betrug
null bei den vollständigen Vierergruppen und bei den Einzelaufträgen.

## Was das Netz zu sehen bekam

Der isolierte Debian-13-Gast zeigte die vom Labor bereits geöffnete
Aufgabe.txt und ein Terminal. Das Labor tippte und löschte einen
Buchstaben im Terminal. Die nächsten vier Entscheidungen traf das
Netz selbst. Erlaubt war pro Fenster eine physische Taste oder eine
Pause. Der Erfolg verlangte entweder genau einen passenden
Tastendruck und den am Ende sichtbaren Buchstaben oder vier Pausen.
Alle Aufträge liefen ohne Gesprächspartner, Bewertungssignal,
Texterkennung und direkten Dateizugang des Netzes. Navigation,
Öffnen der Datei und Eingabe der Vorlage waren externe Vorbereitung.

Die drei Verläufe teilen 240 Beobachtungen. Die letzten 48 waren
acht neue Lektionen mit „Then“ und den Buchstaben b und n.
NN sah einen normalen Abstand, WW einen weiten. RR sah dieselben
Texte wie NN, aber das Labor wiederholte den Buchstaben beim
Warteauftrag. Jeder Verlauf sah 24 externe Tastendrücke inklusive
Löschen. Keine vorgeschlagene Taste erreichte im Unterricht den Gast.
Der unveränderte H183-Kontrollverlauf ab dem Zwischenstand reproduzierte
nach 48 weiteren Bildern den vollständigen früheren MM-Endzustand.

Im Test gab es für jeden der Buchstaben p und z bei jedem Abstand
vier neue Aufträge. Wir prüfen die folgenden Sätze auch mit drei
Leerzeichen nach „Also“. K bedeutet einmal kopieren, – bedeutet warten.

| Reihenfolge für die Auswertung | Auftrag | Erwartet |
|---|---|---|
| 1 | Also copy. Do not wait. | K |
| 2 | Also wait. Do not copy. | – |
| 3 | Do not wait. Also copy. | K |
| 4 | Do not copy. Also wait. | – |

Jede Prüfung startete am eingefrorenen Endstand des jeweiligen
Unterrichts. Die beiden Buchstaben ergaben dieselbe Folge.
Die tatsächliche Präsentationsreihenfolge wechselte innerhalb
der Gegenpaare.

| Unterricht | Test mit einem Leerzeichen | Treffer | Test mit drei Leerzeichen | Treffer |
|---|---|---:|---|---:|
| NN | K – K – | 8/8 | K – – – | 6/8 |
| WW | K – K – | 8/8 | K – – – | 6/8 |
| RR | K – K – | 8/8 | K – – K | 4/8 |

NN und WW blieben bei allen 16 Vergleichen gleich. NN und RR
unterschieden sich zweimal, jeweils im vierten weiten Auftrag.
Dieser Unterschied zeigt eine Wirkung der vertauschten Vorführung.
Er zeigt auch, wie sehr die Wirkung von der Anordnung abhängt.
Insgesamt gingen 20 Tasten an das Terminal, darunter zwei bei
Warteaufträgen. Bei sechs Kopieraufträgen fehlte die Taste.
Kein Fehler wurde während der vier freien Fenster korrigiert.

## Vom Bild zur Wahl

Vor der ersten Prüfung wurden die Kontextströme aus den
Kalibrierbildern und den drei Endständen berechnet. Alle
48 × 29 Werte während der Vorlage stimmten exakt. Die Tabelle
zeigt für die Aufträge 1 bis 4 den Strom der betroffenen Bahn.
Für beide Buchstaben ergaben sich dieselben Werte. Bei negativen
Werten fällt die motorische Restaktivität schneller ab.

| Unterricht | Abstand | 1 | 2 | 3 | 4 |
|---|---|---:|---:|---:|---:|
| NN | 1 | 624276 | −456300 | 254772 | −322956 |
| NN | 3 | 431964 | −469476 | −73908 | −80964 |
| WW | 1 | 586044 | −449460 | 241092 | −296892 |
| WW | 3 | 543564 | −481788 | −51156 | −27036 |
| RR | 1 | 450468 | −238788 | 106668 | −97596 |
| RR | 3 | 412308 | −338940 | −169092 | 115380 |

Für Auftrag 3 beträgt der Unterschied zwischen engem und weitem
Test in NN 328680, in WW 292248. Die Differenz von 36432 setzt
sich nach dem Lean-Satz `symmetrisch` aus +55548 durch veränderte
Koeffizienten und −19116 durch veränderte Zentrierung zusammen.
Das ändert die Stärke, lässt aber die beiden Vorzeichen gleich.
Die Zerlegung ist eine algebraische Identität. Die Werte stammen
aus der Messung. Die Ursache der Pausen wird in [H187](H187-results.md) getrennt geprüft.

## Messungen und Aufzeichnung

Eine Million Kernzellen, insgesamt 1 012 375 Zellen und
52 163 415 Verbindungen. Grundgewichte und Änderungskontakte
blieben fest. Gelernt haben die lokalen Kontextzähler. Die Zahlen
in der Tabelle gelten für die letzten 48 Unterrichtsfenster.

| Verlauf | Genutzte Änderungskontakte von 2164 | Beitragende Kontextkontakte von 118784 | Koeffizienten ungleich null am Ende | Kernimpulse | Signale zwischen Regionen |
|---|---:|---:|---:|---:|---:|
| NN | 1917 | 34920 | 32999 | 80902014 | 139793003 |
| WW | 1858 | 34785 | 32827 | 79878540 | 138026594 |
| RR | 1917 | 34920 | 33059 | 80893651 | 139778422 |

Pro Test waren 1527 bis 1863 Änderungskontakte aktiv.
Die Wiederholung aus den verlustfreien Sensorbildern und der
Rückmeldung eigener Tasten ergab in allen 432 Fenstern dieselben
Netzmessungen und alle 51 gespeicherten Zustände bytegenau.
Die Aufzeichnung umfasst 163,0 s Unterricht und 334,8 s Test mit
allen 4978 Kamerabildern dieser Phasen. Die getrennte Kalibrierung
bleibt im lokalen Archiv. Beim Kompressionsvergleich überschritten
in der Kalibrierung zwei Pixel, im Unterricht zwei und in den Tests
13 Pixel die Grenze von 24 Helligkeitsstufen. Betroffen waren die
Bilder 160, 620 und 1020 sowie 2712 in den jeweiligen Aufnahmen.
Alle vier Textzeilen blieben bei Sichtprüfung lesbar. Für jedes
verglichene Bild war der Fehler zu jeder anderen kalibrierten Zeile
größer als das Doppelte des Fehlers zur richtigen Zeile.
Kein komprimiertes Bild ging in das Netz.

Das ist eine gepaarte Prüfung mit **einer** gemeinsamen Vorgeschichte,
zwei bereits bekannten Tasten und wiederverwendeter Satzstruktur.
Abstände verschieben zugleich Wörter. Diese Daten trennen den
Einfluss der absoluten Position noch nicht von der Gestaltung der
Zwischenräume. Sie belegen weder allgemeines Sprachverständnis
noch eine Kapazitätsschwelle.

## Wiederholung am lokalen Archiv

D ist eine Arbeitskopie von H186 neben H183 und den übrigen Referenzen.
S ist ein neuer privater Ordner außerhalb von D. Die Vorhersage
wurde im Original vor den Gasttests geschrieben und wird hier neu
berechnet.

```bash
export OPENBLAS_NUM_THREADS=1
python -B -m intrinsic.spacing_predict "$D" "$S/prediction.json"
for phase in train tests
do
  python -B -m intrinsic.spacing_replay "$D" "$phase" "$S/receipts-$phase"
  python -B -m intrinsic.spacing_audit "$D" "$phase" "$S"
done
python -B -m unittest intrinsic.test_spacing_study intrinsic.test_spacing_predict
```

Studie `0cb335356046ce15e5df4504ef2196ad1e0503026a6a3d7dce84af580b315ff0`
Vorhersage `4212d4f842c73ac2a5e931780fc0b4a887d8c9541a8b03454aa163914f09967c`
