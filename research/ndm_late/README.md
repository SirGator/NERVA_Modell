# NDM-0 · Alte Zuordnungen behalten, neue Wirkungen erwerben

**In beiden Serien erfüllten 12 von 12 offenen Verläufen das
gemeinsame Kriterium für Erwerb und Erhalt.** Hier sind zwei von
sieben sichtbaren Wirkungen anfangs gar nicht zugänglich. So lässt sich
späterer Neuerwerb auch bei frühem Erfolg prüfen. Dieser Zusatzversuch
folgt auf die Beobachtung einer Deckengrenze im [Hauptlauf](../ndm0/README.md).
Er ersetzt weder dessen Prüfung noch die eigene Explorationskontrolle.

[Festlegung](PLAN.md) · [Daten](results/summary.csv) ·
[Einzelsitzungen](results/cases.csv) · [Gepaarte Effekte](results/effects.csv)

## Was in einer Sitzung passiert

Je Serie kreuzen wir vier neue Graphen mit drei neuen Umgebungen.
Der unveränderte [Stream-Host](../examples/ndm0/stream.rs) erhält RGB8-Dateien,
wie beim [Desktop](../ndm_desktop/README.md). Jede selbst ausgelöste
Aktion kann ein 4 × 4 großes Feld auf einem Raster von 16 × 16 umschalten.
Die sieben Felder und die beiden zunächst unzugänglichen Wirkungen werden
unabhängig vom Aufbau des Graphen gezogen. Der Host bekommt weder
die Zuordnung noch eine Rückmeldung über Treffer. Eine ausbleibende
Bildänderung lässt die Kopie der beabsichtigten Aktion intakt.

Nach 30 s speichern wir den vollständigen neuronalen Zustand. Drei
Fortsetzungen lesen dieselbe Datei und dasselbe aktuelle Raster.
Im Zweig `open` reagieren nach der Öffnung alle Felder. Bei `replace`
werden nur die zwei zuvor blockierten Wirkungen sichtbar, bei `blocked`
bleiben nur die ersten fünf verfügbar. Die letzte vor dem Schnitt
erzeugte Aktion wird noch unter den alten Bedingungen ausgeführt. Eine
vierte Sitzung `frozen` durchläuft die Öffnung mit denselben Anfangsdaten
bei eingefrorener synaptischer Entwicklung.

[Die Diagnose](../examples/ndm_probe.rs) liest nur den Simulationsteil
einer vertrauenswürdigen Kopie. Sie prüft die neuronale Wirkung einer
einzelnen angeregten Aktionskopie ohne spätere Bildzufuhr. Sie prüft
keine Wahl zwischen Handlungen. Die Zuordnung zählt, wenn nach 1,5 ms
mindestens vier der 16 Zielzellen aktiv sind und jede andere Gruppe
strikt unterliegt. Hintergrundaktivität wird durch die zeitgleiche
Leerkopie ausgeschlossen. Die Ausgangssperre am angeregten Motor
entfernt die einzige experimentelle Anregung des Körpers. Dass damit
die Treffer ausfallen, kontrolliert den Versuchsaufbau. Der Vergleich
mit eingefrorenen Gewichten und fortgesetzter Blockade trägt den
eigentlichen Lernvergleich. Bei der gleich großen fremden Sperre
änderte sich keine der binären Endentscheidungen.

## Gemessene Schnittmengen

Die Angaben zeigen die beiden Serien getrennt. Es gibt je 60 mögliche
frühe und 24 mögliche späte Zuordnungen. Bei den frühen Treffern steht
im Nenner die Zahl, die bei 30 s bereits erfolgreich war. Bei den späten
steht im Nenner die Zahl, die tatsächlich eine neue sichtbare Wirkung hatte.

| Fortsetzung | Früh gelernt und bei 45 und 60 s erhalten | Neu nach Öffnung | Mindestens zwei alte und eine neue Zuordnung |
|---|---|---|---|
| Alle Wirkungen | 49/49 und 51/52 | 19/21 und 23/23 | 12/12 und 12/12 |
| Nur neue Wirkungen | 49/49 und 52/52 | 19/21 und 23/23 | 12/12 und 12/12 |
| Weiter blockiert | 49/49 und 51/52 | 0 Scheinzuordnungen von je 24 | 0/12 und 0/12 |
| Fest ab Start | Keine frühen Treffer | 0/21 und 0/23 | 0/12 und 0/12 |

Im offenen Arm aller 24 Sitzungen ergeben sich zusammen **100 von 101**
erhaltene frühe und **42 von 48** möglichen späten Zuordnungen.
Vier späte Wirkungen wurden selbst nach Öffnung nie ausgelöst. Von den
44 tatsächlich ausgelösten blieben zwei am Ende ohne richtige Antwort.
Jeder als erworben gezählte Treffer hatte bereits beim ersten erfolgreichen
Prüfzeitpunkt eine beobachtete Wirkung. Diese zeitliche Zusatzprüfung
steht in `actions.csv.gz`.

In `replace` hatten je fünf der erhaltenen alten Zuordnungen noch einen
ausstehenden Rücklauf am Übergang. Auch bei Ausschluss dieser Fälle
bleiben 44 bzw. 47 erhaltene Zuordnungen ohne erneute sichtbare Wirkung.
Weitere motorische Versuche, Aktionskopien und wechselseitige
Mitaktivierung blieben möglich. Ein solcher Erhalt über 30 s belegt
keine dauerhafte Konsolidierung.

Die gepaarte Erfolgsdifferenz zu beiden Kontrollen beträgt je Serie
100 Prozentpunkte. Alle 4 × 3 beobachteten Paare sind dabei gleich.
Der gekreuzte Bootstrap liefert daher zwangsläufig [100 bis 100].
Dieser Wert misst keine Unsicherheit über neue Populationen. Die
Aussage bleibt auf die untersuchten Starts und diesen Körper beschränkt.

## Reproduktion

Im Ordner `NERVA_Modell/research` ausführen. Die Quellen verwenden
Python mit NumPy, Rust und die gesperrten Cargo-Abhängigkeiten.

```bash
PYTHON=python3 WORKERS=6 bash ndm_late/verify.sh
```

Ein optionales neues Verzeichnis als Argument behält die Rohverläufe.
Der Prüfer vergleicht auch die Zustandsprüfsummen, Aktivitäts- und
Bildverläufe und alle abgeleiteten Tabellen. Die lokale Wiederholung
verglich zusätzlich die vollständigen JSON-Verläufe. Gemessene Laufzeiten
sind in `resources.csv` je Bündel aller vier Verläufe enthalten. Alle
Modellprozesse arbeiten ohne Netzwerk. Das Python-Programm realisiert
die äußere Umgebung, die Rust-Kopie liefert rohe Antwortmengen und
die nachgelagerte Auswertung berechnet die Kriterien.
