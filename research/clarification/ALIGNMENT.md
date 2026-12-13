# Zusatzprüfung · Gehört die Antwort zur ersten Äußerung?

Die Abstandsregel erreicht bei 406 Anfragen im ersten Versuch
1 681 richtige Entscheidungen statt 1 602. Die feste zyklische
Vertauschung senkt die Trefferzahl auf 1 497. Diese Zahlen sind
bekannt. Der folgende Versuch ist eine nachträgliche Diagnose
auf demselben Material. Alle weiteren Zuordnungen sind künstlich.
Es werden weder reale Antwortfehler von Menschen noch ihre
Häufigkeiten geschätzt.

## Lernsignal und Kontrollen

Aus den 8 144 Paaren der Lernmenge werden **ohne Absichtskategorien**
Verbindungen zwischen Wortkanälen der frühen und späten Äußerung
gebildet. Je ein Impuls pro verschiedenem Wort und Seite. Für
jede einmal gemeinsam aktive Verbindung werden die Koinzidenzen
gezählt. Nach dem Unterricht wird der erregende Beitrag auf
max(0, gemeinsame Anzahl − Anzahl links × Anzahl rechts / Paarzahl)
geteilt durch die Wurzel aus (Anzahl links + 2) × (Anzahl rechts + 2)
gesetzt. Das ist eine eigene Zuordnungsregel mit expliziter
Normierung und Korrektur für die gemeinsame Grundhäufigkeit.
Sie ist durch die [Wortzuordnung in parallelen Texten](https://arxiv.org/abs/cmp-lg/9805006)
motiviert. Je Wort auf beiden Seiten trägt nur der höchste aktive
Kontakt bei. Die Summe beider Richtungen wird durch die Gesamtzahl
der Wortkanäle beider Seiten geteilt. Unbekannte Wörter zählen
im Nenner. Die Idee des jeweils besten Gegenstücks ist auch
aus [BERTScore](https://arxiv.org/abs/1904.09675) bekannt. Hier
werden keinerlei vortrainierte Worteinbettungen eingesetzt.

Kontrollen sind der Dice-Wert gemeinsamer Wörter, der Dice-Wert
gemeinsamer Buchstabengruppen der Längen 3 bis 5, der Kosinus
beider NERVA-Ausgangsvektoren, dieselbe Wortverknüpfung nach
zyklischer Vertauschung des Unterrichts mit Präfix 13004 sowie
der Mittelwert aus Wortverknüpfung und Buchstabengruppen.
Wahl der Schwelle pro Verfahren am unteren 5-%-Quantil der
korrekten Paarungen der **272 auf Entwicklung gewählten**
Abstandsfragen. Akzeptiert wird bereits Gleichheit. Ein
verworfener Hinweis belässt die erste Entscheidung. Alle
abgerufenen Hinweise zählen zum Aufwand.

## Störung und Auswertung

* Bei den festen 406 Prüfentscheidungen der Abstandsregel die
  ungestörte und die ursprüngliche vertauschte Folge prüfen.
  Hauptvergleich ist der verbleibende Verlust gegenüber der
  ersten Wahl bei Vertauschung sowie die Zahl der zu Recht
  verbesserten und unnötig verlorenen Treffer unter echten Paaren.
* Zusätzliche 32 zufällige zyklische Verschiebungen in Reihenfolge
  der SHA-256-Werte mit Präfixen 13011 bis 13042. Berichte
  Mittelwert und Spannweite, separat je Verfahren. Auf Entwicklung
  dieselbe Rechnung, mit Präfixen 13051 bis 13082. Die im Werkzeug
  verwendete Kontrolle maximiert auf Entwicklung den mittleren
  Trefferstand aus 80 Prozent richtigen Paarungen und 20 Prozent
  Vertauschungen, einschließlich der Kontrolle ohne Zurückweisen.
  Gleichstände entscheidet die feste Reihenfolge im Programm.
  Die angenommene Beimischung ist eine Versuchsentscheidung.
* Schwierigere Kontrolle ausschließlich anhand der zweiten Texte.
  Zu jedem zweiten Text wird der andere zweite Text mit dem
  höchsten Dice-Wert gemeinsamer Buchstabengruppen gewählt,
  bei Gleichstand der erste. Er kann zufällig die gleiche Absicht
  haben. Weder bei der Wahl noch beim Abweisen des Textes
  werden Prüfziele verwendet. Die Fragen bleiben fest.
* Kein Verfahren darf die gespeicherte Zuordnung aufgrund einer
  automatischen Antwort dauerhaft ändern. Für einen bleibenden
  Eintrag ist eine eigene ausdrückliche Korrektur erforderlich.
