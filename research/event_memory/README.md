# Wer hat wem was gegeben?

[Ergebnisse](RESULTS.md) · [Nachbau](REPRODUCE.md) ·
[Versuchsplan](PLAN.md) · [Vergleich](PROTOCOL.md) · [Varianten](GROUPS.md)

Der Satz „Mira handed Taro a key.“ enthält drei mögliche Antworten.
Welche davon passt, hängt von der Frage ab. Dieses Experiment prüft
an englischen Sätzen, wie viel Information aus der Frage die Auswahl
einer Textstelle erreicht. Im Haupttest trifft der gewählte Leser
25.282 von 37.792 Textstellen exakt. Bei der Kontrolle ohne Fragesignal
nach der Wahl des Bezugswortes bringen dreimal so viele Eingänge
24 zusätzliche Treffer. Eine aus Beispielen gelernte Gruppierung
bringt bei der ursprünglichen Breite 12.199 zusätzliche Treffer.

## Eigene Sätze lesen

Nach dem [Nachbau](REPRODUCE.md) aus `NERVA_Modell/research` aufrufen.
Die Variablen `NERVA_LAB` und `NERVA_EVENTS` zeigen auf Programm und
Ausgabeordner.

```bash
"$PYTHON" -B -m event_memory.ask --satz 'Mira handed Taro a key.' \
    --frage 'Who handed someone something?' \
    --frage 'Who did someone hand something to?' \
    --frage 'What did someone hand someone?' --erklaeren
```

Der geprüfte Stand liefert in dieser Reihenfolge „Mira“, „Taro“ und
„a key“. Er wählt dreimal „handed“ als Bezug. Mit `--frei` verwendet
er einen zweiten Leser mit zusätzlichem Unterricht in frei formulierten
Fragen. Die Wahl des Lesers erfolgt durch den Aufrufer.

```bash
"$PYTHON" -B -m event_memory.ask --frei --satz 'Mira handed Taro a key.' \
    --frage 'What did Mira hand to Taro?' --anzahl 3
```

* `--anzahl` zeigt bis zu acht Vorschläge je Frage in absteigender
  Reihenfolge. `--json` enthält auch die Positionen, ab null gezählt,
  mit ausgeschlossener rechter Grenze. Wörter und Satzzeichen zählen.
* `--erklaeren` zeigt Bezugswort, Gruppennummer, Bekanntheit der
  Frageform und Abstand zur zweitbesten Stelle. Diese Abstände sind
  unkalibriert. Die Gruppennummern sind interne Indizes.
* Bei zwei oder drei Fragen kann man zusätzlich für jede benötigte
  Stelle einmal `--kandidat` angeben, etwa `--kandidat 'a key'
  --kandidat 'Taro' --kandidat 'Mira'`. Die Stellen müssen eindeutig
  im Satz stehen. Das Programm zeigt erst die freien Antworten und
  prüft anschließend alle Zuordnungen der Vorgaben. Bei Gleichstand
  meldet es die Zahl der Optima. Die Störgrenze betrifft die Werte
  der Zuordnungstabelle. Sie sagt nichts über die Richtigkeit der
  vorgeschlagenen Kandidaten aus.

Das Netz wählt immer eine zusammenhängende Stelle aus höchstens
512 Satzwörtern. Die Frage darf bis zu 64 Wörter enthalten. Es kann
eine unbeantwortbare Frage bislang nicht erkennen. Freie Eingaben
werden mit einer einfachen Wortzerlegung verarbeitet. Die Messdaten
verwenden die Wortgrenzen der jeweiligen Sätze im Korpus.

## Was lernt das Netz?

1. Das [Positionsnetz](network.py) sieht im Unterricht zu einer Frage
   das markierte Verb. Es lernt die Position anhand von Wörtern,
   Zeichenfolgen und Übereinstimmungen zwischen Frage und Satz.
2. [Gruppen](groups.py) fassen ähnliche Fragen zusammen. Die 32
   häufigsten Fragetokens bleiben erhalten, die übrigen bekommen
   einen gemeinsamen Platzhalter. Ein gewichtetes sphärisches
   K-Means-Verfahren erhält entweder Merkmale der Frage oder Profile
   der vorgeführten Antwortstellen. Unbekannte Formen übernehmen den
   Code der ähnlichsten gelernten Form. Rollennamen werden nie vorgegeben.
3. Der [native Leser](../examples/fast_memory/events.rs) verbindet die
   Gruppe mit Wortumgebung, Richtung und Abstand zum Bezugspunkt.
   Drei Ausgangspotenziale pro Wort bewerten Anfang, Ende und
   Zugehörigkeit. Für eine Stelle addiert der Leser den doppelten
   Anfangs- und Endwert zur Summe der Innenwerte. Die beste Stelle
   und ihr stärkster Konkurrent sind in einem Durchgang bestimmbar.
4. Der [NERVA-Unterbau](../examples/fast_memory/allocation.rs) nutzt
   Neuronen sowie erregende und hemmende Synapsen. Der Versuchsaufbau
   gibt die Merkmale, das Training über drei Durchgänge und die
   Konkurrenz zwischen gezeigter und stärkster anderer Antwort vor.
   Bei weniger als einem Punkt Abstand löst er eine Korrektur aus.
   Es handelt sich um beaufsichtigtes Lernen. Der Aufbau prüft weder
   autonome biologische Entwicklung noch das H100-Großnetz.

Die [Zuordnungsprobe](BINDING.md) vergleicht feste Antwortstellen.
Der [Transfer](TRANSFER.md) prüft weitere Fragen ohne und mit
zusätzlichem Unterricht. Die [Rangdiagnose](RANK.md) untersucht
nachträglich, wie oft eine spätere Auswahl überhaupt die richtige
Textstelle zur Verfügung hätte.

## Anschluss an die Forschung

[He, Lewis und Zettlemoyer](https://aclanthology.org/D15-1076/)
beschreiben semantische Rollen mit Fragen und Antworten.
[Inducing Semantic Roles Without Syntax](https://aclanthology.org/2021.findings-acl.389/)
motiviert, Gruppen ohne fertige syntaktische Analyse zu untersuchen.
Wir verwenden eine eigene Gruppierung und prüfen die Wirkung am Abruf.
Im Schwesterprojekt NERVA_Math behandeln
`research/investigations/LR-0063.md` und
`research/lean/Research/Model/EventMemory.lean` die exakten Bedingungen
für die Zuordnung. Der Nachweis bezieht sich auf rationale Bewertungen
und einen deterministischen Zugriff bei gleichen Eingaben.
