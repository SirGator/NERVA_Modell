# Kleine Welten für die Regelentdeckung

[Direkt zu den ausführbaren Python-Modulen und Reparaturen](coding/README.md)

[Abhängigkeiten und inkrementelle Builds](graphs/README.md) prüft
die hybride Regelsuche an einem fehlerhaften Python-Programm und
an den Importen einer eingefrorenen Lean-Bibliothek.

Der Versuch trennt Beobachtung, Suche, synaptisches Gedächtnis und
Transfer. Die Umgebung liefert zu einer Anfrage einen beobachtbaren
Wert. Die Suche liest weder die Implementierung der Welt noch Testdaten
oder Beweisergebnisse. Alle Läufe sind deterministisch.

[Transfer auf den Debian-Desktop](results/debian/) zeigt die Wiederverwendung
des Listenprogramms in zwei Durchgängen mit vertauschten Tasten.

Im [Labor für Regelkorrektur](lab/README.md) erzeugt das System nach einem
Widerspruch neue Programme und fragt bei Mehrdeutigkeit selbst nach.

Im [Versuch mit zyklischen Programmen](cycles/README.md) wählt die
Schaltung aus den erlernten Operationen. In zwei Gruppen mit je 30
verdeckten Maschinen entstanden durch gezielte Fragen vollständige
Programme nach sechs bis dreizehn Messungen je Maschine.

Die [neuronale Auswahl von Experimenten](motor/README.md) prüft die
Auswirkung der Rückkopplung und der Motorauflösung auf die Lernlänge.

## Aufruf aus NERVA_Modell/research

Vorausgesetzt sind Python 3.11 oder neuer und das benachbarte NERVA-Repo.
Die beiden Trainingsbefehle legen jeweils eine neue Datei an.

```bash
cargo build --offline --locked --release --example coincidence
cargo test --offline --locked --example coincidence
python3 -m unittest discovery.test_discovery
out=$(mktemp -d)
python3 -m discovery.train "$out/memory.json"
python3 -m discovery.extend "$out/memory.json" "$out/extension.json"
python3 -m discovery.transfer "$out/memory.json" "$out/extension.json"
```

## Was wer lernt

* In der [Mengenwelt](worlds.py) entstehen einzelne Objekte an Plätzen
  in Behältern. Der Beobachter sieht nur die Anzahl. Die [Sprache](language.py)
  bietet 0, 1, zwei Eingaben, Addition und eine begrenzte Iteration mit
  Zustand und Index. Sie hat keinen Multiplikationsoperator.
* Die Logikwelt untersucht, ob ein Gegenbeispiel zur abgefragten Beziehung
  unter den gegebenen Bedingungen existiert. Die Suche prüft alle Teilmengen
  der fünf übrigen gerichteten Beziehungen zwischen drei Eigenschaften.
* Die Listenwelt gibt den letzten Wert einer sortierten Beobachtung zurück.
  Die Sprache enthält Variablen, Addition, eine Schleife und eine
  Vergleichsbedingung. Die Behandlung der leeren Liste ist fest vorgegeben.
* Eine [zweite Sitzung](extend.py) lädt die gespeicherten Regeln. In einer
  neuen Aufgabe wählt sie eine elementweise Operation und eine Zusammenfassung
  aus 16 Kombinationen. Beide gelernten Teilprogramme stehen wieder zur
  Verfügung. Ihre Verknüpfung wird durch neue Beobachtungen bestimmt.

Die [Suche](engine.py) bevorzugt kurze Programme. Nach dem ersten Beispiel
wählt sie das Experiment mit möglichst wenigen übereinstimmenden Paaren
von Vorhersagen. Nach Einigkeit folgen bis zu acht weitere, vorher
unbenutzte Fragen aus demselben kleinen Trainingsbereich. Diese zusätzliche
Kontrolle kann einen zu engen Hypothesenraum erkennen. Sie garantiert
keine allgemeine Gültigkeit.

Die [NERVA-Schaltung](../examples/coincidence.rs) besitzt ein isoliertes
Zellpaar und eine plastische Synapse je Vorschlag. Vorhersage und
Beobachtung werden unabhängig in Zeitschlitze von 100 µs kodiert.
Die Beobachtung trifft 10 µs später im jeweiligen Schlitz ein. Das
30-µs-Fenster der Paar-STDP verstärkt zeitliche Übereinstimmung. Eine
weitere Synapse verarbeitet zwei Kopien der Beobachtung als Referenz.
Nur Synapsen mit dem Referenzgewicht bleiben im Rennen. Ohne plastische
Antwort bricht der Versuch ab. Zwischen Fragen werden die Zellzustände
zurückgesetzt, die Gewichte bleiben erhalten. Die gespeicherten Dateien
enthalten das gewählte Programm, den Kataloghash, alle Gewichte und
die Abfolge der Vorschläge, Beobachtungen und Korrekturen.

Das ist eine hybride, endliche Programmsuche. Python erzeugt und
interpretiert die Programme und stellt die Fragen. NERVA speichert
Übereinstimmungen über lokale Gewichtsänderungen. Die Ausleseregel ist
vorgegeben. Das Verfahren setzt fehlerfreie Beobachtungen voraus. Es gibt
weder eine externe Belohnung noch ein Signal von Lean. Der Versuch zeigt
keine freie Programmentwicklung im rekurrenten Desktop-Netz.

## Gemessener Ablauf vom 11. Dezember 2026

Der [Lernspeicher](results/memory.json) protokolliert jeden Vorschlag.
Die Mengenwelt beginnt mit 230 Programmen. Bei einem Behälter mit
einem Platz bleiben 102 übrig. Die Suche fragt von sich aus nach zwei
Behältern mit drei Plätzen. Vorhersage 1, beobachtet 6. Drei Programme
bleiben. Die nächste Frage betrifft null Behälter mit einem Platz.
Danach stimmen zwei Programme im ganzen Trainingsbereich 0 bis 3
überein. Acht weitere Beobachtungen stützen beide Varianten.

Die gespeicherte Variante beginnt bei null und addiert die zweite
Eingabe so oft, wie die erste angibt. Bei den ungesehenen Eingaben
3 und 4 ergibt das die Folge 0, 4, 8, 12. Die vertauschte Variante
passt ebenfalls. Die Trainingsdaten legen die Schleifenrichtung
daher nicht eindeutig fest.

| Welt | Programme zu Beginn | Nach der Suche | Geänderte Fehlvorhersagen | Transfer nach Neuladen |
|---|---:|---:|---:|---:|
| Mengen | 230 | 2 | 2 | 1.008/1.008 Zahlenpaare |
| Beziehungen | 32 | 1 | 3 | 4.096/4.096 Graphen |
| Listen | 318 | 2 | 4 | 516/516 Listen |
| [Kombination](results/extension.json) | 16 | 1 | 2 | 256/256 Aufgaben |

[Transferergebnisse](results/scores.json). Die Logikregel setzt beide
Kanten A → B und B → C voraus. Alle gerichteten Graphen ohne Schleifen
auf vier umbenannten Knoten wurden gegen alle Wahrheitsbelegungen
geprüft. Der Test wendet die gelernte Klausel bis zum Abschluss an.
Dieses Wiederholen ist Teil des Interpreters. Das Listenprogramm setzt
seinen Zustand auf das erste Element und ersetzt ihn durch jedes
größere Element. Der Test prüft auch negative Zahlen und Gleichstände.
Die kombinierte Aufgabe sucht in einer Liste von Behältergruppen die
größte Objektzahl.

Bei abgeschalteter Plastizität und beim Entfernen der jeweils nötigen
Operation bricht die Suche ergebnislos ab. In einer veränderten Welt
zählt sie eine Treppenform, in einer anderen findet sie das Minimum.
Die Zahlen beziehen sich auf die beschriebenen endlichen Aufgaben.
Sie messen keine allgemeine Intelligenz.

Der [Größenversuch](SCALING.md) trennt die Zahl verschiedener Programme,
Beobachtungsauflösung, Ausgabebreite und Lernlänge.

## Vermutungen und unabhängige Prüfung

Nach dem Speichern erzeugt [conjecture.py](conjecture.py) alle 885
Ausdrücke bis Tiefe zwei mit drei Variablen, Addition und der erlernten
Operation F. Es gruppiert sie anhand von 27 Belegungen und wählt kurze
Vertreter je Operationsanzahl. Die drei [Vermutungen](results/laws.json)
betreffen das Verteilen über die Summe, das Vertauschen der Argumente
und das Vertauschen zweier geschachtelter Anwendungen.

```bash
python3 -m discovery.conjecture "$out/memory.json" "$out/laws.json"
python3 -m discovery.export_lean "$out/memory.json" "$out/extension.json" "$out/laws.json" > "$out/FrozenPrograms.lean"
cmp "$out/FrozenPrograms.lean" ../../NERVA_Math/research/lean/Research/Model/FrozenPrograms.lean
(cd ../../NERVA_Math && python3 research/validation/check_discovery.py)
```

Der [unabhängige Beweis](https://github.com/SirGator/NERVA_Math/blob/main/research/validation/CheckDiscovery.lean)
gilt für alle natürlichen Zahlen und alle endlichen Listen ganzer Zahlen.
Fünf absichtlich verfälschte Programme bzw. Aussagen scheitern in der
Prüfung. Das mathematische Resultat gilt für die exportierten Ausdrücke.
Die Übersetzung und die Dynamik der Simulation sind getrennt zu prüfen.
