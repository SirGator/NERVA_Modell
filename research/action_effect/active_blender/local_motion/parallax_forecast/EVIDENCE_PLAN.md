# Fehlende und widersprechende Feldmeldungen beim lokalen Lernen

Der bisherige Kohortenversuch zeigte einen Ort mit bestätigten und
ausbleibenden Meldungen zum gleichen Kandidaten. Der Folgeversuch prüft,
ob seine lokale Änderung fehlende Beobachtung von belegtem Widerspruch
unterscheiden kann. Ausgangspunkt ist `eb966f6c1f1a9bde581af10491d3979df7e1a107`.
Die bisherigen Lern-, Feld- und Quorumsparameter bleiben fest. Die bereits
ausgewerteten Kameraaufnahmen dienen hier ausschließlich der explorativen
Diagnose.

Jeder der vier Versatzkandidaten eines Felds behält seinen bisherigen
positiven Beobachtungskontakt. Drei neue feste Kontakte melden die tatsächlich
angekommenen Spikes der anderen drei lokalen Lehrer. Diese Kontakte tragen
keinen Membranstrom und lösen die lokale Empfangsregel aus. Jeder verglichene
Arm besitzt dieselben Zellen und neuen Kontakte. Eine ausbleibende Meldung
liefert kein positives oder negatives Ersatzsignal.

| Empfangene unterschiedliche Lehrer im lokalen Fenster | `three_state` | `negative_on_absence` | `confirm_only` |
| --- | --- | --- | --- |
| Nur der passende Lehrer | +0,030 | +0,030 | +0,030 |
| Genau ein anderer Lehrer | −0,022 | −0,022 | 0 |
| Keine Meldung | 0 | −0,022 | 0 |
| Mehrere Lehrer | 0 | +0,030 bei passendem Lehrer, sonst −0,022 | +0,030 bei passendem Lehrer, sonst 0 |

Gleichzeitige Meldungen werden über ihre unterschiedlichen Kontaktidentitäten
gezählt. Mehrere Spikes desselben Lehrers sind ein Lehrer. Die Regel beobachtet
das bisherige strikte 20-ms-Fenster und verbucht die abgeschlossene Erfahrung
erst bei der nächsten Ankunft am selben Kandidatenkontakt. Alle Arme verwenden
dieselbe Auslaufdämpfung und Gewichtsschranke `[0,1]` des Kerns. Eingefrorene
Kontrollen hören dieselben nativen Ereignisse ohne Gewichtsänderungen.

Vor Kameradaten muss ein kleiner Rust-Graph die Lernwirkung durch tatsächlich
zugestellte Kontaktspikes zeigen. Mindestens gehören dazu passende Meldung,
Widerspruch, Stille sowie Konflikte mit und ohne passenden Lehrer. Derselbe
Kandidat wird nach Ablauf erneut ausgelöst. Eine nach Frist eintreffende
Meldung darf die alte Erfahrung nicht verändern. Im Kohortenexperiment
bleiben die frühere Feldeingabe, das blind gelesene Vorhersagefenster, die
späte sensorische Antwort und die Messregeln erhalten. Wir berichten
zusätzlich echte Einzelbestätigungen, Widersprüche, stille Fenster,
Konflikte und Mehrfachrouten. Vergleichsarmspezifische Anpassung und die
Verwendung von Zielbezeichnungen sind ausgeschlossen.

Diese optionale Versuchsregel verwendet keinen eigenen Checkpoint. Aufträge
ohne Versuchsregel behalten das bisherige Checkpoint- und Ausgabeformat.
