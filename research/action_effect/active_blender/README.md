# Aktive monokulare Wahrnehmung in Blender

Zwei räumliche Anordnungen mit vertauschten axialen Tiefen ergeben in der Mittelstellung **dasselbe 1280×800-RGB-Bild** und dieselben tonischen Rezeptorimpulse. Nach einer seitlichen Kameraaktion erzeugen sie unterschiedliche vorzeichenbehaftete Reizmuster. Das belegt, dass die eigene Bewegung in diesem Versuchsaufbau Information liefert, die im einzelnen Bild fehlt. Die Kameraposition und der Tiefenwert wurden nur für die Szenenkonstruktion und externe Messung verwendet. [Versuchsplan](PLAN.md) · [RGB- und Rezeptormessungen](results/sensor_summary.json)

## Bewegung bei unveränderter Blickrichtung

| Szene und Kameraschritt | Cyanfarbener Körper | Orangefarbener Körper |
| --- | ---: | ---: |
| Cyan näher · links | +80,56 px | +43,94 px |
| Cyan näher · rechts | −80,53 px | −44,02 px |
| Orange näher · links | +44,28 px | +80,11 px |
| Orange näher · rechts | −44,24 px | −80,08 px |

Die Werte stammen aus den Schwerpunkten der sichtbaren Farbflächen im gerenderten Bild. Sie messen eine Bildverschiebung bei axialer Tiefe in fester Kamerageometrie. Alle **12** Translationsproben erzeugten sichtbare Änderungen mit phasischer Rezeptorantwort. Die **12** Warteproben waren still. Bei gleichem zentralem Vorbild hat der erwartete linke Translationsschritt **je zwei**, der rechte **je vier** ausschließlich in einer Tiefenanordnung aktive signierte Eingangsadressen. Die volle Zeitstruktur trägt weitere Unterschiede. [Native Rezeptorimpulse und optische Messwerte](results/receptor_transitions.json)

Im Lean-Modell liefert eine feste seitliche Strecke bei unveränderter Blickrichtung eine Verschiebung proportional zum Kehrwert der axialen Tiefe. Der Satz setzt voraus, dass beide Messungen denselben sichtbaren stationären Punkt betreffen. Brennweite und Bewegungsstrecke liefern gemeinsam den Maßstab für metrische Tiefe. Ein Gegenbeispiel hält zwei statische Bildpunkte fest und vertauscht ihre Tiefenordnung. Die Formelsätze beschreiben Bildpunktkoordinaten, während die gespeicherten Rezeptorimpulse Intensitätsänderungen an festen Adressen darstellen. [Lean-Modell, Gegenbeispiele und numerische Prüfungen](https://github.com/SirGator/NERVA_Math/blob/f7d4592387eb68c99a9db86665b45399c7ff71f0/research/investigations/Baby1MonocularParallax.md)

## Gegenprobe mit festem Kamerazentrum

Beim Drehen verändert sich das Bild innerhalb derselben Szene. Zwischen den Tiefenanordnungen blieben alle fünf tonischen Antworten und die signierten Adressmengen beider zentraler Drehaktionen identisch. Bei der Rechtsdrehung wich **ein RGB-Pixel um höchstens fünf Kanalstufen** ab. Die zeitdiskreten Impulse waren für diese Aktion deshalb nicht exakt gleich. Diese Abweichung bleibt im Archiv. Die Adressgleichheit entspricht hier der geometrischen Konstruktion. [Vergleich nach Darstellungs- und Bewegungstyp](results/sensor_summary.json)

## Konsequenz für das Gedächtnisexperiment

Die vorhergehende physische Bewegung von links oder rechts in die Mitte liefert in den beiden Tiefenanordnungen unterschiedliche Rezeptorimpulse. Der mittlere Bildschirm danach ist identisch. Bei anschließender Wiederholung derselben Richtung unterscheidet sich die nächste Wirkung wieder. Damit kann eine neuronale Vorgängerspur grundsätzlich unterscheiden, was eine Abbildung allein aus aktuellem Bild und Aktionskopie in diesen Fällen nicht eindeutig vorhersagen kann. Die Analyse misst die Sensorinformation. Sie prüft noch nicht ihre Speicherung, die neuronale Verwendung oder die Wiedererkennung eines Objekts aus neuen Perspektiven. [Prüfung der ungleichen Vorgeschichte](history.py)

Mit dem gleichen Standard-Gain und derselben Impulsschwelle erfassen **32×20** Rezeptororte für die vorangegangene Translation **22 bis 39** szenenspezifische signierte Adressen pro Anordnung, gegenüber **2 bis 4** bei **8×8**. Die beiden Drehzustände liefern bei beiden Auflösungen weiterhin keine exklusiven Adressen. Dieser Vergleich verändert nur die Zahl der Rezeptororte in derselben Rust-Transduktion. Der Vorhersageversuch verwendet weiterhin seine bisherige 8×8-Anbindung. [Auflösungsvergleich und vollständige Messung](results/grid_probe.json)

## Anzeige und Kamerasteuerung in Debian

Fünf gerenderte Kameraansichten wurden über einen bildschirmfüllenden Betrachter in einem flüchtigen, netzlosen Debian-Gast angezeigt. Jeder abgegriffene RGB-Kanalwert stimmte mit den dekodierten Blender-Dateien überein. Zehn Tastendrücke wurden von der emulierten Tastatur und der Anwendung bestätigt. Acht Ansichtswechsel lösten Sensorimpulse aus, während zwei Wartefälle und zwei Randanschläge sensorisch still blieben. Die vier physischen Rückwege kehrten das zeitliche Vorzeichenmuster exakt um. Die Tasten bedienten den Betrachter mit vorgerenderten Szenen. Das Blender-Programm lief beim Rendern außerhalb des Gasts. [Debian-Gastprüfung und Reproduktion](debian/README.md)

In sechs weiteren Debian-Gästen bestimmte der native Motorentscheid in **64** freien Schritten den tatsächlichen Tastendruck und erhielt das jeweilige Folgebild über Rezeptorimpulse zurück. Die Lernarme erzeugten **22/32** sichtbare Wechsel, eingefroren waren es **4/32** und bei gleichverteilter Wahl **24/32**. Beide Lernarme besuchten jeweils drei Ansichten. Der vorab definierte Erkundungstest blieb in beiden Netzstarts unerfüllt. Die 32 Vorhersagen des jeweils gewählten Anschlusses blieben auf signierte Adressen aus dem Vorlauf beschränkt. [Freie Kamerawahl, Kontrollarme und Reproduktion](debian_choice/README.md)

Zwei Debian-Gäste starteten anschließend die Blender-Anwendung mit der beweglichen Kamera. Der Operator quittierte **20/20** vorgegebene Tastendrücke und erreichte je fünf Perspektiven. Der native Bewegungspfad erkannte an den tatsächlich gezeichneten Oberflächen **16/16** Bewegungen und blieb bei **8/8** stationären Schritten stumm. Seltene Unterschiede von einer RGB-Kanalstufe verhinderten die streng bytegleiche Wiederkehr zum zuerst beobachteten Einzelbild. Beide Gäste reproduzierten den gesamten Bildverlauf mitsamt den Abweichungen. [Echte Blender-Ansicht in Debian](debian_viewport/README.md)

Vier weitere isolierte Blender-Sitzungen trennten seitliche Fahrt und reine Drehung. Die vier anfänglichen Bilder waren bytegleich. Bei der Fahrt verschob sich die nähere Fläche um rund **55 px**, die fernere um rund **28 px**. Beim Schwenken ergaben beide Tiefenanordnungen **20/20** bytegleiche Bildpaare. Die lokale Bewegungsschaltung enthielt bei Auswertung des richtigen Vorzeichens die Reihenfolge aller **16/16** Translationspaare. Das bisherige nachgelagerte Feld erreichte **2/16**. Bei gleicher Zahl an Kontakten und Zellen übertrug eine zeitlich gestaffelte Weiterleitung die Reihenfolge bei **16/16** Paaren. Die simultane Kontrolle bei gleicher Verstärkung lag bei allen 16 Paaren gleichauf. [Physischer Parallaxenversuch und native Analyse](debian_viewport/parallax/README.md)

## Gelernte Vorhersagen bekannter und ungesehener Ansichten

In einem separaten nativen Versuch erhielt das Gewebe tonische Rezeptorimpulse und Kopien der Kameraaktion. Der chronologisch trainierte Arm sagte die signierten Adressmengen bei **24/24** bekannten Ansichten und Aktionen exakt voraus. Eingefroren und mit zeitversetztem Erwerb waren es je **0/24**. Die Ausgabe entstand vor der erwarteten sensorischen Rückmeldung. In der ausgelassenen mittleren Kamerastellung erreichte das Gewebe **0/12** vollständige Vorhersagen. Die 18 nativen Durchläufe und ihre Kontrollbedingungen wurden exakt wiederholt. Bei identischem aktuellen Tonus, identischer Aktion und identischem neuronalem Vorzustand antwortete das Gewebe in allen 18 paarweisen Prüfungen identisch auf die beiden mittleren Translationsszenen. Damit ist der Erwerb bekannter Bildfolgen gemessen. Der räumlich-temporale Transfer bleibt offen. [Native Vorhersage und Daten](https://github.com/SirGator/NERVA_Modell/blob/20ae215829f6a71a34684a85160cbae605e1621d/research/action_effect/active_blender/prediction/README.md)

Mit einer nativen Spur der bestätigten vorangegangenen Bewegung ließ sich das identische Mittelbild disambiguieren. In drei Netzstarts waren **12/12** signierte Ausgaben korrekt. Der Austausch allein der vorangegangenen physischen Rezeptorimpulse vertauschte alle zwölf Vorhersagen. Alle **180** Kontrollproben mit einzeln unterbrochenen Eingangspfaden blieben stumm. In der getrennten Prüfung auf ungezeigten Ansichten betrugen die exakten Treffer **0/12** für unbekannte Folgeansichten und **0/12** für unbekannte aktuelle Ansichten. Der gelernte Zugriff auf Bewegungsgeschichte reicht in dieser Schaltung für die erworbenen Bildfolgen. [Nativer Kausaltest der Vorgängerspur](https://github.com/SirGator/NERVA_Modell/blob/aea6ec5c594234991ef5ebc13e5fb0d35bf4f6db/research/action_effect/active_blender/history_prediction/README.md) · [Getrennte Transferprüfung](TRANSFER.md)

Bei einer festen, ortsübergreifend gleich aufgebauten lokalen Koinzidenzschaltung hielten Bewegungsrichtung und relativer Versatz auf zurückgehaltenen Ansichten. Die Richtung gelang bei **16/16** seitlichen Schritten und **16/16** Drehungen. Ein Replay aller **96** freien Debian-Tastenschritte lieferte die richtige Richtung bei allen acht verschiedenen bewegten Bildpaaren. Beide verschiedenen Randpaare blieben still. [Blender-Versuch mit unbekannten Positionen](local_motion/README.md) · [Replay der 96 physischen Entscheidungen](debian_choice/retina32/README.md)

## Reproduktion

Die Geometrie wurde in Blender 4.5.3 LTS mit Cycles auf der CPU gerendert. Das offizielle Linux-Archiv wurde gegen die veröffentlichte SHA-256-Prüfsumme verifiziert. Die Rohbilder bleiben außerhalb des Repositorys. Ein unabhängiger Rendervorgang reproduzierte alle **20** dekodierten RGB-Bilder und alle **36** Rezeptorübergänge exakt. Blender schreibt Datum und Laufzeit in die PNG-Metadaten. Beim Rerender ändern sich daher die PNG-Dateihashes, während die separaten RGB-Hashes unverändert bleiben. [Offizielle Version](https://download.blender.org/release/Blender4.5/) · [Blender-Handbuch zum Hintergrundrendering](https://docs.blender.org/manual/en/latest/advanced/command_line/render.html)

Aus dem `research`-Verzeichnis einen neuen temporären oder privaten Renderordner wählen. Die Messung verwendet die bereits vorhandenen Rust-Programme des Debian-Rezeptorpfads. Die archivierte Zuordnung wird vor Vergleich der Impulse geprüft.

```bash
blender --background --factory-startup --python-exit-code 1 \
  --python action_effect/active_blender/render.py -- /pfad/zur/neuen/ausgabe
python3 -B -m action_effect.active_blender.sensor verify
python3 -B -m action_effect.active_blender.render_replay --rendered /pfad/zur/neuen/ausgabe
python3 -B -m action_effect.active_blender.history
python3 -B -m action_effect.active_blender.grid_probe replay --rendered /pfad/zur/neuen/ausgabe
```
