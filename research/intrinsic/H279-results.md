# H279 · Zwei passende l bleiben hinter der neuen Grenze

[Plan](H279.md) · [Nachlauf](tolerance_retention.py) · [Tests](test_tolerance_retention.py) · [Beobachter H275](https://github.com/SirGator/NERVA_Modell/blob/991253d585fab1bc401b8cca7d1c3f854ee4484f/research/intrinsic/tolerance_build.py)

**Beim Auftrag „Report the contents here.“ wählten die Motorzellen
in beiden Fällen a statt l.** Mit der eingefrorenen Grenze für alle
aktiven Eingänge hätte NERVA daher die zwei ursprünglichen Wirkungen
des l aus [H278](H278-results.md) auf diesem Weg nicht selbst
erzeugt. Beide Kontrollen behielten die vollständigen Folgen mit
`ls`, Enter und anschließend fünf Pausen bei.

## Was am Relais verloren ging

Wir spielten die Sensorbilder von [H234](H234-results.md)
vom späteren Zustand aus H275 ab Takt 33 840 ein. Die
16 Durchgänge begannen unabhängig mit einer gesperrten
Vorschau. Es folgten acht freie Fenster für den ersten Befehl
sowie bis zu acht weitere für den Folgeauftrag. Jeder Beobachter
erhielt seine eigene tatsächlich gewählte Taste im nächsten
Schritt als Kopie. Sobald eine Taste oder Pause von der jeweils
aufgezeichneten Handlung abwich, endete diese Rechnung.

Im Durchgang 4 war die ursprüngliche Verzeichnisliste zu sehen,
im Durchgang 12 die Pfadausgabe. Bis einschließlich Fenster 8
waren innerhalb jedes Durchgangs alle drei H275-Beobachter
deckungsgleich. In Fenster 9 erhielt die l-Vorhersage jeweils
16 556 erregende Eingänge bei 17 339 aktiven und 16 560 vertrauten
Mustern.

* Bei allen aktiven Mustern lag die Abweichung 783 über der
  Grenze 761. Das l wurde zurückgehalten.
* Unter den vertrauten Mustern lag die Abweichung 4 genau auf
  der Grenze 4. Das l erreichte das Relais.
* Ohne Filter erreichte derselbe Rohimpuls ebenfalls das Relais.

Es gab in diesem Fenster keine weitere Relaisquelle und keine
motorische Hemmung. Bis zur ersten unterschiedlichen Weiterleitung
stimmten die übrigen Berechnungen einschließlich der Ankünfte aus
dem Kern überein. In beiden Durchgängen fiel der erste veränderte
Motorimpuls in Takt 1 bei Zählung ab null. Mit dem l-Vorschlag
erhielt die zugehörige Motorzelle in Takt 1 bis 8 je einen
zusätzlichen Eingang.

| Durchgang | Kernankünfte l / a | Impulse l mit Relais | Impulse l ohne Relais | Impulse a unverändert | Rang l ohne Relais |
|---|---:|---:|---:|---:|---:|
| 4 | 940 / 938 | 16 | 11 | 13 | 13 |
| 12 | 934 / 963 | 17 | 12 | 14 | 3 |

Die l-Zelle feuerte mit Relais zuerst in Takt 1 und ohne
Relais in Takt 3. Die a-Zelle feuerte zuerst in Takt 2.
In beiden Kontrollen erschien der erwartete optische l-Impuls
im folgenden Bild. Nach der Wahl a ist dieses Bild unbekannt.
Eine spätere Berichtigung bleibt möglich.

## Wie viel der früheren Ausführung erhalten blieb

Alle 16 ersten Aufträge ergaben in jeder Variante dieselben
Tasten wie in der Aufnahme. Das schließt die Pausen nach der
ersten Einsendung ein. Die Tabelle zählt für den Folgeauftrag
nur vollständig erhaltene Verläufe aus den zwölf früheren
Erfolgen. Für jeden davon wurden alle acht Entscheidungen
nach dem Textwechsel und die vorherige Vorgeschichte geprüft.

| H275-Verbindung | Erreichte Fenster | Erstaufträge erhalten | pwd danach | ls danach | Frühere Doppelerfolge erhalten |
|---|---:|---:|---:|---:|---:|
| Alle aktiven Muster | 235 | 16/16 | 6/6 | 4/6 | 10/12 |
| Nur vertraute Muster | 249 | 16/16 | 6/6 | 6/6 | 12/12 |
| Ohne Sperre | 249 | 16/16 | 6/6 | 6/6 | 12/12 |

Die beiden Kontrollen stimmten in sämtlichen erreichbaren
Motorimpulsen und in den 16 paarweise verglichenen Endständen
bytegenau überein. Im Vergleich zur ersten Variante änderte
sich allein in den Durchgängen 4 und 12 die Weiterleitung.
In beiden Fällen änderten sich ausschließlich die Impulszeiten
der l-Zelle einschließlich der Anzahl ihrer Impulse.

Schon H234 hatte bei den Aufgaben 28 und 31 die falsche Eingabe
begonnen. Alle drei Varianten aus H275 wichen auch von diesen
Fehlerfolgen ab. Für diese vier Verläufe gibt es keinen
vollständigen Vergleich.

| Durchgang | Fenster | H234 | Alle drei Nachläufe |
|---|---:|---|---|
| 2 | 9 | e | c |
| 5 | 11 | g | e |
| 10 | 10 | j | a |
| 13 | 11 | g | e |

Die vier Änderungen lassen sich nicht der Sperre zuschreiben.
H234 und H275 unterscheiden sich unter anderem im Ausgangszustand
und den hinzugekommenen visuellen Bahnen. Auch bei gleicher
Taste war die Motoraktivität häufig verschieden. Über alle
733 nachgerechneten Fenster stimmten die rohen Impulse der
älteren Vorhersage mit den gespeicherten Impulsen aus H234
überein. Die vollständigen motorischen Impulsfolgen stimmten
in 368 Fenstern mit H234 überein, durchweg bei stiller Motorik.

## Bedeutung für die Selbstbestätigung

Die zwei in H278 nachträglich genutzten l-Wirkungen stehen
auf der Aufzeichnung zur Verfügung. Beim Einsatz der festen
Grenze wird die Handlung, die dieses Lehrbeispiel erzeugte,
in beiden Fällen verdrängt. Ein anderer Weg zur gleichen
sichtbaren Wirkung wäre denkbar. Der Nachlauf endet jeweils
vor dieser Möglichkeit. Aus den unveränderten Folgen übernehmen
wir die geprüfte Ausgabe von H234. Keine der hier berechneten
Tasten wurde an den Gast gesendet.

## Prüfung und Wiederholung

Vier Tests bestanden. Aus dem Verzeichnis `research` benötigen
die folgenden Aufrufe die privaten H234-Aufnahmen, die
unveränderten H275-Programme mit ihren Herkunftsnachweisen
und ein freies Zielverzeichnis.

```sh
python -B -m unittest intrinsic.test_tolerance_retention
python -B -m intrinsic.tolerance_retention "$INTR" "$INTR/H279"
```

Der Dienst lief mit niedriger Priorität, einer Obergrenze von
sechs CPU-Kernen und 8 GiB ohne Swap. Er benötigte 186 Sekunden
bei 1,2 GiB Spitzennutzung. Die lokalen Einzeldateien enthalten
die erreichten Fenster einschließlich aller 32 Motortakte, die
Tastenkopien, die Ränge der 29 Zellen, die Unterbrechungsstelle
und die Prüfsummen der erreichten Endstände. Laufzeiten und
Speicherhöchstwerte können bei Wiederholung abweichen.

SHA-256 der lokalen Ergebnisübersicht
`0859e4339b7d16a11c8f38f9168defae97dc636edc035bf1012d684376fea72f`.
