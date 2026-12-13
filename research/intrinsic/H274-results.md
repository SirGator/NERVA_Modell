# H274 · Was entscheidet zwischen zwei Motorvorschlägen?

[Plan](H274.md) · [Motormodell](https://github.com/SirGator/NERVA_Modell/blob/4bd558c8d5592465b5be219033fe3adeb26d773a/research/examples/retinal_motor.rs) · [Messung](https://github.com/SirGator/NERVA_Modell/blob/330834e2e21ce1e1f7732c13e2a4966845fbc081/research/intrinsic/regional_choice.py) · [Tests](test_regional_choice.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/b28feeb9aacee8aee37fa14fae0cd3ddce23b4db/research/validation/CheckRegionalChoice.lean)

**Die 256 direkten Sensorwerte mit eigenen erlernten Kontakten
lieferten dieselben Motorimpulse wie das in [H273](H273-results.md)
eingesetzte B-Netz bis zur ersten Antwort.** Das gilt für alle
16 Aufgaben bei fester Vorgeschichte. Die Schaltung mit 1 024
Zellen beeinflusste eine Wahl, doch eine besondere Leistung
durch die Ausbildung der Gruppe ist damit offen.

## Zwei Wirkungen derselben Bahn

Bei den vier „symbol“-Fragen schlug der ergänzte Bildvergleich
jeweils den passenden Buchstaben vor. Die ältere Vorhersagebahn
aktivierte zugleich p. Wir trennten ihre erregenden Ausgänge
zum Relais zu Kontrollzwecken, ohne eine Taste auszuwählen.

* Bei Trennung von Anfang an entstand in allen 16 Versuchen
  als erste gesendete Taste f anstelle von l. Damit endet
  der belastbare Nachlauf.
* Bei Trennung für genau eine Wahl mit unveränderter
  Vorgeschichte änderte sich in jedem Durchgang die erste
  Taste des Listenbefehls von l nach f. Sonst änderten sich
  nur die ersten Antworten in den Versuchen 8, 10 und 11 von
  p nach y, y und x. Die vier Einzelproben bei „symbol“
  ergaben zusammen vier richtige erste Buchstaben.

Die Trennung zu einem bestimmten Zeitpunkt war ein äußerer
Eingriff. Keine Schaltung im Gast hat gelernt, wann die ältere
Vorhersage ausbleiben sollte. Eine günstige Einzelwahl erlaubt
keinen Schluss auf den Rest der Eingabezeile.

## Beitrag der Gruppen

[Die optische Messung EFR3](../regionalization/EFR3-results.md)
lieferte für jedes von 36 Netzen die Eingänge unter sieben
Bedingungen. Wir schalteten die Motoren für jede Bedingung ab
demselben Ausgangszustand hinzu. Die Tabelle zählt richtige erste
Tasten bei „symbol“. Je Arm gibt es drei Größen, drei Startwerte
und vier Fragen. Dieselben vier Bilder gehen mehrfach ein.

| Arm | Intakt | Gruppenausfall | Gleich viele je Rezeptor | Auch gleicher Ausgangsgrad, vier Kontrollen |
|---|---:|---:|---:|---:|
| A | 0/36 | 1/36 | 1/36 | 4/144 |
| B | 7/36 | 6/36 | 7/36 | 28/144 |
| C | 9/36 | 7/36 | 9/36 | 28/144 |
| D | 9/36 | 2/36 | 2/36 | 8/144 |

Beim H273-Netz aus B mit Startwert 71 verhinderte der Ausfall
der Gruppe den Treffer in Versuch 9. Alle vier Kontrollen mit
gleicher Eingangsbelegung und gleichem Ausgangsgrad beließen
diesen Treffer. Bei C und D entsprechen die Trefferraten nach
dem Gruppenausfall denen der Gradkontrollen. Der starke Abfall
in D allein würde den spezifischen Beitrag der Gruppe überschätzen.

| Arm intakt | Give | Show | symbol | Umgestellt | Frühe Abbrüche über alle Fragen |
|---|---:|---:|---:|---:|---:|
| A | 28/36 | 28/36 | 0/36 | 0/36 | 32/144 |
| B | 36/36 | 36/36 | 7/36 | 0/36 | 0/144 |
| C | 36/36 | 36/36 | 9/36 | 0/36 | 0/144 |
| D | 36/36 | 36/36 | 9/36 | 0/36 | 0/144 |
| Rezeptoren direkt | 4/4 | 4/4 | 1/4 | 0/4 | 0/16 |
| Nur exakte Treffer | 4/4 | 4/4 | 0/4 | 0/4 | 0/16 |

Frühe Abbrüche bleiben im Nenner. Für die umgestellten Fragen
gab es nach Eingriffen gelegentlich richtige Tasten. Die intakten
Schaltungen scheiterten durchgehend.

## Welche Gegenrechnungen zulässig sind

Die isolierten Motoren übernahmen den vollständigen Motorzustand
aus H267. Sie erhielten für jeden der 32 Takte die gemessenen
Ankünfte aus dem Kern und die jeweilige Erregung und Hemmung.
Der Vergleich endet bei der ersten abweichenden physischen
Wahl oder Hemmung einschließlich dieses Fensters. Die Hemmung
fließt in eine interne Spur. Solange die Rückmeldung unverändert
bleibt, darf der Motorzustand selbst bereits verschieden sein.

Lean beweist die Übereinstimmung mit einem geschlossenen Lauf
unter deterministischer gemeinsamer Vorgeschichte und ohne
weitere direkte Rückwirkung der Motoren. Gegenbeispiele zeigen
die Grenzen bei geänderter Rückmeldung und beim Zurücksetzen des
Motorzustands. Die Übereinstimmung der konkreten Programme wurde
getrennt geprüft. Alle 272 H271-Fenster und die 261, 268 und
261 vergleichbaren Fenster der drei H273-Gegenrechnungen
stimmten in allen 29 Impulsfolgen und den Ausgaben überein.

Für die 4 064 Paarungen aus 254 Bedingungen und 16 Verläufen
werteten wir bis höchstens Fenster 9 aus. Das lokale Protokoll
enthält auch die Relais, alle Impulszeiten, die Vorschau ohne
Ausgabe und die Einzelunterbrechungen. SHA-256 der Datei
`H274/choices.json` in diesem Lauf
`eeeedd3664924046aece32e48d1807a01a1c703aeabaa2207df7fa6ab95f42c8`.

## Wiederholung

Ab research mit dem Stand der [Bibliothek](https://github.com/SirGator/NERVA/tree/b4f8fff1225ca80003b0cdf8163cae77b7f1d20e)
und den geprüften privaten Archiven H271 bis H273 sowie EFR3.
Für die Messung gilt die 8-GiB-Grenze ohne Swap.

```sh
cargo build --offline --locked --release --example retinal_motor
mkdir "$INTR/H274"
cp "${CARGO_TARGET_DIR:-target}/release/examples/retinal_motor" "$INTR/H274/"
python -B -m unittest intrinsic.test_regional_choice
python -B -m intrinsic.regional_choice "$INTR"
```
