# Aufgaben direkt auf dem Debian-Desktop

## Vor dem ersten Aufgabenlauf

Die Leistungsprobe beginnt auf dem unveränderten Xfce-Desktop ohne
vorausgewähltes Symbol. Eine externe Versuchsleitung schreibt ausschließlich
die Aufgabenstellung über den sichtbaren Eigenschaftendialog der
Panel-Uhr. Das Datum wird durch eine kurze Anweisung ersetzt. Die
Versuchsleitung schließt den Dialog und klickt auf die freie Desktopmitte.
Im Film bleibt diese gesamte Vorbereitung erhalten. Das Modell bekommt
sein erstes Bild nach der Übergabe. Es startet keine Anwendung im Voraus.

Nach der Übergabe sind nur die ganze Bildfläche, die verstrichene
Modellzeit und Kopien der eigenen Eingaben verfügbar. Jede Bewegung und
jede Taste muss aus dem rekurrenten Modell stammen. In diesem Versuch
sind Programmstarts durch das Labor, Gastbefehle, Dateizugriff im Gast,
Zwischenablage, OCR im Steuerkreis und Lösungsfolgen ausgeschlossen.
Die Messung und nachträgliche Sichtung bleiben außerhalb des Modells.
Ein Fehler der Vorbereitung macht die Probe ungültig und wird berichtet.

1. Vergleiche `OPEN HOME` und `OPEN FILE SYSTEM` ab frischer
   Initialisierung, Seed 46. 256 Kernzellen, 64×64 Helligkeit,
   Poisson, sieben Navigationstasten, Skala 8/29, Plastizität und
   vollständiger Kontrollzwilling, je 180 Entscheidungen im Abstand
   von mindestens 400 ms. Die Taste wird angetippt. Jede Variante
   startet mit demselben Basis-Snapshot. Die Uhr und die übrigen
   Elemente des Panels können sich durch die Textbreite verschieben.
2. Getrennt erfassen wir die sichtbare Auswahl des richtigen Symbols,
   das erste geöffnete Verzeichnis, eine spätere Zielerreichung und
   das zuletzt sichtbare Verzeichnis. Ein geöffnetes Ziel erfordert
   den Nachweis im Gastbild über Pfad und Inhalt. Eine ausgegebene
   Taste allein genügt nicht. Bei einer Abweichung berichten wir auch,
   ob ein Wechsel zum richtigen Ziel stattfindet. Ein zufälliger
   Wechsel belegt keine gezielte Fehlerkorrektur.
3. Ein Treffer bei nur einem Auftrag genügt nicht. Für einen Hinweis
   auf Zielabhängigkeit müssen sich die Erstöffnungen passend zur
   sichtbaren Anweisung ändern. Für einen Lernnachweis sind darüber
   hinaus Wiederholungen mit veränderter Anordnung, neuen Seeds,
   einem statischen Kontrollmodell und längerer Erfahrung nötig.
   Die Bedienung einer Anwendung durch vorherige externe Starts und
   die symbolischen Verfahren bleiben separate Referenzen.

## Auswahl des Editors und Texteingabe

Als nächste Stufe folgt bei gleichem Startbild der Auftrag
`OPEN EDITOR TYPE HI`. Die Obergrenze beträgt 140 Modellfenster.
Seed 47, 64×64 Helligkeit, 256 Kernzellen, verteilte Projektion,
ursprüngliche Gewichtsskala, 400 ms Mindestabstand, Kontrollzwilling.
Alle 105 physischen Ausgänge stehen gleichzeitig zur Verfügung. 4, 6,
8 und 2 auf dem Ziffernblock steuern die Zeigerrichtung, 5 und
Dezimalzeichen die beiden Klicks, 7 und 1 das Rad. Alle übrigen
Kanäle entsprechen Tasten, darunter separat aktive Modifikatoren.
Das ist eine feste Gerätebelegung ohne Menüs, Zielkoordinaten oder
Textbausteine. Die VM verwendet die englische Tastenbelegung.

Getrennte Kriterien sind eine sichtbare Editoröffnung durch die
eigenen Eingaben und eine neue Zeile mit dem Text HI. Wir prüfen auch,
wie oft Zusatztasten eine normale Texteingabe erschweren. Eine
Wiederholung mit anderen Übertragungseigenschaften gilt als Folgetest.

## Zusatzprobe nach dem ersten Editorlauf

Alle acht Modifikatoren waren in 140 von 140 Fenstern aktiv. Der
bisherige Decoder überträgt sie bereits bei einem Spike. Wir prüfen
deshalb eine andere, ausdrücklich externe Gerätekonfiguration
`desktop-peak`. Ein Modifikator muss allein die höchste Spikezahl aller
105 Ausgänge erreichen. Die normale Taste bleibt unverändert. Kein
Zugriff auf Bildinhalt, Aufgabenstellung oder Zeitpunkt. Die
Aktionskopie erhält nur die gesendeten Kanäle. Der Befund wird mit
dem unveränderten Start, Auftrag und Seed über 140 Fenster geprüft.
Zuerst zählen wir Eingaben ohne Zusatztasten, dann prüfen wir das
Gastbild auf Editor und Text. Eine neue Gerätebelegung ist kein
Lernfortschritt.

## Messungen vom 12. Dezember 2026

**Kein vollständiger Auftrag in vier Durchläufen.** Die sichtbare
Bedienung von Desktop und Dialogen gelang teilweise. Weder das Lesen
der Anweisung noch eine gezielte Korrektur sind nachgewiesen. Die
sichtbare Aufgabenzeile im oberen Panel ist nach Verkleinerung der
gesamten 1280×800 Pixel auf 64×64 nur wenige Sensorzeilen hoch.

| Auftrag und Modus | Abgabe an das Modell | Beobachtung im Gast | Ergebnis |
|---|---:|---|---|
| OPEN HOME, tap | 11,56 s | Zuerst war „Install Debian“ markiert. Später wechselte die Auswahl über Diskette, Papierkorb und Dateisystem. Erst bei 83,3 s war „Home“ markiert. | 11 Ausgaben, kein Ordner geöffnet. |
| OPEN FILE SYSTEM, tap | 12,21 s | Der Desktop markierte zunächst den Installer, dann die Diskette und wieder den Installer. Enter öffnete den Installer. Er meldete zu wenig Speicherplatz. Die Installation fand nicht statt. | 12 Ausgaben, kein Zielordner, keine Rückkehr zum Desktop. |
| OPEN EDITOR TYPE HI, desktop | 12,48 s | 8 Bewegungen, 4 linke und 9 rechte Klicks. Desktopmenüs wurden sichtbar. Alle 140 Eingaben enthielten alle acht Modifikatoren. | Kein Editor und keine geforderte Textzeile. |
| OPEN EDITOR TYPE HI, desktop-peak | 12,48 s | 2 Bewegungen, 6 linke und 3 rechte Klicks. Alle 140 Ausgaben ohne Modifikatoren. Ab rund 27 s erschienen Zeichen in „Create Link“, später in der Symbolauswahl. | Zeichen im falschen Fenster. Kein Editor, keine Korrektur. |

Bei den Editorversuchen war das erste Kamerabild pixelgleich.
Später unterschieden sich sowohl die Aktionskopien als auch die
gesehenen Bilder. Die zweite Probe belegt, dass die geänderte
Geräteanbindung in diesem Verlauf Eingaben ohne Zusatztasten erlaubt.
Ob sie Tastenkombinationen zu stark unterdrückt, bleibt offen.
[Lean über Modifikatoren](https://github.com/SirGator/NERVA_Math/blob/main/research/validation/CheckMillion.lean)
beweist höchstens einen übertragenen Modifikator und keinen bei einem
gewöhnlichen Ausgang am Maximum. Daraus folgt keine Lernfähigkeit.

Die [Protokollprüfung](audit_task.py) ordnete in allen 640 Fenstern
sämtliche protokollierten Geräteereignisse der Ausgabe zu und verglich
die Rückmeldung im jeweils nächsten Fenster. Es gab nach der Übergabe
keinen externen Eingriff. Alle 640 Zustandsvergleiche mit dem
unbeobachteten Zwilling waren positiv. Das ist eine Kontrolle der
Aufzeichnung. Ob eine Eingabe in der Anwendung ankommt, ist separat
anhand des Sichtbilds zu prüfen. Die Aufnahmen umfassen in
Tabellenreihenfolge 852, 872, 700 und 748 Kamerabilder bei 10 Hz.

## Wiederholung

Start im Ordner `NERVA_Modell/research` mit [vorbereitetem Labor](README.md).
Die externe Aufgabendarstellung setzt den unveränderten englischen
Debian-Xfce-Desktop mit 1280×800 voraus. Die Klickpositionen stehen
nur dem getrennten [Versuchsaufbau](instruction.py) zur Verfügung.
Im ersten Bild nach der Übergabe muss die Anweisung sichtbar und der
Desktop ohne markiertes Ziel sein. Bei abweichendem Layout sind die
Einrichtung und das Bild vor der Interpretation zu prüfen.

```bash
common=(--resolution 64 --cells 256 --distributed --verify --delay 0.4)
for task in "OPEN HOME" "OPEN FILE SYSTEM"; do
  python3 -m observatory.live "$STATE" "$OUT/${task// /_}" "${common[@]}" \
    --seed 46 --steps 180 --motor-scale 0.27586206896551724 --task "$task"
done
for mode in desktop desktop-peak; do
  python3 -m observatory.live "$STATE" "$OUT/$mode" "${common[@]}" \
    --seed 47 --steps 140 --keyboard full --mode "$mode" --task "OPEN EDITOR TYPE HI"
done
python3 -m observatory.audit_task "$OUT"/{OPEN_HOME,OPEN_FILE_SYSTEM,desktop,desktop-peak}
```

Der neuronale Build stammt aus NERVA `514ac220` und NERVA_Modell
`005051c1`. Der Versuchsaufbau und die Geräteprofile entstanden im
damaligen Arbeitsbaum und sind mit diesem Bericht versioniert.
SHA-256 des Modellprogramms
`723e7a1848529fd3f8cb397c60d8cbb05851fe78b686f237c2ab824c99e01b48`.
Die ISO hatte SHA-256
`99e40aa5a1602454f28042a1199852e90c283182f29ba3736cb4f3f0fe174dae`.
Die folgenden SHA-256-Werte bezeichnen die lokalen Messprotokolle
in Tabellenreihenfolge.

```text
fc3810f77d93a04a749f5f6543797a9ea229fa81cb11bbd6984bfb7b640f5cfe
685d429a48c024ea9810954e5d3d4548f23ec65fe85c217fbddfaf170f2ef89b
f2534fce1eed6a11b3f0dfcd84d1d9b605af9f2516caf31dfa5ffdb21a971a0d
c4c6ffd882ea3afb92ee917a45f4ce1e8990f5cf56b42c970bad968c88698f5e
```
