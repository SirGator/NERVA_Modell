# Lokaler Schutz bestätigter Handlungseffekte

Der technische Versuch variiert ausschließlich die Gewichtsanpassung der vorhandenen Merkmalskontakte auf die lokalen Hemmzellen. Alle Varianten verwenden denselben Graphen, dieselben Ein- und Ausgabefenster und dieselbe Aktionskopie. `init.effect_protection` ist optional und lässt sich mit allen vorhandenen Modi kombinieren. Die Wirksamkeit über viele Zustände und selbst erzeugte Aktionen wird separat gemessen.

| Wert | Kopie mit beobachteter Wirkung | Kopie ohne beobachtete Wirkung |
| --- | --- | --- |
| `standard` | −0,20 | +0,20 |
| `strong_depression` | −0,40 | +0,20 |
| `local_reserve` | −0,20 und eine lokale Schutzreserve bis zum Maximum von drei | Einen gültigen Reservepunkt verbrauchen, sonst +0,20 |

Die Gewichte bleiben im Intervall [0,02; 1,10]. Eine Wirkung zählt, wenn nach einer lokal geöffneten Kopie ein nativer Beobachtungsspike mit strikt mehr als 2.000 µs und weniger als 12.000 µs Abstand eintrifft. Der erste passende Spike liefert den Zeitstempel. Beim ersten erneuten Merkmalseingang ab 12.000 µs nach der Kopie wird das Fenster einmal ausgewertet. Für die Reserve verfällt vorhandener Schutz bei einem Abstand von mindestens 750.000 µs seit dem letzten bestätigten Effekt. Der Verfall prüft den Zeitpunkt der Kopie beim Ausbleiben einer Wirkung und den Zeitpunkt des neuen bestätigten Effekts beim Auffüllen. Höchstens drei weitere wirkungslose Kopien lassen sich so abfangen. Nach weiterem Ausbleiben steigt das Gewicht wieder, sodass eine veränderte Umwelt künftig neu gelernt werden kann.

Die Schutzreserve gehört jeweils einem Merkmalskontakt. Bei gemeinsam aktiven Merkmalen kann denselben Kontakten widersprüchliche Evidenz vorliegen. Je nach Beobachtungsmodus kann ein Beobachtungsspike außerdem unbeteiligte Bewegungen enthalten. Übereinstimmende Zell- und Kontaktbudgets erfassen den zusätzlichen lokalen Zustand der Reserve nicht. Die technischen Prüfungen betreffen Reihenfolge, Wiederholung, Widerspruch, Verfall, umgekehrte Effekte und Gewichtsschranken. Der Explorationstest läuft separat.

## Kausale Probe

`probe` akzeptiert optional `"cut_brakes": true`. Der Diagnosezweig schaltet nur gerichtete Verbindungen von Motorhemmzellen zu intrinsischen Motorzellen ab und löscht bereits gebuchte Übertragungen auf diesen Verbindungen. `brakes` misst weiterhin die Aktivität der Hemmzellen. Der Host gibt das unveränderte Probenformat zurück und verwirft den Diagnosezweig. Das erlaubt den Vergleich des Motorverhaltens bei gleichen Kontextspikes und Lernspuren.

## Technische Reproduktion

Der native Test hält die Motoraktion bei zwei getrennten Kontextpulsen gleich und liefert die gemessene sensorische Folge nur für einen Kontext. Danach prüft er dieselbe lokale Verbindung bei wiederholtem Ausbleiben und erneutem Eintreffen dieser Folge. Die Reserve fing die ersten drei Ausfälle ab. Weitere Ausfälle führten wieder zu Hemmung, und bestätigte Effekte lösten die Hemmung erneut. Nach einem gezielten Eingriff blieben der binär serialisierte Elternzustand und das Protokoll der weiteren Ausführung byteidentisch. Die 60 archivierten A/B-Verläufe und 72 räumlichen Verläufe reproduzierten ihre nativen Ausgaben exakt.

```bash
CARGO_TARGET_DIR="$PWD/target" cargo test --offline --locked --release --manifest-path action_effect/debian_goal_choice/adaptive_motor/Cargo.toml
CARGO_TARGET_DIR="$PWD/target" cargo build --offline --locked --release --manifest-path action_effect/debian_goal_choice/adaptive_motor/Cargo.toml
python3 -B -m action_effect.debian_goal_choice.adaptive_motor.check_effect_protection
```
