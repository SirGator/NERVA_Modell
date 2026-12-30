# Welche Gewichte kann NERVA anhand eigener Signale schützen?

**Mit der lokalen Zeitmessung bleiben rund drei Viertel der 1.440
lokalen Kontakte der Zusatzregionen lernfähig. Die Leistung ist
vergleichbar mit dem vollständigen Festhalten dieser Kontakte.**
Gegenüber einer gleich großen Zufallsauswahl bleibt der Vorteil
unsicher. Eine sehr genaue Erkennung des frühen Signalwegs reicht
allein für den Nachweis eines Leistungsvorteils nicht aus.

[Vorabfestlegung][plan] · [Vorserie](calibration.md) ·
[Native Regel][engine] · [Messdaten](results/local-time.json.gz) ·
[Schätzungen](results/local-time-estimates.json.gz) ·
[Unabhängige Kontrolle](audit_local_time.py)

![Erkannte zeitliche Kontaktgruppen und Wirkung auf neue Bilder](figures/local_time.svg)

## Was das Netz selbst ermittelt

Vor einem Lernblock mit vier möglichen Zuordnungen werden 48 zufällige
Elektrodenmuster auf Kopien des Anfangsnetzes präsentiert. Die lokale
Regel erhält für jeden Kontakt die Zeiten der beiden beteiligten
Zellen. Wenn der Median des ersten Spikes an der Quelle um 360 bis
960 µs früher liegt als am Ziel, bleibt das Gewicht auf seinem
Anfangswert. Auch dieser Kontakt überträgt weiter Impulse. Dem Netz
wird für diese Auswahl keine Liste früher und später Quellen gegeben.
Die Zeitstruktur der Schaltung und das Auswertungsfenster sind
weiterhin konstruiert.

Von im Mittel 364 frühen Quellen an späten Zielen findet die Regel
357,38. Die mittlere Abdeckung über beide Orientierungen und alle
40 Starts beträgt 98,18 %. Nur 0,19 weitere Kontakte pro Netz werden
erfasst. Das entspricht im Mittel 357,56 festgehaltenen lokalen
Gewichten. Die Zufallsauswahl hält gleich viele Gewichte fest,
bei exakt gleicher Zielzelle und gleichem Quellvorzeichen.
Auch dabei gehören bereits 238,65 Kontakte zur gesuchten Richtung.

## Wie sich das auf die gelernten Antworten auswirkt

Ein Wechsel zählt nur dann, wenn NERVA dasselbe Bild unter zwei
entgegengesetzten Handlungszuordnungen jeweils richtig beantwortet.
Für die erste und zweite Aufgabe zählen die Ergebnisse nach der
zweiten Übung auf drei ungeübten Bildansichten. Pro Bedingung sind es
3.840 Wechsel aus 40 Starts, jeweils zur Hälfte für die erste und
zweite Aufgabe. Die Unsicherheit wird über ganze Starts ermittelt.

| Lokale Festlegung | Erste Aufgabe | Zweite Aufgabe | Beide im Mittel |
|---|---:|---:|---:|
| Ohne zusätzliche Einschränkung | 29,11 % | 35,05 % | 32,08 % |
| Zufall zur Medianregel | 36,25 % | 41,20 % | 38,72 % |
| **Medianregel** | **40,31 %** | **40,94 %** | **40,63 %** |
| Bekannte Zeiteinteilung | 40,52 % | 41,15 % | 40,83 % |
| Alle lokalen Gewichte fest | 41,15 % | 41,30 % | 41,22 % |
| Paarregel | 39,22 % | 40,78 % | 40,00 % |
| Zufall zur Paarregel | 35,68 % | 39,69 % | 37,68 % |

* **Medianregel gegenüber Zufall** ergibt +1,90 Prozentpunkte mit
  einem 97,5-%-Intervall von −0,29 bis +4,04. Auf 26 Starts liegt
  die lokale Regel vorn, auf zwölf hinten, bei zwei gleichauf.
  Das Intervall lässt sowohl null als auch einen Gewinn über drei
  Punkten zu. Der in der Vorserie beobachtete Abstand von 7,46
  Punkten wiederholt sich in dieser Größe nicht.
* **Medianregel gegenüber allen festen lokalen Gewichten** ergibt
  −0,60 Punkte mit einem 97,5-%-Intervall von −1,46 bis +0,16.
  Das gesamte Intervall liegt innerhalb der vorab festgelegten
  Grenze von ±3 Punkten. Auf 22 der 40 Starts sind die Quoten gleich.
  Ob die verbleibende Plastizität bei weiteren Lernaufgaben hilft,
  ist damit ungeprüft.

Weitere Vergleiche sind beschreibend. Gegenüber uneingeschränktem
lokalem Lernen liegt der Gewinn bei +8,54 Punkten mit einem
95-%-Intervall von +6,33 bis +10,78. Gegenüber Zufall entfallen
+4,06 Punkte auf die frühere und −0,26 auf die spätere Aufgabe.
Die strengere Paarregel verlangt Aktivität im selben Durchgang
und erreicht gegenüber ihrer eigenen Zufallsauswahl +2,32 Punkte
mit einem 95-%-Intervall von +0,21 bis +4,45. Diese Zusatzbefunde
liefern Hypothesen für die Erhaltung früherer Zuordnungen.

## Nachvollziehen

Alle 4.480 vorgesehenen Simulationen wurden ausgeführt. Die
Lernläufe beanspruchten 624 s bei fünf Arbeitern und 2.869
CPU-Sekunden zuzüglich der separaten Kalibrierung. Die unabhängige
Kontrolle reproduziert aus den Spikezeiten 1.280 Kontaktlisten,
2.520 Kennwerte und die beiden vorab festgelegten Intervalle.
Aus dem Verzeichnis `research` lassen sie sich so nachprüfen.

~~~sh
export OPENBLAS_NUM_THREADS=1
p=sensory_organization/results
python3 -B -m sensory_organization.calibration_confirmation "$p/local-time.json.gz" \
  --estimates "$p/local-time-estimates.json.gz"
python3 -B -m sensory_organization.audit_local_time "$p/local-time.json.gz" \
  "$p/local-time-estimates.json.gz"
python3 -B -m sensory_organization.calibration_figure
~~~

[plan]: https://github.com/SirGator/NERVA_Modell/blob/ee1173c7daa56385cc2b7204008cf1ab6e8be7c7/research/sensory_organization/CALIBRATION_PLAN.md
[engine]: https://github.com/SirGator/NERVA_Modell/blob/7a63c7cc30e6fb4a4d87dcc5f814ae4d33114b27/research/examples/sensory_organization/calibration.rs
