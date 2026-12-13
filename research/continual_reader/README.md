# Weiterlernen in einem zweisprachigen Auftragsleser

[Messungen](RESULTS.md) · [Wiederholung](REPRODUCE.md) ·
[Versuchsplan](PLAN.md) · [Paarbildung](PAIRS.md)

NERVA hat auf Deutsch gelernt, aus einem Auftrag die Absicht und die
zugehörigen Textstellen zu lesen. Was behält es, wenn anschließend
englische Beispiele dieselben Kontakte verändern? Für die Gegenrichtung
beginnt ein eigenes Experiment mit Englisch. Beim Abruf kennt der Leser
die Sprache der Eingabe in beiden Versuchen nur aus dem Text.

Bei Deutsch als erster Sprache erkennt die lokale Regel nach dem Wechsel
noch 2 471 von 2 504 zuvor vollständig gelösten deutschen Aufträgen.
Direktes Weiterlernen erhält 2 156. Dafür löst die direkte Regel auf
Englisch 61 Aufgaben mehr. Die [ausgetauschten Lesestufen](CROSS.md)
zeigen, dass der größte Unterschied bei der Zuordnung der Angaben liegt.

## Anwendung

Nach [Aufbau und Export](REPRODUCE.md) in `NERVA_Modell/research` ausführen.

```bash
./continual_reader/ask.sh --vergleich --erklaeren "What's the weather in London at 7am?"
./continual_reader/ask.sh --json "Wie wird das Wetter morgen in Berlin?"
./continual_reader/ask.sh --umgekehrt --vergleich "Wie wird das Wetter morgen in Berlin?"
```

Der zuerst deutsche Leser ordnet die englische Frage anfangs der
Veranstaltungssuche zu. Nach dem Weiterlernen liest er sie so.

```text
Wetter abfragen
  Ort  London
  Datum oder Zeit  at 7am
```

`--vergleich` zeigt den früheren und den fortgesetzten Stand.
`--umgekehrt` wählt das Experiment mit englischem Start.
`--schwaecher` verwendet den [optionalen gröberen Zähler](TIMESCALE.md)
für den Rollenleser. Dazu den Zusatz aus der Anleitung exportieren.
`--erklaeren` zeigt die Wortgrenzen und den Abstand zur zweiten
Absicht. Der Abstand ist kein Wahrscheinlichkeitswert.
`--json` liefert die Namen der Klassen, Textstücke sowie Start
und exklusives Ende in Unicode-Zeichen des NFC-normalisierten Texts.
`--einfach` verwendet den regulären Ausdruck aus der ersten Messung.
`--tokenisiert` behandelt Leerraum als einzige Wortgrenze.
Eine Eingabe darf höchstens 4 096 Zeichen und 256 Wörter samt
Satzzeichen umfassen. Das Werkzeug führt keine Handlung aus.

## Welche Komponenten lernen?

1. **Zeichen.** Der [spätere Zusatz](BOUNDARIES.md) lernt aus den
   vorgegebenen Wortgrenzen, wann etwa eine Ziffernfolge und Buchstaben
   aufeinanderfolgende Wörter bilden. Das Modell liest bis zu drei
   Zeichen links und rechts. Weißraum trennt immer. Buchstabenfolgen
   und Ziffernfolgen bleiben intern zusammen.
2. **Absicht.** Ein NERVA-Leser vergleicht 113 Ausgänge für den ganzen
   Auftrag. Die Eingänge umfassen Wörter, Paare und Zeichenfolgen aus
   [der bisherigen Kodierung](../allocation/features.py).
3. **Angaben.** Der zweite Leser verwendet lokale Wortmerkmale,
   [Gruppen aus dem Satzumfeld](../category_memory/README.md), den
   Vorschlag der ersten Stufe und gelernte Übergänge. Die Auswertung
   wählt über 149 Zustände einen gültigen Pfad für 74 Rollen. Die
   Wortgruppen entstehen ohne Zielrollen. Der Unterricht für die
   beiden Leser verwendet markierte Beispiele. Für Trainingssätze
   stammt der Absichtsvorschlag jeweils aus einer von acht getrennten
   Faltungen der jeweiligen Sprache.

Die [Rust-Erweiterung](../examples/fast_memory/continuation.rs) lädt
die veröffentlichten Kontaktwerte. Sie erhält die Adressen und hängt
zusätzliche Eingänge an. Die Zellnummern der neuen Wortgruppen liegen
außerhalb der alten Gruppen. Bereits aufgetretene Wörter behalten ihre
ursprünglichen Häufigkeiten und Zuordnungen. Eine gemeinsame Eingabe
kann nach der Erweiterung auch neue Merkmale aktivieren.

## Lernregel und Grenzen

Ein Eingang wurde in einem früheren Durchgang k Mal benutzt. Sein
Faktor m beträgt beim Weiterlernen 1/(1+k). Alle Kontakte des Eingangs
teilen ihn. Für neue Eingänge gilt m = 1. Die früheren Zähler werden
beim Laden aus dem ursprünglichen Unterricht rekonstruiert und anhand
der gespeicherten Prüfsummen geprüft. Im zweiten Abschnitt bleiben
sie konstant. Die Variante ohne Wiederholung verwendet dort keine
alten Unterrichtsbeispiele für die Korrekturen. Der Versuchsaufbau
benötigt den früheren Unterricht für die Rekonstruktion und die
getrennten Wiederholungskontrollen.

Bei einem Fehler bezeichnet d die signierte Differenz der Zählungen
von Ziel und Konkurrent, g den fehlenden Abstand. Für den Rollenpfad
wird die Zahl der falschen Positionen zur Bewertung des Konkurrenten
addiert. Mehrfache Kontakte werden vor dem Quadrieren zusammengefasst.

    B = Σᵢ mᵢ dᵢ²
    Δᵢ = min(1, g/B) mᵢ dᵢ

Bei B = 0 bleibt der Zustand stehen. Das zeitliche Mittel der Zustände
nach den einzelnen Beispielen der acht neuen Durchgänge bildet den
nächsten gespeicherten Stand. Der Vergleich mit direktem Lernen setzt
alle m auf eins. Die gleichförmige Kontrolle verteilt die erreichbare
Abstandsänderung entlang d. Die starre Sperre setzt alle Faktoren der
bisherigen Adressen auf null. Die Wiederholungsvarianten fügen je
Durchgang dieselben 256 früheren Trainingsbeispiele hinzu.

Die lokale Lernstärke ist eine technische Form der Metaplastizität.
Das Verfahren enthält einen vorgegebenen Lehrer, einen gemeinsamen
Normalisierungsfaktor und eine explizite Pfadsuche. Es gibt keine
Belohnung aus der Testbewertung. Der Leser ist ein Forschungsbeispiel
mit NERVA-Zellen und Synapsen. Freie Textgenerierung, eine selbst
entstandene Sprachhierarchie, das große H100-Netz und autonome
Handlungswahl wurden in diesem Versuch nicht geprüft.

## Bezug zur Forschung

* [Li et al.](https://aclanthology.org/2021.eacl-main.257/) stellen
  die mehrsprachigen MTOP-Aufträge bereit. Hier wird die äußere
  Absicht mit allen flachen Angaben bewertet. Eingebettete Aufträge
  untersucht [ein eigener Versuch](../segment_memory/README.md).
* [M’hamdi und May](https://aclanthology.org/2024.naacl-long.432/)
  untersuchen gezielte Wiederholung beim Lernen weiterer Sprachen.
  Unsere Kontrolle wiederholt eine feste Auswahl mit zusätzlicher
  Lernzeit. Sie bildet deren Leitner-Verfahren nicht nach.
* [Laborieux et al.](https://pubmed.ncbi.nlm.nih.gov/33953183/)
  nutzen verborgene Gewichte in binarisierten Netzen zur Regulation
  der Veränderbarkeit. Hier bestimmt die Nutzung des Eingangs die
  Lernstärke. Diese konkrete Zählregel ist eine eigene Hypothese.
* [Crammer et al.](https://www.jmlr.org/papers/v7/crammer06a.html)
  behandeln Online-Lernen mit vorgegebenem Abstand. Die gewichtete
  Variante und ihre Grenzen sind im Schwesterprojekt NERVA_Math
  als `Research.Model.ContinualReader` untersucht.
