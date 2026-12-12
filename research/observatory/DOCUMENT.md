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
