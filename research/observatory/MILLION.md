# Eine Million Kernzellen vor dem Debian-Desktop

12. Dezember 2026 · [Versuchsplan](PLAN.md) · [Größenvergleich](SCALING.md) ·
[Versuche mit sichtbarer Aufgabe](DESKTOP.md)

**Eine einzelne Rücktaste in zwölf Fenstern.** Die verteilte
Projektion leitet visuelle Signale bis zur Motorik. Bei elf Gleichständen
bleibt der Decoder stumm. Diese Probe misst Aktivität und Rechenaufwand.
Die Versuchsleitung startete Thunar. Das Netz hatte keinen sichtbaren
Arbeitsauftrag. Es gibt keinen Beleg für erlernte Navigation.

## Messung im Gast

Debian 13 mit Xfce und Seed 42, ganzer Bildschirm über 16×16 RGB,
Poisson, kortikales Profil, Ausgradparameter 4, verteilte Projektion,
laufende Paar-STDP, Homöostase, Entwicklung, motorische Rückkopplung
und Aktionskopien. Die sieben Ausgänge sind links, rechts, hoch,
runter, Enter, Escape und Rücktaste. Alle 12 Fenster dauern je 50 ms
Modellzeit. Die visuellen Verläufe wurden nach dem ersten Bild durch
unterschiedliche Rechenzeiten und Handlungen verschieden.

| Größe | 256, Faktor 1 | 256, Faktor 8/36 | 1.000.000, Faktor 1 |
|---|---:|---:|---:|
| Gesamtzahl Zellen | 1.038 | 1.038 | 1.000.782 |
| Direkte Kernquellen je Motor | 29 | 29 | 36 |
| Anfangssynapsen | 4.341 | 4.341 | 5.000.294 |
| Neuanlagen / Abbau | 1.024 / 0 | 1.024 / 0 | 3.563.301 / 1.933 |
| Endsynapsen | 5.365 | 5.365 | 8.561.662 |
| Spikes gesamt | 37.278 | 37.261 | 11.813.688 |
| Ankünfte vom Kern an Motoren | 14.323 | 14.332 | 2.805 |
| Motorspikes | 406 | 366 | 351 |
| Gleichstände insgesamt / am Maximum | 12 / 12 | 10 / 9 | 11 / 8 |
| Ausgaben | keine | Escape, Hoch | Rücktaste |
| Median Schrittzeit | 41,88 ms | 42,34 ms | 77,59 s |

Alle zwölf Bilder des kleinen Ausgangslaufs waren pixelgleich.
Mit verändertem Gewicht waren es zwei verschiedene Bilder, bei der
Million zwölf. Die Uhr lief weiter. Der Faktor 8/36 war vorab
festgelegt. Seine Herleitung wurde nach dem Auslesen der
tatsächlichen Kantenzahlen für das kleine Netz korrigiert.
Die [getrennte Gegenprobe](SCALING.md) hält die Historie fest.

Das große Netz enthielt 768 Bildzellen, eine Million Kernzellen,
sieben Motoren und sieben Rückmeldezellen. Pro Fenster feuerten
547.214 bis 656.322 Kernzellen. Der Median betrug 611.680,5.
Im achten Fenster zählten wir 4, 4, 4, 4, 3, 4, 5 Motorspikes.
Bei 548,202 s wurde die Rücktaste entschieden. Der Ordner blieb
sichtbar. Die 63.968.007 Erhöhungen, 76.803.830 Absenkungen und
6.004.072 Homöostaseereignisse sind einzelne Vorgänge. Eine Kante
kann mehrfach vorkommen.

## Aufwand und Messkontrolle

Der Ryzen 9 7900X mit rund 61 GiB nutzbarem RAM rechnete auf der CPU.
Der beobachtete Prozess benötigte für die zwölf Modellschritte
894,02 s gegenüber 899,20 s im getrennten unbeobachteten Prozess.
Sie liefen zeitlich überlappend. Planung und Systemlast beeinflussen
die Werte. Eine Beschleunigung durch Beobachtung lässt sich daraus
nicht ableiten. Im Median nutzte der beobachtete Prozess 98,33 %
eines Kerns und 7.506,6 MiB RAM. Der höchste gemessene resident
belegte Speicher betrug 8.879,64 MiB. GPU-Auslastung von 18,5 %
und VRAM von 2.148,5 MiB im Median betreffen das gesamte Gerät.

Der [separate Prozess](mirror.py) hat in allen zwölf Fenstern
Motorzählungen, Tasten und beide Grenzen der Simulationszeit exakt
reproduziert. Die beiden kleinen Läufe lieferten ebenfalls je zwölf
gleiche Zählvektoren und Tasten. Ein vollständiger interner
Zustandsvergleich fand bei diesen drei Proben nicht statt.

Von 1.932 einzeln beobachteten Zellen liegen 27.541 Einzelspikes vor.
Weitere 11.786.147 Spikes sind in den vollständigen Aggregaten
enthalten. Der Film umfasst 9.016 Bilder in 901,6 s mit fünf
protokollierten Wiederholungen. Die Rechenpausen sind Teil der
Beobachtung. Die Modellzeit betrug insgesamt nur 0,60 s.

## Anschlusstest mit Halten und Loslassen

`held45` lief mit 256 Kernzellen, Faktor 8/36 und Seed 45 im Modus
`held`. Drei extern gestartete Anwendungen erhielten 180 Fenster je
Phase. Thunar hatte 50, Mousepad 49 und die Ristretto-Phase 55 aktive
Fenster. Jedes Mal kamen alle sieben Tasten vor. Die Auswahl in Thunar
wechselte sichtbar. Keine Taste wurde über zwei aufeinanderfolgende
Fenster gehalten. Der vollständige interne Zustandsvergleich war
540-mal positiv. Die 120,9 s Kameraaufnahme enthalten 27 s Modellzeit.

Bei identischen Bildern und Rückmeldungen der Originalhistorie
reproduzierte der unbeobachtete Prozess alle 540 Entscheidungen.
Mit Faktor 1 gab es eine einzige Ausgabe, 155 Entscheidungen waren
anders. Ohne Plastizität waren es 51 Ausgaben und 189 Unterschiede.
Ohne Rückkopplung waren es 169 Ausgaben und 265 Unterschiede.
Das sind Offline-Vergleiche. Eine größere Zahl von Tastendrücken
belegt keine höhere Kompetenz.

## Herkunft

NERVA `514ac220`, NERVA_Modell `8cfeee91` und NERVA_Math `bec13c86`
für den ursprünglichen Vergleich. SHA-256 des Modellprogramms
`06fe4c4c433734024a9c03db728a42556ec99da896b09bf5f97ac7b85048164b`.
Nach der Erweiterung um den Skalierungsparameter NERVA_Modell
`005051c1` und NERVA_Math `67b6e9f7` bei unverändertem Kern.
SHA-256 `723e7a1848529fd3f8cb397c60d8cbb05851fe78b686f237c2ab824c99e01b48`.
[Lean](https://github.com/SirGator/NERVA_Math/blob/main/research/validation/CheckMillion.lean)
beweist Bedingungen für Sättigung und Blockade des Decoders. Die
gemessenen Spikezahlen selbst stammen aus dem Modell.
