# Die Frage kommt an, die Auswahl schweigt

Bei 600 µs Verspätung zeigt die Vorhersage im Standardnetz noch in
**7.488 von 7.488 Prüfungen** die richtige Seite an. Keine Auswahlzelle
feuert. Wenn Übungen und Laufzeiten zum späteren Eintreffen der Bilder
passen, gelingen mit derselben Zahl von Zellen **432 von 432 Fällen**.
Der Versuch trennt die gelernte Auswahl des Zeitkanals von der zeitlichen
Abstimmung mit dem Bild.

[Vorabplan][plan] · [Versuch](context_test.py) ·
[Rohdaten](results/context-test.jsonl.xz) ·
[Auswertung](results/context-test-estimates.json.gz) ·
[Gegenrechnung](context_test_audit.py)

## Welche Funktionen der Regionen hier geprüft werden

* **Thalamus-Hypothese.** Hilft die selektive Weiterleitung, wenn die
  angefragte Bildposition leer ist? Die gelernte
  [Vorhersage](../examples/sensory_organization/timed_visual/regulator.rs)
  hemmt die konkurrierende Auswahlgruppe mit Gewicht 1,2 oder 0.
  Die gegenseitige Hemmung am Bildrelais bleibt in beiden Fällen aktiv.
* **Präfrontale Hypothese.** Wie lange wirkt die Frage, wenn die Bilder
  später kommen? Wir verändern den Abstand und prüfen, ob passende
  Laufzeiten ausreichen. Das ist eine Funktionsprobe der bestehenden
  Schaltung. Eine zusätzliche Gedächtnisregion und anhaltende
  Aktivität während einer Wartezeit sind damit nicht getestet.

Das reguläre Rust-Beispiel `sensory_organization --timed-visual` erhält
die Elektrodenmuster der ruhenden Bilder direkt. Der Versuch umfasst
24 neue Starts von 32500 bis 32523. Für jede Bedingung üben zwei
getrennte Netze desselben Starts an je 96 Folgen mit einem Zeichen.
Die Fragen w und g haben im zweiten Netz die vertauschte Bedeutung.
Die sichtbaren Reize bleiben gleich. Jedes Netz besitzt 675 Zellen und
20.160 Kontakte. Jede Testfolge läuft auf einer Kopie mit festgehaltenen
Gewichten. Die Ergebnisse beziehen sich auf den Abruf nach dem Lernen.
Diese Messreihe lief lokal im Rust-Beispiel.

## Wann die Hemmung hilft

Im Standardfenster liegen die beiden Zeichen bei 2.400 und 3.600 µs
nach der Frage. Im späten Fenster liegen Übungen und erwartete Zeichen
jeweils 600 µs später. In der Prüfung erhalten beide Schaltungen dieselben
Bilder mit denselben Zeiten. Alle folgenden Abstände sind **zusätzliche**
Verzögerungen gegenüber dem Standard.

Ein Fall umfasst acht Entscheidungen zwischen zwei Zeichen und 16
Antworten auf einzelne Zeichen. Beide Reihenfolgen, Fragen und
Bedeutungen müssen stimmen. Bei leerem Ziel ist jeder Motorimpuls ein
Fehler. Ein Gleichstand zählt ebenfalls als Fehler. Die sechs Paare in
den drei neuen Ansichten `zoom2`, `joint`, `bold` ergeben 18 Fälle je
Start. Die Spalte „Paare“ erfasst die acht Entscheidungen mit zwei
Zeichen. „Intern exakt“ verlangt das richtige Elektrodenmuster oder ein
leeres Ausgabefeld bei allen 24 Entscheidungen eines Falls.
Bei h, r und y ohne geübte Bewegung prüfen wir nur die exakte
innere Weitergabe in allen acht Kombinationen je Paar und Ansicht.

| Fenster | Zusatz µs | Hemmung | Paare /432 | Einzelziel richtig /1.152 | Leeres Ziel still /1.152 | Vollständig /432 | Intern exakt /432 | Transfer /216 |
|---|---:|---|---:|---:|---:|---:|---:|---:|
| Standard | 0 | aus | 423 | 1.152 | 770 | 108 | 49 | 201 |
| Standard | 0 | an | 432 | 1.152 | 1.152 | 432 | 432 | 216 |
| Standard | 150 | aus | 7 | 252 | 1.152 | 1 | 0 | 0 |
| Standard | 150 | an | 7 | 252 | 1.152 | 1 | 0 | 0 |
| Standard | 600 | aus | 0 | 0 | 1.152 | 0 | 0 | 0 |
| Standard | 600 | an | 0 | 0 | 1.152 | 0 | 0 | 0 |
| Standard | 1.200 | aus | 0 | 162 | 576 | 0 | 0 | 0 |
| Standard | 1.200 | an | 0 | 0 | 576 | 0 | 0 | 0 |
| Spät | 0 | aus | 0 | 0 | 1.152 | 0 | 0 | 0 |
| Spät | 0 | an | 0 | 0 | 1.152 | 0 | 0 | 0 |
| Spät | 150 | aus | 0 | 0 | 1.152 | 0 | 0 | 0 |
| Spät | 150 | an | 0 | 0 | 1.152 | 0 | 0 | 0 |
| Spät | 600 | aus | 423 | 1.152 | 785 | 120 | 52 | 201 |
| Spät | 600 | an | 432 | 1.152 | 1.152 | 432 | 432 | 216 |
| Spät | 1.200 | aus | 0 | 0 | 1.152 | 0 | 0 | 0 |
| Spät | 1.200 | an | 0 | 0 | 1.152 | 0 | 0 | 0 |

Bei passendem Standardtakt verhindert die Hemmung alle **382**
beobachteten Fehlreaktionen bei leerem Ziel. Alle besetzten Einzelziele
bleiben richtig. Schon eine Verspätung von 150 µs lässt nur noch einen
vollständigen Fall übrig. Bei 600 µs bleiben zwar alle leeren Ziele
still, aber auch alle 1.152 besetzten Einzelziele. Die Stille allein
würde den Ausfall der Auswahl verdecken.

Die einzelnen Zeichen kommen in mehreren Fällen vor. Die folgenden
Differenzen vergleichen deshalb ganze Starts. Für den zusätzlichen
Gewinn durch die Hemmung ziehen wir vom Gewinn des späten Fensters bei
600 µs mit Hemmung den entsprechenden Gewinn ohne Hemmung ab.

| Vergleich der vollständigen Fälle | Differenz /432 | Positiv | Gleich | Negativ |
|---|---:|---:|---:|---:|
| Hemmung an gegenüber aus, Standard bei 0 µs | +324 | 24 | 0 | 0 |
| Verlust im Standard mit Hemmung, 0 minus 600 µs | +432 | 24 | 0 | 0 |
| Spätes gegenüber Standardfenster mit Hemmung bei 600 µs | +432 | 24 | 0 | 0 |
| Zusätzlicher Gewinn des späten Fensters durch die Hemmung | +312 | 24 | 0 | 0 |
| Beide passend mit Hemmung, spät gegenüber Standard | 0 | 0 | 24 | 0 |

## Warum die Zeitfenster auseinanderlaufen

In der [Verschaltung](../examples/sensory_organization/timed_visual/graph.rs)
sei `i` die tatsächliche Bildposition und `j` der Zeitkanal, jeweils
0 oder 1. Das Bild erreicht die Eingabezellen bei
`1 + 2400 + 1200 i + d` µs. Dabei ist `d` die Zusatzverspätung.
Für ein bei `w = 0` oder `w = 600` geübtes Fenster beträgt die
zugehörige Pfadzeit `pⱼ = 2400 + 1200 j + w`. Das Bildsignal zur
Auswahl benötigt weitere `150 + 7250 − pⱼ` µs. Durch Einsetzen folgt

```text
Ankunft an der Auswahl = 7401 + (d − w) + 1200 (i − j) µs
Ankunft am Bildrelais  = 7701 + (d − w) + 1200 (i − j) µs
```

Die zweite Zeile folgt aus der direkten Bildleitung mit Laufzeit
`7700 − pⱼ`. Der frühe Vergleich bei 7.351 µs kann die konkurrierende
Auswahl nach weiteren 50 µs hemmen. Falls `d = w`, trifft das Bild
im eigenen Kanal genau zu diesem Zeitpunkt ein. Bei `d − w = 600`
trifft kein Kanal genau. Bei `d − w = 1200` erreicht das **erste**
Bild genau den Termin des **zweiten** Kanals. Die Rechnung beweist die
Ankunftszeiten. Ob die Ladung für einen Impuls genügt, hängt zusätzlich
von Schwellen, Integration und Gewichten ab.

Die folgenden zusätzlichen Zählungen zeigen, an welcher Stelle die
Signale ausfallen. Sie umfassen im Standardnetz mit Hemmung jeweils
7.488 nichtleere Folgen, einschließlich der ungeübten Zeichen. Eine
Gruppe zählt als aktiv, sobald eine ihrer Zellen feuert.

| Zusatz µs | Vergleich bei 7.351 µs richtig | Auswahl aktiv | Inneres Bild aktiv | Motor aktiv |
|---:|---:|---:|---:|---:|
| 0 | 7.488 | 6.336 | 6.336 | 6.336 |
| 150 | 7.488 | 4.190 | 2.654 | 2.041 |
| 600 | 7.488 | 0 | 0 | 0 |
| 1.200 | 7.488 | 3.168 | 3.168 | 3.168 |

Bei 1.200 µs und zwei bekannten Zeichen erreicht auf die Frage nach
dem zweiten Bild in **1.728 von 1.728 Folgen** exakt das erste Bild
das innere Ausgabefeld. Bei der Frage nach dem ersten Bild bleibt das
Feld in allen 1.728 Folgen leer. Dieser nachträgliche Vergleich passt
zur berechneten Überlappung der Zeitfenster.

## Was der Vergleich zulässt

Zwischen ein- und ausgeschalteter Hemmung stimmen die Trainingsspuren
und erlernten Gewichte in allen 96 Vergleichen überein. Das stützt die
Zuordnung des Effekts zur Hemmung beim Abruf.

Zwischen den Zeitfenstern ändern sich die Laufzeiten **und** die Zeiten
der geübten Bilder. Von 48 Vergleichen der beiden Lernstände sind 45
in allen 12.288 erlernten Gewichten gleich. Über die übrigen drei
Vergleiche unterscheiden sich 83 Auswahlgewichte und 70 Gewichte der
Vorhersage. Die Motorgewichte bleiben in allen Vergleichen gleich.
Wir zählen jede Bedeutung und jeden Start nur einmal.

Bei jeweils passendem Takt mit Hemmung unterscheiden sich die Impulse
der Auswahl in 22 von 7.488 Folgen. Das innere Ausgabefeld und die
Motorzellen zeigen in allen 7.488 Folgen dieselben Impulse zu denselben
Zeiten. Ohne Hemmung sind es 240 Abweichungen an der Auswahl, 17 im
inneren Ausgabefeld und 15 an den Motorzellen. Diese nachträgliche
Prüfung vergleicht Impulse, auch wenn sie dieselbe Bewegung auslösen.

Die Daten sprechen dafür, die Toleranz der bestehenden Zeitfenster zu
prüfen, bevor wir einen zusätzlichen Kontextspeicher entwerfen. Ein
aufschlussreicher nächster Versuch würde bei unveränderten Lerngewichten
die Laufzeiten nur beim Abruf wechseln und unbekannte Abstände zwischen
den geübten Zeitpunkten testen. Die feste Abstimmung in diesem Versuch
belegt weder eine flexible Anpassung noch eine anatomische Zuordnung.

## Nachrechnung

Die Gegenrechnung bestimmt die erwarteten Antworten aus den ursprünglichen
Bildmustern und den vertauschten Bedeutungen. Sie zählt Motorimpulse
über die gesamte Folge, einschließlich verspäteter Antworten, und
vergleicht alle Häufigkeiten pro Start und Bedingung. Die 192 Netze
lieferten 18.432 Übungen und 120.000 Prüfungen einschließlich 192
Leerproben. Das Archiv enthält 27.473.598 protokollierte Impulse.

```sh
cd research
export OPENBLAS_NUM_THREADS=1
p=sensory_model/results/context-test
python3 -B -m sensory_model.context_test "$p.jsonl.xz" --estimates "$p-estimates.json.gz"
python3 -B -m sensory_model.context_test_audit
python3 -B -m unittest sensory_model.test_context_test
```

Für neue Simulationen zuerst das [native Beispiel bauen](build.py).
Ein leerer Zielordner trennt die neuen Messungen vom Archiv. Die
Laufzeiten und die Kennung einer neu gebauten Binärdatei können abweichen.

```sh
python3 -B -m sensory_model.build --offline
run=$(mktemp -d)
python3 -B -m sensory_model.context_test "$run/data.jsonl.xz" \
  --binary target/release/examples/sensory_organization --jobs 5 \
  --folder "$run/cache" --estimates "$run/estimates.json.gz"
python3 -B -m sensory_model.context_test_audit "$run/data.jsonl.xz" "$run/estimates.json.gz"
```

[plan]: https://github.com/SirGator/NERVA_Modell/blob/8e7d5a1f8de14565062a24a16c7d53c90d61f6ed/research/sensory_model/CONTEXT_TEST_PLAN.md
