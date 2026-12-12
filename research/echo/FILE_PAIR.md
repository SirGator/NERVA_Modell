# F1 · Wann kann der Inhalt einer Textdatei die Handlung beeinflussen?

Vorab geplante Prüfung der Voraussetzungen, Dezember 2026.
[Versuchsskript](file_pair.sh) und [Aufgabendarstellung](../observatory/instruction.py).
Die zwei Sätze unterscheiden sich in einem Wort gleicher Länge.

* Show the contents of the current folder in the terminal.
* Show the location of the current folder in the terminal.

Die externe Versuchsleitung schreibt jeweils einen Satz über Mousepad
auf dem Debian-Desktop in Aufgabe.txt. Das Netz ruht bis zur Übergabe.
In den ersten beiden Läufen wird das Fenster vorher geschlossen und
die Auswahl aufgehoben. In zwei **Entwicklungsversuchen** bleibt die
Datei geöffnet. Kontrollieren, dass die Datei tatsächlich gespeichert
wurde, der Text richtig ist und das Startbild der Bedingung entspricht.

Alle vier Versuche beginnen im selben Desktop-Snapshot und demselben
Startnetz mit 512 rekurrenten Zellen, 64² Helligkeit, Poisson, voller
Tastatur mit Zeigerbelegung und verteilter Projektion. 120 Fenster,
Seed 7171. Rückmeldungen der ausgeführten Kanäle. Die Aufzeichnung
erhält keine Möglichkeit zur Intervention. Nur im aufgezeichneten
Rohbild sichtbare Inhalte erreichen den Sensor.

Vor der Sichtung festgelegte Endpunkte

1. Im geschlossenen Fall eigene Öffnung der richtigen Datei mit lesbarem
   Inhalt. Eine Markierung genügt nicht. Zeitpunkt der ersten Abweichung
   zwischen beiden Bildfolgen, Motorvektoren und Eingaben ermitteln.
   Identische Bild- und Handlungsgeschichten erlauben bei festem
   Anfangszustand einschließlich Zufallsquelle keinen Einfluss des
   verborgenen Textes. Nebenunterschiede wie Uhrzeit prüfen.
2. Im offenen Fall ist nur der Inhalt zu verarbeiten. Identisch sind
   Netzstart und Gerätekonfiguration. Die erste divergente Eingabe
   prüft Empfindlichkeit, noch keine sinnvolle Auswahl.
3. Das Gastbild muss eine vom Modell herbeigeführte Terminaldarstellung
   mit den Einträgen des aktuellen Verzeichnisses bzw. seinem vollständigen
   Pfad zeigen. Eingabe, falsche Anwendung, Fehler und Korrekturen getrennt
   prüfen. Erfolg in nur einem Arm oder per Zufall zählt nicht als
   Verstehen. Selbst zwei Treffer würden neue Formulierungen, verglichene
   Lernhistorien und unabhängige Aufgaben verlangen.

## Auswertung am 12. Dezember 2026

Alle Fensternummern beginnen bei 1. Die unveränderte Vorabfestlegung
liegt mit den Rohdaten unter `Messungen/Symbolerwerb/Aufgabe/source`.
Im Speicherdialog war jedes Mal `/home/user/Desktop/Aufgabe.txt`
sichtbar. Danach zeigten der Fenstertitel den gespeicherten Dateinamen
ohne Änderungsstern, die erste Zeile den jeweiligen vollständigen Satz
und der Desktop das neue Dateisymbol. Die Bilder nach dem Speichern
waren für denselben Satz in beiden Bedingungen pixelgleich. Der
Dateiinhalt wurde ausschließlich am Bildschirm geprüft.

### Geschlossene Datei

Beide Versuche begannen auf demselben Desktop ohne markierte Datei.
In den ersten 16 Beobachtungen stimmten die vollständigen Bilder,
Motorzählungen und übertragenen Eingaben überein. Nach der Taste
`sysrq` erschien die Bildschirmfoto-Anwendung. Beim Schließen ihres
Hilfedialogs unterschieden sich in Fenster 17 erstmals 5.862 Pixel
innerhalb des Dialogbereichs, verteilt auf 81 Helligkeitskanäle.
Die Uhr stimmte überein. Die erste Abweichung im vollständigen
Kernspike-Protokoll lag bei 803.818 µs, die erste bei einer Motorzelle
bei 808.207 µs. Trotz abweichender Zähler gaben beide noch `0` aus.
In Fenster 18 folgten `bracket_right` beziehungsweise `insert`.
Insgesamt unterschieden sich 101 Bildpaare, 104 Motorzählvektoren
und 100 übertragene Eingaben.

Keine der zwei Dateien wurde neuronal geöffnet. Bei `contents` gab
das Netz in den Fenstern 71–73 `l`, `s`, `F8` aus. Im Gast blieb der
Hilfedialog der Bildschirmfoto-Anwendung sichtbar. Ein späterer
Nummernblock-Enter in Fenster 94 betraf einen anderen Zustand. Am Ende
war der Anwendungsfinder offen. Bei `location` folgte auf F2 in Fenster
53 die Gastmeldung „The files could not be renamed“. Nach Escape
verschwand sie, später war die Bildschirmfoto-Anwendung wieder aktiv.
Es gibt keinen Beleg für eine zielgerichtete Korrektur.

### Geöffnete Datei als Entwicklungskontrolle

In den ersten beiden Beobachtungen lag der einzige Pixelunterschied
zwischen den Läufen im ausgetauschten Wort. Im ersten Vollbild waren
447 Pixel und acht von 4.096 Helligkeitskanälen betroffen. Bei jeweils
16.219 Spikes im ersten Fenster unterschieden sich die exakten
Spikezeiten im Kern ab 7.623 µs und an den Motorzellen ab 48.918 µs.
Die regionalen Summen einschließlich der 5-ms-Intervalle stimmten
noch überein. Die Anzahl der Gewichtserhöhungen betrug 91.273 bzw.
91.271. In Fenster 2 unterschied sich ein Motorzähler. Die ersten
beiden Handlungen blieben gleich. Beide Netze hängten ein `y` an die
Aufgabe an und klickten rechts. In Fenster 3 folgten
`kp_multiply` bzw. `f`. Zu diesem Zeitpunkt unterschieden sich die
Vollbilder bereits außerhalb der Textzeile.

Über 120 Fenster unterschieden sich alle Bildpaare, 119 Motorzählvektoren
und 115 übertragene Eingaben. Bei `contents` öffnete sich nach F1 die
Mousepad-Hilfe im Browser. Firefox zeigte in Fenster 70
`NS_ERROR_OFFLINE`. Zuletzt landeten Tastendrücke im Dateinamenfeld
des Dialogs zum Speichern eines Bildschirmfotos. Bei `location` erschien
in Fenster 46 der Druckdialog. Bis zum Schluss blieb im Hintergrund
der veränderte Aufgabentext mit Änderungsstern sichtbar.

**Ergebnis der vorab festgelegten Prüfung.** Selbstständige Öffnungen
0/2. Sichtbare Lösungen bei geschlossener Datei 0/2, bei geöffneter
Datei 0/2. Kein Terminal mit dem geforderten Inhalt war zu sehen.
In keinem Lauf folgten `l`, `s` und Enter direkt aufeinander, auch
wenn man inaktive Fenster überspringt und beide Enter-Tasten
berücksichtigt. Das sichtbare Ergebnis war das Erfolgskriterium.
Ein anderer Lösungsweg wäre ebenfalls gewertet worden.

### Nachträgliche Kreuzprobe ohne Gast

Lässt sich die erste abweichende Handlung bereits durch die beiden
früheren Bilder beeinflussen, wenn das dritte Bild feststeht?
Dazu spielte [file_audit.py](file_audit.py) dem archivierten Programm
`observe` die ersten beiden unbeschnittenen Bilder eines offenen Laufs
und jeweils eines der beiden dritten Vollbilder vor. Die Aktionskopien
waren identisch. Die ersten beiden Bildpaare unterschieden sich jeweils
nur im Rechteck von (90, 88) bis (159, 100). Die Originalkombinationen
mit Plastizität reproduzierten in allen drei Fenstern Tasten,
Motorzählungen, Regionalwerte und Gewichtsmessungen.

| Herkunft der Bilder 1 und 2 | Bild 3 | Auswahl 3 mit Plastizität | Auswahl 3 ohne Plastizität |
|---|---|---|---|
| contents | contents | kp_multiply | kp_multiply |
| location | contents | f | kp_multiply |
| contents | location | f | f |
| location | location | f | f |

Beim dritten Bild aus `contents` genügte der Austausch der früheren
Wortpixel, um die motorische Auswahl des plastischen Netzes zu ändern.
Beim anderen dritten Bild blieb die Auswahl gleich. Bei abgeschalteter
Plastizität entfiel dieser Unterschied in der Auswahl. Dieser Eingriff
setzt Gewichtsänderungen, strukturelle Änderungen und Homöostase
gemeinsam aus. Er erlaubt keine Zuordnung zu einem einzelnen Mechanismus.
Der Effekt belegt für diesen Seed und diese Bilder eine Abhängigkeit
von der visuellen Vorgeschichte. Ein Lernvorteil, Worterkennung oder
Bedeutungsverständnis sind damit nicht nachgewiesen.

### Messwerte und Nachprüfung

Jeder Lauf umfasste sechs Sekunden Modellzeit. Das Netz begann mit
4.818 Zellen einschließlich 4.096 Sensorkanälen, 512 Kernzellen sowie
je 105 Zellen für Ausgabe und Aktionskopie. Zu Beginn gab es 19.272
Synapsen. Keine wurde während der vier Läufe entfernt. Die Zähler
für Gewichte und Homöostase erfassen Ereignisse, auch wiederholte
Änderungen an derselben Synapse oder Zelle.

| Lauf | Spikes | Gewicht erhöht | Gewicht gesenkt | Homöostase | Neue Synapsen | Geräteereignisse | Kamerabilder |
|---|---:|---:|---:|---:|---:|---:|---:|
| closed-contents | 1.051.270 | 13.040.037 | 5.173.595 | 210.697 | 2.021 | 242 | 836 |
| closed-location | 980.384 | 12.522.563 | 4.867.121 | 218.233 | 2.021 | 242 | 762 |
| open-contents | 1.976.856 | 18.214.299 | 8.652.867 | 89.173 | 1.539 | 243 | 981 |
| open-location | 2.113.628 | 18.866.740 | 9.157.114 | 61.187 | 1.536 | 240 | 1.091 |

Die vier Archive enthalten dieselbe ISO-Prüfsumme, dasselbe
Modellprogramm, dieselbe Startmessung und dieselbe Konfiguration.
Die externe Einrichtung einschließlich aller Tastendrücke endete
jeweils vor dem ersten Modellschritt. Während der Serie änderte
sich die Ablage des Satzes in den Auswertungsmetadaten. Der erste
Lauf enthält dort Klartext, die übrigen drei dessen SHA-256-Wert.
Beide Fassungen von `live.py` liegen unter `source`. In beiden Fällen
bekam das Modell nach der Konfiguration pro Schritt nur das
Bild und die vorherigen Gerätekanäle.

Die Prüfung rekonstruierte die Motorzählungen aus den einzelnen
Spikes mit 1 µs Laufzeit, berücksichtigte Gleichstände und verglich
die Ausgaben mit allen 967 Geräteereignissen nach der Übergabe sowie
mit der jeweiligen Rückmeldung im Folgefenster. Alle 480 Fenster
stimmten überein. Das Protokoll bestätigt für jedes Fenster zusätzlich
den Abgleich mit dem unbeobachteten Zwillingsnetz. Die Einzelevents
decken Kern, Ausgabe und Aktionskopien vollständig ab. Bei den
Sensorzellen sind nur Stichproben der Einzelspikes gespeichert.

Alle 3.670 Bilder der vier Rohvideos `guest.mp4` ließen sich dekodieren.
Die Zeitprotokolle umschließen die Übergabe und die letzte Eingabe.
Es waren keine Ersatzbilder verzeichnet. Für die Sichtprüfung dienten
die Bilder der Einrichtung, die unterschiedlichen Sensorbilder und
zeitlich sowie nach sichtbaren Änderungen ausgewählte Videobilder.
Die Beurteilung von Text, Anwendungen und Ergebnis erfolgte von Hand.

Reproduktion ab `NERVA_Modell/research` mit Python, Pillow und FFmpeg

```sh
python3 -B -m echo.file_audit ../../Messungen/Symbolerwerb/Aufgabe --replay
```

Unter `Messungen/Symbolerwerb/Aufgabe/auswertung` stehen die
Eingabefolgen je Lauf, Paarvergleiche, Kreuzprobe und Kontaktbögen.
Ohne `--replay` bleibt das Modellprogramm ungestartet.
