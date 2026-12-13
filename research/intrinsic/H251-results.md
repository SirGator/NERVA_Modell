# H251 · Der Buchstabe bleibt erhalten, die Pause danach nicht immer

[Plan](H251.md) · [Nachlauf](role_retention.py) · [Tests](test_role_retention.py) ·
[Original H242](H242-results.md) · [Zweiter Unterricht H248](H248-results.md)

Die acht älteren Aufgaben beginnen mit derselben Aufforderung zur
Anzeige des Ordnerinhalts. Nach dem Wechsel in Aufgabe.txt soll
der Anfangsbuchstabe des ersten Ordners **ungesendet** stehen bleiben.
Nach dem zweiten Unterricht blieben die eigenständige Eingabe von
`ls` mit Enter und die erste Buchstabenwahl in allen acht Fällen
erhalten. Bei beiden Namen mit D folgte unerwartet ein weiteres Enter.

| Netzstand und aktivierte Wege | Verglichene Fenster | Folge zur Anzeige identisch | Erste Antwort richtig | Alle 16 Wahlen erhalten |
|---|---:|---:|---:|---:|
| Original H242 | 136 | 8/8 | 8/8 | 8/8 |
| H248 mit abgetrenntem Zusatzweg | 124 | 8/8 | 8/8 | 6/8 |
| H248 mit verbundenem Zusatzweg | 124 | 8/8 | 8/8 | 6/8 |

Die Fensterzahl schließt je eine gesperrte Vorschau ein. In beiden
Nachläufen bleiben je drei der vier früher unterrichteten Namen und
drei der vier damals neuen Namen vollständig erhalten. Die acht
Beispiele sind feste Verläufe aus einer Aufnahme. Sie liefern keine
unabhängigen Wiederholungen einer Zufallsstichprobe.

## Wo das Verhalten abweicht

* Carch, Ablue, Bbell, Aarch, Cblue und Bblue behalten in beiden
  Varianten sämtliche Entscheidungen einschließlich der Pausen.
* Bei Dblue und Dbell wählen beide Varianten im Fenster 9 wie zuvor
  `d`. In Fenster 10 folgt Enter statt Pause. Die Zählung beginnt
  bei 0. Die neue Handlung beendet den Vergleich. Sechs weitere
  Bilder der Aufzeichnung werden dem jeweiligen Netz nicht mehr gezeigt.
  Ob und wie ein Gast auf Enter reagiert hätte, wurde nicht gemessen.

In beiden Fällen meldet bereits der frühere zeitliche Nachfolger
den Enter-Kanal 28. Auch im Original wird dieses Relais aktiviert.
Die Hemmung ist in allen 32 Takten des Fensters wirksam. Im
Original bleibt die Motorzelle still. Nach dem weiteren Unterricht
erzeugt sie einen einzelnen Impuls in Takt 7, ab null gezählt.
Die Zahl der ankommenden Impulse unterscheidet sich bereits vor
diesem Impuls. Am Enter-Kanal wurden im ersten Takt zunächst 14,
nach dem Unterricht 18 Ankünfte gezählt. Ein isolierter ursächlicher Nachweis für eine
bestimmte Verbindung steht aus.

Die in H248 hinzugekommenen Einheiten erkennen bei keiner der 124
geprüften Ansichten pro Variante eine Übereinstimmung. Sie liefern
weder einen Tastenvorschlag noch ein Ruhesignal. Abgesehen vom
Verbindungsmerkmal und Laufzeitmessungen stimmen die beiden
Nachläufe in allen gemeinsamen Fenstern exakt überein. Das spricht
gegen einen unmittelbaren Effekt des Zuschaltens auf diese Fehler.
Der frühere und der spätere Netzstand unterscheiden sich auch durch
die 48 zusätzlichen Beobachtungen und die verstrichene Modellzeit.
Die Daten trennen diese Einflüsse nicht.

## Nachvollziehbarkeit

Der Nachlauf prüft die archivierten Fingerabdrücke, die acht
ursprünglichen Bildfolgen und die sichtbaren Antworten erneut.
Alle 136 ursprünglichen neuronalen Antworten und acht Endzustände
wurden exakt reproduziert. Der H248-Unterricht ergab aus dem
alten Stand dieselben 48 Antworten und dasselbe Abschlussabbild.
Eine getrennte Rechnung aus den Bildern prüft die neuen Erkennungen.
Ein erster Prüflauf scheiterte beim nachträglichen Bildabgleich,
weil die Kennung des ungedämpften Bildes dort fehlte. Die Prüfung
verwendet jetzt den zugehörigen Originaleintrag. Die vollständige
Rechnung wurde danach neu gestartet. Alle 24 Endzustände und
alle zurückgegebenen Netzmessungen des ersten Laufs stimmten
mit dem zweiten überein, abgesehen von Rechenzeiten.

Aus `NERVA_Modell/research` mit einem privaten Archiv unter `$INTR`
und einem freien Zielordner `H251` ausführbar.

```sh
OPENBLAS_NUM_THREADS=1 python -B -m unittest intrinsic.test_role_retention
systemd-run --user --pipe --wait --collect --working-directory="$PWD" \
  -p MemoryMax=8G -p MemorySwapMax=0 -p CPUQuota=600% -p Nice=15 \
  --setenv=OPENBLAS_NUM_THREADS=1 --setenv=OMP_NUM_THREADS=1 \
  /usr/bin/python -B -m intrinsic.role_retention "$INTR/H251"
```

Der Speicherbedarf der gepackten Zellen und ausstehenden Ereignisse
betrug 46 000 000 Byte je Prozess. Vor jedem Start wurden die
Größen und die verfügbare Reserve geprüft. Fünf Prozesse konnten
gleichzeitig laufen. Pro Prozess waren 1 119 741 824 Byte
eingeplant. Die isolierte Gruppe erreichte etwa 1,4 GiB, ohne Swap.
Die privaten Dateien `results.json` und die 24 komprimierten
Einzelprotokolle verbleiben beim Archiv. Der Versuch erzeugt
keine neuen Gastaufnahmen.
