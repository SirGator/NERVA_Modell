# Die direkte Zeichenverbindung hilft besonders während der ersten Paarungen

Ohne Übertragung vom Zeicheneingang zu seinem Ausgang ab der
ersten Aufnahme löst die lokale Partnerwahl **keine von 7.680
Positionen**. Bei gleicher Unterbrechung und vorgegebenem
Vergleichspartner löst das Netz 6.198. Damit lässt sich der
Ausfall auf die frühe Zuordnung eingrenzen. Der Versuch liefert
noch keine eigenständige Lösung für diese Zuordnung.

## Eingriffe auf 40 neuen Graphen

Im [vorab festgelegten Vergleich](refinement-bridge-protocol.md)
22581 bis 22620 gibt es anfangs 160 direkte Kontakte für 160
Zeichenpaare. Jede der vier geänderten Zuordnungen je Graph läuft
getrennt. Eine vollständige Position verlangt vier richtige,
spikende und eindeutig führende Ausgänge am gleichen Bild.
Die Prüfung umfasst vier Helligkeiten zu je 48 Bildern je Graph.

| Übertragung und Lernregel | Vollständig / 7.680 | Einzeln / 30.720 |
|---|---:|---:|
| Intakt, lokale Kovarianz | 6.114 | 28.676 |
| Unterbrochen ab Prüfung | 3.939 | 24.102 |
| Unterbrochen ab Übung | 5.577 | 27.708 |
| Stumm ab Anfang, lokale Kovarianz | 0 | 584 |
| Stumm ab Anfang, nur eigene Aktivität | 0 | 67 |
| Stumm ab Anfang, Partner vorgegeben | 6.198 | 28.176 |
| Wie vorgegeben, neue Quellen zufällig | 0 | 813 |
| Wie vorgegeben, neue Erregung gesperrt | 0 | 0 |
| Wie vorgegeben, neue Hemmung gesperrt | 6.072 | 27.916 |

Die intakte Variante verfehlt die Grenze von 6.144 um 30.
Die Eingriffe ab Prüfung, Übung und Anfang kosten 2.175, 537 und
6.114 Lösungen mit Verlusten auf 39, 33 und 39 Graphen. Alle drei
erreichen die vorab gesetzte Schwelle von 384 und 26 Graphen.
Wird schon bei der Übung unterbrochen, gelingen 1.638 Lösungen
mehr als bei später Sperre. Das ist mit Anpassung während der
Übung vereinbar. Der Eingriff verändert auch den weiteren
Zustandsverlauf.

Mit intakter Übertragung findet die Kovarianz **630 von 640**
vorgesehenen Nachbarn. Sind die Kontakte ab Anfang stumm, trifft
sie 13. In 583 Fällen fehlt positive Evidenz und die Regel fällt
auf die eigene Aktivität zurück. 545 von 640 Empfängern erhalten
keine einzige neue visuelle Verbindung. Die Auswertung erfasst
solche Empfänger bei früher Unterbrechung mit freier Wahl oder
eigener Aktivität ausdrücklich. Alle Zeicheninputs müssen
weiterhin Kontakte bilden. Die Obergrenzen für Einzelgewichte
und Gesamtgewicht gelten unverändert.

Der vorgegebene Partner ersetzt die fehlende Vergleichsinformation
bei der Ausbildung. Er schlägt die freie Wahl, die zufälligen
Quellen und die Sperre der neuen Erregung auf allen 40 Graphen.
Bei Sperre der Hemmung gehen nur 126 vollständige Positionen auf
20 Graphen verloren. Der Unterschied liegt im vorab definierten
kleinen Bereich. Der gemeinsame Wirksamkeitsnachweis für beide
Polaritäten scheitert damit in dieser Kontrolle.

## Reproduktion

Der [Eingriff](../../Modell/examples/token_binding/bridge.rs)
belässt bei früher Unterbrechung das Gewicht auf null und den
Kontakt als möglichen Vergleichskandidaten im Graphen. Die
späteren Sperren deaktivieren die Übertragung einschließlich
ausstehender Ereignisse. An diesen Grenzen war kein Ereignis
zu stornieren. Nach der Ausbildung erhält das Netz nur Bilder.

~~~sh
python3 -B research/token_ports/refinement_bridge.py
python3 -B research/token_ports/refinement_bridge.py --run /tmp/new-bridge --jobs 6
~~~

Die [Prüfung](refinement_bridge.py) berechnet die Partnerwahl aus
den archivierten Aktivitätsfolgen neu. Sie prüft Kontaktzustände,
Portidentitäten, Gewichtsgrenzen, Reizabfolge und Prüfantworten
in den [Messdateien](refinement_bridge). Die Prozesse benötigten
summiert 1.731,797 s bei maximal 22.312 KiB RSS je Prozess.
