# LR-0090-H · Bestätigung lokaler Abrufregulation

## Vorabplan

Sechs zuvor unbenutzte Netzstarts 91411–91416 werden mit vier zuvor unbenutzten Reizbelegungen 91471–91474 gekreuzt. Weiterhin verwenden alle Arme denselben nativen LR-H-Graphen je Start mit 208 Zellen und 5.648 gleich initialisierten Kontakten. Für die lernenden Arme wird derselbe erworbene Zustand verzweigt. Ein eigener Erwerbsverlauf mit unverändertem Aufbau friert synaptisches Lernen von Beginn an ein. Alle Test- und Anpassungszweige frieren die Gewichte nach Erwerb ein.

Der im Pilot gewählte lokale Regler bleibt bei η = 0,004 pro Hz und denselben Grenzen, lokalen Spuren und 80-ms-Intervallen. Es gibt keine zweite Rate in der Bestätigung. Nach 64 physischen Handlungen ohne Rückmeldung folgt eine Pause von 2 s im gleichen Wartungsrhythmus. Die Prüfung verwendet vor der Exposition, danach und nach der Ruhe je vier reguläre Kontext-Handlungs-Paare und dieselben isolierten und zeitversetzten Abrufproben. Probe-Forks hinterlassen keine Zustandsänderungen.

| Arm | Schwellenregel nach Erwerb |
| --- | --- |
| Deaktiviert | Alle Effektzellen bleiben bei 1,00 |
| Feste Reserve | Alle Effektzellen beginnen und bleiben bei 0,84 |
| Lokal | Jede Effektzelle verwendet den lokalen Pilotregler |
| Synchron | Alle Effektzellen erhalten in jedem Wartungsschritt den Schwellenmittelwert aus dem zugehörigen lokalen Verlauf |
| Eingefrorener Erwerb | Erwerbsphase ohne synaptisches Lernen, anschließend derselbe lokale Regler |

Der synchrone Arm ist eine externe Intervention. Er verwendet die Zeitreihe des Mittelwerts aller 32 lokalen Schwellen für genau denselben Erwerbszustand und dieselbe physische Reizfolge. Er erhält weder Probeantworten noch erwartete Ausgaben. Der Vergleich prüft, ob die über Zellen verteilten Schwellenwerte über die gemeinsame zeitliche Verschiebung hinaus beitragen.

Primär sind mindestens 12/24 vollständige Abrufsätze und mindestens sechs zusätzliche gepaarte vollständige Sätze gegenüber dem deaktivierten Arm nach der Exposition erforderlich. Vollständig bedeutet vier korrekte Kontext-Handlungs-Antworten ohne einen isolierten Ausgabespike. Höchstens 1/24 vollständige Sätze sind nach eingefrorenem Erwerb zulässig. Keine im deaktivierten Arm korrekte oder ausbleibende Einzelantwort darf im lokalen Arm eine falsche Auswahl werden. Jeder isolierte Spike im lokalen Arm verfehlt das Kriterium. Vergleiche mit der festen Reserve und der synchronen Kontrolle sowie Gewinne und Verluste nach der Pause werden separat berichtet. Die Unsicherheit der Differenzen wird über Netzstarts und Reizfamilien gekreuzt gebootstrappt. Das angepasste Netz verwendet keine externen Bewertungen oder koordinierte Schwellen.
