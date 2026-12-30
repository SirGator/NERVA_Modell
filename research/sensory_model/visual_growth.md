# Wohin wachsen neue Kontakte im laufenden Sehmodell?

Nach zwei Sekunden neuronaler Zeit lag bei vier Hemisphären
etwa **drei Viertel der erhaltenen alten Kontakte** innerhalb
derselben Hemisphäre. Bei den erhaltenen neuen Kontakten
waren es **22,5 bis 24,1 Prozent**. Der Unterschied trat bei
gemischter Verschaltung, Schichten und Zellgruppen auf.
Die räumliche Nähe freier Nachbarn erklärt einen großen Teil
dieses Musters bereits ohne Annahme einer Spezialisierung.

[Vorab festgelegter Vergleich](VISUAL_GROWTH_PLAN.md) ·
[288 Sitzungen](results/visual-growth.jsonl.xz) ·
[Durchführung](visual_growth.py) · [Prüfung](audit_visual_growth.py) ·
[Testfälle](test_visual_growth.py) · [Modell](../../Modell/src/model.rs) ·
[Langzeitforschungsziel](../SENSORY_LANGZEITFORSCHUNG_GOAL.md)

![Im achten Fenster sinkt die Zahl der Kernkontakte bei freier Entwicklung. Bei vier Hemisphären verbindet ein deutlich kleinerer Teil der neuen Kontakte Zellen derselben Hemisphäre.](../sensory_organization/figures/visual-growth.svg)

## Was während einer Sitzung erhalten blieb

Wir starteten das reguläre Modell je Konfiguration mit denselben
24 Startwerten von 32000 bis 32023. Jeder Lauf erhielt einen
eigenen isolierten QEMU-Gast mit der VGA-Testdiskette, 64 × 64
Helligkeitssensoren, 256 Kernzellen und 105 Tastaturkanälen.
Das kortikale Profil verwendete die automatische Paarregel,
Homöostase und Aktionsrückmeldung. Die 40 Fenster einer Sitzung
liefen ohne Rücksetzen durch. Der Vorlauf mit Start 42 ist ausgeschlossen.

Je Zelle gab es anfangs vier ausgehende Kontakte. Bei mehreren
Hemisphären führte einer davon in die jeweils nächste. Die
Einteilung mischt die Zellen räumlich. Die Zellpositionen bleiben
gleich. Die [Aufteilung in Teile, Schichten und Zellgruppen](../../Modell/README.md#hemisphären-und-innere-verschaltung)
bestimmt die Anfangsverschaltung. Die spätere Suche nach neuen
Kontakten nutzt weiterhin den lokalen Modellraum.

Ein alter Kontakt gilt als erhalten, wenn seine Kennung bis zum
Ende besteht. Ein späterer Kontakt zwischen denselben Zellen hat
eine neue Kennung und zählt als neu. Bei beiden Gruppen zählt der
Anteil der Verbindungen innerhalb einer Hemisphäre. Die Tabelle
zeigt Mediane über die 24 Starts. Die Differenz wird zuerst
innerhalb jedes Starts berechnet.

| Vier Hemisphären | Alt und erhalten | Neu und erhalten | Differenz in Prozentpunkten, Median und Spannweite | Starts mit mindestens 20 Punkten |
|---|---:|---:|---:|---:|
| Gemischt | 74,9 % | 22,5 % | 52,6 (46,6 bis 58,6) | 24/24 |
| Vier Schichten pro Teil | 75,5 % | 24,1 % | 52,0 (44,1 bis 56,6) | 24/24 |
| Vier Zellgruppen pro Teil | 74,8 % | 23,2 % | 51,5 (46,6 bis 57,4) | 24/24 |

Alle drei Vergleiche erreichen die vorab geforderte Grenze von
18 Starts. Diese Vergleiche teilen sich dieselben Startwerte.
Die Daten belegen einen Unterschied der Verschaltung. Ob damit
frühere Fähigkeiten verloren gehen, bleibt offen.

## Entwicklung der Kontaktzahl

Im Median stieg die Zahl der Kernkontakte der räumlichen Referenz
von 1.024 zu Beginn auf 1.182 nach 300 ms. Nach 400 ms waren es
551 und nach zwei Sekunden 564,5. Bei vier Hemisphären mit
Zellgruppen waren es 1.024, 1.169, 477 und 470. Das Modell prüft
die Entwicklung im Abstand von 100 ms. Die Mindestdauer für
den Abbau unterhalb der Nutzenschwelle betrug 300 ms. Der starke
Rückgang liegt damit früh in der Sitzung. Die kurze anschließende
Beobachtung erlaubt keine Aussage zum langfristigen Gleichgewicht.

Alle Kontaktzahlen in der nächsten Tabelle sind Summen über
24 unabhängige Sitzungen je Zeile, jeweils mit insgesamt 24.576
Anfangskontakten. Der letzte Wert ist der Median der Anteile je
Start unter allen am Ende bestehenden Verbindungen.

| Schaltung | Alt erhalten | Gebildet | Davon wieder abgebaut | Neu erhalten | Am Ende | Davon innerhalb |
|---|---:|---:|---:|---:|---:|---:|
| Räumliche Referenz | 8.061 | 6.785 | 316 | 6.469 | 14.530 | ohne Einteilung |
| 1 Teil | 6.582 | 6.350 | 418 | 5.932 | 12.514 | 100,0 % |
| 2 Teile | 6.448 | 6.071 | 441 | 5.630 | 12.078 | 62,9 % |
| 3 Teile | 6.572 | 6.077 | 371 | 5.706 | 12.278 | 55,9 % |
| 4 Teile | 6.429 | 6.063 | 464 | 5.599 | 12.028 | 51,4 % |
| 4 Teile mit Schichten | 6.599 | 6.256 | 452 | 5.804 | 12.403 | 51,6 % |
| 4 Teile mit Zellgruppen | 6.502 | 6.158 | 452 | 5.706 | 12.208 | 51,9 % |
| 6 Teile | 6.591 | 6.213 | 389 | 5.824 | 12.415 | 48,0 % |
| 8 Teile | 6.558 | 6.258 | 464 | 5.794 | 12.352 | 46,8 % |
| 16 Teile | 6.561 | 6.240 | 491 | 5.749 | 12.310 | 43,9 % |

Über alle 240 Sitzungen mit Entwicklung entstanden 62.471
Verbindungen. 183.115 wurden abgebaut, darunter 4.258 der
neu entstandenen. Aus 245.760 Anfangskontakten blieben so
insgesamt 125.116 Kontakte am Ende. Die Kennungen und Endpunkte
stimmen mit dem unabhängig aus den Änderungen rekonstruierten
Endzustand jeder Sitzung überein.

## Wie viel erklärt die räumliche Suche?

Alle 62.471 neuen Verbindungen lagen innerhalb des Suchradius
von 0,25 Modelleinheiten mit einer numerischen Toleranz von
0,000001. Bei vier gemischten Teilen betrug die mittlere Distanz
der erhaltenen alten Kontakte 0,511, die der erhaltenen neuen
Kontakte 0,173. In der räumlichen Referenz lagen beide Mittelwerte
mit 0,177 und 0,175 nahe beieinander.

Für vier gleich große Teile wären bei zufälliger Einteilung
zweier verschiedener Zellen 63 von 255 möglichen Partnern im
selben Teil. Das entspricht 24,7 Prozent. Diese Orientierung
berücksichtigt bereits besetzte Verbindungen und die tatsächlichen
Zellpositionen nur unzureichend.

**Nachträgliche Gegenrechnung.** Für jedes tatsächliche Ziel
betrachten wir zum Zeitpunkt der Neubildung alle anderen Kernzellen
im Suchradius, die noch keinen Kontakt zu diesem Ziel haben. Der
Zustand vor dem gesamten Entwicklungsschritt zählt, auch wenn
im selben Schritt ein Kontakt verschwindet. Wie oft würde eine
gleichverteilte Wahl unter diesen freien Nachbarn innerhalb des
Teils bleiben? Wir mitteln die Anteile erst über Neubildungen
je Sitzung und bilden dann den Median über die Starts. Hier zählen
alle gebildeten Kontakte, auch die später wieder entfernten.

| Schaltung | Tatsächlich innerhalb bei Bildung | Erwartet bei freier lokaler Wahl |
|---|---:|---:|
| 2 Teile | 49,0 % | 49,1 % |
| 3 Teile | 32,6 % | 31,9 % |
| 4 Teile | 22,3 % | 23,5 % |
| 4 Teile mit Schichten | 23,4 % | 23,5 % |
| 4 Teile mit Zellgruppen | 23,5 % | 23,3 % |
| 6 Teile | 15,3 % | 15,8 % |
| 8 Teile | 10,4 % | 11,2 % |
| 16 Teile | 4,5 % | 4,8 % |

Die beobachteten Mediane liegen nahe dieser einfachen
Vergleichsrechnung. Sie berücksichtigt weder Aktivität noch
die Bewertung der Kandidaten durch das Framework. Die frei
wählbaren Nachbarn und die tatsächlichen Zielzellen hängen bereits
vom bisherigen Verlauf ab. Daraus folgt kein Beleg für zufälliges
Wachstum oder eine aktive Bevorzugung fremder Hemisphären.

## Wann wich die Tastenauswahl ab?

Für die räumliche Referenz und für vier Teile mit Zellgruppen
lief je eine zweite Sitzung mit `--fixed-topology`. In beiden
Kontrollen blieben alle Kontakte erhalten. Bei 2.610 bzw. 1.346
der jeweils 24.576 Kernkontakte änderte sich das Endgewicht.

| Freie Entwicklung gegenüber fester Topologie | Erste andere Tastenwahl im Fenster | Paare bis dahin mit gleichen Bildern | Fenster mit anderer Wahl | Paare mit abweichenden Eingabebildern im Verlauf |
|---|---|---:|---:|---:|
| Räumlich | 13-mal im 3., 11-mal im 4. | 24/24 | 887/960 | 14/24 |
| Vier Teile mit Zellgruppen | 18-mal im 3., 5-mal im 4., einmal im 5. | 24/24 | 880/960 | 13/24 |

Bis einschließlich der ersten abweichenden Auswahl stimmen in
jedem Paar die Prüfsummen der gesehenen Bilder und die Zahlen
sensorischer Impulse überein. Spätere Bildunterschiede können
ihrerseits das Verhalten ändern. Insgesamt gab es in 143 von
288 Sitzungen mindestens einen Bildwechsel einschließlich des
abschließenden Bildes. Sämtliche Sitzungen blieben in der
Auswertung. Für die Tasten gab es kein Richtigkeitskriterium.

Für die Langzeitreihe ist entscheidend, die Anfangseinteilung,
die aktuelle räumliche Nachbarschaft und die funktional beteiligten
Gruppen getrennt zu verfolgen. Die nächste Gegenprobe sollte
bei gleichem Kontaktbudget die räumliche Zuordnung der Teile
variieren und bei Rückkehr zur alten Umwelt den Erhalt bereits
erworbener Handlungen prüfen.

## Zeit und Wiederholung

Eine Sitzung umfasst **zwei Sekunden Modellzeit**. Die monotone
Hostzeit lag pro Aufruf zwischen 3,94 und 4,93 Sekunden, im Median
bei 4,31 Sekunden. Darin stecken Gaststart, Tastaturprüfung,
Aufzeichnung und Ausgabe. Bis zu drei Gäste liefen gleichzeitig.
Diese Kurzläufe bilden unabhängige Sitzungen. Sie liefern keine
durchgehende Entwicklungslinie und keinen Durchsatzwert für
den Debian-Desktop.

Ab `NERVA_Modell/research` verwendet die Nachrechnung nur das
Archiv und die Python-Standardbibliothek. Die Grafik benötigt
zusätzlich Matplotlib und NumPy.

```sh
python3 -B -S -m sensory_model.visual_growth
python3 -B -S -m unittest sensory_model.test_visual_growth
python3 -B -m sensory_organization.visual_growth_figure
```

Der folgende Aufruf startet neue isolierte VGA-Gäste. Er benötigt
das gebaute reguläre Modell, QEMU, GNU binutils und lokale
Unix-Sockets. Wir verwendeten QEMU 11.2.0. Benutze für eine
unabhängige Messung einen neuen Ordner und Archivnamen. Bereits
vollständig gespeicherte Sitzungen desselben Versuchs können
bei einer Fortsetzung wiederverwendet werden. Die Hostzeiten
einer Neumessung unterscheiden sich. Auch die Gastbilder können
durch den realen Takt variieren.

```sh
python3 -B -S -m sensory_model.build --offline --test --vm
python3 -B -S -m sensory_model.visual_growth --simulate target/guest-growth-repeat \
  --jobs 3 --archive target/guest-growth-repeat.jsonl.xz
```

Das Archiv enthält die Modellberichte, die Kontaktlisten vor und
nach den 40 Fenstern, die Strukturänderungen, die Zeitreihe,
die Prüfsummen der 41 Bilder je Sitzung sowie die Kennung des
ausführbaren Programms. Die Bilder selbst und die Gastlaufwerke
bleiben außerhalb des Archivs.
