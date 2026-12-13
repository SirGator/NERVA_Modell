# H183 · Vier richtige Gegenpaare am Satzanfang, keines am Ende

[Versuchsplan](H183.md) · [Lernverlauf](majority_course.py) · [Desktop](majority_desk.py) · [Gastversuch](majority_study.py) · [Prüfung](majority_audit.py) · [Tests](test_majority.py) · [Vorgeschichte](H182-results.md) · [Grenzen der Regel](H184-results.md)

**Mit einer lokalen Mehrheit als Lernregel kopierte NERVA p und z
bei „Just copy. Do not wait.“ und wartete bei „Just wait. Do not
copy.“. Dasselbe gelang mit „Next“. Stand die Aufforderung an
zweiter Stelle, wartete das Netz in allen acht Fällen.** Der
vorab festgelegte Hauptvergleich ergab keinen Vorteil. Beide
Varianten lösten null von vier vollständigen Vierergruppen.

Im lokalen Vollfilm beginnt bei 00:56 der Vergleich mit der
Mehrheitsregel für Just. Ab 01:23 folgen die beiden Aufträge
mit vertauschter Satzstellung. Bei 01:50 beginnt die nächste
Wortvariante. Die letzten acht Prüfungen ab 02:45 zeigen die
Referenz mit Next.

## Alle 32 Prüfungen in Debian 13

Eine Gruppe besteht aus denselben vier Aufgaben für einen
Buchstaben und ein Anfangswort. Hier sind sie in Textreihenfolge
für Just angegeben. Bei Next wechselt nur dieses Wort.

1. Just copy. Do not wait.
2. Just wait. Do not copy.
3. Do not wait. Just copy.
4. Do not copy. Just wait.

K bezeichnet genau eine richtige Taste und einen am Ende
sichtbaren Buchstaben. Der Strich bezeichnet vier Pausen.
Gefordert war jeweils **K – K –**.

| Lernregel | Just p | Just z | Next p | Next z | Richtig | Ganze Gegenpaare |
|---|---|---|---|---|---:|---:|
| AA · Treffer zählen | K K K K | – – – – | K K K K | K – – – | 9/16 | 1/8 |
| MM · lokale Mehrheit | K – – – | K – – – | K – – – | K – – – | 12/16 | 4/8 |

Die neue Regel half vor allem beim Warten. Von acht
Warteaufträgen gelangen vorher vier und danach acht.
Von acht Kopieraufträgen gelangen vorher fünf und danach
vier. Fünf frühere Fehler verschwanden, zwei zuvor richtige
Kopien gingen verloren. Durchgängiges Kopieren oder Warten
ergäbe acht richtige Einzelantworten.

Bei unverändertem Text reagierte AA in sieben von acht Fällen
unterschiedlich auf p und z. Bei MM stimmten die Kategorien
Kopie und Pause in allen acht Vergleichen überein. Alle
13 eigenen Tasten kamen bei der ersten freien Entscheidung.
Keine der 96 weiteren Entscheidungen brachte eine Korrektur.

**Wie viel leisten die Kopierhäufigkeiten allein?** Verteilen
wir die beobachtete Zahl der Kopien je Vierergruppe über alle
Positionen, erreichen bei AA zwei von vier Anordnungen neun
Treffer. Bei MM erreichen 16 von 256 Anordnungen zwölf Treffer.
Das ist die endliche [Zählung](correction_control.py) bei
getrennter Verschiebung aller Gruppen. Die Gruppen teilen
sich den Lernstand. Insbesondere sind bei MM die Vorlagenströme
für p und z gleich. Verschiebt man deren Kopien gemeinsam je
Wortvariante, erreichen bereits vier von 16 Anordnungen zwölf
Treffer. Diese Zahlen sind keine unabhängigen Wiederholungen
und kein Beleg für Satzverständnis.

## Welche Eingriffe gab es?

Beide Verläufe starteten mit demselben vollständigen Zustand aus
H135. Bei einer Million verbundenen Kernzellen enthält das
CPU-Modell 1 012 375 Zellen und 52 163 415 Verbindungen. Über
288 aufgezeichnete Bilder lief es jeweils 92,16 Sekunden
Modellzeit ohne Rücksetzung. Die lokale Erregung wird mit den
Bildpaaren des vorigen Fensters verbunden. Während dieses
Unterrichts lernen nur die Kontextstatistiken. Das Labor
demonstrierte b, n, k und q. Die vorgeschlagenen Tasten blieben
gesperrt. Das Programm und die Beobachtungen stammten aus
der vorangegangenen Versuchsreihe.

* AA addiert pro Zelle die Zahl der momentan aktiven Muster mit
  leitendem Kontakt. Der gesamte Endzustand stimmt bytegenau mit
  dem ursprünglichen AA aus H176 überein.
* MM trägt eine Eins ein, wenn von den aktiven Mustern mehr
  einen leitenden Kontakt zu dieser Zelle haben als keinen.
  Sonst trägt es eine Null ein. Diese Entscheidung verwendet
  keine Auftragsnummer, Position, Richtigkeit oder Phase. Das
  Signal für die Musterimpulse selbst bleibt unverändert.

Der [Lean-Beweis](https://github.com/SirGator/NERVA_Math/blob/4f06ffeef35437a22636602a80df53841c09ecdd/research/validation/CheckPanelMajority.lean)
behandelt die strikte Grenze, Gleichstand, Stille und
Wiederholungen. Die Wahl der Regel folgte einer Sichtung alter
H176-Daten. Beide Varianten verwenden im Unterricht die lineare
Auslese und im Test dasselbe eingefrorene H176-Programm mit
Vorzeichenauslese. Diese Auswahl ist Teil des Versuchsaufbaus.

Für jeden Test lud das Labor den jeweiligen Lernstand neu.
Es öffnete Aufgabe.txt und das Terminal, tippte und speicherte
den Auftrag und zeigte und löschte eine Vorlage. p und z
konnte das Netz vorher bereits kopieren. Es erhielt den
gedämpften gesamten Bildschirm und Rückmeldungen eigener Tasten.
Nach dem Löschen waren vier freie Entscheidungen möglich.
Der externe Decoder übermittelt höchstens eine von 29 einzelnen
Tasten je 320 ms Modellzeit. Es gab keinen Gesprächspartner,
keine Bewertung als Eingang und keine Änderung der Lernkontakte
während des Tests. Die Messung prüft die Übertragung auf zwei
ausgetauschte Wörter in einem bekannten Satzbau. Eigenständiges
Öffnen der Datei und das Lösen eines Terminalauftrags stehen aus.

## Messwerte und Kontrollen

Während des Unterrichts waren in beiden Verläufen dieselben
2 164 Änderungskontakte leitend. Die Spalten zählen jeweils die
mindestens einmal verwendeten Kontakte pro Abschnitt und die
Koeffizienten ungleich null am Abschnittsende. Die 118 784
Kontextkontakte sind jeweils 4 096 Kontakte pro Zelle.

| Abschnitt | Bilder kumuliert | Änderungskontakte aktiv | Kontextkontakte beitragend AA / MM | Koeffizienten am Ende AA / MM |
|---|---:|---:|---:|---:|
| H156 matched | 96 | 2 044 | 30 225 / 30 225 | 30 225 / 29 990 |
| H171 varied | 192 | 2 033 | 33 090 / 33 090 | 33 090 / 32 003 |
| H176 A | 240 | 1 879 | 34 575 / 34 575 | 34 590 / 32 928 |
| H176 AA | 288 | 1 867 | 34 530 / 34 530 | 34 590 / 32 959 |

Die Lernverläufe stimmten in den vorgeschalteten Signalen und
im gesamten Kernzustand überein. Alle lokalen Zähler, Ströme
und motorischen Schritte wurden unabhängig nachgerechnet.
Die gesperrten Vorschläge unterschieden sich bereits im
Unterricht. Für AA gab es 158 und für MM 122.

| In den Gastprüfungen | AA | MM |
|---|---:|---:|
| Eigene Tasten / freie Fenster | 9/64 | 4/64 |
| Motorimpulse | 272 | 172 |
| Kernimpulse | 167 523 853 | 166 901 813 |
| Übertragungen zwischen Regionen | 289 061 887 | 287 988 098 |
| Beitragende Kontextkontakte je Prüfung | 34 545 bis 34 560 | 32 926 bis 32 929 |

Die Maxima des gemessenen Prozessspeichers waren 401 776 640
Byte beim Unterricht, 147 009 536 Byte im Gastversuch und
287 154 176 Byte beim Nachlauf. Die Größen betreffen die
Modellprozesse dieser Konfiguration. Die Sitzungen liefen in
begrenzten Gruppen mit jeweils 8 GiB und deaktiviertem Swap.

Die vor der ersten Gastprüfung festgeschriebenen Vorhersagen
stimmten bei 928 von 928 Strömen während der Vorlagen überein.
Jede der 32 Prüfungen erreichte im Nachlauf ihren gespeicherten
Endzustand bytegenau. Alle 16 Vergleiche zwischen AA und MM
hatten bis einschließlich der ersten unterschiedlichen Wahl
dieselbe Sensor- und Aktionsvorgeschichte. In jedem Vergleich
zweier Gegenaufträge unterschieden sich in dieser Zeitspanne
genau 2 382 Sensorpixel innerhalb der Textzeile und null außerhalb.
[H184](H184-results.md) prüft die motorische Wirkung der lokalen
Rate und zeigt die Grenzen einer anderen festen Anteilsgrenze.

## Aufzeichnung

Der lokale Vollfilm umfasst alle 2 207 Bilder der Prüfaufnahme
in Reihenfolge, darunter 48 zeitlich gehaltene Kamerabilder.
Er dauert 3 Minuten und 40,7 Sekunden. Die Kurzfassung zeigt
die ersten 16 Tests mit Just vollständig am Stück, 1 Minute
und 50,4 Sekunden. Die aufgezeichneten Unterrichtsbilder stammen
aus früheren Gastversuchen. Das erneute Durchlaufen dieser
Bildfolge geschah außerhalb der VM und ist getrennt protokolliert.

Die Kalibrierung bestand die strenge Kameraprüfung. Bei der
Prüfaufnahme überschritten zwei Pixel im nullbasierten Bild
700 die Grenze von 24 Helligkeitsstufen. Die Abweichungen
betrugen 30 und 26. Die strenge Prüfung bleibt als
fehlgeschlagen vermerkt. Wir haben alle 727 ausgewerteten
Kamerabilder mit allen acht Textzeilen verglichen. Die größte
Abweichung zur richtigen Zeile blieb jeweils unter der Hälfte
des Abstands zur nächstbesten anderen Zeile. Die Sichtprüfung
bei 01:10 bestätigt „Just copy. Do not wait.“. Alle 192
verlustfreien Sensoreingänge bestanden die Prüfung. Die
Kamerakompression lag außerhalb des Sensorpfads.

## Wiederholung

D ist ein neuer privater Ordner neben den geprüften Archiven
H144 bis H176 mit ihren Vorgängern. GUEST ist eine isolierte
Debian-13-XFCE-Kopie mit dem vorbereiteten Desktop
`sentenceReady`. Der Versuchsaufbau verlangt die gespeicherte
Bildgeometrie. Aus dem Verzeichnis `research` ausführen.

```bash
set -eu
umask 077
export OPENBLAS_NUM_THREADS=1
limited=(systemd-run --user --scope -p MemoryMax=8G -p MemorySwapMax=0 -p CPUQuota=1000%)
"${limited[@]}" python -B -m intrinsic.majority_desk "$GUEST" "$D/setup"
"${limited[@]}" python -B -m intrinsic.majority_course "$D"
"${limited[@]}" python -B -m intrinsic.majority_study "$D" "$GUEST" prepare
"${limited[@]}" python -B -m intrinsic.majority_study "$D" "$GUEST" tests
"${limited[@]}" python -B -m intrinsic.majority_audit "$D"
python -B -m unittest discover -s intrinsic -t .
```

| Privater Nachweis | SHA-256 |
|---|---|
| training.json | `0652334df788f2a943ce24f058f586bf14fe9dbe2fbb8942d232f68915db25bb` |
| study.json | `120442586f7098e75b8177392ab8a3887416d46028bacd81e310616c91150e68` |
| tests/meta.json | `48a58b69599b88eeea6a95ced64fc36dbbf5cf2099e2fef8b7b885b9dc3fc532` |
| tests/audit.json | `00958efab484ab37ab74c04109476e099fa44d9f98adbfcc7ff58a03f464c558` |
