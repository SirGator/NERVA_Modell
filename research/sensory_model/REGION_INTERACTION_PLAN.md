# Wirken die vier Eingriffe zusammen?

Vorabplan für 24 neue Starts 32900–32923 des regulären `nerva_vm::model::Model`.
Die [erste Serie](REGION_JOINT_PLAN.md) und die [Ortsprobe](REGION_LOCAL_PLAN.md)
motivieren diesen eigenen Vergleich. Die lokalen Wege im zweiten Teil
bleiben in allen 16 Bedingungen anfangs verstärkt. Neu ist die Kreuzung
der drei übrigen Eingriffe mit einer langsameren Membran am Empfangsort.

| Bit | Eingriff | 0 | 1 |
|---|---|---|---|
| 1 | Gewicht der Handlungskopie | 0 | 1,5 |
| 2 | Gegenhemmung der Motorzellen | 0 | 2 |
| 4 | Starke Brücken vom ersten zum zweiten Teil | 32 | 64 |
| 8 | Membranzeitkonstante der 64 Zellen im zweiten Teil während der Prüfpause | 20 ms | 40 ms |

Je Start die acht Netze mit den Bits 1, 2 und 4 bei gleicher Zell- und
Kontaktzahl wie in der ersten Serie lernen lassen. Jede Vorgeschichte
für beide Pausenbedingungen deterministisch wiederholen. Identische
Hinweisantworten und Zahl der Gewichtsänderungen verlangen. Im
bestehenden Programm entsprechen dem die Arme 8–15 mit `same` und
`local`. Alle übrigen Bedingungen einschließlich der acht Lernfolgen,
der beiden Abstände von 16 und 80 ms und des identischen Folgebildes
bleiben gleich. Die Mechanismen vertreten Teilfunktionen. Die Kopie
ist noch kein gelerntes Vorhersagemodell, die Hemmung kein eigenständiges
Auswahlzentrum. Die längere Zeitkonstante wirkt nur im eingefrorenen Test.

## Messungen und Vergleiche

* Primär die Wechselwirkung von Brücken und Zeitkonstante bei 80 ms im
  zweiten Teil prüfen. Für jeden der beiden Höhenversätze müssen beide
  Impulszahlvektoren der ersten 20 ms näher an ihrer passenden Vorlage
  liegen. Gleichstand zählt als Fehler. Pro Start den Gewinn durch die
  langsamere Membran bei 64 starken Brücken minus denselben Gewinn bei
  32 berechnen und über die vier übrigen Belegungen mitteln.
* Ergänzend für beide Abstände alle sechs solchen Differenzen von
  Differenzen und den vollen Arm gegen die Grundbedingung sowie gegen
  jedes einzelne Weglassen auswerten. Getrennt berichten, ob die
  dekodierte A/D-Wahl bei allen drei Höhen stabil links und rechts
  unterscheidet und ob zugleich in jedem der sechs Versuche genau eine
  Motorzelle feuert. Doppelaktivität, Stille und einzelne Kanäle ausweisen.
  Dieselben Vorlagenvergleiche auch in den drei übrigen Teilen zeigen.
* Für jeden Vorlagenvergleich den Kopiegewinn nach tatsächlich gemeldeter
  Hinweiswahl aufschlüsseln. Bei beiden Kopiestärken alle vier
  Hinweiswahlen vergleichen (Vorlagenpaar und versetztes Paar). Trennen
  nach identischen vier ausgeführten Wahlen ohne Ausfall, identischen
  Folgen mit Ausfall und geänderten Folgen. Zusätzlich bei vier gleichen
  Meldungen zwischen einer einzigen Taste und beiden Tasten unterscheiden.
  Das ist eine nachträgliche Gruppierung nach Verhalten und kein
  zusätzlicher randomisierter Eingriff. Leere Gruppen kenntlich machen.
* 100.000 gepaarte Ziehungen ganzer Starts mit Zurücklegen für
  beschreibende 95-%-Perzentilintervalle. Die Gruppen nach Handlung
  nur mit Zählern und Nennern beschreiben. Keine Auswahl des besten
  Arms, keine Gleichwertigkeitsaussage aus einem Nullbefund und keine
  anatomische Zuordnung aus den Effekten.
