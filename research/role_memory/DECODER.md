# Zusatzkontrolle zur Ausgaberegel der Referenz

Die 1 839 Treffer der gemischten NERVA-Variante und 1 848
Treffer des zweiten GELECTRA-Laufs sind bekannt. Der Vergleich
ist nachträglich. Die bisherige Referenz wählt pro Wort den
höchsten Ausgang und behandelt verwaiste Fortsetzungen als
neue Anfänge. Die NERVA-Kombination darf über eine ganze
zulässige Folge maximieren und den Ausgang ohne Rolle
verschieben. Wie stark beeinflusst diese Wahl den Vergleich?

* Beide eingefrorenen GELECTRA-Zustände noch einmal laden.
  Die Ausgabe mit lokaler Wahl muss für jeden gespeicherten
  Testfall einschließlich der Absicht exakt reproduziert werden.
* Die Absicht des auf der Entwicklung stärkeren zweiten
  Zustands bleibt fest. Gleiche Grammatik wie in der
  NERVA-Kombination, ohne trainierte Übergangsgewichte.
  Den zweiten Rollenleser allein bei Verschiebung null ausweisen.
* Unterschiede der Skalen berücksichtigen. Pro GELECTRA-Leser
  alle Wortwerte durch den Median des Abstands zwischen
  erstem und zweitem Ausgang auf der Entwicklung teilen.
  Wie bei NERVA 25 Einstellungen. Der Anteil des ersten
  GELECTRA-Laufs an den Wortwerten ist 0, 0,25, 0,5, 0,75 oder 1.
  Zum Kanal ohne Markierung kommt −0,25, −0,125, 0, 0,125
  oder 0,25. Auswahl nach vollständigen Entwicklungstreffern,
  dann nach kleinerem Betrag der Verschiebung, kleinerem
  Anteil des ersten Laufs, kleinerer Verschiebung.
  Zusätzlich die Wahl ohne Beimischung ausweisen.
  Die ursprüngliche lokale Wahl des zweiten Laufs behalten,
  falls sie mindestens so gut wie die neue Auswahl abschneidet.
* Die Entscheidung vor Anwendung auf die Testwerte speichern.
  Die gleiche Auswertung mit den gruppierten Intervallen wie
  bisher. Auswahl und Vergleich sind explorativ. Das ist eine
  Sensitivitätsprüfung der Ausgaberegel. Rechneraufwand, Parameter,
  Vortraining und die Einheiten der inneren Signale bleiben verschieden.
