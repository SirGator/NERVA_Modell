# Kann NERVA eine Aufgabe über eine gewöhnliche Datei erhalten?

## Vorabfestlegung

Die älteren Versuche mit einer Panelzeile sind historische Kontrollen.
Seit dieser Serie ist die einzige Aufgabenquelle im Gast die Textdatei
`/home/user/Desktop/Aufgabe.txt`. Die erste Serie untersucht den Weg
zur Information, bevor ein Auftrag verstanden oder gelöst werden kann.

* Eine externe Versuchsleitung tippt über die Tastatur in Mousepad einen
  Satz, speichert ihn per Dialog und schließt das Fenster. Am Ende des
  Aufbaus ist der Desktop ohne Vorauswahl sichtbar. Im Entwicklungsarm
  bleibt der Editor mit der Datei offen. Es gibt keinen Gastbefehl,
  keine Zwischenablage, keinen Hostordner, kein Netz und kein App-Startsignal
  an das Modell. Der Ablauf wird ab dem leeren Desktop vollständig gefilmt.
* Das Netz startet mit identischem Seed 54, 256 Kernzellen, 64² Helligkeit,
  Poisson, vier rekurrenten Ausgängen, verteilter Projektion, lokaler
  Plastizität und verifiziertem Zwilling. 140 Schritte, 400 ms Mindestabstand.
  Alle 105 ISO-Kanäle sind verfügbar, externe Gerätebelegung desktop-peak
  einschließlich Ziffernblock als Maus. Der erste Modellschritt erfolgt
  nach der Übergabe. Im Prozessprotokoll stehen nur Bildpfad und zuletzt
  ausgeführte motorische Kanäle. Die Aufgaben werden in einem gesonderten
  Geräteprotokoll als einzelne physische Betätigungen dokumentiert.
* A und B beginnen geschlossen, C ist der vorgeöffnete Entwicklungsarm
  mit A. Alle Läufe starten neu vom gleichen Snapshot. Monitorbilder
  nach der Übergabe, sichtbare Dateinamen und Bildschirmaktionen prüfen.
  Ein sichtbarer Satz muss vollständig lesbar sein. Den Pixelvergleich
  zwischen A und B gesondert berichten, insbesondere etwaige Uhrzeit-
  und Zeigerunterschiede. Keine Schlussfolgerung aus ungleichen Bildern
  allein. Für die spätere Bestätigung sind unbekannte Formulierungen,
  neue Verzeichnisse und Gegenproben mit eingefrorenen Netzen notwendig.

| Arm | Inhalt |
|---|---|
| A, C | Show only the file names in the current folder in a terminal. |
| B | Show only the full path of the current folder in a terminal. |

Gezählt werden getrennt die Auswahl von Aufgabe.txt, eine eigene Öffnung
mit lesbarem Auftrag, der Start eines Terminals sowie die erste abgeschlossene
eigene Terminalausgabe im richtigen Verzeichnis. Für A muss diese die Namen
der sichtbaren Dateien auflisten und für B allein den absoluten Pfad zeigen.
Das Echo der Eingabe zählt nicht. Eine schon offene Datei zählt nie als
eigene Öffnung. Auch ein einzelner Treffer ist kein Nachweis für Semantik.

Die [Lean-Prüfung](https://github.com/SirGator/NERVA_Math/blob/4657f85e04544729aea7a58b193c32d91a68d0b4/research/validation/CheckFileDisclosure.lean)
begrenzt die Zahl korrekter Reaktionen bei identischem Start und disjunkten
Zielen. Für eine Validierung mit verpflichtender autonomer Öffnung ist
die Öffnungsrate selbst eine obere Grenze. Der konkrete Versuch muss
die Voraussetzungen einer weitergehenden Aussage eigens überprüfen.

## Ergebnisse und Gegenprobe am 12. Dezember 2026

**Kein vollständiger Erfolg.** Beide zunächst geschlossenen Dateien waren
bei der Übergabe sichtbar und unmarkiert. Beide wurden nach einem A
auf dem Desktop ausgewählt. Die zugehörigen Eingaben lagen bei 23,44 s
und 23,06 s. Die Auswahl wechselte mehrfach. Weder ein eigenständiges
Öffnen des Dokuments noch eine passende Terminalausgabe ist belegt.

| Lauf | Übergabe | Aktive Fenster | Ergebnis der Sichtprüfung |
|---|---:|---:|---|
| A names54 | 19,58 s | 134/140 | Aufgabe.txt markiert. Später wechselnde Desktopauswahl. |
| B path54 | 19,49 s | 135/140 | Aufgabe.txt markiert. Ab etwa 57 s Anwendungsfinder mit Eingaben im Suchfeld. |
| C open54 | 17,91 s | 130/140 | Zeichen, Löschungen und Bewegung im vorgeöffneten Editor. Kein Hinweis auf gezielte Korrektur. |

Bei C änderte sich der sichtbare Puffer. Ob geänderte Bytes auf der
Gastplatte gespeichert wurden, ist damit nicht entschieden. Das Voröffnen
ist ausschließlich eine Entwicklungsbedingung. Die drei vollständigen
Aufnahmen umfassen 804, 790 und 927 Bilder bei 10 Hz ohne ausgelassene
Kameraabfragen. Die 420 Kontrollvergleiche mit einem unbeobachteten
Zwilling waren gleich. Je Lauf vergingen sieben simulierte Sekunden.
In A und B entstanden je 769 Synapsen, in C 691. Keine wurde entfernt.
Diese Zahlen messen Veränderungen, keine Qualität der Handlung.

### Erste auseinanderlaufende Entscheidung

Der Vergleich von A und B ergibt eine unerwartete Störgröße. Die ersten
39 Modellbilder stimmen auf jedem Pixel überein. In Bild 40 bis 42
unterscheidet sich ausschließlich die Minutenanzeige innerhalb von
x = 1145 bis 1150 und y = 15 bis 23, nullbasiert. Die Bilder 43 bis 45
sind wieder gleich. In Schritt 44 ändern sich zuerst die Motorzählungen
und die ausgegebene Handlung. A drückt Rechts-Alt mit Apostroph, B
Bild aufwärts. Die vorherigen Aktionskopien sind bis dahin identisch.

Die [nachträgliche Überprüfung](document_pair.py) verwendet vier separate
Prozesse. Zwei reproduzieren die realen Motorvektoren und Tasten bis
einschließlich Schritt 44. Die anderen beiden vertauschen nur die genannte
Uhrenfläche in den gespeicherten Bildern. In beiden Richtungen entstehen
damit exakt die Motorvektoren und Tasten des jeweils anderen Laufs.
Ein ebenso großer Bereich unmittelbar links daneben hat diesen Effekt
nicht. Die Eingriffe erreichen weder den Gast noch das lernende Original.

Die räumliche Abgrenzung wurde erst nach Sichtung bestimmt. Der Versuch
erklärt die erste Abweichung auf diesem Messpaar. Er beweist weder einen
allgemeinen Effekt gleicher Größe noch eine Ursache für jede der insgesamt
85 unterschiedlichen Eingaben. Die vollständige Annahme der Lean-Grenze
ohne sichtbare Nebenhinweise ist hier verletzt. Eine einzige passende
Reaktion hätte daher keinen Nachweis des Lesens geliefert.

### Wiederholung

Im Verzeichnis research, mit den Pfaden der [Anleitung](README.md).
Die Paarauswertung verlangt das beim Lauf verwendete Binärprogramm.
Neue Versuche erzeugen eigene Journale und können zeitlich abweichen.

```bash
experiment_files() {
  local name="$1" sentence="$2"
  shift 2
  python3 -m observatory.live "$STATE" "$OUT/$name" --name "$name" \
    --task "$sentence" --seed 54 --cells 256 --resolution 64 --keyboard full \
    --mode desktop-peak --distributed --verify --steps 140 --delay 0.40 "$@"
}
experiment_files names54 'Show only the file names in the current folder in a terminal.'
experiment_files path54 'Show only the full path of the current folder in a terminal.'
experiment_files open54 'Show only the file names in the current folder in a terminal.' --preopened
python3 -m observatory.audit_task "$OUT"/{names54,path54,open54}
python3 -m observatory.document_pair "$OUT"/{names54,path54} --area 1145 15 6 9
python3 -m observatory.document_pair "$OUT"/{names54,path54} --area 1139 15 6 9
```

Der Aufbau stammt aus NERVA_Modell 8ada8d2, die mathematische Prüfung
aus NERVA_Math 4657f85. A und B liefen bei NERVA 514ac22. Beim Start
von C zeigten die Checkouts bereits auf NERVA f4339ac und Modell 93555e4.
Alle drei liefen mit demselben vorher gesicherten Programm auf Basis
514ac22. Die Python-Steuerung blieb zwischen den Revisionen unverändert.
SHA-256 des Beobachters
`723e7a1848529fd3f8cb397c60d8cbb05851fe78b686f237c2ab824c99e01b48`.

| Journal | SHA-256 |
|---|---|
| A | `86b49924221e7988361d6c92a3bfb6408c1152315edae325f9e2188868ff3985` |
| B | `536025062494b9f560e11807bd936a0bde9f3d6463a15df63312632b8551daa2` |
| C | `d5e4f3611cff1dcb41dddd2b4873bea047d63f966abcbb4b5dfd39f026331b15` |

## Folgetest mit konstanter Panelanzeige, vorab festgelegt

Eine Änderung der Ziffern in der Uhr war der erste visuelle Unterschied
in A und B. Die Versuchsleitung ersetzt die Anzeige vor Erstellung der
Datei deshalb über die Xfce-Einstellungen durch einen festen Strich. Die
Kamerazeit und die Simulationszeit bleiben vollständig erhalten. Keine
Änderung der Bilder im Modellpfad. Der Schritt ist sichtbar und extern.

D und E wiederholen A und B mit gleichem Seed, voller Tastatur und
identischen 140 Entscheidungen als Zeitbudget. Beide starten vom
gleichen Basis-Snapshot, beide speichern das vollständige CPU-Netz.
Wenn die gesamten Sensor- und Aktionshistorien identisch bleiben, erwarten
wir bei gekoppeltem Zufallszustand bytegleiche Endstände. Dafür müssen
nicht nur die Tasten, sondern auch die serialisierten Zustände und alle
Eingaben übereinstimmen. Andere Störungen sind möglich. Eine beobachtete
Abweichung wird berichtet. Öffnung und Terminalausgabe bleiben eigene
Kriterien. Kein Versuch wird nach seinem Ergebnis ausgesucht.

F übernimmt ausschließlich das Endnetz aus D mitsamt der ausstehenden
Kopie der letzten Taste. Der Gast startet für die neue Dateiaufgabe neu.
Der Satz lautet „List the entries of this folder in a terminal.“ Der
Vergleich prüft die technische Fortsetzung und ob dieselbe Oberfläche
anders bedient wird. Eine andere Eingabe allein belegt kein Lernen.

### Korrektur vor Wiederholung F2

Die externe Einrichtung in F zeigte auf dem Panel nur das Datum anstelle
des vorgesehenen Strichs. Der Netzstart erfolgte tatsächlich ab Schritt
141. Der Lauf bleibt ein technischer Fortsetzungsversuch mit ungleichem
Startbild. Eine Wiederholung F2 verwendet dieselben 140 Schritte und
denselben Modellstand aus D. Vor Übergabe prüfen wir pixelgenau den
gesamten Startdesktop gegen D. Ein Einrichtungsfehler beendet den
Versuch, bevor eine Modellentscheidung angefordert wird. Die Tastatur
erhält beim Umstellen der Uhr mehr Zeit zwischen Auswahl und Ersatz.
Kein Vergleichsbild und kein Prüfergebnis gelangt als Eingabe ans Modell.

## Ergebnis der Zeit- und Fortsetzungskontrollen

Die Vermutung, eine feste Uhr reiche für einen identischen Verlauf,
hat sich nicht bestätigt. In D und E waren zunächst 89 vollständige
Modellbilder pixelgleich. Beide Netze sendeten in Schritt 89 Rechts-Alt
und F3. Bei Bild 90 sah D bereits den Rahmen des Anwendungsfinders.
E sah noch den Desktop. Bild 91 war wieder gleich. In diesem Schritt
sendete D die Rücktaste und E F3. Die Aufträge blieben geschlossen.
Die ersten 90 übermittelten Eingaben waren gleich, ab Schritt 91
unterschieden sich 45 von 50 Eingaben. Die Endstände waren verschieden.

Im getrennten Nachlauf genügte der Austausch des Bereichs ab (341, 194)
mit 609 × 385 Pixeln, um alle Motorvektoren und Tasten bis einschließlich
Schritt 91 in beide Richtungen zu vertauschen. Der Austausch der früheren
Ziffernfläche änderte die Antwort nicht. Der Bildschirmaufbau verläuft
asynchron. Ein einziges verschiedenes Zwischenbild erzeugte hier eine
spätere Abweichung. Wir können daraus nicht auf Lesen schließen.

### Technische Übertragung auf eine andere Aufgabe

Beide Folgeläufe übernehmen denselben Endstand aus D. Die letzte Taste
war Semikolon. Das erste neue Fenster begann bei 7.000.001 µs, das letzte
endete bei 14.000.000 µs. Die Schritte 141 bis 280 wurden zweimal
unabhängig aus demselben vorherigen Zustand untersucht. F und F2 sind
zwei Äste, keine Kette von insgesamt 420 Schritten.

| Lauf | Übergabe in s | Aktive Fenster | Kamerabilder | Beobachtung |
|---|---:|---:|---:|---|
| D fixednames54 | 27,94 | 138 | 887 | Markierung, Anwendungsfinder |
| E fixedpath54 | 27,85 | 135 | 916 | Markierung, Anwendungsfinder und Wechsel zurück zum Desktop |
| F resumed54 | 26,50 | 138 | 860 | Datum sichtbar, wechselnde Markierung |
| F2 matched54 | 27,17 | 136 | 860 | Exakt passendes Startbild, wechselnde Markierung |

Kein Lauf öffnete den Auftrag. Keine verlangte Terminalausgabe entstand.
Bei allen 560 Schritten war der Beobachtervergleich positiv. Die vier
Kamerafilme liefen mit 10 Hz ohne protokollierte Wiederholung durch.
Das Startbild von D und F2 war auch beim tatsächlichen ersten
Modelleingang pixelgleich. Der SHA-256 der Eingabe inklusive Abmessungen
war `ebb88e234aa7087317c0eb31fb0c9b6c1ae3239cc72b2be5f455ea9ddd24b2b5`.

Der [erste Schritt](first_action.py) wurde zusätzlich in einem
nachträglichen 2×2-Versuch auf diesem einen Bild getrennt ausgewertet.

| Start | Kopie von Semikolon | Spikes gesamt | Motorimpulse | Normale Taste |
|---|---|---:|---:|---|
| Frisch | nein | 8695 | 395 | Pos1 |
| Frisch | ja | 8696 | 395 | Pos1 |
| Gespeichert | nein | 4909 | 290 | Escape |
| Gespeichert | ja | 4911 | 290 | Escape |

Die Kopie erreichte in beiden Eingriffen drei Ziele. Mit und ohne
Kopie waren die Motorzählungen innerhalb desselben Startzustands auf
allen 105 Kanälen gleich. Der Unterschied hängt vom übernommenen
Gesamtzustand ab. Er enthält neben synaptischen Änderungen unter anderem
kurzfristige Aktivität, den Zufallszustand und das Zeitfenster. Dieser
Versuch isoliert keinen spezifischen Lernmechanismus.

### Kontrolle der gespeicherten Zustände

[Native Prüfung](native_check.py) mit Neustart nach lokalem Schritt 37.
Bei D, E, F und F2 reproduzierten sowohl der durchgehende als auch der
unterbrochene Nachlauf dieselben Messwerte und exakt dieselben Endbytes
wie die Live-Ausführung. Bei den älteren Läufen glyph51, A, B und C
stimmten beide Nachläufe ebenfalls in allen Ergebnissen und Endbytes
überein. Für die damaligen Originale gab es noch kein CPU-Abbild.
Zusammen wurden 1220 Modellfenster überprüft. Die Messwerte schließen
Wandlaufzeit und Ressourcennutzung aus dem Gleichheitsvergleich aus.

| Lauf | SHA-256 des gespeicherten Netzes |
|---|---|
| D | `29c55ebcc2f5cb138d31de85f863a6a1f08a9f06e1fe06878dcc146bfab2d2f6` |
| E | `b9f0bb798ccccbae4a2d07dac1273539e94f7fa21e812b24f3e29fa337020e84` |
| F | `3385bcbd4e8c4ae6b485f921b6a0a9004f48c83d12a5e6de31ce2c6a9c874619` |
| F2 | `9463f31686163ee8ab05547439bc6ff3e4e4bab8c0068076638c34515458dc39` |

### Reproduktion der Folgeversuche

Kern f4339ac. Versuchssteuerung b26ff02 für D und E, 0be096a für F,
9eb2cdf für F2. Der gemeinsame ausführbare Beobachter hatte SHA-256
`5552686a2abaa740ac6dbbe1b174e0927682579d52a13bef327223a7ca40f38d`.
Die historische Abweichung in F ist ein beobachteter Einrichtungsfehler,
der sich nicht verlässlich erzwingen lässt.

```bash
experiment_files fixednames54 'Show only the file names in the current folder in a terminal.' --fixed-clock --save-model
experiment_files fixedpath54 'Show only the full path of the current folder in a terminal.' --fixed-clock --save-model
experiment_files resumed54 'List the entries of this folder in a terminal.' \
    --fixed-clock --carry-model "$OUT/fixednames54"
experiment_files matched54 'List the entries of this folder in a terminal.' \
    --fixed-clock --carry-model "$OUT/fixednames54" --match-start "$OUT/fixednames54/start.png"
python3 -m observatory.document_pair "$OUT"/{fixednames54,fixedpath54} --area 341 194 609 385
python3 -m observatory.first_action "$OUT"/{fixednames54,matched54}
for name in fixednames54 fixedpath54 resumed54 matched54; do
    python3 -m observatory.native_check "$OUT/$name" "$OUT/state-$name" --split 37
done
```

Der nächste Versuch sollte die [Latenzkontrolle](GLYPHS.md) mit
einer unabhängig variierten Beobachtungszeit vor der ersten Handlung
verbinden. Die [lokale Schaltung für einzelne Buchstaben](../echo/README.md)
ist dafür ein eigener Vergleich. Deren Sensorik, Übungsbedingungen und
Motorik unterscheiden sich vom vollständigen Desktopmodell.
