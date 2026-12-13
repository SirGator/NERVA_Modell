# Vorabfestlegung zum zweiten Blick

Dieser Zusatzversuch folgt auf die Messung des Lernzustands.
Die beiden Schriften waren dabei jeweils durchgehend dieselben.
Der gemeinsame Leser bewahrte die erste Schrift, bezahlte das
aber mit schlechterer Genauigkeit in der zweiten. Kann eine
gelehrte Aufteilung der Arbeit zwischen zwei Lesern helfen?
Nützt es, beim Widerspruch gezielt ein Bild neu aufzunehmen?
Die Ideen kommen aus Arbeiten zu [spezialisierten
Lesern](https://pubmed.ncbi.nlm.nih.gov/31141872/) und zur
[aktiven Auswahl visueller Information](https://arxiv.org/abs/1406.6247).
Die Wahl des zweiten Blicks ist hier eine vorgegebene Regel.

## Festgelegter Ablauf

* 60 weitere zufällige Folgen mit jeweils drei Aufträgen in
  beiden Schriften. Die 360 Aufgaben werden gemischt, Zufallsstart
  9901. Pro Zeichen unabhängige Versätze in x aus −12, −8, 8, 12
  und in y aus −10, −7, 7, 10. Darunter sind neue Zwischenlagen.
  100 000 Zellen je Ring mit Startwert 991 für den Hauptweg und
  992 für den Weg des zweiten Blicks. Beide Ringe behalten ihren
  Zustand über den ganzen Lauf. Die zweite Kamera und ihr Ring
  werden ausschließlich bei einer Anforderung weitergeschaltet.
  Die Arbeitsplätze altern relativ zum Hauptstrom.
* Zwei Leser aus der ersten und aus der zweiten Unterrichtsphase,
  mit den eingefrorenen Gewichten `initial` und `only8`. Ein
  zusätzlicher linearer Leser lernt an denselben Aktivitäten
  die Zugehörigkeit zu einer Unterrichtsphase. Ziel für sichtbare
  Eingänge −1 und +1, für leere Eingänge 0. Gewichtung je Phase
  nach Zahl der Durchläufe, Faktor 4,5 für den zweiten Block.
  Er erhält keine Kennung beim Einsatz. Ein positiver Wert wählt
  den zweiten Leser, alle übrigen Werte den ersten.
* Der Eingang für die Wahl und alle Projektionen besteht aus
  den Kernimpulsen. Weicht die geschätzte Klasse des gewählten
  Lesers von der Klasse des gemeinsamen Lesers `retain8` ab,
  fordert der aktive Weg einen zweiten Blick an. Das ist auch
  bei einem ungültigen Auftrag möglich. Nur zur Aufnahme wird
  der helle Bildbereich durch die Kamera neu zentriert. Die
  zweite Aufnahme wird über denselben gelernten Wähler separat
  ausgewertet. Sie ersetzt die erste Entscheidung vor dem
  Schreiben. Ein Bild der Hauptkamera ergibt weiterhin genau
  einen möglichen Schreib- oder Ausgabeschritt.
* Kontrollen auf demselben Hauptstrom sind der gemeinsame Leser,
  der jeweils gewählte Spezialist ohne Nachschauen und der direkte
  Rezeptorleser mit erhaltenem Lernzustand. Zwei weitere
  Kameraläufe mit gleichem Zusatzbudget prüfen dieselben Stellen
  ohne Zentrierung sowie gleich viele zufällige Stellen mit
  Zentrierung. Die Zufallswahl erfolgt im Nachlauf ohne Zielwerte
  aus allen Fenstern, in denen mindestens einer der beiden
  Hauptwege eine sichtbare Klasse erkennt. Startwert 9902.
* Maß ist die vollständig richtige Aufgabe einschließlich
  verlangter Stille, getrennt nach Schrift und gemittelt.
  Gepaarte Intervalle werden mit 2 000 Ziehungen über die
  60 Folgen bestimmt, Zufallsstart 9903. Jeder Vergleich umfasst
  beide Schriften und alle drei Aufträge. Zusätzlich werden Zahl
  der Zweitansichten und Güte der Schriftwahl je Zeichen gemessen.
  Die Versuche zeigen die Kosten in Bildern, ohne Annahme eines
  Echtzeitbetriebs. Die jeweils wirksamere Methode wird erst
  nach der Auswertung benannt.
