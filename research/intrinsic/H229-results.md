# H229 · Dieselbe lokale Bestätigung in der NERVA-Bibliothek

[Plan](H229.md) · [Bibliothek](https://github.com/SirGator/NERVA/blob/947480fc19313ca9f2a15362d835542d30ba1688/src/learning/sensory_trace.rs) · [Übergangstests](https://github.com/SirGator/NERVA/blob/947480fc19313ca9f2a15362d835542d30ba1688/tests/sensory_trace.rs) · [Vergleich](field_library.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/52cecbf839a9f52dcc24904aa832672be55826e5/research/validation/CheckSensoryLibrary.lean)

**Der mit der Bibliothek neu gebaute Beobachter reproduzierte
alle 136 neuronalen Antworten und alle acht Endzustände aus
[H227](H227-results.md).** Ausgenommen sind die gemessenen
Rechenzeiten. Die frühere Auswertung mit drei passenden
ersten Tasten und keinem vollständigen zweiten Auftrag gilt
unverändert.

## Was zur Bibliothek gehört

`nerva::learning::SensoryTrace<T>` speichert den Zustand eines
einzelnen Eingangs. Für den Wert genügt ein kopierbarer Typ
mit eindeutiger Gleichheit. `SensoryTransition` fasst drei
Beobachtungen zusammen. Eine eigene motorische Kopie ist
eingetroffen, im vorherigen Schritt wurde Ruhe vorhergesagt
und der Änderungssensor meldet im aktuellen Schritt Aktivität.
Jede dieser Angaben kann unabhängig wahr oder falsch sein.

| Zustand | Wirkung auf die aktuelle Auslese |
|---|---|
| Empty | Kein gespeicherter Ursprung, Rohwert |
| Marked | Ursprung nach Änderung mit Kopie gespeichert, Rohwert |
| Once | Eine Bestätigung, Rohwert |
| Confirmed | Zwei aufeinanderfolgende Bestätigungen, Rohwert |
| Active | Früherer Wert, bis sich der lokale Eingang ändert |

Der Aufrufer übergibt immer die zwei aufeinanderfolgenden
**Rohwerte**. Das Ergebnis von `advance` ist für die nachgelagerte
Auslese bestimmt. Eine örtliche Änderung hat auch unterhalb
der Schwelle des gemeinsamen Änderungssensors Vorrang. Die
Bibliothek setzt keine Gewichte, sendet keine Tasten und
kennt weder Bildschirmpositionen noch Aufgabengrenzen.
Eine zeitgleiche äußere Änderung kann eine eigene Wirkung
vortäuschen. Die Regel enthält keinen Schutz gegen jede
Form einer falschen Bestätigung.

Die Modellanwendung wählt die Felder, speichert nur vorhandene
Markierungen, fasst Muster über Orte zusammen und leitet sie
an Vorhersagezellen weiter. Bei leerer Spur und unverändertem
Rohwert kann der lokale Übergang entfallen. Bei einer offenen
Bestätigung muss auch eine ereignisbasierte Verarbeitung
ruhige Intervalle berücksichtigen.

## Drei getrennte Prüfungen

1. Lean zeigt für die formalisierten Regeln gleiche Ausgaben
   und Zustände nach jeder Eingabefolge. Der Wechsel zwischen
   den Darstellungen ist an jedem Speicherpunkt möglich, wenn
   vorheriger Rohwert und folgende Signale erhalten bleiben.
   Der Beweis enthält ein Gegenbeispiel zum Weglassen einer
   Wiederholung. Er betrifft weder Rust-Compiler noch Dateiformat.
2. Die Bibliothek bestand 354 Tests in der Grundeinstellung
   und 425 mit Entwicklung, Diagnostik, Visualisierung und
   Speicherunterstützung, jeweils einschließlich Dokumentation.
   Die Testmengen überschneiden sich. Der Übersetzungstest
   aller Funktionen umfasste auch CUDA. Für H229 lief die CPU.
3. Der private Nachlauf ersetzte allein die Fortschreibung
   in `hundred/reentry.rs`. Alle 19 nativen Beobachtertests
   und vier [Adaptertests](test_field_library.py) bestanden.
   Für die acht Folgen lagen 73 verschiedene verlustfreie
   Sensorbilder vor. Jede wiederholte Beobachtung blieb erhalten.
   Die Größe und SHA-256 jedes der acht Endzustände stimmten
   überein. Alle 120 Rust-Quelldateien und die Cargo-Projektdatei
   der Bibliothek entsprachen dem angegebenen Git-Stand.

## Wiederholung

Ab `research/` mit den privaten H227-Daten und ihren Vorstufen
in einer auf 8 GiB begrenzten Prozessgruppe ohne Swap. Das
Ausgabeverzeichnis muss für die neuen Ergebnisse frei sein.

```sh
python -B -m unittest intrinsic.test_field_library
python -B -m intrinsic.field_library "$INTR/H227" "$INTR/setup-H229" \
    --nerva 947480fc19313ca9f2a15362d835542d30ba1688
```

Der Revisionsparameter ist ein Vermerk. Der Vergleich protokolliert
die tatsächlich gelesenen Bibliotheksquellen zusätzlich über
Prüfsummen. Der höchste gemessene Prozessspeicher während der
Wiedergabe betrug 119 369 728 Bytes. Es wurde kein Gast bedient.
Die Aufnahme von H227 dokumentiert den ursprünglichen Versuch.

SHA-256 der lokalen Auswertung
`a5115e3c56801c82eff4a0de09558bba4877a06167cc0f61323ec6d5c83a18f6`.
