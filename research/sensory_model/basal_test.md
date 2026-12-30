# Hilft die Hemmung des konkurrierenden Wegs bei unvollständiger Sicht?

**Mit gegenseitiger Hemmung wählte NERVA in 84,81 % der Fälle die
richtige Bewegung, bei Ausgangsstärke null in 59,64 %.** Dem
gefragten Zeichen fehlte ein Viertel seiner aktiven Elektroden.
Das andere Zeichen war vollständig. Alle 24 neuen Netzstarts
gewannen in diesem Vergleich. Bei einem leeren Ziel half die
Hemmung dagegen keinem der 24 Starts.

[Vorabplan](BASAL_TEST_PLAN.md) · [Versuch](basal_test.py) ·
[Messungen](results/basal-test.jsonl.xz) · [Je Start](results/basal-test-estimates.json.gz) ·
[Nachrechnung](basal_test_audit.py) · [Tests](test_basal_test.py)

## Wie die Schaltungen abschnitten

| Schaltung | Nur Ziel / 1.152 | Ziel leer, korrekt still / 1.152 | Beide vollständig / 3.456 | Ziel geschwächt / 3.456 | Konkurrent geschwächt / 3.456 |
|---|---:|---:|---:|---:|---:|
| Gegenseitige Hemmung | 1.147 | 814 | 3.444 | **2.931** | 3.444 |
| Hemmstärke null | 1.147 | 814 | 2.597 | **2.061** | 2.960 |
| Hemmstärke null, mittlere Schwelle 1,12 | 1.092 | 1.152 | 3.327 | 2.760 | 3.364 |
| Hemmung des eigenen Wegs | 0 | 1.152 | 0 | 0 | 0 |
| Ohne Fragelernen | 0 | 1.152 | 0 | 0 | 0 |
| Ohne Motorlernen | 0 | 1.152 | 0 | 0 | 0 |

Die letzten drei Varianten blieben bei jeder Prüfung motorisch
stumm. Ihr hoher Wert beim leeren Ziel zeigt, warum wir die
Fälle mit und ohne Handlungsbedarf getrennt zählen.

**Vorab bestimmter Vergleich.** Jeder Start trug 144 Entscheidungen
bei geschwächtem Ziel und vollständigem Konkurrenten bei. Die
gegenseitige Hemmung brachte 11 bis 65 zusätzliche Treffer je Start,
im Mittel **+25,17 Prozentpunkte**. Das 95-%-Perzentilintervall
von +20,78 bis +29,60 Punkten beruht auf 20.000 Ziehungen ganzer
Starts mit Zurücklegen. Es liegt oberhalb von null und erfüllt das
[vorab gesetzte Kriterium](https://github.com/SirGator/NERVA_Modell/blob/a410e7c6782e862c8a86d72a633a25b7e4793749/research/sensory_model/BASAL_TEST_PLAN.md).
Die mehrfach verwendeten Bilder und beide Bedeutungen bilden je
Start eine gemeinsame Beobachtung. Das Intervall erfasst die
Streuung dieser Starts samt Masken bei festem Bildmaterial.

**Eine einfachere Alternative bleibt konkurrenzfähig.** Wenn wir
die mittlere Schwelle ohne Hemmwirkung wie vorher festgelegt von
1,08 auf 1,12 erhöhen, bleiben im Vergleich zur gegenseitigen Hemmung
nur 4,95 Prozentpunkte Abstand bei geschwächtem Ziel. Mit Hemmung
gewinnen hier 17 Starts, sechs bleiben gleich und einer verliert.
Die höhere Schwelle löst alle leeren Ziele. Dafür verliert sie
gegenüber der gegenseitigen Hemmung 55 Treffer, wenn nur das
angefragte Zeichen zu sehen ist. Dieser Vergleich ist beschreibend.

## Welche Fehler die Hemmung verhindert

| Geschwächtes Ziel | Richtig | Eindeutig falsch | Davon Konkurrent | Konflikt | Still | Exakte Weitergabe |
|---|---:|---:|---:|---:|---:|---:|
| Gegenseitige Hemmung | 2.931 | 0 | 0 | 489 | 36 | 3.423 |
| Hemmstärke null | 2.061 | 656 | 640 | 713 | 26 | 1.877 |
| Hemmstärke null, Schwelle 1,12 | 2.760 | 51 | 50 | 502 | 143 | 3.019 |
| Hemmung des eigenen Wegs | 0 | 0 | 0 | 0 | 3.456 | 33 |
| Ohne Fragelernen | 0 | 0 | 0 | 0 | 3.456 | 0 |
| Ohne Motorlernen | 0 | 0 | 0 | 0 | 3.456 | 3.423 |

Ohne Hemmwirkung entfielen 640 der 656 eindeutigen Fehlentscheidungen
auf die Bewegung des sichtbaren Konkurrenten. Die Hemmung verhinderte
in dieser Prüfung sämtliche eindeutigen Fehlentscheidungen. Die
nachträgliche Auswertung derselben Bildpaare zeigt aber auch Kosten.
899 vorher falsche, unentschiedene oder stille Fälle wurden richtig,
29 vorher richtige Fälle scheiterten.

**Der nächste Engpass liegt bei der Motorentscheidung.** Von 525
verbleibenden Fehlern mit Hemmung traten 519 trotz exakter Weitergabe
der 18 sichtbaren Zielelektroden auf. In 486 dieser 519 Fälle lagen
mehrere Bewegungen gleichauf. Über alle 489 Konflikte mit Hemmung
betrug der höchste Wert 99-mal eine, 330-mal zwei und 60-mal drei
aktive Zellen von acht. Keine Gruppe erreichte dabei ihre Kapazität.
Ungeklärt bleibt, ob die fehlenden sechs Elektroden für die gelernte
Unterscheidung entscheidend waren.

Wenn die angefragte Stelle leer war, erzeugten beide Hauptarme
je 321 falsche Bewegungen und 17 Konflikte. Unter den falschen
Bewegungen entsprachen 320 dem einzigen sichtbaren Zeichen. Die
Unterdrückung eines Konkurrenten bei vorhandenem Ziel und die
Entscheidung, bei fehlendem Ziel ganz still zu bleiben, erfordern
hier verschiedene Nachweise.

## Was hier an einer Basalganglien-Hypothese prüfbar ist

Eine mögliche Funktion einer Auswahlregion ist es, zugunsten einer
angeforderten Handlung einen konkurrierenden Weg zu hemmen. In diesem
Versuch greift die Hemmung **vor** der gemeinsamen Auslese ein.
Wir variierten nur vorhandene Verbindungen und Lernregeln im
[Auswahlkreis von NERVA Sensory](../examples/sensory_organization/timed_visual/graph.rs#L124-L187).
Der Versuch enthält weder eine anatomische Schleife durch die
Basalganglien noch eine Bewertung der Folgen eigener Handlungen.

Eine Frage, w oder g, erscheint vor den Positionen 1 und 2. Die
[Unterrichtsfolge](../sensory_organization/selection.py#L41-L81)
enthält nur einzeln besetzte Positionen. Ein Lehrerimpuls demonstriert
die passende von vier Bewegungen für i, m, c oder x, wenn das Zeichen
an der gefragten Position steht. Im anderen Fall bleibt er aus.
Für jeden Start von 32400 bis 32423 lernen zwei getrennte Netze die
entgegengesetzten Bedeutungen derselben Fragen an identischen Bildern.
Die Zuordnung der Zeichen zu Bewegungen variiert zwischen Starts.

Pro Netz gibt es 96 Übungen in drei Darstellungen und 265 Prüfungen
einschließlich einer Schwarzprobe. Beim Test bekommt jede
[eingefrorene Kopie](../examples/sensory_organization/timed_visual.rs#L420-L441)
nur die Elektroden und Zeitpunkte der Bilder. Die drei Ansichten
`zoom2`, `joint` und `bold` sowie alle gemeinsam besetzten Folgen waren
in dieser Übung ausgespart. Die [Aufnahmen](../sensory_field/results/still.json.gz)
waren in früheren Studien schon im Einsatz.

### Der neue Reizkonflikt

In einem Teil der Prüfungen fehlen einem der beiden Zeichen sechs
seiner 24 aktiven Elektroden. Die Maske wird pro Start, Ansicht und
Zeichen einmal gezogen und über alle Positionen, Fragen, Bedeutungen
und Schaltungen hinweg wiederverwendet. Derselbe Reiz mit geschwächtem
ersten Zeichen verlangt in einem Netz die Bewegung für dieses Zeichen
und im anderen die für das vollständige zweite Zeichen. Auf diese Weise
liefert die Reizstärke keinen verlässlichen Hinweis auf die Lösung.

Alle sechs Schaltungen enthalten 640 Zellen und 15.904 Kontakte.
Jede der beiden Gruppen für die Positionswahl hat acht erregende
und acht hemmende Zellen. Die erregenden Zellen unterstützen die
eigene Position. Die hemmenden Zellen dämpfen in der untersuchten
Variante die Weitergabe der anderen Position. Bei der Nullkontrolle
bleiben die Kontakte vorhanden, ihre hemmende Ausgangsstärke ist null.
Die Zahl der **wirksamen** Kontakte ist damit geringer. Die Kontrolle
mit umgeleiteter Hemmung erhält auch die hemmenden Stärken.

Wir zählen eine Bewegung als richtig, wenn die zugehörige Achtergruppe
die meisten aktiven Motorzellen hat und der Höchstwert eindeutig und
positiv ist. Geteilte positive Höchstwerte zählen als Konflikte, keine
Motoraktivität als Stille. Nur beim leeren Ziel ist Stille erwünscht.
Alle Prüfungen bleiben im Nenner. Die exakte Weitergabe verlangt im
gemeinsamen Feld die tatsächlich gezeigten 18 oder 24 Elektroden des
Ziels ohne weitere Impulse, beim leeren Ziel ein leeres Feld.


## Warum weniger Impulse eine bessere Wahl ergeben können

In allen 48 paarweisen Unterrichtsverläufen der Hauptarme stimmten
sämtliche protokollierten Impulsfolgen, Änderungszahlen und
Endgewichte beider lernender Projektionen überein. Das grenzt die
Wirkung auf den Abruf ein. Bei der höheren Schwelle veränderten sich
in 43 der 48 Verläufe bereits die Gewichte zur Positionswahl. Bei
Hemmung des eigenen Wegs änderten sich in allen 48 Verläufen die
Endgewichte der Motorprojektion.

Eine nachträgliche Prüfung vergleicht Impulse nach Zellkennung
und Zeitpunkt in allen 3.456 Paaren des Hauptvergleichs.

| Abschnitt | Paare mit verschiedenen Impulsen | Paare mit mindestens einem zusätzlichen Impuls durch Hemmung |
|---|---:|---:|
| Eingang bis einschließlich Positionswahl | 0 | 0 |
| Beide Weiterleitungswege | 1.650 | 0 |
| Gemeinsames Feld | 1.573 | 0 |
| Motorik | 1.464 | 0 |

Für die letzte Stufe lässt sich der Befund unter den hier geprüften
Bedingungen direkt herleiten. In der Testkopie kommt aus dem
gemeinsamen Feld nur eine gleichzeitige Welle bei 7.901 µs. Die
erregenden Kontakte zum Motor verzögern sie um 200 µs. Der Test
enthält keinen Lehrerimpuls. Es bezeichnen `A` und `B` die aktiven
Feldzellen mit bzw. ohne Hemmung. In allen Paaren war `A ⊆ B`.

Für jede Motorzelle `j` haben die beiden Kopien gleiche Schwellen,
gleiche Vorbedingungen der Motorentscheidung und dieselben
nichtnegativen effektiven Gewichte `wᵢⱼ`. Wegen
`Σᵢ∈A wᵢⱼ ≤ Σᵢ∈B wᵢⱼ` kann die kleinere Menge bei dieser einzelnen
Welle keine zusätzliche Motorzelle über die Schwelle heben. Die
Wahl hängt aber vom **Abstand** der Gruppenwerte ab. Fallen etwa
beim Konkurrenten zwei von drei Impulsen weg, während beide
Zielimpulse bleiben, wechselt die Entscheidung von 2 gegen 3 auf
2 gegen 1. Diese Beispielrechnung erklärt die Möglichkeit einer
Verbesserung. Die Mengenbeziehung im vorgeschalteten Feld wurde
gemessen. Für beliebige rekurrente Netze, andere Impulszeiten oder
unterschiedliche Lernverläufe folgt sie aus der Rechnung nicht.

## Grenzen und Wiederholung

Die Bildzeitpunkte sind der Verschaltung vorgegeben. Geprüft wurde
ein bestehender neuronaler Teilkreis mit erlernten Gewichten und
kontrollierter Demonstration. Es gab weder einen laufenden Gast noch
eine Variation der Hemisphärenzahl. Die Ergebnisse begründen einen
weiteren Vergleich der Auswahlmechanismen im regulären Desktopmodell.
Die Notwendigkeit einer eigenständigen zusätzlichen Region bleibt offen.

Die 288 Simulationen liefen mit vier parallelen Aufträgen in rund
213 Sekunden bis zum letzten Cache-Eintrag. Der ausführbare Messstand
hatte SHA-256
`37d7df96e20c0e3eb44a062175faeea1f551c93f49b9524d17403cef6ddd0d6f`.
Die [separate Rechnung](../sensory_organization/temporal_replay.py#L370)
rekonstruiert aus den Eingangsereignissen, Lehrerimpulsen und
protokollierten Lernaktivitäten die Impulse und Gewichtsänderungen.
Sie prüft die für das Lernen benutzten Impulse ihrerseits gegen ihre
Zuflüsse. Die Verifikation umfasste 103.968 Übungs- und Prüffolgen,
19.482.187 Impulse, 6.288.896 Gewichtsänderungen und 2.359.296
Endgewichte mit absoluter Gewichtstoleranz 10⁻⁷. Der zweite
Auswerter erkennt jede Prüfaufgabe an den Eingangsmustern ohne
Verwendung ihrer Reihenfolge.

Aus `NERVA_Modell/research` mit Python und NumPy nachrechnen.

```bash
export OPENBLAS_NUM_THREADS=1
p=sensory_model/results/basal-test
python3 -B -m sensory_model.basal_test "$p.jsonl.xz" --estimates "$p-estimates.json.gz"
python3 -B -m sensory_model.basal_test_audit "$p.jsonl.xz" "$p-estimates.json.gz"
python3 -B -m unittest sensory_model.test_basal_test
```

Eine neue Messung mit [festgelegter Framework-Revision](build.py)
schreibt in ein eigenes Verzeichnis. Der Offline-Bau benötigt den
lokalen NERVA-Quellstand und vorhandene Cargo-Abhängigkeiten.

```bash
export OPENBLAS_NUM_THREADS=1
export CARGO_TARGET_DIR="$PWD/target/region-bg"
python3 -B -S -m sensory_model.build --offline
out=$(mktemp -d "$PWD/target/basal-run.XXXXXXXX")
python3 -B -m sensory_model.basal_test "$out/result.jsonl.xz" \
  --binary "$CARGO_TARGET_DIR/release/examples/sensory_organization" \
  --folder "$out/cache" --jobs 4 --estimates "$out/estimates.json.gz"
python3 -B -m sensory_model.basal_test_audit "$out/result.jsonl.xz" "$out/estimates.json.gz"
python3 -B -S -c 'from sensory_organization.trials import read
import sys
assert read(sys.argv[1]) == read(sys.argv[2])' \
  "$out/estimates.json.gz" sensory_model/results/basal-test-estimates.json.gz
```
