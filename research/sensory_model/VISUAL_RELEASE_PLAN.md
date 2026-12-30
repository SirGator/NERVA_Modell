# Trägt die kurzfristige Freisetzung den Unterschied bei gleichen Gewichten?

Im [Versuch mit dem regulären Sehmodell](visual_placement.md)
blieben im hippocampalen Profil nach Wiederherstellung der
Ausgangsgewichte bei 219 von 1.152 Bildern nach 100 ms Unterschiede
in den Kernimpulsen. Nach einer Sekunde blieb einer. Diese
Beobachtung begründet die Frage. Wir verwenden dafür dieselben
24 Starts 31620 bis 31643 und dieselben Bilder. Das ist eine
gezielte Untersuchung der beobachteten Fälle.

[Die innere Verschaltung](../../Modell/src/model/topology.rs)
verwendet im hippocampalen Profil an einigen erregenden
Kontakten ein [Freisetzungsprofil](../../Modell/src/model/area.rs).
Wie viel beim nächsten Impuls übertragen wird, hängt dort von
den vorherigen Impulsen der Quelle ab. Beim kortikalen Profil
sollte es solche Kontakte in diesem Aufbau nicht geben.

## Eine einzelne Änderung

Nach 48 Bildern und zwei schwarzen Fenstern kopieren wir jeden
der folgenden Zustände und stoppen die Gewichtsänderungen.

* Gleich lange geübt ohne Gewichtslernen.
* Gelernt, anschließend alle Gewichte auf die jeweils
  ursprünglichen Werte zurückgesetzt.
* Gelernt, alle Gewichte beibehalten.

Auf einer zweiten Kopie jedes Zustands setzen wir ausschließlich
an den Kontakten mit einem Kurzzeitprofil die verfügbaren
Ressourcen und die Ausnutzung auf den Startwert zurück und
löschen den Zeitpunkt der letzten Freisetzung. Die bisherigen
Profilparameter bleiben erhalten. Die nächste Freisetzung
folgt derselben Dynamik. Im kortikalen Profil dient die leere
Änderung als Kontrolle. Wir prüfen die Kontakte vor und nach
dem Eingriff und archivieren die betroffenen Zustände.
Alle früher gemessenen Varianten müssen sich mit den Ergebnissen
des ersten Versuchs genau reproduzieren lassen.

Wir zeigen wieder die 48 Prüfzeichen und ein zusätzliches
schwarzes Bild nach 100 ms, einer und fünf Sekunden auf jeweils
eigenen Kopien. Für die Pause, Sensoraktivität, Motorik und
Tastenauswahl gelten die [bisherigen Kontrollen](VISUAL_PLACEMENT_PLAN.md).

## Entscheidung vor dem neuen Lauf

Der Hauptvergleich betrifft bei 100 ms die Kopie mit
zurückgesetzten Gewichten und die Kontrolle ohne Gewichtslernen.
Wir setzen den Kurzzeitzustand auf **beiden** Seiten zurück.
Als Hinweis auf einen wesentlichen Beitrag verlangen wir
mindestens eine Halbierung der 219 unterschiedlichen
Kernimpulsfolgen und einen Rückgang auf mindestens 16 der
24 Starts. Wir zählen verschwundene, weiterhin bestehende
und neu hinzugekommene Unterschiede getrennt. Auch ein
Ausbleiben des Rückgangs wird berichtet.

Das kortikale Profil muss in jeder Variante genau dieselben
beobachteten Reaktionen wie vor der leeren Änderung zeigen.
Zusätzlich berichten wir, wie oft der Eingriff eine Seite für
sich verändert und welche Unterschiede bei erhaltenen Gewichten
sowie nach längerer Pause verbleiben. Der Eingriff erfasst
Ressourcen und Ausnutzung gemeinsam. Aus den Tasten lässt
sich hier keine erfolgreiche Lösung einer Aufgabe ableiten.
