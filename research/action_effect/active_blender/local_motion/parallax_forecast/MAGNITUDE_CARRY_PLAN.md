# Fester lokaler Betragstransport mit gelerntem Bewegungszeichen

Der Vergleich prüft, ob der feste Betrag des vorangegangenen Versatzes
für die neue Richtung nutzbar bleibt. Die native Erwerbsregel und ihre
lokalen Bestätigungen bleiben gleich. Ein Relais je Feld, signierter
Vorgängerklasse und Richtung vereinigt die zwei gelernten
Folgebetragswege derselben Richtung. Es aktiviert nur diejenigen
B-geankerten Träger, deren Folgebetrag gleich ihrem eigenen früheren
Versatzbetrag ist. Alle Kontakte und Orte gehören zum lokalen Feld.
Beide Richtungen stehen symmetrisch bereit. Weder der Host noch die
Schaltung erhalten einen Hinweis auf Rückkehr, Tiefe oder Bildinhalt.

Die optionale Konfiguration `magnitude_relay: "carry"` verbindet die
Ausgabe der Richtungsrelais mit diesen Trägern. Die anatomisch genaue
Kontrolle `"sham"` reserviert alle neuen Zellen und Kontakte, belässt
die Träger jedoch an den bisherigen gelernten Betragspfaden. Beide
Arme verwenden denselben festen Zeitversatz von 100 µs bis zum Träger.
Ein deaktivierter Pfad bleibt anatomisch vorhanden. Ohne das Feld
wird die frühere Variante verwendet. Der Versuch gilt für die normale
Kohorte mit der etablierten lokalen Evidenzregel. Er verändert den
motorischen Sitzungsmodus und die Checkpointformate nicht.

Der synthetische Test zeigt richtige und umgekehrte Richtung nach
gleichem Präfix, Stille nach Schnitt der Motorkopie und keine
Vorhersage ohne Erwerbsbestätigung. Bei ungleichen Beträgen dient ein
unverändertes Präfix mit zwei real beobachteten Folgegrößen als
konkrete Negativkontrolle. Das Carry-Relais soll dort weiterhin den
vorherigen Betrag senden. Ein Verlust an Größenanpassung ist eine
messbare Grenze des festen Transports.

Die sechs bereits ausgewerteten Innenraumpaare dienen zur explorativen
Wiederholung. Wir wenden die festgelegten Auslesekriterien unverändert
an. Trennschärfe heißt mindestens fünf von sechs richtige Vorzeichen
je Richtung und mindestens fünf korrekt gepaarte Zeichenwechsel.
Ein Transfergewinn verlangt mindestens vier von sechs gemeinsame
Treffer in Zeichen und Feldordnung je Klasse und einen höheren Wert
als im budgetgleichen Sham. Eingefrorener Erwerb und ein
Bestätigungsschnitt kontrollieren die gelernte Richtungsinformation.
Verglichen werden zusätzlich frühe Trägerphasen, Mehrfachrouten und
tatsächliches spätes Erkennen. Der Auswertungsstand und das Korpus
bleiben wie im [Innenraumbericht](https://github.com/SirGator/NERVA_Modell/blob/579c95fb85d801a963b9c462c5174cde5864166c/research/action_effect/active_blender/debian_viewport/parallax/step_confirmation/INTERIOR.md).
Neue Szenen werden für diesen Mechanismus nicht ausgewertet.

Das Experiment prüft festen Betragstransport unter gleich großen
realen Kamerabewegungen. Ein gelernter Folgebetrag und eine
Rekonstruktion des dritten Bildes wären gesonderte Nachweise.
