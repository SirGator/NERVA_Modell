# Zusatzversuch zum Schutz alter Kontakte

Vorab festgelegt nach der Messung des Umweltwechsels. Alles wie in
[STABILITY.md](STABILITY.md), neue Starts 26031 bis 26038. Drei
Varianten D, E, F. Keine Information über den Zeitpunkt des Wechsels.

* D entspricht der bisherigen vollständigen Variante.
* E belässt die Regel für den verzögerten Kanal. Für die anderen
  veränderlichen Eingänge wirkt ab drei Bestätigungen eine langsamere
  Abnahme. Bei fehlender Bestätigung nimmt der Zähler ab dieser Höhe
  nur in Blöcken mit nullbasiertem Index durch fünf teilbar ab.
  Kontakte mit mindestens drei Bestätigungen nach der Aktualisierung
  erhalten einen Zusatz von 192, entsprechend drei zusätzlichen
  gemeinsamen Impulsen bei gleichen Randsummen. Schutz ist überwindbar.
* F berechnet dieselben Zähler. Nur der Zusatz von 192 wandert
  zyklisch an einen anderen Kontakt derselben Zelle. Die Zahl der
  Zuschläge stimmt bei gleichem Zustand mit E überein. Nach abweichendem
  Austausch dürfen sich Zähler und Anzahl unterscheiden.

Hauptvergleich E minus D beim Minimum aus alter und neuer
Familienerkennung nach dem Wechsel mit beiden eingefrorenen Auslesen.
Minimum je Netz, danach Mittel über die drei Größen je Start.
E minus F, alte und neue Leistung getrennt sowie die Ausgangsleistung
vor dem Wechsel ergänzen die Auswertung. Eine geringere Einbuße
für sich ist unzureichend, wenn bereits die Ausgangsleistung niedriger
liegt. Die Prüfungen der ersten Reihe bleiben unverändert.
