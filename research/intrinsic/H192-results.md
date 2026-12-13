# H192 · Zwei erkannte Buchstaben, ein Anschlag

[Versuchsplan](H192.md) · [Vorbereitung](sequence_desk.py) · [Fortsetzung](sequence_course.py) · [Herkunft](sequence_origin.py) · [Gastversuch](sequence_study.py) · [Nachlauf](sequence_replay.py) · [Prüfung](sequence_audit.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/e2bb43319e8a22be8165a4780ec4531c515a2ed0/research/validation/CheckSequenceTail.lean)

**Keines der beiden Netze löste einen der zwei neuen Terminalaufträge.
Bei der späteren Vorführung von `ls` reagierten in M nacheinander
die passenden lokalen Zellen für l und s. Das Netz tippte nur s.
Bei `sl` tippte es nur l.** Es drückte in keinem der 44 Versuche
Enter. Ein eigener vollständiger Befehl und die Auswertung einer
Shell-Antwort stehen damit weiterhin aus.

## Zwei Fragen ohne jede Vorlage

In der isolierten Debian-13-VM öffnete das Labor Aufgabe.txt und
ein Terminal vorab. Das Labor wechselte die Texte über die grafische
Oberfläche und speicherte mit der Tastatur. Die Fragen lauteten
„Display the files here.“ und „Print the current path.“. NERVA lief
außerhalb des Gasts. Es erhielt regulär gedämpfte Bildschirmbilder
und nur die Rückmeldung tatsächlich ausgeführter eigener Tasten.
Kein Gesprächspartner, keine Texterkennung, kein Erfolgswert,
keine direkte Eingabe eines Befehls durch das Labor.

Diese vier Prüfungen liefen zuerst. Je Verlauf und Frage blieben
alle zehn Fenster von je 320 ms Modellzeit ohne Taste. Alle Vor-
und Nachbilder entsprachen pixelgenau dem jeweiligen Ausgangsbild.
Die Bewertung der sichtbaren Ausgabe erfolgte nach der Messung.
Der automatische Kopiertest vergibt für diese vier Fragen kein Urteil.

## Anschließend kopieren oder warten

Das Labor tippte die Vorlage und entfernte sie vollständig mit der
Rücktaste. Währenddessen waren die Motorvorschläge des Netzes
gesperrt. Die erste freie Wahl erfolgte beim Anblick der geleerten
Zeile. Das Netz hatte bei einem Buchstaben acht, bei zwei Buchstaben
sechs freie Wahlen. Ein externer Dekodierer erlaubte pro Fenster
eine einzelne Taste oder eine Pause. Alle 22 eigenen Anschläge
fielen auf das erste freie Fenster. Danach gelang keine Korrektur.

Jede Zelle der Tabelle nennt die vollständige eigene Tastenfolge.
Ein Strich bedeutet durchgehende Pause.

| Vorlage | C kopieren | C warten | M kopieren | M warten |
|---|---|---|---|---|
| l | – | – | l | l |
| s | – | – | s | s |
| p | p | – | p | p |
| z | z | – | z | z |
| ls | – | – | s | s |
| sl | – | – | l | l |
| ll | – | – | l | l |
| ss | – | – | s | s |
| pz | z | z | – | – |
| zp | p | p | – | – |

Für eine Kopie mussten alle Tasten in der richtigen Reihenfolge
ankommen und das Endbild mit dem Bild der vollständigen Vorlage
übereinstimmen. Warten verlangte durchgehende Stille und die leere
Zeile. Das Hauptmaß verlangt beide Leistungen bei derselben Vorlage.

| Verlauf | Kopie einzeln | Warten einzeln | Beides einzeln | Kopie Paar | Warten Paar | Beides Paar |
|---|---:|---:|---:|---:|---:|---:|
| C | 2/4 | 4/4 | 2/4 | 0/6 | 4/6 | **0/6** |
| M | 4/4 | 0/4 | 0/4 | 0/6 | 2/6 | **0/6** |

Nur bei den Einzelzeichen p und z in C änderte sich die Wahl
zwischen „Also copy. Do not wait.“ und „Also wait. Do not copy.“.
Für alle sechs Paare blieb die gesamte freie Folge im jeweiligen
Verlauf bei beiden Aufgaben gleich. Von zwölf Kopieraufträgen mit
zwei Zeichen begann M bei ll und ss mit der passenden Taste, C in
keinem Fall. Kein Paar erschien auch nur in umgekehrter Reihenfolge.
Bei verschiedenen Zeichen stimmte jeder einzelne erzeugte Anschlag
mit dem zuletzt gezeigten Buchstaben überein.

## Wie sich die Lernverläufe unterscheiden

C und M sind gezielt ausgewählte vollständige Zustände aus
[H135](H135-results.md). Bei C war damals die Kopplung der lokalen
Änderungszellen an die Motorik aktiv, bei M stumm. Beide hatten
unterschiedliche eigene Tasten und Bilder erlebt. Hier arbeiteten
beide mit aktiver Kopplung. Der Import von M akzeptierte die alte
Kennung des stummen Zustands. Der geladene Zustand blieb vollständig
erhalten. Kein Kontakt wurde ausgetauscht.

Beide Verläufe sahen vor den Tests dieselben 288 passiven
Unterrichtsbilder in gleicher Reihenfolge, darunter 54 verschiedene
Sensorbilder. Zu Beginn stand je eine eigene Taste aus H135 aus,
k in C und e in M. Die lokalen Kontextzähler lernten weiter. Die
Grundgewichte und visuellen Änderungskontakte blieben fest.
C entspricht NN aus [H186](H186-results.md). Bei M ergab die
ununterbrochene Nachrechnung denselben vollständigen Endstand wie
die Fortsetzung in vier Abschnitten. Jeder Test begann neu am
jeweiligen eingefrorenen Endstand bei Takt 33 840.

Die Ausgangslage ist für die Auswertung wichtig. In C traf keine
eigene Rückmeldung für s ein. Bei l fiel die letzte Rückmeldung mit
einem Aufgabenwechsel zusammen. In M traf eine eigene Rückmeldung
für l und zwei für s mit der jeweiligen sichtbaren Wirkung zusammen.
Die Unterschiede der Gesamtzustände lassen sich keiner einzelnen
Verbindung zuschreiben. Eine Pause allein beweist kein aktives Warten.

## Messungen

Eine Million Kernzellen, insgesamt 1 012 375 Zellen und 52 163 415
Verbindungen. Die Bereiche aktiver Kontakte beziehen sich auf die
jeweils zehn Fenster eines Tests. Die Impulssummen gelten über alle
22 Prüfungen je Verlauf einschließlich der Beobachtungsfenster.
Beide Verläufe hatten je 156 freie und 64 gesperrte Wahlen.

| Messung | C | M |
|---|---:|---:|
| Genutzte Änderungskontakte je Test | 1527–1869 von 2164 | 2267–2699 von 3289 |
| Beitragende Kontextkontakte je Test | 32961–32976 von 118784 | 77143–77169 von 118784 |
| Kernimpulse | 342 820 082 | 343 300 763 |
| Signale zwischen Regionen | 591 937 640 | 592 767 645 |
| Motorimpulse | 215 | 720 |
| Gesperrte Tastenvorschläge während der Vorführung | 16 | 44 |
| Eigene Tasten im Gast | 6 | 16 |

In allen 440 Fenstern änderten sich die Gewichte um null.
Die Wiederholung aus den verlustfreien Bildern und eigenen Tasten
bestätigte die Netzmessungen sowie alle 44 Endzustände bytegenau.
Die durchgehende Testaufnahme umfasst 3706 Kamerabilder in 370,6 s,
davon 88 gehaltene Bilder. Bei 1620 geprüften Kamerabildern der
Aufgabenzeile lag die größte Abweichung bei neun Helligkeitsstufen.
Die separate Kalibrierung bestand ebenfalls die Grenze von 24.
Die Kamera diente nur der Beobachtung. Die Kurzfassung zeigt 20
vollständige Prüfungen. Beide Filme und die Messarchive bleiben lokal.

## Nachrechnung mit privaten Archiven

`INTR` bezeichnet den Archivordner. Die Prüfung erwartet die
vorhandenen Vorgänger und die für die Motorik geprüfte H144-Datei.
Für den erneuten Nachlauf ein neues Arbeitsverzeichnis benutzen.

```bash
python -B -m unittest intrinsic.test_sequence_study intrinsic.test_sequence_origin
python -B -m intrinsic.sequence_origin "$INTR/H192" "$WORK/origin.json"
python -B -m intrinsic.sequence_replay "$INTR/H192" "$WORK/receipts"
python -B -m intrinsic.sequence_audit "$INTR/H192" "$WORK"
```

SHA-256 der Herkunftsprüfung
`9d873753e2b97838938350e3f56c62ff138a3af0cda22151d81cafaf571896b2`.
SHA-256 der ursprünglichen Prüfdatei einschließlich gemessenem Speichermaximum
`42843997a68502957ba849029cb54acb3095fbf639f5f206acd18cd0ce2e4ded`.
