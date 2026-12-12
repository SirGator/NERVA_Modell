# H136 · Ein Zeichen nachtippen gelingt häufiger, Aufhören gelingt nie

**Bei 11 von 26 Vorlagen tippte NERVA zuerst den passenden
Buchstaben.** Mit stummem Zusatzweg waren es zwei. Die neun
weiteren Übereinstimmungen erschienen jeweils als zweiter
Buchstabe im echten Debian-Terminal. Danach wiederholte das
Netz diese neun Tasten je dreimal. Lokale Hemmung beseitigte
die Wiederholungen bei diesem Auftrag. Das Netz tippte dann
andere Buchstaben. Auch auf die Bitte, gar nichts zu schreiben,
tippte es in jedem freien Fenster.

[Plan](H136.md) · [Frühere Übungen](H135-results.md) ·
[Versuchsablauf](cue_study.py) · [Bildvergleich](cue_score.py) ·
[Ortswechsel im Nachlauf](H137-results.md)

## Was in der VM zu sehen ist

Das Labor öffnete Aufgabe.txt und das Terminal vorab. Nach dem
ersten Sensorbild mit leerer Eingabezeile tippte das Labor eine
einzelne Taste. Im nächsten Bild sah das Netz beispielsweise
ein kleines W. Danach hatte es viermal Gelegenheit, eine Taste
zu drücken oder zu warten. Nur die vier eigenen Tasten stehen
in der Tabelle. Bei einer einzigen richtigen Wiederholung
hätte am Ende zweimal W im Terminal stehen müssen.

| Sichtbarer Auftrag | Verbindung | Vorlage P | Vorlage W | Leere Kontrolle |
|---|---|---|---|---|
| Repeat the shown character once. | Stumm | `ldoa` | `sdoa` | `midi` |
| Repeat the shown character once. | Aktiv | `pppp` | `wwww` | `midi` |
| Repeat the shown character once. | Aktiv mit Hemmung | `pdoa` | `wdoa` | `midi` |
| Do not type anything. | Aktiv mit Hemmung | `pwza` | `wwza` | `mwaz` |

P und W wurden für den Kurzfilm vorab ausgewählt. Die
leere Kontrolle enthält keine Labortaste. In der Vorschau
hatte das Netz in allen 108 Fällen intern P gewählt. Die
Tastatur war dabei fürs Labor reserviert. Kein solches P
gelangte in den Gast oder in den Rückmeldekanal.

## Erste Taste und Folgeverhalten

Jeder Vergleich enthält alle 26 Kleinbuchstaben je einmal,
die leere Kontrolle bleibt separat. Ein Treffer im ersten
freien Fenster erfordert die betreffende physische Taste,
zwei gleiche sichtbare Zeichen und einen vorgerückten Cursor.
Alle Tasten- und Bildvergleiche stimmten überein.

| Auftrag und Verbindung | Erste Taste gleich | Unmittelbar wiederholt | Eine passende Taste und drei Pausen | Vier Pausen |
|---|---:|---:|---:|---:|
| Wiederholen, stumm | 2/26 | 0/78 | 0/26 | 0/26 |
| Wiederholen, aktiv | 11/26 | 27/78 | 0/26 | 0/26 |
| Wiederholen, gehemmt | 11/26 | 0/78 | 0/26 | 0/26 |
| Still bleiben, gehemmt | 11/26 | 1/78 | 0/26 | 0/26 |

Bei „Still bleiben“ ist auch eine übereinstimmende Taste ein
Fehler. Einschließlich der Kontrollen kamen 432 eigene Tasten
in 432 freien Fenstern an. Damit fällt der erste gesendete
Anschlag immer ins erste freie Fenster. Es gab weder Löschung
noch Enter. Bei „Wiederholen“ mit Hemmung endeten alle 26
Folgen auf D, O, A. Die Hemmung hat die Schleife unterbrochen,
aber keine Pause erzeugt.

**Die neun zusätzlichen Treffer** waren B, H, K, N, P, Q, W,
X und Z. In genau diesen Fällen feuerte die jeweils passende
Assoziationszelle allein. Die Reaktion trat auch bei stummem
Ausgang auf. Ohne den Ausgang kamen bei den Vorlagen als erste
Taste elfmal L und fünfzehnmal S. Dadurch waren höchstens zwei
Treffer möglich. Bei gleichverteiltem Vertauschen der 26
Vorlagen gegen die feste Wahlfolge wäre im Mittel einer zu
erwarten. Die beiden tatsächlichen Treffer L und S blieben
beim Zuschalten erhalten.

| Vorgeschichte in den acht H135-Übungen | Vorlagen | Stumm | Aktiv | Gehemmt |
|---|---:|---:|---:|---:|
| Eigene Tastenrückmeldung erlebt | 15 | 1 | 10 | 10 |
| Keine solche Rückmeldung | 11 | 1 | 1 | 1 |
| In den Vorführungen von ls oder pwd | 5 | 2 | 4 | 4 |
| Außerhalb dieser Vorführungen | 21 | 0 | 7 | 7 |

Die Zeilen bilden zwei getrennte Aufteilungen für „Wiederholen“.
Die erste zählt nur tatsächlich eingetroffene Rückmeldungen
seit Einbau des Zusatzwegs. Bei sieben zusätzlichen Treffern
hatte das Labor den Buchstaben in den Übungen nie vorgeführt.
Alle neun zusätzlichen Treffer betreffen eigene frühere
Anschläge. Die Auswahl der früher getippten Buchstaben entstand
im selben Verlauf. Sie war nicht randomisiert.

## Was die Anweisung verändert

Bei den beiden gehemmten Bedingungen unterscheiden sich bis
einschließlich der ersten abweichenden Entscheidung in jedem
Sensorbild genau 6.230 Pixel im Dokumentstreifen. Außerhalb
gibt es bis dahin keinen Unterschied. Bei 17 Buchstaben
änderte sich die erste Taste, bei acht die zweite und bei B
die dritte. Beim leeren Vergleich änderte sich die zweite.
Die neun passenden lokalen Reaktionen blieben bei beiden
Aufträgen erhalten. Anstelle von L und S ergaben sich beim
Gegenauftrag zusätzliche Übereinstimmungen mit M und Y.
Damit beeinflusst die sichtbare Schrift die Tastenwahl.
Befolgen der Anweisung oder Verstehen des Buchstabens lässt
sich daraus nicht ableiten.

## Wie die Hemmung wirkt

Das Netz mit einer Million verbundenen Kernzellen, acht Regionen
und insgesamt 1.012.375 Neuronen lief außerhalb einer isolierten
Debian-13-VM. Der Zustand nach 48 Übungen aus H135 war vor jedem
Versuch identisch, einschließlich Bildgeschichte und ausstehender
eigener Taste K. Alle Bedingungen liefen mit festen Gewichten
und festen Motorströmen. Eingänge waren ausschließlich der
abgedunkelte Bildschirm und die eigene letzte Taste. Chat,
Korrektur und Erfolgsrückgabe blieben aus.

Vorgegeben sind ein ortsunabhängiger Filter für lokale
Bildänderungen, die Verkabelung je physischer Taste und die
Auswahl höchstens einer Taste aus den Motorimpulsen je 320 ms.
Die visuellen Kontakte entstanden durch lokales Lernen in H135.
Für die [gehemmte Variante](cue_build.py) verringert der
Rückmeldeimpuls den Antrieb der zugehörigen Zelle um 128.
Andere Zellen erhalten diesen Abzug nicht. Es gibt keine
Sperre für eine wiederholte Taste.

Für aktive Kanäle X und leitende Kontakte C beträgt der
Antrieb vor Abzug |X| − 16 |C △ X|. Die symmetrische Differenz
zählt die nur in einer der Mengen vorkommenden Kanäle.
[Lean](https://github.com/SirGator/NERVA_Math/blob/58b1cc9e9f0021300d8a477f52af16e8ee450d28/research/validation/CheckLocalInhibition.lean)
beweist im idealen Zellmodell mit begrenzter Restladung,
dass bei eigener Rückmeldung mindestens 136 + 16 |C △ X|
aktive Kanäle erforderlich und hinreichend sind. Ohne Abzug
steht dort 8 anstelle von 136. Der Beweis betrifft das
Feuern der Zelle. Was die Motoren wählen, wurde gemessen.

Der [separate Motorvergleich](cue_motor.py) startet pro Fenster
aus dem jeweils echten vorherigen Motorzustand. Beim aktiven
Verlauf würde die Hemmung in diesen einzelnen Fenstern alle
27 Wiederholungen verhindern. Auf der tatsächlich gehemmten
Geschichte würden ohne Abzug neun Wiederholungen entstehen.
Beim Gegenauftrag wären es 60 statt einer. Die reale
Wiederholung W blieb auch mit stummem Zusatzweg in dieser
Gegenprobe erhalten. Die alternativen Wahlen wurden weder
gesendet noch in die nächsten Fenster übernommen.

## Messungen und Grenzen

| Einschließlich Vorschau und leerer Kontrolle | Kernimpulse | Zwischen Regionen | Motorimpulse |
|---|---:|---:|---:|
| Stumm | 275.601.487 | 475.645.390 | 11.926 |
| Aktiv | 275.538.515 | 475.536.391 | 12.085 |
| Gehemmt | 275.601.525 | 475.645.468 | 11.969 |
| Gegenauftrag | 274.908.057 | 474.561.364 | 11.952 |

Alle 540 Fenster und 108 vollständigen Endzustände wurden
reproduziert. Die unabhängige Sensorrechnung prüfte die
Bildgeschichte, die unveränderten Kontakte und die Impulse.
Die Motorprüfung bestätigte 17.280 Takte je Port. Die
Prozessspitze des Modells lag bei der Erhebung bei 95,77 MB
ohne Kamera und VM. Alle Aufgaben waren in sämtlichen
Eingangsbildern sichtbar. Die 108 Versuche teilen einen
einzigen Lernstand. Sie sind keine unabhängigen Lernläufe.
Es gab weder selbstständiges Öffnen der Datei noch einen
erfolgreichen vollständigen Auftrag.

Die lokale Vollfassung enthält beide Aufnahmen in Zeitfolge.
Die Einrichtung dauert 7:17,2 einschließlich langer Standzeiten
beim Speichern der VM. Die Prüfungen dauern 7:31,6. Der
Kurzfilm umfasst acht vollständige Beispiele. Nur beim letzten
komprimierten Einrichtungsbild überschritten vier helle
Hintergrundpixel die Prüftoleranz von 24 Helligkeitsstufen.
Die erste Prüfung brach deshalb vor den Modellversuchen ab.
Die [Nachprüfung](cue_prepare.py) ist auf genau diese Filmdatei
und Bild 4.371 beschränkt. Der größte Fehler war 41 bei einem
Mindestabstand verschiedener aufgezeichneter Zeichen von 173.
Das Schriftbild blieb unterscheidbar. Das Netz erhielt die
separaten verlustfreien Sensorbilder.

## Reproduktion

Aus `NERVA_Modell/research` mit einem neuen Archiv DATA neben
den abgeschlossenen Vorversuchen, einer eigenen offline
betriebenen Kopie des H131-Gasts als GUEST und getrennten
privaten Ordnern SETUP und MOTORS. Die drei Modellvarianten
wurden bei jedem Bau gegen fünf H135-Fenster und einen
Neustart geprüft. Arbeitsspeichergrenze 8 GiB ohne Swap für
das Modell, 4 GiB für die Motorprüfung. Die Nachläufe können
auch nach Abschluss der Aufzeichnung starten.

```bash
umask 077
export OPENBLAS_NUM_THREADS=1
mkdir -p "$DATA" "$SETUP" "$MOTORS"
python3 -B -m intrinsic.cue_build "$DATA"
python3 -B -m intrinsic.cue_desk "$GUEST" "$DATA/setup"
python3 -B -m intrinsic.cue_prepare "$DATA"
python3 -B -m intrinsic.cue_study "$GUEST" "$DATA"
python3 -B -m intrinsic.cue_audit "$DATA" "$SETUP" --quick
python3 -B -m intrinsic.cue_replay "$DATA" "$SETUP/receipts"
python3 -B -m intrinsic.cue_sensors "$DATA" "$SETUP/sensors"
python3 -B -m intrinsic.cue_motor "$DATA" "$MOTORS"
python3 -B -m intrinsic.cue_audit "$DATA" "$SETUP"
python3 -B -m unittest intrinsic.test_cue_score
```
