# H206 · Was längere Übung mit denselben Bildern erreichen kann

[Fragestellung](H206.md) · [Berechnung und Zertifikate](outcome_history.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/50c36939bdfa34689912ab741e5d2ba45949846e/research/validation/CheckOutcomeHistory.lean)

**In jedem der vier Lernverläufe bleiben die beiden vorgeführten
Enter-Wirkungen für die einzelne lokale Zelle außer Reichweite.
Das gilt selbst dann, wenn wir die bisherigen eigenen Enter-Bilder
beliebig oft und in beliebiger Reihenfolge wiederholen und für
jede der beiden Wirkungen einen eigenen Lernverlauf erlauben.**

Anders als [H205](H205-results.md) verlangt diese Prüfung keine
gemeinsame Leitung für beide Antworten. Wir fragen einzeln nach
dem Bildwechsel X nach dem vorgeführten `ls` und Y nach `pwd`.
Die Zelle hat 1 024 Kontakte. Nur bei eigener Enter-Kopie mit
freigegebenem Lernen ändert sich deren Zustand. In H131 begann
sie mit leeren Kontakten. Jedes Bild im jeweiligen Vorrat ist die
Änderung, die bei einer solchen Kopie tatsächlich im Netz ankam.
Ein neuer Bildwechsel verändert die Voraussetzungen der Aussage.

## Weshalb auch unbegrenzt viele Wiederholungen eine Grenze haben

Zwei Merkmale, die in sämtlichen verfügbaren Bildern zusammen
auftreten oder zusammen fehlen, bleiben bei gleichem Anfangszustand
unterscheidungslos. Für eine solche Gruppe müssen alle Kontakte
leiten oder alle stumm bleiben. Enthält das Ziel beispielsweise
drei von fünf Merkmalen, entstehen mindestens zwei Fehler.
Das Aufsummieren des kleineren Teils jeder Gruppe ergibt die
erste Schranke. Sie gilt auch für weitere deterministische Regeln
mit demselben lokalen Übergang und einem gemeinsamen Zellkontext.

Bei der Grundregel und der vorläufigen Leitung gilt außerdem eine
Ordnung. Tritt i nur dann auf, wenn auch j auftritt, kann i vom
leeren Zustand aus nie allein leiten. Gehört nur i zum Ziel, muss
mindestens ein Kontakt dieses Paars falsch stehen. Wir zählen
disjunkte Paare und prüfen zu jeder Zahl eine ordnungstreue Leitung
mit genau so vielen Fehlern. Damit ist die Grenze für die
Ordnungsbedingung scharf. Das tatsächliche Lernen kann stärker
eingeschränkt sein.

Lean beweist die Invarianten und die Folgerung für beliebig lange
endliche Folgen einschließlich Pausen. Die Zuordnung zu den
Messbildern, die disjunkten Paare und die passenden Leitungen
prüft das Auswertungsprogramm. Bei n aktiven Zielmerkmalen und
mindestens f Abweichungen beträgt der Antrieb höchstens
`n − 16 · f`. Der zusätzliche Abzug von 128 ist hier ausgeschaltet.
Ein Wert unter acht schließt das Feuern aus.

## Tatsächlich erlebte eigene Enter-Bilder

Bei X mit 247 Merkmalen sind 14 Fehler erlaubt, bei Y mit 222
Merkmalen 13. Die beiden Fehlerzahlen je Ziel in der Tabelle
geben die Untergrenzen aus gleichen Gruppen und aus der Ordnung an.
Die Antriebsgrenzen verwenden die stärkere zweite Bedingung.

| Vorrat | Ereignisse / verschiedene Bilder | Gruppen | Fehler X | Maximaler Antrieb X | Fehler Y | Maximaler Antrieb Y |
|---|---:|---:|---:|---:|---:|---:|
| H199 view | 4 / 4 | 6 | 37 / 39 | −377 | 14 / 14 | −2 |
| H199 reset | 5 / 5 | 10 | 48 / 48 | −521 | 18 / 18 | −66 |
| H203 view | 4 / 4 | 6 | 37 / 39 | −377 | 14 / 14 | −2 |
| H203 reset | 4 / 4 | 6 | 48 / 48 | −521 | 18 / 18 | −66 |
| Alle zusammen | 17 / 9 | 20 | 28 / 29 | −217 | 10 / 13 | 14 |

Schon die schwächere Gruppenbedingung genügt in jedem einzelnen
Verlauf. Das Zusammenlegen aller vier Verläufe ist eine
rechnerische Kontrolle. Bei Y bleibt dann genau ein möglicher
Fehlerabstand von 13 für einen Treffer. [H207](H207.md) prüft
die Erreichbarkeit und die Herkunft der dafür nötigen Bilder.

## Bildzeitpunkt und zusätzlich verfügbare Erfahrungen

In drei der 17 Fälle erreichte das Netz bereits das vom Labor
geleerte Terminal. Ersetzen wir diese Bilder durch die vorher
aufgezeichnete eigene Tastenwirkung, bleiben zusammen sieben
verschiedene Bilder. Auch im vereinigten Vorrat sinkt die
Obergrenze für Y auf −2. Die Tabelle gibt wieder die
Ordnungsgrenzen an.

| Rechnerische Kontrolle | Ereignisse / verschiedene Bilder | Fehler X / Y | Antrieb X / Y höchstens |
|---|---:|---:|---:|
| Vor Rücksetzung, beide view je | 4 / 4 | 39 / 14 | −377 / −2 |
| Vor Rücksetzung, H199 reset | 5 / 4 | 39 / 14 | −377 / −2 |
| Vor Rücksetzung, H203 reset | 4 / 4 | 39 / 14 | −377 / −2 |
| Vor Rücksetzung, alle | 17 / 7 | 39 / 14 | −377 / −2 |
| Mit Prüfungen, H199 view | 18 / 10 | 39 / 14 | −377 / −2 |
| Mit Prüfungen, H199 reset | 15 / 9 | 31 / 13 | −249 / 14 |
| Mit Prüfungen, H203 view | 18 / 10 | 39 / 14 | −377 / −2 |
| Mit Prüfungen, H203 reset | 10 / 7 | 31 / 13 | −249 / 14 |
| Mit Prüfungen, alle | 61 / 16 | 29 / 13 | −217 / 14 |

Die zweite Kontrolle ergänzt 44 eigene Enter-Beobachtungen aus
den eingefrorenen Prüfungen zum ursprünglichen Vorrat. Auf einen
weiteren letzten Tastendruck folgte dort kein Eingabebild mehr.
In den Prüfungen selbst fand kein Lernen statt. Mit dem jeweiligen
Zielbild als rein rechnerischer Positivkontrolle fiel die
Fehlergrenze stets auf null.

Die Befunde begrenzen eine lokale visuelle Antwort unter genau
diesen Eingabebedingungen. Sie setzen der Lernzeit des Gesamtnetzes
keine allgemeine Grenze. Schon eine neue eigene Wirkung kann bisher
untrennbare Kontakte unterscheidbar machen.

## Reproduktion

Ab `research/` mit den privaten Archiven, dem Ergebnis von H205
und einem freien Zielpfad.

```sh
python -B -m unittest intrinsic.test_outcome_history
python -B -m intrinsic.outcome_history "$INTR" "$INTR/setup-H206/results.json"
```

SHA-256 der Auswertung, auch aus einer getrennten Quellkopie bestätigt,
`97bef568113d3f10be15ee0aff831fd51a58c56993c566aa5846003a9052d002`.
