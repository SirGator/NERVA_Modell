# Nächste Experimente nach LR-0083

Planungsstand, keine bereits erzielten Ergebnisse. Die Nummern
LR-0084 bis LR-0088 bleiben Vorschläge. Der [bisherige Befund](LINK_ROBUSTNESS.md)
betrifft drei getrennt vorgeführte Übergänge. Weiterhin gelten feste
Zellorte, lokales Lernen und dieselben Ausgangszustände aller Kopien.

## Zuerst die Ursache der Mitaktivierung isolieren

Die Zelle, die für eine falsche Antwort mitfeuert, kann zugleich eine
wichtige Quelle für eine andere Erfahrung sein. Eine pauschal stärkere
Hemmung hat in [LR-0082](overlap_learning/README.md) den Erwerb nicht
abgesichert. Im [Eingriff](dense_transfer/REENTRY.md) half ein Austausch
der zusätzlichen Quellen bei konstanter Anzahl und Polarität.
Ausgangsgrad, Gewicht und Zielwahl sind mögliche Ursachen.

1. Vor dem nächsten Lauf kumulierte **ausgehende** Beträge je Quelle
   am Ende des Lernens protokollieren. Jede Messung bleibt extern.
   Nach der Kalibrierung zwei disjunkte Serien mit mindestens sechs
   Netzstarts und vier Belegungen reservieren. Keine Wiederverwendung
   der Diagnosesitzungen als Bestätigung.
2. Dieselbe Y-Welle auf identischen Ruhekopien wiedergeben. Vergleichen
   mit unveränderter Kette, tatsächlich aktiver Teilmenge des
   vorgesehenen Y und Ersatzquellen gleicher Polarität, Anzahl,
   Ausgangsgrade und Betragssummen. Mindestens acht vorab gezogene
   Ersatzmengen pro Fall. Pro Polarität maximal fünf Prozent Abweichung
   bei summiertem Grad und Betrag. Keine Wahl durch spätere Aktivität
   oder Treffer. Bei fehlender Übereinstimmung den Fall kennzeichnen
   und zusätzlich ungematcht berichten. Ziehungen innerhalb eines
   Falls zuerst mitteln.
3. Hypothese für den Vergleich der Ersatzmenge mit den beobachteten
   Zusätzen. Der Vorteil bei Z bleibt bei mindestens zehn Punkten mit
   positiver unterer gepaarter 95-%-Grenze in beiden Serien. Bleibt
   er aus, als Nächstes die Rolle der Ausgangsstärke isolieren.
   Andernfalls prüfen, ob sich erregende Kontakte auf dieselben
   Empfänger konzentrieren. Keine Klassenzugehörigkeit im Organismus.
4. Erst danach die vorhandene lokale synaptische Konkurrenz gegen
   Kurzzeitdepression, reine Paarregel, Einfrieren, Durchmischung und
   angeglichene Aktivität testen. Neue Parameter nur auf separaten
   Piloten wählen. Ein Kandidat muss die strenge vollständige Kette
   bei vier gemeinsamen Stellen um mindestens zehn Punkte verbessern
   und in der disjunkten Kontrolle höchstens fünf Punkte verlieren.
   Stille und Sättigung separat messen. Gefordert sind auch der
   weitere Erhalt der Direktbindungen und eine Replikation mit
   gestreuten Leitungszeiten. Eine von außen bereinigte Welle zählt
   hier niemals als Erfolg.

## Danach die Komplexität steigern

| Geplante Reihe | Versuchsaufbau und Entscheidung |
|---|---|
| LR-0084 · Tiefe | Zuerst zwei, vier und acht getrennt erlebte Bindungen, dann 16 und 32. Kontrollieren, ob Gruppengröße, Zellen und Messdauer alle Stufen zulassen. Für 32 Übergänge à 1,5 ms sind nach dem Hinweis bereits 48 ms bis zur letzten Antwort nötig. Pro Stufe den ersten Fehler, alle Direktantworten und die gemeinsame Schnittmenge messen. Gezielte und gleich starke fremde Sperren auf Kopien, Umgehungen und Einzelabrufe vergleichen. Danach Verzweigung, Zusammenführung und Rekurrenz mit vertauschten Bindungen. |
| LR-0085 · Kontext | Auf identisches X nach zwei verschiedenen vorangegangenen Pulsmustern unterschiedliche Nachfolger lernen. Gleichzeitig präsentierten Kontext, vorausgehenden Kontext, Kontextverlust nach Pause und vertauschte Paarungen trennen. Beide Richtungen müssen bei denselben Eingaben umkehrbar sein. Kein Kontextfeld in der Lernregel. |
| LR-0086 · Dauer | 10 und 60 s, dann 10 min, 1 h und nach Kostenprüfung 24 h. Ruhende, weiterlernende, wiederholende und widersprüchliche Erfahrungen mit Hintergrund vergleichen. Prüfen, ob die identischen alten Zuordnungen gemeinsam mit den neuen abrufbar bleiben. Leere Ereigniswarteschlangen ohne laufende Zerfallsprozesse sind nur eine technische Speicherprüfung. |
| LR-0087 · Regionale Integration | Weiche Felder für Dichte und Hemmung. Erst gleiche Zellzahl und gleiches Synapsenbudget, dann zusätzlicher Zuwachs an anderer Stelle als Kontrolle. Rückwege und lokale Sperren nach Kontaktzahl, Stärke, Verzögerung und Polarität abgleichen. Funktion aus Interventionen bestimmen. |
| LR-0088 · Debian | Neue Aufnahmen und tatsächlich neue Bildinhalte getrennt prüfen. Zunächst Veränderungen und ähnliche Zeichen, später Tastendruck und Wirkung. Kein autonomer Browserbetrieb vor bestätigter Wahrnehmung und Handlungsauswahl. |

## Anschluss an die vorhandene Debian-Umgebung

Die Bestandsaufnahme war rein lesend. Der persistente Gast blieb
unverändert. Für eine spätere Übertragung bieten sich folgende
vorhandene Versuchswege an.

* [Offline-Kopie und Vorprüfung](selective_vm/capture.py) zum
  Wiederanlaufen einer getrennten, netzlosen Testumgebung.
* [Bildvarianten](generalization/debian.py) und
  [zusätzliche Zeichen](fixed_vision/capture.py) für getrennte
  Lern- und Prüfaufnahmen. Der Inhalt eines Bildes darf keine
  vorbereitete Reizgruppen-ID liefern.
* [Fortgesetzte Wahrnehmung](sensory_field/online.py) als historische
  Vergleichsbedingung. Die dort festgelegten Auslesepopulationen
  bleiben eine Kontrollarchitektur. Der Anschluss des neuen Gewebes
  an RGB und physische Aktionen ist offen.
* [Der ältere Beobachter](intrinsic/debian_view_learning.py) erlaubt
  Fortsetzung, Konflikttests und Replay. Für die neue Architektur
  gemeinsam prüfbare Zustände von Gast, neuronaler Ereigniswarteschlange,
  Rezeptoren und Zufallsströmen sichern. Zeitlich geordnete Ereignisse
  mit Herkunft Mensch, Organismus oder Umgebung kennzeichnen.

Ein späterer lokaler Messenger soll nur Eingaben und Ausgaben vermitteln.
Manuelle Übernahme muss die Ausgabe des Organismus unterbrechen können.
Beobachtung bleibt lesend. Netzwerkisolation, Ressourcenlimits und
wiederherstellbare Checkpoints sind vor Dauerversuchen praktisch zu
prüfen. Die Versuche dieser Reihe haben diese Schnittstellen nicht
in Betrieb genommen.
