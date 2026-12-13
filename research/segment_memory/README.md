# Wenn ein Auftrag einen weiteren enthält

[Messungen](RESULTS.md) · [Wiederholung](REPRODUCE.md) ·
[Ausgangspunkt](../role_feedback/README.md)

Bei „Erinnere mich daran, Oma morgen anzurufen“ muss der Leser
entscheiden, wozu „morgen“ gehört und was „Oma anzurufen“ bedeutet.
Das lokale Werkzeug gibt für diesen Satz folgenden Aufbau aus.

```text
Erinnerung anlegen
  Zu erinnernde Person  mich
  Aufgabe  Oma … anzurufen
    Anruf starten
      Kontakt  Oma
        Kontakt suchen
          Beziehung  Oma
  Datum oder Zeit  morgen
```

Die Punkte markieren eine Lücke. „morgen“ bleibt eine eigene Zeitangabe.
Die Ausgabe beschreibt den Auftrag. Das Programm hat keinen Zugriff
auf Adressbuch, Telefon oder Kalender und führt keine Aktion aus.

## Anwenden

Nach dem [lokalen Aufbau der Modelle](REPRODUCE.md) im Verzeichnis
`NERVA_Modell/research` aufrufen.

```bash
./segment_memory/ask.sh --erklaeren 'Erinnere mich daran, Oma morgen anzurufen'
./segment_memory/ask.sh --json 'Erinnere mich morgen daran, meine Mutter anzurufen'
./segment_memory/ask.sh --massive 'Spiele Musik von Adele'
./segment_memory/ask.sh --liste
```

* Der Standard verwendet das deutsche MTOP-Modell. `--massive` wechselt
  zum zweiten, flachen Modell mit eigener Einteilung der Aufträge.
* `--json` gibt je Rolle ihre Teile unter `pieces` und einen möglichen
  Teilauftrag unter `request` aus. `start` zählt ab null, `end`
  bezeichnet das erste Zeichen nach dem Bereich. Gezählt werden
  Unicode-Codepunkte im NFC-normalisierten Eingabetext. `text`
  verbindet die Teile mit einem Leerzeichen. Die genauen Belege
  stehen in den einzelnen Teilen, auch auf tieferen Ebenen.
* `--erklaeren` zeigt die erste und zweite Absicht, einen Wechsel
  sowie Änderungen bei der Wortaufteilung an. Zusammen mit
  `--json` stehen diese Angaben unter `decision`. Der Modus
  `--tokenisiert` verwendet Leerraum zwischen vorgegebenen Wörtern
  und Satzzeichen bei MTOP. Eine Eingabe umfasst höchstens 4 096
  Zeichen und 256 Einheiten.
* Die Anwendung ist auf die gelernten Kategorien beschränkt. Für eine
  sachfremde Eingabe kann sie eine unpassende Absicht ausgeben.
  Sie lernt beim Aufruf keine neuen Kontakte.

## Was wird gelernt?

1. Der [bisherige Leser](../role_feedback/README.md) prüft seine
   Absicht anhand der markierten Wörter. Danach bleibt die
   Hauptabsicht fest. Ein weiteres Paar von Lesern bewertet
   die Wörter in umgekehrter Reihenfolge. Die [gemeinsame Suche](decode.py)
   bewertet für beide Richtungen dieselben Bereiche. Ein Wort
   erhält je nach Lage die Kennzeichnung außerhalb, allein, Anfang,
   Mitte oder Ende. Dadurch können beide Seiten gemeinsam eine
   Zerlegung bevorzugen, die für sich genommen keine Seite gewählt hat.
2. [Zwei gelernte Ausgänge](joining.py) entscheiden, ob Bereiche
   derselben Rolle zusammengehören. Dadurch kann eine Angabe
   aus mehreren Textstücken bestehen.
3. Der [innere Leser](expand.py) bewertet für jede Angabe eine
   wörtliche Ausgabe und zehn mögliche innere Absichten. Bei einer
   inneren Absicht bestimmt ein geteilter Leser die nächsten Rollen.
   Derselbe Mechanismus verarbeitet die nächste Ebene. Die größte
   Tiefe im Unterricht begrenzt die Ausgabe auf vier Absichten
   entlang eines Asts.
4. Ein [lokaler Index](index.py) lädt aus den großen äußeren
   Netzen nur die für diese Eingabe benötigten Kontaktzeilen.
   Die ursprüngliche Reihenfolge bleibt für die Fließkommasummen
   erhalten. Der Index enthält keine Tabelle mit Testantworten.

Die Signale und Kontaktänderungen stammen aus dem Rust-Beispiel
[fast_memory](../examples/fast_memory.rs) mit den Modulen
[allocation](../examples/fast_memory/allocation.rs),
[slots](../examples/fast_memory/slots.rs),
[feedback](../examples/fast_memory/feedback.rs) und
[trajectory](../examples/fast_memory/trajectory.rs). Der Unterricht
verwendet annotierte Beispiele und Korrekturen anhand der Zielausgabe.
Wortmerkmale, Pfadsuche, Rollen, rekursiver Aufruf und maximale
Tiefe sind konstruiert. Die Versuche messen, welche Zuordnungen
die Leser in diesem Aufbau erwerben und übertragen. Die selbstständige
Entstehung einer Hierarchie im laufenden Großnetz bleibt offen.

## Forschung und Prüfungen

[MTOP von Li et al.](https://aclanthology.org/2021.eacl-main.257/)
liefert neben der äußeren Aufgabe verschachtelte Bedeutungsstrukturen.
Die [Arbeit von Pasupat et al.](https://aclanthology.org/D19-1163/)
untersucht hierarchische Aufträge über Wortbereiche. Die Trennung
zwischen Erkennen von Bereichen und Verbinden ihrer Teile knüpft
an die Erkennung unterbrochener Entitäten bei
[Fei Li et al.](https://aclanthology.org/2021.acl-long.372/) und
[Wang et al.](https://aclanthology.org/2021.acl-long.63/) an.
Unser Versuch beschränkt Verbindungen auf unmittelbar aufeinanderfolgende
Vorkommen derselben Rolle. [MASSIVE von FitzGerald et al.](https://aclanthology.org/2023.acl-long.235/)
dient als zweiter Test der äußeren Markierung.

Die Versuchsfolge ist in [Richtung](PLAN.md), [Teilaufträge](TREES.md),
[Verbindungen](JOIN.md) und [Diagnose](DIAGNOSIS.md) festgehalten.
Im Schwesterprojekt NERVA_Math beschreiben
[SegmentMemory](../../../NERVA_Math/research/investigations/SegmentMemory.md)
und [TreeAssembly](../../../NERVA_Math/research/investigations/TreeAssembly.md)
die Voraussetzungen der Beweise. Die lokalen Verweise setzen voraus,
dass beide Repositories im selben Verzeichnis liegen.
