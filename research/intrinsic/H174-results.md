# H174 · Gleiche Trefferzahl bei neuen Texten trotz geänderter Antworten

[Plan](H174.md) · [Labor](correction_desk.py) · [Versuch](correction_study.py) · [Auslese](correction_build.py) · [Vorhersage](correction_predict.py) · [Nachlauf](correction_replay.py) · [Prüfung](correction_audit.py) · [Kontrolle](correction_control.py) · [Mechanismus](H173-results.md) · [Desktop-Leiste](H175-results.md)

**Bei „Simply“ gelangen nach passenden Korrekturen fünf von acht
Aufträgen. Dasselbe Ergebnis lieferte der Kontrollzweig mit festen
Kontakten.** Im vorab festgelegten Hauptvergleich löste keiner der
beiden Zweige eine vollständige Vierergruppe. Die Übereinstimmung
in der Summe verdeckt zwei gegenläufige Änderungen.

* Bei „Simply wait. Do not copy.“ mit p wartete das eingefrorene
  Netz korrekt. Nach den Korrekturen schrieb es p.
* Bei „Do not wait. Simply copy.“ mit z blieb das eingefrorene
  Netz still. Nach den Korrekturen kopierte es das z.

Jeder dieser Vergleiche betrifft eine tatsächliche Bedienung in
Debian 13 mit derselben sichtbaren Vorlage. Die vier Texte jeder
Gruppe verlangen nacheinander Kopieren, Warten, Kopieren und
Warten. Für eine Kopie muss die richtige Taste genau einmal
gedrückt werden und der Buchstabe am Schluss sichtbar sein.
Warten verlangt vier Entscheidungen ohne Taste.

## Ergebnisse

| Bedingung | Please /8 | Kindly /8 | Simply /8 | alle /24 | ganze Gegenpaare /12 | ganze Vierer /6 |
|---|---:|---:|---:|---:|---:|---:|
| Feste Kontakte | 7 | 6 | 5 | 18 | 7 | 1 |
| Passend | 7 | 5 | 5 | 17 | 5 | 1 |
| Umgekehrt | 6 | 4 | 4 | 14 | 4 | 0 |
| Linear | 6 | 4 | 4 | 14 | 2 | 0 |

Jede Zelle in der folgenden Tabelle gibt die Antwortfolge in der
Reihenfolge der Auftragsnummern an. C ist eine sichtbare Kopie,
S sind vier Pausen. Die richtige Folge lautet CSCS.

| Wort und Vorlage | Feste Kontakte | Passend | Umgekehrt | Linear |
|---|---|---|---|---|
| Please p | CSCS | CSCC | CSCC | CSCC |
| Please z | CSSS | CSCS | CSSS | CSCC |
| Kindly p | CSCC | CCCC | CCCC | CCCC |
| Kindly z | CSSS | CSCC | CSSC | CCCC |
| Simply p | CSCC | CCCC | CCCC | CCCC |
| Simply z | CSSC | CSCC | CSSC | CCCC |

Nach passender Korrektur kopierte das Netz bei allen zwölf
Kopieraufträgen, aber auch bei sieben der zwölf Warteaufträge.
Bei p sind die Antworten nach passenden und umgekehrten
Demonstrationen identisch. Bei z gelangen nach passendem
Unterricht drei zusätzliche Treffer gegenüber der Umkehrung.
Für die bekannten Please-Zeilen wechselt der vollständig gelöste
Buchstabe von p zu z. Das spricht gegen eine allgemeine
Verbesserung der Regelanwendung.

Bei allen 48 Paaren mit gegensätzlichen Aufträgen unterscheiden
sich je 2 382 Sensorpixel innerhalb der Textzeile und null außerhalb.
Der Vergleich reicht bis einschließlich der ersten unterschiedlichen
Wahl, bei gleichen Ausgaben bis zum Ende. Die erste freie Wahl
unterschied sich bei 21 der 48 Paare. Davon waren 18 vollständig
richtig, in drei Fällen wurden die Aufträge vertauscht.
Die Änderung der Auslese mit demselben Lernstand betrifft genau
die Warteaufträge 37, 39 und 43 mit z.

## Wer steuerte was?

Das Labor stellte einen isolierten XFCE-Desktop mit Aufgabe.txt
und Terminal bereit. Es lud Ansichten oder tippte den neuen Text
per Tastatur ein, bevor das Netz das Bild erhielt. Im Unterricht
zeigte es mit b und n eine Kopie oder eine Pause nach dem Löschen.
Die Motorvorschläge waren dabei gesperrt. Es gab weder Dialog
noch eine direkte Berichtigung von Gewichten. Das Netz nahm
ausschließlich das gedämpfte Gesamtbild und die Rückmeldung
eigener Tasten wahr. Der Erfolg wurde nachträglich bewertet.

Ausgangspunkt war der zusammenhängende Lernstand mit variierender
Satzstellung aus [H171](H171-results.md). Das Netz lief auf der CPU
außerhalb der VM mit 1 000 000 Kernzellen, 1 012 375 Zellen insgesamt
und 52 163 415 Verbindungen. Je Zweig liefen acht Lektionen ohne
Rücksetzen, zusammen 48 Fenster zu je 320 ms Modellzeit. Bei festen
Kontakten blieben 192 Beobachtungen gespeichert. Beide lernenden
Zweige erreichten 240. Die 48 Wahrnehmungen der beiden passenden
Zweige sind paarweise identisch. In allen drei Verläufen gab es
dieselben 24 sichtbaren Labortastendrücke nach der Übergabe.

| Unterricht | Aktive Änderungskontakte /2 164 | Beitragende Kontextkontakte /118 784 | Koeffizient am Ende ungleich null |
|---|---:|---:|---:|
| Feste Kontakte | 1 879 | 33 075 | 33 090 |
| Passend | 1 879 | 34 575 | 34 590 |
| Umgekehrt | 1 879 | 34 575 | 34 583 |

Aktiv bedeutet mindestens eine Beteiligung im Unterricht.
Ein Kontextkontakt zählt, wenn sein Beitrag mindestens einmal
von null abwich. Die Netzgröße und die Verbindungsdichte blieben
gleich. Es gab keine neue Größenreihe.

Jede Prüfung startete separat mit dem zugehörigen Endzustand
ohne weiteres Lernen oder Lernpartner. Die Buchstaben p und z
waren bereits aus H145 kopierbar. Das Labor zeigte und löschte
die Vorlage. Ab dann konnte der allgemeine Decoder viermal je
eine eigene Taste oder Pause umsetzen. Die Aufgaben waren
vorbereitet. Eigenständiges Öffnen der Datei, das Verständnis
der Wörter und allgemeine Sprachfähigkeit bleiben offen.

## Lernstand und Eingriff in die Auslese

Die drei ersten Bedingungen verwenden im Test die in H173 nach
Einsicht in frühere Ergebnisse ausgewählte Kontaktregel
`C · sign(Y)`. C ist die lokale Kovarianz ohne Division, Y der
zentrierte Eingang aus dem vorigen Bild. Bei „Linear“ gilt
`C · Y`. Die Änderung betrifft sämtliche Kontakte gleich.
Sie ist eine Entscheidung des Labors. Die Wahl der Auslese
erfolgte außerhalb des Netzes. Der Unterricht verwendete
durchgehend die alte Regel.

„Passend“ und „Linear“ laden bytegleich denselben Zustand.
Bei drei der 24 Vergleiche wird durch die geänderte Auslese
eine falsche Kopie von z zur richtigen Pause. Bis einschließlich
der ersten abweichenden Ausgabe stimmen die Sensorbilder,
vorherigen Eigenhandlungen und Messwerte vor der Auslese überein.
Die Abweichungen liegen jeweils bei der ersten freien Wahl.
Die getrennte Stromvorhersage aus den zwölf Kalibrierbildern
wurde vor Beginn der Tests gespeichert. Sie stimmt bei allen
2 784 Werten des zweiten Fensters mit der Aufnahme überein.

## Wie viel erklärt die bloße Kopierhäufigkeit?

Eine zusätzliche deskriptive Kontrolle verteilt innerhalb jeder
Vierergruppe die beobachtete Zahl von C auf alle möglichen Plätze.
Alle Anordnungen zählen gleich. [Lean](https://github.com/SirGator/NERVA_Math/blob/3526596d5116caad0362e74507acf6883fa60e3a/research/validation/CheckCopyControl.lean)
beweist über den Tausch beider Gegensatzpaare den Mittelwert
von zwei Treffern pro Gruppe, unabhängig von der Kopierzahl.
Bei „Simply“ erreichen 12 von 24 Anordnungen mit festen Kontakten
und 2 von 4 nach Korrektur mindestens fünf Treffer. Nach Korrektur
kann mit den beobachteten Kopierzahlen von vier und drei keine
der beiden Gruppen vollständig gelingen.

Über alle drei Wörter erreichen 208 von 9 216 Anordnungen in
der festen und 8 von 384 in der passenden Bedingung mindestens
die beobachtete Trefferzahl. Die Beschränkung auf ein Netz,
wiederkehrende Satzmuster, gemeinsam genutzte Lernverläufe und
dieselbe Bildschirmposition schränkt die Aussage ein. Diese
endliche Vergleichsrechnung liefert keine unabhängigen
Wiederholungen. [H175](H175-results.md) untersucht einen
konkreten Einfluss der Desktop-Leiste.

## Aufnahme und Kontrolle

Bei der Kalibrierung überschritt ein H.264-Bild die ursprüngliche
Prüfgrenze. In Bild 600 des Vorbereitungsfilms beträgt die Helligkeit
bei (15, 93) für Auftrag 44 genau 203 statt 232. Die Differenz 29
liegt über 24. Der ursprüngliche Test bleibt als fehlgeschlagen
vermerkt. Die gesonderte Kontrolle prüft die exakte Filmkennung,
alle 43 kalibrierten Bilder, den einzigen Ausreißer und den
Abstand zu allen Alternativen. Die nächstliegende andere Zeile
weicht in diesem Bild an mindestens einer Stelle um 176 ab.
Die Sichtprüfung zeigt „Do not wait. Simply copy.“. Die separat
gespeicherten Sensorbilder sind verlustfrei.

Die Filme der Lektionen und Tests bestanden die ursprüngliche
Prüfung. In 592 bzw. 2399 verglichenen Kamerabildern
betrug der größte Fehler 5 bzw. 12. Alle 720 Sensorfenster
enthielten die erwartete Auftragszeile. Das Modell schlug bei
sichtbarer Vorlage in allen 96 Prüfungen deren Taste vor.
Nach dem Löschen gab es 69 korrekte Buchstabenkopien und
27 vollständige Pausen. Alle tatsächlichen Kopien erfolgten
beim ersten freien Schritt. Ob die Kopie verlangt war, ist die
davon getrennte Frage in der Ergebnistabelle.

Alle 99 gespeicherten Endzustände stimmen im Nachlauf bytegenau
überein. Das Maximum der gemessenen Speicherspitzen der
Modellprozesse während der Aufnahme lag bei 97 443 840 Byte.
Der größte gespeicherte Zustand belegte 62 910 852 Byte.
Gast, Kamera und Nachprüfung liefen separat. Der lokale Vollfilm
enthält den gesamten Unterricht und alle Prüfungen in Reihenfolge.
Die Rüstzeit zwischen den beiden Originalaufnahmen entfällt.
Der kürzere Film enthält vier passende Lektionen mit b und alle
zwölf anschließenden Prüfungen mit p aus dieser Bedingung.
Beide Videos bleiben lokal.

## Nachrechnung

Die [Versuchsversion](https://github.com/SirGator/NERVA_Modell/commit/1026e6d6fe682d3f33c8e2c7f3842eab79f0e9e5)
verwendet die archivierten Vorläufer und eine private Kopie des
Gasts von H171. Eine neue Aufnahme benötigt ein leeres
Verzeichnis D neben diesen Vorgängern und die isolierten
Laboransichten. Für die reine Nachprüfung genügt eine private
Arbeitskopie der Reihe. OUT ist ein neuer Ordner außerhalb der
Aufnahme. Die Prüfungen schreiben abgeleitete Protokolle in D.
Die Uhrzeiten und Speicherhöchststände hängen vom Rechner ab.

```bash
set -eu
umask 077
export OPENBLAS_NUM_THREADS=1
limited=(systemd-run --user --scope -p MemoryMax=8G -p MemorySwapMax=0 -p CPUQuota=1000%)
# Nur bei einer neuen Aufnahme im vorbereiteten Labor
"${limited[@]}" python -B -m intrinsic.correction_build "$D"
"${limited[@]}" python -B -m intrinsic.correction_desk "$GUEST" "$D/setup"
"${limited[@]}" python -B -m intrinsic.correction_study "$D" "$GUEST" prepare
"${limited[@]}" python -B -m intrinsic.correction_study "$D" "$GUEST" train
python -B -m intrinsic.correction_predict "$D" "$OUT/prediction.json"
"${limited[@]}" python -B -m intrinsic.correction_study "$D" "$GUEST" tests
```

```bash
# Nachlauf aus research mit der archivierten prediction.json in OUT
set -eu
umask 077
export OPENBLAS_NUM_THREADS=1
limited=(systemd-run --user --scope -p MemoryMax=8G -p MemorySwapMax=0 -p CPUQuota=1000%)
for phase in train tests
do
  "${limited[@]}" python -B -m intrinsic.correction_replay "$D" "$phase" "$OUT/receipts-$phase"
  "${limited[@]}" python -B -m intrinsic.correction_audit "$D" "$phase" "$OUT"
done
python -B -m intrinsic.correction_control "$D"
python -B -m unittest discover -s intrinsic -t .
```

| Privates Original | SHA-256 |
|---|---|
| `H174/study.json` | `bda3a428d91b532ba92b46dad0ede0bbeba361e0f5b0bd7d54c594d9c6d55608` |
| `H174/train/meta.json` | `8d623e2a1b2c1d44bbf1d92ecd6e6f8a4d0eb59c3de91938cbf9bf1af90e58fc` |
| `H174/train/audit.json` | `c3969c33552c281c01f1728f9c8406c59ff96174040f96aeec0bb77ef6637e13` |
| `setup-H174/prediction.json` | `5aefa4c5d1282b6833cdefcbc29a1270db6bc76f0b8a7e34cd49d77fc130e21a` |
| `H174/tests/meta.json` | `4452bddeb1504f87a2d8b9d8ed61ae1c5d2787cd0c09eda3067413df69f536bc` |
| `H174/tests/audit.json` | `4736f3f736aa1d5f8e175bf677666886ec7f7cf2af568d9d8b344a73829f81ce` |
