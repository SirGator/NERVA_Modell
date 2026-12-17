# LR-0090-G · Gematchte Laufzeitänderungen

Nach Auswertung der Hauptreihe wurde vor diesem
Zusatzlauf die Zahl der veränderten Kontakte als
mögliche Erklärung für den Vorteil der vollständig
umgeordneten Laufzeiten festgehalten. Diese
Zusatzdiagnose verwendet dieselben 24 Netz- und
Reizpaare und den ursprünglichen AESM-Zustand.
Sie ist eine nachgelagerte Kontrolle und keine
weitere unabhängige Bestätigung.

Je Zielzelle behalten beide Kontrollen das gesamte
Multiset vorzeichenbehafteter Laufzeitänderungen
einschließlich der Nullen. Damit stimmen Anzahl
und Beträge der geänderten Kontakte exakt überein.
In der ersten Kontrolle darf die Orientierung einer
Änderung nur innerhalb der beiden physikalischen
Teilpositionen mit gleicher Ursprungslaufzeit
vertauscht werden. In der zweiten Kontrolle werden
die Änderungen unabhängig über alle afferenten
Kontakte derselben Zielzelle verteilt. Die ursprüngliche
Laufzeit plus Änderung muss im zulässigen Bereich
95 bis 565 µs liegen. Falls die per Seed erzeugte
Zuordnung in einer Zielzelle nicht vervollständigt
werden kann, bleiben dort die ursprünglichen
Zuordnungen erhalten und die Fälle werden gezählt.

Der Vergleich verwendet denselben Graphen, Gewichte,
Spikesequenzen und dieselbe gestörte Prüfung wie die
Hauptreihe. Zuordnung, aktive Antworten und die
Zahl anders platzierter Änderungen werden erfasst.
Das archivierte AESM-Ergebnis muss vor dem Vergleich
bitgenau nachgespielt werden. Ein Verteilungsvorteil
bedarf eines positiven gepaarten Intervalls. Die
Kontrollarme bestimmen keine Lern- oder Modellparameter.
