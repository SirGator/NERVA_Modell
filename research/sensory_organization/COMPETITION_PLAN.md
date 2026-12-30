# Vorabfestlegung · Gegenseitige Hemmung bei wechselnden Fragen

Bei der [zeitlichen Auswahl](temporal.md) bleiben neue Darstellungen
der beiden Fragen schwierig. Mit niedriger Schwelle feuern auch
[Zellen des konkurrierenden Wegs](visual_limits.md). Wir testen,
ob die Hemmung des anderen Wegs die Entscheidung verbessert.

## Was bereits bekannt ist

Die [offene Suche](competition.py) auf den sechs Starts 30450–30455
umfasst 40 Bedingungen und [480 Simulationen](results/competitive.json.gz).
In 27 der Bedingungen variierten wir die mittlere Schwelle (1,08 bis 1,12),
deren Spannweite (0,08 bis 0,20) und die Hemmstärke (0,75 bis 1,05).
Die Bedingung 1,08 / 0,08 / 0,75 erreichte 108/108 vollständige
Bewegungen und exakte Weitergaben auf neuen Ansichten, außerdem
54/54 exakte Fälle auf h, r und y. Diese Bedingung wird weiter geprüft.
Die [Suche](results/competitive-estimates.json.gz) nutzte bereits die
Bilder der künftigen Prüfung. Neue Starts prüfen die Zuverlässigkeit
über Netze und Belegungen bei gleichem Bildmaterial.

## Gleiche Zahl von Zellen und Kontakten

In der [nativen Schaltung][engine] besitzt jeder der beiden
Auswahlwege acht erregende und acht hemmende Zellen. In beiden
Achtergruppen steigen die Schwellen gleichmäßig von 1,04 bis 1,12.
Erregende Zellen treiben die Weiterleitung desselben Wegs, hemmende
die des jeweils anderen Wegs mit negativem Vorzeichen. Jede Zielzelle
hat einen eigenen Bildkontakt der Stärke 0,925 sowie acht erregende
Kontakte mit zusammen 0,9 und acht hemmende mit zusammen 0,75.
Der Unterrichtsbeitrag beträgt 0,58. Alle Angaben gelten vor
räumlicher Abschwächung. Es bleiben 640 Zellen und 15.904 Kontakte.

Der [Versuch](competition_confirmation.py) verwendet 36 neue Starts
30460–30495 mit 16 Bedingungen und zwei entgegengesetzten Bedeutungen.
Das ergibt 1.152 Simulationen. Bilder, 96 Einzelübungen, beide
Reihenfolgen, beide Bedeutungen und die Forderung nach acht richtigen
Entscheidungen folgen dem [Plan der Positionsauswahl](TEMPORAL_PLAN.md).
In **allen** Bedingungen wechselt auch die Darstellung der Frage
mit der Ansicht des jeweiligen Zeichens.

## Drei Hauptvergleiche

1. Vollständige Bewegungen bei gegenseitiger Hemmung gegenüber
   derselben Verschaltung mit hemmendem Ausgangsgewicht null.
2. Dieselbe Messung gegenüber der je Start **nachträglich besten**
   mittleren Schwelle bei hemmendem Ausgangsgewicht null. Zur Auswahl
   stehen 1,04 bis 1,16 in Schritten von 0,02 bei gleicher Spannweite
   0,08. Bei einem Gleichstand zählt die erste Schwelle. Diese bewusst
   bevorzugte Referenz bekommt Zugriff auf die Testergebnisse. Sie
   ist eine Obergrenze für genau diese sieben Einstellungen.
3. Exakte Weitergabe der nie geübten Zeichen h, r und y gegenüber
   derselben Verschaltung mit hemmendem Ausgangsgewicht null.

Wie in der Positionsauswahl zählen wir Starts mit einem Vorteil
von **mehr als fünf Prozentpunkten**. Die einseitige Binomialsumme
ab dieser Anzahl bei n = 36 und p = 1/2 muss unter 0,05/3 liegen.
Gleichstände bleiben im Nenner. Die mittleren Unterschiede und
zweiseitigen Perzentilintervalle mit 1 − 0,05/3 Abdeckung beruhen
auf 99.999 Ziehungen ganzer Starts mit Zurücklegen per
NumPy `default_rng(20261230)`.

Beschreibende Kontrollen prüfen Hemmung des eigenen Wegs, einheitliche
Schwellen bei erhaltener Hemmung, 16 ausschließlich erregende Zellen
je Weg, die frühere niedrigere Schwelle, getrennte Lernsperren und
zwei widersprüchliche Übungsblöcke. Die Eingriffe gelten schon im
Unterricht. Wir prüfen unmittelbar, welche Endgewichte dabei gleich
bleiben.

~~~sh
export OPENBLAS_NUM_THREADS=1
python3 -B -m sensory_organization.competition_confirmation /tmp/lateral.json.gz \
  --binary target/release/examples/sensory_organization --folder /tmp/nerva-lateral \
  --jobs 8 --estimates /tmp/lateral-estimates.json.gz
~~~

[engine]: https://github.com/SirGator/NERVA_Modell/blob/1a73a73b28c1c97263aa63e50527d4f8fd6b3515/research/examples/sensory_organization/timed_visual/graph.rs
