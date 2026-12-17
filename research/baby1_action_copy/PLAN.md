# Baby-1 · Ausgeführte Handlung und visuelle Rückmeldung

LR-0090-H zeigte den Abruf gelernter Handlungswirkungen in einer
Miniwelt bei technisch ausgelösten Handlungen. Der kontextabhängige
Abruf verfehlte sein Kriterium. Dieser Versuch prüft, ob die Quittung
eines real ausgegebenen Kommandos im nativen Baby-1 messbar zur
Verarbeitung realer Folgebilder und zur freien Aktionswahl beiträgt.

## Versuchsaufbau

Jede Sitzung startet einen eigenen isolierten Debian-Gast mit realer
HID-Interaktion und 1280×800 RGB. Die bekannten Farb- und Formzustände
werden mit frischen Aufnahmen und drei neuen gepaarten Netzstarts
gekreuzt. Je Sitzung sind 48 Schritte zu 24 ms simulierter Zeit und
100 ms nomineller Aufnahmetakt vorgesehen. Nach Schritt 24 wird der
Modellprozess aus seinem Checkpoint neu gestartet. Der Gast bleibt
währenddessen aktiv. Die Sitzung läuft ohne weitere Eingriffe.

| Arm | Motorwahl | Plastizität | Kopie |
| --- | --- | --- | --- |
| `baseline` | natives G-Quorum | aktiv | ursprünglicher Graph |
| `no-copy` | natives G-Quorum | aktiv | Kopiegewebe ohne Rückmeldung |
| `immediate` | natives G-Quorum | aktiv | frühe Quittung |
| `delayed` | natives G-Quorum | aktiv | Quittung spät im nächsten Modellfenster |
| `frozen` | natives G-Quorum | eingefroren | frühe Quittung |
| `random` | gleichverteilte Kontrollaktion einschließlich Warten | eingefroren | frühe Quittung |

Die fünf Kopiearme teilen pro Netzstart denselben Anfangsgraphen,
Kontaktpaare und Anfangsgewichte. Der ursprüngliche Graph dient als
zusätzlicher Referenzarm. Die Quittung bezeichnet die tatsächlich
ausgegebene Aktuatoradresse. Auch eine an der Zeigergrenze wirkungslose
Ausgabe wird quittiert. Warten gibt keinen Aktuatorimpuls aus. Es gehen
keine Koordinaten, Funktionsnamen, Erfolgsmessungen oder Gastquittungen
in die Lernregel ein. Das Bild nach der Aktion ist der sensorische
Eingang. Zwischen den Gewebeteilen wirken native Synapsen.

Bei der ersten sichtbaren Folge einer aktiven Handlung ab Schritt 8
bis einschließlich Schritt 47 wird der gleiche Modellzustand mit
dem tatsächlichen Folgebild und dem vorherigen Bild geprüft. Beide
Kopien haben die gleiche ausgeführte Aktuatoradresse. Die Ausgaben
dieser Forks gelangen zu keinem Gast. Eine Änderung ist ein Nachweis
eines Einflusses des Bildes auf den Zustand oder die einzelne
Entscheidung im Fork. Das allein weist keinen Erwerb einer
Handlungserwartung nach.

## Vorab festgelegte Auswertung

Primär zählt die Zahl quittierter Tasten- oder Kacheleingaben, deren
Folge sichtbar ist, pro Sitzung. Ein explorativer Vorteil der frühen
Kopie verlangt in jeweils mindestens vier von sechs gepaarten
Sitzungen einen strikt höheren Wert als bei `no-copy`, `delayed`,
`frozen` und `random`. Als zweites Kriterium soll der Anteil sofortiger
wirkungsloser Wiederholungen im Mittel mindestens zehn Prozentpunkte
unter `no-copy` liegen, ohne den Warteanteil gegenüber `no-copy` um
mehr als zehn Punkte zu erhöhen. Beide Kriterien gelten zusammen.
Der Baselinevergleich gibt die Richtung der Beziehung zur G-Architektur
an. Gewertet werden auch positive Wiederholungen und gültige Kacheln,
damit eine bloße Abnahme der Aktivität sichtbar bleibt.

Sekundär erfassen wir Quoren, Ausgabeverteilung, visuelle Änderungen,
erreichte unterschiedliche Funktionen, Blockierungen, Warteanteil,
Regionalaktivität, Kopieankunft, Veränderungen der nativen Gewichte und
die Bildforks. Paare sind Netzstart × Ausgangszustand. Die 48
aufeinanderfolgenden Schritte eines Gastes sind keine unabhängigen
Stichproben. Frische Aufnahmen derselben beiden Umwelttypen prüfen eine
begrenzte Wiederholung. Eine Bestätigung mit zuvor zurückgehaltenen
Umwelttypen und neuen Netzstarts ist ein eigener Versuch.

Technische Kriterien gelten für alle Arme. Die Gastbilder zu Beginn
müssen innerhalb eines Umwelttyps identisch sein. Nur der Rust-Host
bestimmt die aktiven Ausgaben außerhalb des Zufallsarms. Der
Wiederanlauf muss den Checkpoint bytegenau erhalten. Die privaten
RGB-Replays einschließlich der Forks müssen dieselben nativen
Antworten und Zustandshashes liefern. Protokollierte Fehler dürfen
keine Auswertungszeilen stillschweigend entfernen.

Kriterien oder Parameter werden nach dem ersten Gastlauf für diese
Serie nicht geändert. Ein bestandenes Screening wäre ein Grund für
unabhängige Bestätigung. Stufen von 10 Minuten und darüber bleiben
von nachgewiesenem Funktionsgewinn, Erwerb und Erhalt abhängig.
