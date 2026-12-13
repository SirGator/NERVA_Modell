# Vorabfestlegung · Allgemeine Zuordnung

Der Vergleich mit Qwen läuft bereits getrennt. Für die eigenen
Modelle sind bisher nur Umfang und Aufteilung der Daten bekannt.

Ein aktives Merkmal erzeugt je einen erregenden und hemmenden
Eingangsimpuls mit getrennter Leitung. Das größte Ausgangspotenzial
entscheidet, ein uneindeutiges Maximum führt zur Enthaltung.
Ereignisse liegen 50 ms auseinander, die Membranzeit ist 300 µs.
Wir verwenden NERVAs Neuronen und Synapsen mit zeitgleicher
zusammengefasster Zustellung. Ein eigener kleiner Ablauf übernimmt
Impulsverteilung, Vergleich und Lehrsignal. Keine Rückpropagation.

Der Unterricht bezeichnet eine der 60 Zielzellen. Deren Differenz d
zum stärksten übrigen Ausgang ergibt eine lokale Korrektur des
konkurrierenden Paares nach der Idee des
[passiv-aggressiven Lernens](https://www.jmlr.org/papers/v7/crammer06a.html).
Bei n aktiven Eingängen erhalten auf der Zielseite alle aktiven
Beiträge den Zuwachs max(0, 1−d)/(2n), auf der Gegenseite den
entsprechenden Abzug. Der Summenstrom hat danach im idealisierten
Modell gegenüber genau diesem Rivalen mindestens Marge eins.
Das sagt noch nichts über alle übrigen Konkurrenten aus.
Eine Kontrolle verändert bei d ≤ 0 beide Seiten um 1/n, sonst
bleiben die Gewichte bestehen. Beide Varianten verwenden eine
vorgegebene Auswahl der stärksten konkurrierenden Zelle.
Sie benötigen den Lehrer und eine Rückmeldung des Zellpaares.
Sie sind keine reine Paar-STDP.

## Wahl auf der Entwicklungsmenge

* Aktive Merkmale sind einmalige Wörter (W), Wörter und
  benachbarte Wortpaare (P), diese plus Buchstabengruppen der
  Längen 3, 4 und 5 innerhalb jedes Wortes mit Randmarken (C)
  sowie diese plus drei getrennte Kopien der Wörter (D).
  Jeweils ein konstanter Eingang. Alle Merkmale außer Wörtern
  und dem konstanten Eingang benötigen zwei Vorkommen in
  verschiedenen Lernzeilen. Nie neue Eingänge aus Testtexten.
* Vergleiche beide Lernschritte nach 1, 3 und 8 Durchläufen
  in denselben per SHA-256 permutierten Folgen mit Start 12821.
  Jeweils Endgewicht und zeitlicher Mittelwert der Gewichte
  nach jeder einzelnen Lektion seit Beginn. Ein zusätzlicher
  Zähler je aktivem Kontakt ermöglicht diese Auslese.
  Hauptverfahren ist die höchste Entwicklungsgenauigkeit, bei
  Gleichstand weniger Durchgänge, danach weniger Eingänge,
  dann Regelname und Ablesung alphabetisch. Vor der ersten
  Testbewertung Modell, Gewichte und Testprognosen versiegeln.
  Die unabhängige Wortkontrolle ist multinomiales Naive Bayes
  mit binären Wortvorkommen, geglätteten Klassen und Merkmalen
  (jeweils +1). Eine zusätzliche Kontrolle verwendet dieselben
  Merkmalsmengen wie das gewählte Netz.
* Gegenüberstellung des besten Verfahrens und der vorab
  definierten reinen Wortvariante mit acht Durchläufen,
  Margenregel und Mittelung. Erfolgsmaß und Trennung folgen
  [LANGUAGE.md](LANGUAGE.md). Erst anschließend dürfen Fehler
  und Zusatzvarianten auf Prüfdaten betrachtet werden.
