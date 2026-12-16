# LR-0087 · Wann beeinflusst eine Erfahrung die nächste Handlung?

**NDM-2 lernte im Raster, in welcher Situation sich eine Bewegung oder
Taste auswirkt. Im Debian-Gast blieb die Erkundung hinter beiden
Kontrollgruppen zurück.** Die Ergebnisse grenzen ein, woran die
Übertragung scheitern kann. Schon ein gemeinsamer heller Hintergrund
ließ im kontrollierten Versuch die Wirkung des Kontextabrufs verschwinden.

[Versuchsplan](ndm_context/PLAN.md) · [Daten und Wiederholung](ndm_context/README.md) ·
[Erste Stunde Baby-0](baby_reference/README.md) ·
[Skalierung der Projektion](sensor_transfer/README.md) ·
[Mathematische Grenzen](https://github.com/SirGator/NERVA_Math/blob/main/research/investigations/LR-0087.md)

## Die laufende Referenz

Die erste vollständige Stunde des [NDM-1-Langlaufs](NDM-1.md) ist als
eigenständiges Paar aus Modell und Debian-Gast lokal gesichert. Dazu
gehören die ausführbare Datei, das Bild und 36.000 bestätigte Schritte.
Der ursprüngliche Lauf blieb unverändert. Von 18.961 Mausbewegungen
waren 10.358 vollständig am Rand blockiert. In den letzten 18.000
Schritten kam kein zuvor ungesehenes RGB-Bild hinzu. 8.048
Schreibvorgänge lösten nur 41 Mal einen Wechsel im nachfolgenden
Bild aus. Umgekehrt wechselte das Bild bei 21 blockierten Bewegungen.
Ein unverändertes Bild kann also mit einem realen Effekt einhergehen.
Die Sicherung dokumentiert weder den Abschluss noch einen Abbruch des
24-Stunden-Versuchs.

## Ein Körper, zwei Eingangszeiten

NDM-2 bezeichnet hier den [neuen Rust-Versuch](examples/ndm2.rs)
mit **256 Zellen**. Die ursprünglich vorgeschlagenen Größenstufen
werden separat behandelt. Der Framework-Kern und die alten Einstiege
bleiben unverändert. Alle Zellen behalten ihre Positionen. Pair-STDP,
Konsolidierung, Kontaktwachstum und lokale Budgets stammen aus
[NDM-0](examples/ndm0/organism.rs).

Der Organismus erhält ausschließlich RGB. Der phasische Eingang reagiert
wie bisher auf Bilddifferenzen. Ein zusätzlicher tonischer Eingang
mittelt jeden Kanal in 16 × 16 Feldern und normiert den Vektor. Dadurch
steht auch bei einem unbewegten Bild eine Anregung zur Verfügung.
Jeder der sieben Motorpole besitzt bis zu 16 eigene dendritische Zweige.
Die Kopie der letzten Handlung bindet nur den betroffenen Pol an das
**Bild vor dieser Handlung**. Die Wirkung wird einen Takt später an
diesem Zweig eingetragen. Beim Abruf konkurrieren die Zweige mit dem
aktuellen Bild. Der beste Kosinus ab 0,85 gewinnt. Für Dunkelheit
gilt eine eigene Gleichheitskonvention. Ohne passenden Zweig wird bei
einer Kopie ein freier Platz mit dem Eingangsvektor belegt. Bei voller
Belegung bleibt ein neuer, unpassender Reiz ungespeichert.
Erneute Übereinstimmung aktualisiert die Gewichte im Verhältnis 7 zu 1
mit anschließender Normierung.

Eine lokale Summe s aus drei Vierteln der phasischen Kontaktgruppen
dämpft die Wirkung der Kopie. Die Gruppen sind je Pol versetzt.
Die folgenden Gleichungen sind experimentelle Festlegungen.

```text
h = 1 / (1 + 4 s)
mit Kopie am ausgewählten Schreibzweig    f' = (f+h)/2      l' = (7l+h)/8
sonst                                    f' = 3f/4         l' = l
H = (f+l)/2
```

Der Strom am Pol enthält −2 mal die neue Hemmung H des **abgerufenen**
Zweigs, kurzfristige motorische Ermüdung, spontane Schwankungen und
bei eigener Kopie direkte sensorische Aktivierung. Wenn h unter der
früheren Hemmung liegt, kommt ein kleiner positiver Strom hinzu.
Dies erfasst die Stärke einer unerwarteten Rückmeldung. Es gibt keine
semantische Bewertung der Neuheit und keine neuronale Entscheidung,
ob eine Änderung erwünscht war. Die erste motorische Entladung nach
2.501 µs entscheidet. Gleichzeitige Konkurrenten und Stille führen zum
Warten. Nur die Zufallskontrolle ersetzt die Ausgabe extern.

Die Zusatzfelder liegen im nativen Modellhost außerhalb des
synaptischen Graphen. Bis zu 86.016 tonische Gewichte und 224
Spurwerte kommen zu den sieben Ermüdungszuständen hinzu. Die
Verknüpfung von Kopie und Pol, die Konkurrenzregel und die
Ähnlichkeitsschwelle sind vorgegeben. Gewebeplastizität und
Kontextlernen lassen sich unabhängig deaktivieren. Die Wirksamkeit
einer Handlung, Kachelnamen, Randkontakte und Bildschirmkoordinaten
des Zeigers gelangen nie als Zielwerte ins Modell.

## Zwei unabhängige Rasterserien

Im Bild A schalten drei Ausgaben einzelne Lichtpunkte um, in B die vier
übrigen. Eine dritte Belegung C unterbricht das Wiedersehen mit A
für 240 Takte. Das Modell sieht keine Zustandsnummer. Alle 20 Takte
wechselt die Umgebung von sich aus. Der letzte Ausgang des alten
Blocks und der Wechsel können somit gemeinsam auf den Folgeeingang
wirken. Der Messwert ist der Anteil wirksamer Ausgaben an allen Takten
im letzten AB-Abschnitt. Warten bleibt im Nenner.

| Bedingung | Serie I, je 2.880 Takte | Serie II, je 2.880 Takte |
|---|---:|---:|
| Gemeinsames Modell | **2.237 (77,7 %)** | **2.314 (80,3 %)** |
| Alles eingefroren | 1.436 (49,9 %) | 1.417 (49,2 %) |
| Gleichverteilter Zufall | 1.460 | 1.414 |
| Nur ein Kontext je Motorpol | 1.535 | 1.530 |
| Nur schnelle Spur | 1.688 | 1.715 |
| Langsame Spur mit passivem Zerfall | 1.686 | 1.734 |
| Lernende Zweige auf eingefrorenem Körper | 2.257 | 2.288 |

Je Serie liegen vier Netzstarts und drei gekreuzte Reizbelegungen
vor. Die Takte einer Sitzung sind voneinander abhängig. Gegenüber
Einfrieren betrug der gepaarte Vorteil **27,81 Prozentpunkte**
(95%-Intervall 24,44 bis 31,98) und **31,15 Punkte** (24,17 bis 38,12).
Auch je ausgegebenem Befehl waren es 27,41 und 30,61 Punkte.
Alle vorab festgelegten Rasterkriterien sind in beiden Serien erfüllt.
Die [gekreuzten Intervalle](ndm_context/results/effects.csv) beruhen
auf wenigen unabhängigen Netz- und Reizstarts.

* **Abruf.** An 288 vollständigen Zustandskopien wurde nur der tonische
  Abrufreiz gegen den anderen AB-Kontext getauscht. Bei unveränderter
  Fortsetzung wirkten 235 erste Ausgaben, mit vertauschtem Abruf 42.
  Die Handlung wechselte in 243 Fällen. Die ungestörte Kopie reproduzierte
  jedes Mal den vollständigen nativen Folgezustand.
* **Erhalt.** In den ersten vier Takten bei Rückkehr von A wirkten
  40/48 und 41/48 Ausgaben gegenüber 18/48 und 16/48 beim Einfrieren.
  Auf dem allerersten Takt waren es 8/12 und 10/12. Bereits ab dem
  zweiten Takt ist erneutes Lernen möglich. Die Abwesenheit dauerte
  nur 24 simulierte Sekunden.
* **Ort des Lerngewinns.** Der Vergleich mit lernenden Zweigen bei
  festem Körper ergab −0,69 und +0,90 Prozentpunkte. Beide Intervalle
  schließen null ein. Ein eigener Beitrag der Körperplastizität ist
  hier offen. Der Abruf nutzt einen stark vorstrukturierten Kontext.
* **Vielfalt.** In Serie II nutzte das gemeinsame Modell 82 von 84
  möglichen wirksamen Kontext-Handlungs-Paaren über zwölf Sitzungen.
  Zufall erreichte 84. Eine höhere Wirkungsrate belegt noch keine
  größere Vielfalt.

## Zwölf frische Debian-Gäste

Vier gepaarte Starts je Bedingung, jeweils 600 Takte ab identischem
Bild. Alle zwölf Journale wurden gegen die geprüften Gast- und
Modellstände validiert. Die Eingaben wirkten auf die echte GTK-Anwendung
der isolierten [Baby-0-Umgebung](baby0/README.md).
Die Anzahl verschiedener tatsächlich ausgelöster Funktionen ist die
vorab gewählte Hauptmessung.

| Bedingung | Funktionen je Start | Mittel aus 12 möglichen | Blockierte Bewegungen | Klicks |
|---|---|---:|---:|---:|
| Lernend | 4, 3, 4, 2 | 3,25 | 68/1.210 (5,62 %) | 198 |
| Eingefroren | 4, 5, 3, 2 | 3,50 | 260/1.247 (20,85 %) | 295 |
| Zufall | 6, 6, 4, 5 | 5,25 | 31/1.381 (2,24 %) | 362 |

**Das Desktopkriterium ist verfehlt.** Ein Sieg gegen eingefroren
und keiner gegen Zufall reichen nicht. Das gemeinsame Modell blieb
in jedem Start seltener als das eingefrorene am Rand stecken. Es
wiederholte trotzdem häufiger unmittelbar eine Ausgabe (407 gegenüber
337 und 315 in jeweils 2.400 Takten). Andere Klickzahlen und die
geringe Zahl an Starts begrenzen den Vergleich. In allen vier
lernenden Gästen entstand genau ein Zweig je Pol. Ein Nachweis
situationsabhängiger Auswahl im Desktop fehlt.

## Warum höher aufgelöste Bilder allein nicht genügen

Die [nachträgliche Bildanalyse](ndm_context/results/geometry.csv)
vergleicht alle 66 Paare der zwölf Schlussbilder. Der kleinste
Kosinus lag bei 0,9702 auf dem 16 × 16-Raster und bei 0,9276
auf den vollständigen 1.280 × 800 RGB-Pixeln. Selbst der kleinste
Wert lag jeweils oberhalb der Schwelle 0,85. Die Bilder sind
unterschiedlich, teilen sich aber viel unveränderte Helligkeit.
Die zwölf Aufnahmen ersetzen keine Prüfung aller Zwischenbilder.

In einer [separaten Wiedergabe](ndm_context/results/replay.json.gz)
erhielten zwei neue Netze diese Schlussbilder sechsmal in derselben
Folge. Alle 72 gemeldeten Antworten des Kontextmodells und der
Einzelzweigkontrolle stimmten bis auf die Armkennung überein. Das
Kontextmodell bildete erneut einen Zweig je Pol. Diese Probe liefert
einen direkten Vergleich bei identischen Bildfolgen. Die Aktionen
konnten hier die Folgebilder nicht verändern.

Für einen [getrennt geplanten Folgetest](ndm_context/OFFSET.md)
erhielten dieselben Reizmuster zwei Grundhelligkeiten. Der Zuschlag
von 90 pro Kanal, die möglichen RGB-Differenzen nach dem Start und die
Aufgabenverteilung blieben gleich. Neue Netz- und Belegungsseeds.

| Grundhelligkeit | Lernend | Gemeinsamer Zweig | Vorteil in Prozentpunkten |
|---|---:|---:|---:|
| 24 | 1.820/2.880 | 1.464/2.880 | +12,36 (10,38 bis 14,17) |
| 165 | 1.464/2.880 | 1.464/2.880 | 0 |

Im hellen Arm stimmten alle 8.640 Aktionen und Spikeprüfsummen mit
dem gemeinsamen Zweig überein. Im dunklen Arm entstanden an allen
84 Motorpolen drei Zweige, im hellen jeweils einer. Bei eingefrorenen
und bei kontextlosen Modellen änderte der Helligkeitswechsel keine
Aktion und keine Spikeprüfsumme. Das isoliert einen Ausfallmodus
für diese Raster. Geringe sensorische Vielfalt, die Ein-Takt-Zuordnung
und häufig nutzlose Bildänderungen bleiben weitere mögliche Ursachen
auf dem realen Desktop.

## Mathematische und experimentelle Grenzen

Im idealisierten Hauptversuch sichern schon die 64 disjunkten Orte
und die sieben zusätzlichen Markierungen eine Trennung an der
Schwelle 0,85. Für zwei positive Vektoren mit Komponenten zwischen
m und M beträgt die untere Kosinusgrenze 2mM/(m²+M²). Bei 165 bis 255
ist das mindestens 187/205. Unter den modellierten Voraussetzungen
kann eine normierte Mischung der gespeicherten Muster diese gemeinsame
Richtung erhalten. Der [Lean-Bericht](https://github.com/SirGator/NERVA_Math/blob/main/research/investigations/LR-0087.md)
behandelt Voraussetzungen und Grenzen. Für die Zählungen prüft Lean
ganze Zahlen aus der Auswertung. Der Rust-Simulator und die
Unsicherheitsintervalle wurden dadurch nicht formal verifiziert.

Bei der [getrennten Untersuchung mit 16.384 Zellen](sensor_transfer/README.md)
genügten räumlich gebündelte Rezeptorkontakte für 38/42 strikte
Kachelzuordnungen gegenüber 0/42 mit der ursprünglichen oder einer
durchmischten Anbindung. Bei festen Gewichten gelangen bereits 36/42,
bei verstreuten Reizen 0/42. Das spricht für eine Wirkung der
Kontaktverteilung. Aus dem Befund folgt kein universelles
Größenverhältnis zwischen Regionen.

## Entscheidung für Baby-1

Baby-0 bleibt Referenz. Als Nächstes sollen lokal adaptierende
tonische Kontakte gegen unveränderte und eingefrorene Kontakte
antreten. Jeder Rezeptor darf dazu nur seine eigene längere
Helligkeitsspur und aktuelle Anregung nutzen. Gleiche phasische
Signale, versetzte Helligkeitswechsel und zeitlich unregelmäßige
Kontextwechsel prüfen, ob der Gleichanteil verschwindet, während
ruhende relevante Bildunterschiede erhalten bleiben. Dann nur
in einem Kontext eine frühere Wirkung umkehren. Die Erholung dort
und der Erhalt in den anderen Kontexten sind getrennte Messgrößen.

Erst die Wiederholung mit frischen Debian-Starts und derselben
Funktionsprüfung kann einen Fortschritt zur erfahrungsbasierten
Exploration belegen. Handlungsfolgen, ein vollständiger Desktop und
eine offene Wissensumgebung bleiben spätere Entwicklungsziele.
