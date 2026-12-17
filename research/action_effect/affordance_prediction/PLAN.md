# Vorabplan zur vorzeichenbehafteten Wirkungsvorhersage im Leseraum

## Auswahl

Der [native Vorwärtsabruf](../debian_recall/README.md) verbindet eine Aktionskopie mit einem sensorisch angeregten Ausgabeträger. Im Leseraum kann dieselbe Aktion unterschiedliche Folgen haben. Diese Vorprüfung verlangt daher zwei verschiedene Ausgangsbilder und zwei identische Motoranschlüsse in demselben Graphen. Untersucht werden zwei Teilmengen der gekreuzten Raumübergänge. Die externe Ansichtstabelle bezeichnet die Ausgangspaare als `2` und `3/1` sowie `1/1` und `2/1`. Für jedes Paar werden die tatsächlich erfassten Effekte von Runter und Eingabe eingesetzt. Beide Aktionen sind in allen vier Ansichten sichtbar wirksam. Die Auswahl folgt der Baumstruktur und den gemeinsamen physischen Anschlüssen. Der Graph erhält unveränderte vollständige tonische und phasische Impulse. Drei unabhängige Graphstarts 95121–95123 ergeben sechs gepaarte Fälle. Pro Zustand und Motoranschluss werden acht Episoden in blockweise permutierter Reihenfolge abgespielt.

## Schaltung

Zwei native Motorzellen erreichen die Vorhersagepfade über ihre Aktionskopien. Jeder der 384 tonischen Orte speist je Motoranschluss eine erregende und eine gleich platzierte hemmende Koinzidenzzelle. Die beiden Teilreize genügen einzeln nicht für einen Spike. Die Koinzidenz paart den ersten Rezeptorspike einer 64-ms-Episode mit der Aktionskopie. Jedes aktivierte Paar führt über gegenläufige Kontakte zu allen vorzeichenbehafteten Vorhersagezellen. Ein separater afferenter Kontakt überträgt für jede dieser Zellen den tatsächlichen sensorischen Effekt. Die Ausgangszelle empfängt ausschließlich den Spike ihrer Vorhersagezelle.

Die beiden gegenläufigen Kontakte starten mit Gewicht 0,125. Der erregende Kontakt ändert sich um genau 1/64 im Intervall [0; 0,25]. Nach einer Koinzidenz wird er erhöht, falls im zugehörigen lokalen Fenster zwischen 2.000 und 6.000 µs eine echte sensorische Eingabe an dieser Vorhersagezelle eintraf. Sonst wird er vermindert. Die Aktionskopie erzeugt bei 32.400 µs einen lokalen Auswertungsimpuls. Das Lernfenster wird nur für die in dieser Episode aktivierten, ankommenden Merkmalskontakte ausgewertet. Das beobachtete Sensorsignal stammt aus dem physischen RGB-Replay. Der Graph erhält ausschließlich Motor- und Rezeptorsignale. Die synthetische Auswertungsaktivität bei 32.400 µs gehört ausschließlich zum Erwerb. Alle 384 Adressen haben je einen fest zugeordneten sensorischen Vorhersageempfänger und nachfolgende Ausgabezelle. Die Einflussgewichte aller tonischen Koinzidenzen gegenüber diesen Empfängern sind anfänglich gleich. Die beiden unabhängigen späteren Aufnahmedarstellungen bleiben unberührt.

## Arme und Probe

| Arm | Sensorbeginn relativ zum Episodenstart | Lernen |
| --- | ---: | --- |
| Chronologisch | 25.000 µs | Aktiv |
| Eingefroren | 25.000 µs | Aus |
| Zeitlich vertauscht | Je zur Hälfte 5.000 und 45.000 µs | Aktiv |

Die Zeitkontrolle verschiebt das gesamte unveränderte Raster. Alle Arme verwenden pro Fall denselben Graphen, dieselben Episoden, dieselbe Motorzuordnung sowie identische tonische und phasische Dosen. Die Motoraktivität beginnt bei 22.000 µs, die Kopie bei 22.400 µs. Die frühesten phasischen Eingaben des chronologischen Arms liegen ab 25.000 µs. Die sensorischen Referenzen entstehen in separaten, eingefrorenen Forks über den nativen Rezeptorpfad bei unterbrochener Motorzufuhr. Die Vorhersageprobe erhält nur tonische Impulse und den jeweiligen Motorreiz. Sie läuft bis 24.999 µs. Warten, Kopieunterbrechung und Motorreiz ohne tonischen Eingang sind zusätzliche Kontrollen. Alle Referenzen und Proben laufen von unveränderten Anfangs- oder Abschlusszuständen ab.

Der Primärendpunkt ist ein vollständiger Vierersatz. Alle vier frühen, nichtleeren Ausgabemengen müssen ihren separaten nativen sensorischen Referenzen entsprechen. Für jede Aktion müssen sich die Referenzen zwischen den beiden Kontexten unterscheiden. Für jeden Kontext müssen sich die Ausgaben beider Aktionen unterscheiden. Kontrollproben bleiben im Vorhersagefenster stumm. Der chronologische Arm muss mindestens vier von sechs vollständigen Vierersätzen erreichen und mindestens drei mehr als jeder Kontrollarm. Vor Erwerb und in den Kontrollarmen sind jeweils höchstens ein vollständiger Satz zulässig. Die Prüfung umfasst Ausgabeträger mit Vorzeichen. Rekonstruktion der ursprünglichen Spikezeiten, neue physische Situationen und Änderungen der Handlungsauswahl gehören zu späteren Versuchen.
