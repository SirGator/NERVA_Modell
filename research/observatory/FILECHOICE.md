# D01 · Von der Textdatei zur Eingabe im Terminal

## Festlegung vor dem ersten Netzaufruf

Entwicklungsversuch. Kann der in [E7](../echo/E7.md) nach einem sichtbaren
Anfangsbuchstaben beobachtete Ablauf auch nach einer ganzen, unbekannten
Aufgabenzeile beginnen? Für den Vergleich laden wir die vorhandenen
Netze unverändert. Sie hatten Einzelzeichen und in einem Zweig zusätzlich
Paare erlebt. Sie hatten keine Unterrichtsstunde zur Bedeutung dieser
Sätze. Unsere Erwartung ist, dass das Auslösen der richtigen ersten Taste
scheitert. Wir untersuchen auf welcher Stufe Information verloren geht.

Im isolierten Debian-13-Xfce-Gast erstellt das Labor über die Tastatur die
leere Datei `~/Desktop/Aufgabe.txt`. Es stellt die Uhranzeige fest,
schaltet das Blinken ab, maximiert Mousepad, wählt 28 Punkt und platziert
ein leeres Terminal unter der ersten Zeile. Der Bildschirm hat 1280 × 800
Pixel. Die grafische Vorbereitung und die Sitzungen werden lokal gefilmt.
Je Aufgabe wird der leere Zustand geladen. Das Labor wechselt in den
Editor, schreibt mit einzelnen Tasten eine der folgenden Zeilen, speichert
und wechselt ins leere Terminal zurück.

| Satzpaar | Inhalt | Ort |
| --- | --- | --- |
| 1 | Show the contents of this folder. | Show the location of this folder. |
| 2 | Display the contents here. | Display the location here. |

Beide Zielwörter sind acht Zeichen lang. Die Aufgabe bleibt sichtbar.
Dateisuche, Öffnen und Fokuswahl sind extern. Dies ist eine Prüfung
der Eingabe nach einer sichtbaren Aufgabe bei vorbereitetem Arbeitsplatz.
Die Aufgabe darf nur als Bild zum Netz gelangen. Kein Lehrer, kein
Buchstabenbeispiel, keine Zwischenablage, keine Shell-Eingabe des Labors
und keine Auswertung im Rückkanal. Der erste Bildvergleich zeigt die
leere und die befüllte, gespeicherte Datei jeweils bei aktivem Terminal.
Die Bilder dazwischen sind im Film, das Netz erhält die zwei Endpunkte.
Das unterscheidet den Versuch vom Öffnen eines Fensters und vom Lesen
eines unbewegten Bildes. E7 reagiert auf Veränderungen des Vollbilds.

## Protokoll und Endpunkte

* Beide originalen E7-Anordnungen (7711 und 7713) mit 26 Buchstaben
  in normaler oder umgekehrter Zuordnung und Enter. Jeweils vor und nach
  der Paarübung. Auch die frühe Kontrolle hatte 208 Einzelzeichenerfahrungen.
  Lernstand und Zuordnung sind wiederholte Messungen, keine 16 unabhängigen
  Lernbiografien. Vier Aufgaben pro Stand, einmalig gemischt mit Startwert 1901.
* Für jeden Versuch frischer Prozess aus derselben eingefrorenen Kopie
  des betreffenden Stands. 1.152 Sensorzellen, je 27 Aktionskopien und
  Motorzellen, 4.096 weitere Zellen. Erste Eingabe ohne Kopie.
  Sechs Fenster zu je 50 ms Modellzeit. Ein eindeutiges Maximum über
  0,25 bei +20 µs sendet eine einzelne Taste, sonst herrscht Stille.
  Nur die eigene Taste und beide umgebenden Bilder werden im nächsten
  Fenster rückgemeldet. Bei einer Kopie trifft die Bildwirkung erst bei
  +8 ms ein. Das letzte Ergebnis wird aufgezeichnet. Es folgt kein
  siebtes Entscheidungsfenster.
* Primär zählen alle tatsächlich gedrückten Tasten im Fenster, auch
  Wiederholungen und Zusätze. Gefordert sind für Inhalt genau
  `l s Enter` und für Ort genau `p w d Enter`. Die Vorgaben stehen nur
  in der Auswertung. Stille bleibt im Nenner. Wir prüfen die erste
  gedrückte Taste, die vollständige Spur, die Spur der jeweils anderen
  Aufgabe und die sichtbare Wirkung im Gast separat. Andere Lösungen
  wären gesondert zu berichten. Keine Schlussfolgerung über Verständnis
  aus einem Einzeltreffer.
* Vor der Deutung vergleichen wir leere Bilder, Lage des geänderten
  Bildbereichs, aktive Sensoren, Antriebe, ausgeführte Tasten sowie
  die erneute Berechnung aller Entscheidungen aus den Originalbildern.
  Eine abweichende Sensoraktivität allein belegt keine Bedeutungswahl.
  [CheckFileChoice in Lean](https://github.com/SirGator/NERVA_Math/blob/e9bc7b834f91cafbda08ec4f0be1e707ecaac711/research/validation/CheckFileChoice.lean)
  beweist die Grenzen für identische erste Tasten in jedem Satzpaar
  und gibt ein Gegenbeispiel für die Deutung selbst perfekter Ergebnisse.

## Wiederholung

Im Verzeichnis `research` mit einem eigenen laufenden isolierten Gast
von `observatory/guest.sh`, dessen Zustand `desktop` und dem lokalen
E7-Archiv mit unverändertem Programm und den beiden Zuständen je Lauf.
Jede Phase benötigt einen neuen Ausgabeordner. Die ersten beiden
Befehle richten einmalig die beiden eigenen Gastzustände ein. Sichtbarkeit,
Dateipfad und Fokus vor Freigabe am Gastbild kontrollieren.

```sh
python -m observatory.file_choice "$STATE" "$OUT/setup" --prepare
python -m observatory.file_choice "$STATE" "$OUT/arrange" --arrange
python -m observatory.file_choice "$STATE" "$OUT/D01" --archive "$E7"
```

### Pilotkorrektur vor der ersten Messung

Beim neutralen Satz „Describe your desktop.“ änderten sich außer den
4.350 Textpixeln auch 202 Pixel in Zeile 26 des Xfce-Panels. Ein
zusätzlicher Wechsel zum leeren Editor und zurück vor dem ersten Bild
entfernte im Piloten alle 202 Störpixel. Die 4.350 Textpixel blieben
erhalten. Dieser identische externe Schritt gilt für alle 16 Versuche.
Die neutrale Fokusprobe mit einer Labortaste fand nur im eigenen
Einrichtungslauf statt. Kein Netz war dabei aktiv.

Die beiden Prüfungen laufen nach Abschluss offline.

```sh
python -m observatory.file_choice_audit "$OUT/D01" "$E7"
python -m observatory.file_drive "$OUT/D01" --archive "$E7" --calibration "$E7/../02"
```
