# H231 · Drei vollständige Folgeaufträge bei sichtbarer erster Ausgabe

[Plan](H231.md) · [Lernregel und Bau](successor_build.py) · [Aufnahme](successor_study.py) · [Prüfung](successor_audit.py) · [Tests](test_successor_audit.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/32a6182a08398d12d3b31166b045b06a8aeca7e9/research/validation/CheckOpticalSuccessor.lean)

**Alle acht ersten Aufgaben und drei von acht zweiten Aufgaben
gelangen.** Mit derselben räumlichen Spur allein gelangen in
[H227](H227-results.md) acht erste und keine zweite. Bei beiden
Versuchen begann die zweite Eingabe nur dreimal passend. Hier
setzte das Netz jeden passenden Anfang richtig fort. Auch zwei
unpassende Anfänge führte es bis zum Ende des falschen Befehls aus.

## Was das Netz sah und tat

In der isolierten Debian-13-VM waren Aufgabe.txt und das Terminal
bereits offen. Das Labor richtete jede Folge separat ein und änderte
nach dem ersten Auftrag den Text per Tastatur in Mousepad. Im
Terminal blieb die erste Ausgabe stehen. Im Wechsel erhielt das
Netz weder Bild noch Takt noch Kopie der Labortasten. Die Kamera
lief durch. Die ursprüngliche Vorschau vor der ersten Aufgabe
sperrte externe Ausgaben für ein Fenster. Danach waren zweimal
acht Entscheidungen frei. Der erste neue Blick erlaubte schon
eine Taste. Es gab keine Hilfe nach Enter und keinen Gesprächspartner.

Das Netz außerhalb der VM erhielt das gedämpfte Vollbild
und Kopien eigener Tasten. Die feste Auslese gab höchstens
eine einzelne Taste pro Fenster frei. Alle Folgen starteten
mit demselben gelernten Zustand. Die Gewichte blieben im Test
fest. Die Bezeichnungen der Befehle und die Wertung stammen aus
der nachträglichen Auswertung.

| Fall aus [H223](H223.md) | Zweites Ziel | Tatsächliche Tasten bis zur letzten Eingabe | Pausen danach | Neue passende Ausgabe |
|---|---|---|---:|---|
| 18 | Inhalt | `ls ↵` | 5 | ja |
| 19 | Pfad | `pwd ↵` | 4 | ja |
| 20 | Inhalt | `hqove ↵ ↵` | 1 | nein |
| 21 | Pfad | `pwd ↵` | 4 | ja |
| 22 | Inhalt | `pwd ↵` | 4 | nein |
| 23 | Pfad | `ejgve ↵ ↵` | 1 | nein |
| 24 | Inhalt | `pwd ↵` | 4 | nein |
| 25 | Pfad | `eegveygv` | 0 | nicht abgeschickt |

Die Prüfung verlangt neben den passenden Tasten die zuvor leere
neue Ausgabezeile, die passende sichtbare Antwort und den neuen
Prompt. Eine vorhandene richtige Zeile zählt kein zweites Mal.
Bei 18 änderten sich in der neuen Zeile 3 989 Pixel, bei 19 und
21 jeweils 529. Auch die beiden falschen Pfadausgaben hatten
529 geänderte Pixel. Eine bloße Bildänderung reicht zur Wertung
nicht aus.

In der unabhängigen Sichtprüfung der Kamera erschienen die
neuen Antworten erstmals in den nullbasierten Bildern 140,
308 und 647. Bei Fall 21 waren danach zwei getrennte Zeilen
mit demselben Pfad sichtbar.

## Entstehung der Fortsetzung

Der Unterricht bestand wie in [H230](H230-results.md) aus
48 optischen Beobachtungen früherer externer Vorführungen,
ohne deren Tastenkopien. Zur räumlichen
[Bibliotheksspur](H229-results.md) kamen 870 mögliche Kontakte
von 29 optischen Antworten zu 29 Antworten und einer Ruheantwort.
Zwölf lokale Änderungen bestätigten sechs Kontakte. Die gelernte
Folge verband die Wirkungen von `l` mit `s`, von `p` über `w`
mit `d`, von `s` und `d` mit Enter und von Enter mit Ruhe.
Diese Beziehung ist eine beobachtete Regelmäßigkeit. Die Regel
kann eine unpassende Eingabe ebenso zuverlässig fortsetzen.

In 14 der 64 zweiten Fenster erreichte die zeitliche Vorhersage
je ein zusätzliches Relais. Neun neue und 16 nachwirkende
Ruhevorhersagen aktivierten die Hemmung. Es gab 41 Tasten,
23 Pausen, 3 252 Motorimpulse und 121 848 693 Kernimpulse.
Zweimal gelang trotz Hemmung ein weiteres Enter. Die aktive
Hemmung lässt sich erst durch Vergleich mit einer abgetrennten
Bahn beurteilen. [H232](H232.md) legt die Gegenproben fest.

Alle drei Erfolge betrafen bekannte Zielwörter. Sämtliche vier
Formulierungen mit anderen Wörtern scheiterten. Diese Aufträge
waren in vorangegangenen Versuchen bereits ausgewertet worden.
Der Vergleich misst die Fortsetzung einer gelernten Assoziation.
Selbstständiges Öffnen der Datei, sprachliches Verständnis,
Fehlerkorrektur und Übertragung auf neue Aufträge bleiben offen.

## Nachprüfung

Die 21 nativen Tests bestanden. Bei der ersten Prüfung der
Speicherdatei verglich der Kontrollcode auch die acht Byte der
Prüfsumme, die den erweiterten Kopf einschließt. Nach Abgrenzung
dieser Prüfsumme und Wiederholung des Unterrichts waren beide
neuen Kursdateien bytegleich. Die bisherigen Kopfwerte, alle
44 000 000 Kernbytes und die bisherigen neuronalen Messwerte
stimmten mit H220 überein. Auch ein Neustart nach Bild 22 ergab
denselben neuen Endzustand. Die Prüfung aller 136 Fenster
reproduzierte alle acht Endzustände und die neuronalen Messwerte
außer Laufzeiten. Der höchste gemessene Prozessspeicher betrug
156 516 352 Bytes beim Lernen, 107 225 088 bei der Aufnahme
und 419 917 824 beim Nachlauf.

Die Kamera erfasste 132,5 Sekunden mit 1 325 Bildern einschließlich
78 Wiederholungen. Bei der Textprüfung von 701 Bildern überschritten
14 Pixelmessungen die ursprüngliche Toleranz von 24 Helligkeitsstufen.
Die größte Abweichung betrug 31. Der Vergleich mit allen 26
kalibrierten Zeilen ergab mindestens 111 Stufen Abstand über
dem doppelten Fehler. Alle 136 verlustfreien Sensoreingaben
enthielten die erwartete Textzeile exakt.

Ab `research/` mit den privaten Vorstufen, dem [Bibliotheksstand](https://github.com/SirGator/NERVA/tree/947480fc19313ca9f2a15362d835542d30ba1688)
und 8 GiB ohne Swap. Für einen neuen Gastlauf freie Zielordner und
den vorbereiteten isolierten H223-Gast verwenden.

```sh
python -B -m unittest intrinsic.test_successor_audit
python -B -m intrinsic.successor_build "$INTR/H231"
python -B -m intrinsic.successor_study "$INTR/H231" --guest "$GUEST"
python -B -m intrinsic.successor_audit "$INTR/H231"
```

SHA-256 des Kurszustands
`1d1dc58a3460be689aeafd94f6b817678fabe6d2f837241db20c714f12d902a4`.
SHA-256 der lokalen Prüfung
`4330bad6f4b5d79598425c395e56eef3b264a7495f19d8abbc1dc023bd176ac9`.
