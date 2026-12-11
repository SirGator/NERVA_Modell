# Neue Programme nach einem Widerspruch

Das Labor beginnt mit Konstanten und Eingaben. Wenn die Auslese keinen
überlebenden Vorschlag meldet, erzeugt die Grammatik längere Ausdrücke.
Alle neuen Vorschläge durchlaufen auch die alten Beobachtungen. Die Welt
wird für diese Wiederholung nicht erneut befragt.

Für Anzahlen gibt es Addition und eine begrenzte Iteration mit Index und
Zustand. Bei Listen sind auch Vergleiche erlaubt. Die Grammatik hat ein
Kostenlimit von drei Operationen bei Anzahlen und zwei bei Listen. Sie
lässt keine verschachtelten Schleifen zu. Die Reihenfolge der Operatoren
und die Zellschwelle gehören zur Versuchsanordnung. Der Symbolgenerator
läuft in Python, die lokale Speicherung und der Abruf in NERVA.

## Zwei Sitzungen

Aus dem Ordner `NERVA_Modell/research` ausführen

```bash
cargo build --offline --locked --release --example coincidence
out=$(mktemp -d)
python3 -m discovery.lab.session "$out/initial.json"
python3 -m discovery.lab.session "$out/revised.json" --resume "$out/initial.json"
python3 -m unittest discovery.lab.test_revision
```

Die erste Sitzung kennt nur einzelne Reihen und Listen mit einem
Element. Beide Umgebungsvarianten liefern in dieser Phase dieselben
Beobachtungen. Die zweite Sitzung liest das gespeicherte Gedächtnis
und erhält weitere Möglichkeiten zum Experimentieren. Bei den Listen
kann sie bekannte Folgen verlängern oder deren Werte verschieben.
Die Auswahl bevorzugt Fragen mit unterschiedlichen Vorhersagen.

Jede Hypothese hat eine lokale STDP-Synapse. Beim Abruf wird nur die
präsynaptische Zelle angeregt. Die postsynaptische Schwelle liegt
zwischen den beiden letzten Referenzgewichten. Eine Kontrollzelle für
vollständige Übereinstimmung muss feuern, eine mit einer fehlenden
Übereinstimmung muss stumm bleiben. Die [Lean-Bedingung](https://github.com/SirGator/NERVA_Math/blob/main/research/validation/CheckRevision.lean)
für diese Auslese setzt getrennte Gewichtsbereiche voraus. Ein
Rust-Test prüft die Trennung für alle 64 möglichen Positionen eines
Fehlers. Die Beobachtungen müssen deterministisch sein.
