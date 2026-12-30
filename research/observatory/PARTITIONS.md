# Lassen sich aufgeteilte Netze ohne Veränderung ihrer Entwicklung fortsetzen?

Der reguläre Desktop-Beobachter erzeugte in **52 von 52 Paaren**
denselben Endzustand mit und ohne drei Prozessneustarts. Die
verglichenen Modellstände waren bytegleich. In allen 1.040
Fensterpaaren stimmten die ausgegebenen neuronalen Messwerte und
Aktionen überein. Das ist eine technische Voraussetzung für die
[Langzeitreihe](../SENSORY_LANGZEITFORSCHUNG_GOAL.md).

[Modell und Checkpoints](../../Modell/README.md#neuronalen-zustand-direkt-fortsetzen) ·
[Bedienung](README.md#hemisphären-und-gewebe-im-desktop-beobachter) ·
[Prüfprogramm](partition_replay.py) · [Prüfsummen und Zählwerte](partition-replay.json.gz) ·
[Tests](test_partitions.py)

## Wie wir die Fortsetzung geprüft haben

Der Versuch verwendet einen Startwert (32024), das kortikale und
das hippocampale Profil, zwei Sensorauflösungen und je 13
Anfangskonfigurationen der 256 Kernzellen.

- Die räumliche Referenz und die gemischte Aufteilung in 1, 2, 3,
  4, 6, 8 und 16 Teile.
- Vier gleich große Teile mit jeweils vier Schichten oder Gruppen.
- Eine ungleiche Aufteilung mit 96, 64, 48 und 48 Zellen und vier
  Schichten je Teil.
- Die räumliche Referenz und vier Teile mit Zellgruppen zusätzlich
  mit fester Topologie bei weiterhin lernfähigen Gewichten.

Alle Netze erhalten 20-mal das [erste archivierte VGA-Bild](../sensory_model/results/visual-frame.ppm.xz).
Das entspricht einer Sekunde neuronaler Zeit je Verlauf.
Helligkeitsanpassung, getrennte Desktop-Motorik, Richtungs- und
Tastenregulation sind eingeschaltet. Ein Kontrollzwilling prüft für
jedes Fenster, ob die Beobachtung selbst den Modellzustand verändert.

Ein Durchgang bleibt im selben Prozess. Der zweite speichert und
lädt das Netz nach Fenster 7, 8 und 13 jeweils in einem neuen
Beobachterprozess. Bei der ersten Kontrolle mit 16 × 16 Sensoren
lag die einzige Ausgabe im achten Fenster. Deshalb haben wir diesen
Zeitpunkt zusätzlich zu 7 und 13 gewählt. Die Auswahl der Zeitpunkte
ist eine technische Belastungsprobe.

Der Test führt die ausgewählten Motorkanäle als simulierte
Aktionskopie im nächsten Fenster zurück. An den drei Grenzen
speichert er die letzte Ausgabe separat, prüft die zugehörige
Modelldatei und lädt die Rückmeldung anhand des Prüfstands und der
Tastaturbelegung neu. Es werden keine Geräte angesteuert. Das
Bild ändert sich durch die Ausgabe nicht.

Das Hostprogramm prüft die Zuordnung der Zellkennungen bei jedem
Start anhand von Startwert, Zellzahlen und Sensorbelegung. Der
Beobachter selbst verwirft widersprüchliche Einstellungen beim
Laden. Bei gewachsenen Netzen bleibt die tatsächliche Verschaltung
erhalten. Alte, inzwischen abgebaute Kontakte werden beim Laden
nicht wieder angelegt.

## Ergebnisse und Grenzen

Die Tabelle zählt jeden der beiden identischen Verläufe pro Paar
nur einmal. Jede Zeile umfasst 13 Konfigurationen zu je 20 Fenstern.
Ausgabefenster enthalten mindestens eine gewählte Taste oder einen
Zeigerkanal. Bei einer offenen Aktionskopie war im letzten Fenster
vor dem Neustart mindestens ein Kanal ausgewählt.

| Sensor | Profil | Fenster mit Ausgabe | Grenzen mit offener Aktionskopie | Neue Kontakte | Abgebaute Kontakte |
|---|---|---:|---:|---:|---:|
| 16 × 16 | kortikal | 13/260 | 13/39 | 66 | 9.031 |
| 16 × 16 | hippocampal | 13/260 | 13/39 | 43 | 9.031 |
| 64 × 64 | kortikal | 260/260 | 39/39 | 3.510 | 7.974 |
| 64 × 64 | hippocampal | 260/260 | 39/39 | 2.031 | 8.718 |

In allen 44 Varianten mit freier Entwicklung waren sowohl Wachstum
als auch Abbau messbar. In allen acht Varianten mit fester Topologie
blieben die Kontaktzahlen unverändert und es trat kein einziges
Strukturereignis auf. Insgesamt hatten 104 von 156 Neustarts eine
offene Aktionskopie.

Bei diesem Bild und Startwert hing die Zahl der Ausgabefenster
stark von der Sensorauflösung ab. Mit der Auflösung ändern sich
zugleich die Zahl der Eingangszellen und deren Projektionen. Für
die Architekturvergleiche der Langzeitreihe sollten diese Bedingungen
innerhalb jedes Paars gleich bleiben. Viele aktive Fenster allein
sagen nichts über die Nützlichkeit der Handlungen aus.

Die Prüfsummen beziehen sich auf die gespeicherten Endzustände und
auf den Anfangskopf mit allen ausgegebenen Fensterdaten außer der
variablen Rechendauer `model_us`. Die Beobachtung kann große
Ereignislisten begrenzen. Daher werden zusätzlich die vollständigen
Enddateien im Versuch direkt verglichen. Das Archiv enthält die
kompakten Nachweise. Die temporären Modelle bleiben außerhalb des
Repositorys.

Die Messung verwendet den echten Beobachter auf einem aufgezeichneten
Bild. Für eine durchgehende VM-Linie sind die Wiederherstellung
des Gastes, seiner Geräte und seiner laufenden Programme sowie der
Abgleich der ersten neuen Aktion nach der Wiederaufnahme noch
gesondert nachzuweisen. Die [288 kurzen VGA-Sitzungen](../sensory_model/visual_growth.md)
prüfen den Kontaktumbau mit wirklichen Geräteausgaben in eigenen Gästen.

## Erneut prüfen

Die folgenden Befehle beginnen in `NERVA_Modell/research`. Der
letzte Aufruf führt die vollständige Gegenprobe mit neu erzeugten
Modellständen aus. Er prüft sämtliche gespeicherten Werte und
meldet die Gleichheit der ausführbaren Datei getrennt. Für die
Fortsetzung einer existierenden Hauptlinie ist die ursprüngliche
ausführbare Datei aufzubewahren.

```bash
python3 -B -S -m sensory_model.build --offline --test --observer
export NERVA_OBSERVER_BINARY="$PWD/target/desktop-observer/release/examples/observe"
export NERVA_INTERVENE_BINARY="$PWD/target/desktop-observer/release/examples/intervene"
python3 -B -m unittest observatory.test_partitions observatory.test_native
python3 -B -m observatory.partition_replay --jobs 4 --check
```
