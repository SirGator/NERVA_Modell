# Abhängigkeiten lernen und ein Python-Werkzeug reparieren

**Hybride Referenz.** Das Werkzeug liefert für eine gewünschte
Modulmenge und eine Änderung die Menge neu zu bauender Module.
Im Beispiel mit dem Lean-Ziel `Research` und der Änderung
`NERVA.Core.Basic` nannte das ursprüngliche Programm zwei,
das korrigierte alle 21 betroffenen Module. Die unabhängige
Wegsuche bestätigt die Menge. Die Ausführungszeit von Lean wurde
hier nicht gemessen.

[Versuchsplan](PLAN.md) · [Ausgaben](scores.json) · [Kontrollen](controls.json) ·
[ursprünglicher Code](fixture/planner.py) · [Korrektur](repaired/project/planner.py) ·
[Testbeobachtungen](repaired/report/trace.json)

## Herkunft der Leistung

* Das [Objektlabor](../lab/README.md) liefert gespeicherte Klauseln.
  Python stellt den Suchraum für Mengen, Umkehrung, Bildbildung,
  Klauselanwendung und wachsende Schleifen bereit. Es erzeugt und
  führt Entwürfe aus, sucht nach unterscheidenden Eingaben und
  überträgt den ermittelten Ausdruck in Quelltext.
* Die Motorsteuerung wählt aus Vorschlägen mit unterschiedlichen
  Vorhersagen. Die lokale Koinzidenzschaltung verarbeitet die
  16-Bit-Wörter der vorhergesagten und beobachteten Mengen. Die
  nächste Sitzung liest wieder die gespeicherten Gewichte.
* Drei Sitzungen nutzten je zwölf Messungen. Für erreichbare Paare,
  Voraussetzungen und abhängige Nutzer gab es zwei, drei und vier
  Entwürfe. Der Editor sah die Schnittstelle, der Sensor kannte die
  gewünschte Ausgabe. Die erste gespeicherte Lösung erweitert eine
  Relation bis zum Stillstand. Die beiden nächsten verwenden sie wieder.
* Der [externe Editor](../coding/autofix.py) ordnet fehlgeschlagene
  `assertEqual`-Beobachtungen den Rückgaben in einer Projektkopie zu.
  Er lokalisierte `planner.py` und `rebuild`. Aus 16 Ein- und Ausgaben
  entstanden drei Entwürfe. Der letzte kombiniert gespeicherte
  Mengenfunktionen. Der Installationsschritt verlangt `--apply` und
  unveränderte bestandene Tests in einer Kopie. Nur vertrauenswürdige
  Projekte ausführen. Die Kopie ist keine Sicherheitsgrenze.
* Die Grammatik, der Testzugriff, die Zuordnung von Fehlerstellen und
  der Compiler sind externe Leistungen. Der Versuch belegt keinen
  selbständigen Erwerb von Python durch das visuelle Desktopnetz.

## Prüfung nach dem Einfrieren

| Unabhängige Anfragen | Ursprünglich richtig | Nach Reparatur richtig |
|---|---:|---:|
| Alle gerichteten Dreiknotengraphen und Startmengenpaare | 28.688 / 32.768 | 32.768 / 32.768 |
| 256 größere Graphen mit 8–64 Knoten, je zwei Darstellungen | 98 / 512 | 512 / 512 |
| Lean-Ziel Research | 511 / 539 | 539 / 539 |
| Alle lokalen Wurzelmodule | 159 / 539 | 539 / 539 |

Der [Importstand](lean.json) bezieht sich auf den Commit
`56eea907` von NERVA_Math mit 539 Modulen und 741 lokalen Kanten.
Für Research waren nur 78 der 539 Sollmengen nicht leer. Der hohe
Ausgangswert in dieser Zeile überschätzt daher den praktischen Nutzen.
Bei den größeren Graphen sind die beiden Darstellungen abhängig.
Es gab in diesen Prüfungen keinen zuvor korrekten Fall, den die
Änderung verschlechterte.

Ohne die Klauseln oder die Schleife war nach der dritten Messung
kein passender Paar-Ausdruck mehr vorhanden. Ohne die gespeicherten
Programme scheiterten die folgenden Aufgaben nach vier, sechs bzw.
zwei Beobachtungen. Ohne Plastizität verweigert das Verfahren das
Weiterlernen unmittelbar. Dies ist eine Abbruchbedingung der hybriden
Kontrolle. Bei mehreren möglichen Fehlerursachen, widersprüchlichen
Beispielen oder einem gefundenen Gegenbeispiel zur Eindeutigkeit
kann der Editor eine Installation ablehnen. Die endliche Suche nach
Gegenbeispielen garantiert keine Vollständigkeit.

[Lean prüft die exportierten Alternativen](https://github.com/SirGator/NERVA_Math/blob/main/research/validation/CheckGraph.lean)
separat. Das betrifft die formalen Ausdrücke unter den Modellannahmen.
Die Python-Übersetzung wird zusätzlich gegen eine unabhängige
Wegsuche getestet. Keine der Prüfungen liefert ein Lernsignal.

## Reproduktion aus dem Ordner research

```bash
cargo build --release --locked --example motor --example coincidence
python3 -m unittest -v discovery.graphs.test_graphs
python3 -m discovery.graphs.imports ../../NERVA_Math | cmp - discovery/graphs/lean.json
python3 -m discovery.graphs.export discovery/graphs | cmp - ../../NERVA_Math/research/lean/Research/Model/FrozenGraph.lean
(cd discovery/graphs && sha256sum -c SHA256SUMS)
```

Der Regressionstest baut alle drei Module in getrennten Prozessen
neu, prüft die Korrektur an einer frischen Kopie, vergleicht die
Dateien und wiederholt die Auswertung. Für die unabhängige
Formalprüfung im benachbarten NERVA_Math läuft `bash check.sh`.
