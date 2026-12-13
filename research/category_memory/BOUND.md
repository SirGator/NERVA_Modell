# Wie viele Rollen gehen beim Zusammenfassen verloren?

Explorative Diagnose nach den Hauptvergleichen. Die Beweise
`Research.Grounding.hits_le_ceiling`, `ceiling_attained` und
`projection_bound` aus NERVA_Math gelten auch für Wortpositionen.
Ein deterministischer Leser muss für dieselbe Eingabe dasselbe
Zeichen ausgeben. Die beste erreichbare Anzahl korrekter Zeichen
ist daher die Summe der häufigsten Zielzahlen je Eingabe.

Für jede Position einer äußeren Markierung zählt ein Zielzeichen.
Es bezeichnet außerhalb, Beginn oder Fortsetzung einer bestimmten
Rolle. Getrennt untersuchen wir die Kennung einer der beiden
Populationen, das Paar, die drei Vertauschungen, das normalisierte
Einzelwort, seine Nachbarn und den ganzen Satz mit Position. Auch
die erste und die stabile Belegung der beiden Populationen prüfen.
Unbekannte Wörter erhalten für die Gruppensicht dieselbe Kennung.
In der Wortsicht bleiben sie unterscheidbar.

Die Schranke wird für Training und Test getrennt berechnet, jeweils
mit Zugriff auf alle Ziele dieses Ausschnitts. Zusätzliche Angabe für
eine einfache Nachschlagetabelle, die pro Eingabe das häufigste
Trainingszeichen wählt, bei Gleichstand die kleinere Nummer, bei
fehlenden Einträgen „außerhalb“. Erlernte Tabelle und Ausgabe
vor der Auswertung speichern. Kein Abstimmen mit den Testzielen.
Die Wahl des Eingangs ändert die möglichen Tabellengrößen.

Die Grenze betrifft unabhängige Wortentscheidungen. Die echte Anwendung
kombiniert mehrere Hinweise, die Hauptabsicht und eine gemeinsame
Pfadsuche. Ein hoher Grenzwert bedeutet weder guten Transfer noch
einen gültigen Rollenpfad.
