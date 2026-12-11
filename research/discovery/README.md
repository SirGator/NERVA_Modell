# Kleine Welten für die Regelentdeckung

Der Versuch trennt Beobachtung, Suche, synaptisches Gedächtnis und
Transfer. Die Umgebung liefert zu einer Anfrage einen beobachtbaren
Wert. Die Suche liest weder die Implementierung der Welt noch Testdaten
oder Beweisergebnisse. Alle Läufe sind deterministisch.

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
