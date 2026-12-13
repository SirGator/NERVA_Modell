# Wann lernt NERVA, wer an einem Ereignis welche Rolle hat?

13. Dezember 2026. Vor dem Modellbau und der Benotung. Wir haben die
Archivstruktur, Beispiele von Training und Entwicklung sowie die
Anzahlen nach Mehrheitsfilter und Satzlängen vorab angesehen.

## Eingaben und Lehre

QA-SRL Bank 2.0, originaler Trainings-, Entwicklungs- und Testsatz.
Zusätzlich die Testfragen aus QA-SRL GS als Zweitannotation. Jede
Frage braucht eine strikte Mehrheit aller Urteile für genau dieselbe
einzelne zusammenhängende Textstelle. Antworten aus mehreren Teilen
sind eine eigene offene Aufgabe. Sätze mit denselben kleingeschriebenen
Token wie im Training von Entwicklung und Tests ausschließen.
Beide Tests zusätzlich gegen die Entwicklung prüfen. Überlappungen
zwischen den beiden Tests ermitteln und die Ergebnisse getrennt zeigen.

Frage und Satz sind die einzigen Texteingaben. In der Hauptbedingung
lernt ein erstes Netz aus der markierten Verbposition der Lehrsätze,
welches Wort im Satz zur Frage gehört. Seine Wahl wird bei der Anwendung
verwendet. Eine Kontrolle kennt die richtige Position. Ein zweites Netz
lernt die richtige Antwortspanne im Training bei gegebener Verbposition.
Die Eingabe enthält keine fertigen syntaktischen Analysen, Fragefelder,
Rollennamen, Annotationsquellen oder Verbfamilien. Die Satzteile liegen
als Wörter mit Satzzeichen vor. Freie Eingaben werden eigens zerlegt.

## Vergleich

* Gleiche Antriebe für alle Fragen zu einem Ereignis, mit identischem
  Positionshinweis. Eine zweite Variante mit mehr Kontakten prüft,
  ob Kapazität fehlende Unterscheidbarkeit behebt.
* An feste Zufallsgruppen gekoppelte Kontakte als Kontrolle sowie
  gemeinsam aus den Fragetexten gebildete Gruppen in zwei Größen.
  Nur die Fragen im Training dürfen die unüberwachten Gruppen bestimmen.
* Eine Variante darf die Lage und die Umgebung demonstrierter
  Antwortstellen zur Gruppenbildung verwenden. Diese zusätzliche
  Information gesondert kennzeichnen.
* Die beste Variante nach exakten Testantworten auf dem
  **Entwicklungssatz** mit selbst ermittelter Verbposition vor der
  Testbewertung wählen. Bei Gleichstand die kleinere, dann die erste
  in der festgelegten Reihenfolge wählen.

## Was zählt?

Die vollständige richtige Textstelle je Frage ist das Hauptmaß.
Außerdem Token-F1, richtige Verbposition, beide Antworten eines
Fragepaares gemeinsam richtig und die Zuordnung vorgegebener
Antwortpaare. Für den letzten Test pro Ereignis zwei verschiedene
Fragen mit disjunkten Antworten per Hash auswählen. Bei der Zuordnung
muss der richtige Gesamtwert den vertauschten strikt schlagen.
Gleichstände offen ausweisen. Die Abfrage mit vorgegebenen Antworten
ist eine Diagnose nach der freien Vorhersage. Der Lerner erhält diese
Antwortpaare nie beim freien Abruf.

Weitere Proben ersetzen beide Antworttexte durch unbekannte Bezeichnungen
und vertauschen sie. Abdeckung, gemeinsame Treffer und Unterschiede bei
gleich bleibendem Wortvorrat zählen. Keine sprachliche Gültigkeit für
alle künstlichen Veränderungen behaupten. Gegenprobe ohne Information
über die Frage sowie mit vertauschten Fragegruppen. Unsicherheit durch
Wiederziehungen ganzer Sätze. Eine lokale Sprachmodellreferenz auf
einer vorab gezogenen Teilmenge erhält dieselben Sätze und Fragen.
Keine Änderungen an der gewählten Hauptvariante nach der Testöffnung.
