# I01 · Freie Wahl zwischen einem Zyklus und einer Zufallsfolge

[Vorabfestlegung und Aufnahmecode](https://github.com/SirGator/NERVA_Modell/tree/b02d79587ba09541d879316999b0a0bfb64d5f5b/research/intrinsic) ·
[Auswertung der Bewegungen](https://github.com/SirGator/NERVA_Modell/tree/f40e08278de0dff38072dff51bff0895c8a6b3ee/research/intrinsic) ·
[Formale Kontrollen](https://github.com/SirGator/NERVA_Math/blob/06546a9df330d284ae0edaa47fa72e1a7e1c84f0/research/validation/CheckIntrinsicMotivation.lean)

## Ergebnis im Debian-Gast am 12. Dezember 2026

**Kein Lernverfahren bestand das vorher festgelegte Kriterium.** In
2.048 neuronalen Fenstern wurden 1.012-mal das zyklische und 1.013-mal
das pseudozufällige Licht bewegt. Es gab 23 Pausen. Alle 32 Netzläufe
besuchten beide Seiten. Die vier externen Zufallsläufe trugen weitere
256 Tastendrücke bei und gehen in diese Summen nicht ein.

Der annähernde Gleichstand fasst sehr verschiedene Verläufe zusammen.
Ein positives Ergebnis hätte bei jeder Größe und bei beiden Startwerten
mehr zyklische als zufällige Bewegungen erfordert, jeweils mit einer
größeren Differenz als in der passenden eingefrorenen Kontrolle.

### Was sich mit der Erfahrung änderte

Die Tabelle zählt Entscheidungen über zwei Startwerte und beide
Zuordnungen. Jede Zeile umfasst 256 Gelegenheiten. Die Differenz ist
die Zahl der zyklischen Bewegungen abzüglich der Bewegungen auf der
Zufallsseite. Jede Hälfte umfasst 128 Gelegenheiten. Ein Wechsel ist
hier eine andere Taste als beim letzten Tastendruck, auch nach Stille.

| Bedingung | Kernzellen | Zyklus | Zufall | Stille | Differenz erste Hälfte | zweite Hälfte | Wechsel |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Eingefroren | 128 | 127 | 125 | 4 | −12 | +14 | 131 |
| Eingefroren | 256 | 139 | 116 | 1 | +14 | +9 | 128 |
| Paar-STDP | 128 | 126 | 128 | 2 | −7 | +5 | 135 |
| Paar-STDP | 256 | 127 | 127 | 2 | +1 | −1 | 128 |
| Mit Ratenkorrektur | 128 | 131 | 121 | 4 | −7 | +17 | 128 |
| Mit Ratenkorrektur | 256 | 114 | 141 | 1 | −5 | −22 | 136 |
| Hippocampus-Konfiguration | 128 | 123 | 128 | 5 | +9 | −14 | 118 |
| Hippocampus-Konfiguration | 256 | 125 | 127 | 4 | +8 | −10 | 129 |
| Externe Zufallstasten | — | 128 | 128 | 0 | 0 | 0 | 120 |

Über alle Netzläufe gab es 1.033 Wechsel. Die längste Serie derselben
Taste hatte 11 Anschläge. Der exakte Gleichstand der externen Kontrolle
folgt aus der Kopplung ihrer Tastenfolgen beim Seitentausch.

| Differenz über 128 Gelegenheiten je Paar | 128 Zellen, 71 | 128 Zellen, 73 | 256 Zellen, 71 | 256 Zellen, 73 |
| --- | ---: | ---: | ---: | ---: |
| Eingefroren | −4 | +6 | +9 | +14 |
| Paar-STDP | −3 | +1 | +5 | −5 |
| Mit Ratenkorrektur | +21 | −11 | −9 | −18 |
| Hippocampus-Konfiguration | +9 | −14 | −8 | +6 |

Beispielsweise erreichte die Ratenkorrektur bei 128 Kernzellen mit
Startwert 71 einen Vorsprung von 21 Bewegungen für den Zyklus. Bei
Startwert 73 lagen die Zufallsbewegungen um 11 vorn. Auch bei
eingefrorenen Netzen wechselte die Präferenzrichtung zwischen
Zeithälften. Beide Größen hatten dieselben 256 Sensoren, zwei
Motorzellen und zwei Kopierkanäle. Die Startwerte 71 und 73 variieren
gleichzeitig die Erzeugung des Netzes und den Strom der Umgebung.
Sie sind zwei Kopplungen. Sie trennen diese Einflussgrößen nicht.
Die 3,2 Modellsekunden pro Start erlauben keine Aussage über ausgedehnte
Lernphasen oder eine Schwelle der Netzwerkgröße.

## Neuronale Messung und Kontrollen

Alle Varianten wählten im ersten Fenster innerhalb ihres Paares
dieselbe Aktion. Im zweiten Sensorbild unterschieden sich die beiden
Seitenzuordnungen in jedem Paar. Alle 16 Netzpaare entwickelten bis
einschließlich Fenster 10 mindestens eine abweichende Wahl. Von
1.024 zeitlich zugeordneten Gelegenheiten ergaben 469 unterschiedliche
Handlungen, davon 126 bei übereinstimmenden A- und D-Impulszahlen
zwischen den Läufen. Nach der ersten Trennung unterscheiden sich auch
die Handlungsgeschichten. Die 469 Fälle sind keine isolierten
Wirkungen einzelner Bilder.

In 1.261 der 2.048 neuronalen Fenster waren beide positiven
Motorzählungen gleich. In dieser Situation entscheidet der frühere
erste Impuls. In 17 dieser Fenster blieb die Ausgabe stumm, in
weiteren sechs gab es gar keinen Motorimpuls. Eine Betrachtung
nur der Impulszahl würde einen großen Teil der Motorik verfehlen.

| Bedingung über acht Netzstarts | Impulse aller Regionen | gebildete Verbindungen | entfernte Verbindungen | summierte Gewichtsbewegung |
| --- | ---: | ---: | ---: | ---: |
| Eingefroren | 398.034 | 0 | 0 | 0 |
| Paar-STDP | 242.286 | 6.220 | 19 | 193,28 |
| Mit Ratenkorrektur | 241.329 | 6.215 | 21 | 124,46 |
| Hippocampus-Konfiguration | 154.192 | 6.757 | 895 | 54,57 |

Die Summe absoluter Gewichtsänderungen ist kein Wissensmaß. Die
Hippocampus-Variante ändert Adaptation und Verschaltung zusammen.
In dieser Studie wurde kein chemisches Feld zugeschaltet. Es wurde
kein zusätzlicher Mechanismus zur Steuerung von Interesse eingebaut.

## Wie gut war der visuelle Abgleich?

* Genau 16 verschiedene Kamerabilder entsprachen den 16 möglichen
  Stellungen. Jede Bewegung änderte 47.816 RGB-Pixel und 24 der
  256 Grauwertfelder. Bei ganzzahliger Auswertung der Helligkeit mit
  Gewichten 2126, 7152 und 722 sind die Gesamtsummen identisch.
* Im tatsächlichen Sensor mit 32-Bit-Fließkommazahlen schwanken die
  Summen um bis zu 0,000008837. Der exakte Symmetriesatz
  `blind_swap` gilt unter einer Gleichheitsannahme. Die Summen am
  Eingang erfüllen diese Annahme nur näherungsweise. Zudem sieht das
  Netz räumliche Muster und die Bewegungsrichtung.
* Eine nachträgliche Rechnung in `rounding.py` reproduzierte alle
  380.621 protokollierten Sensorzellimpulse samt Zeitpunkt. In einer
  reinen Offline-Kontrolle ersetzten wir die Ratenänderung beim
  Aufleuchten durch dasselbe mittlere 4×3-Muster an allen acht Orten.
  Hintergrund und erlebte Bildfolge blieben erhalten. Der größte
  Unterschied betrug 0,000403 Hz. In jedem Netzlauf änderten sich
  Impulszeiten. Von 380.621 Originalereignissen hatten 115.052 im
  Vergleich kein Ereignis mit exakt gleicher Kanalnummer und Zeit.
  Die Gesamtsumme von 380.622 wich nur um eins ab. Nur 25 der
  524.288 Kombinationen aus Kanal und Fenster änderten ihre Impulszahl.
  Der Vergleich endet an den Sensorzellen. Er sagt nichts darüber,
  welche Tasten mit diesen geänderten Impulsen gewählt worden wären.
* Die ungeschnittene Aufnahme umfasst 4.519 Bilder bei 10 Hz ohne
  Kamerawiederholungen. Sämtliche 2.304 Bewegungs- oder Ruhefenster
  passen zum Gastbild, einschließlich der letzten Wirkung jedes
  Durchgangs. Alle 2.048 neuronalen Fenster wurden aus archivierten
  Vollbildern und eigenen Aktionskopien wiederholt. Die neuronalen
  Messwerte stimmten vollständig überein, alle 32 Endzustände waren
  bytegleich. Die Ausführungszeit des Hostprozesses blieb beim
  Vergleich unberücksichtigt.

## Was offen bleibt

Die Aktivität reagiert auf die Anordnung der Angebote. Eine stabile
Vorliebe für erlernbare Folgen ist in diesen Daten nicht nachgewiesen.
Weder Vorhersagefortschritt noch selektive Aufmerksamkeit, Langeweile
oder ein eigenes Bedürfnis nach Information wurden direkt gemessen.

Am wichtigsten ist jetzt ein Test mit unabhängig variierten
Netz- und Umgebungsstartwerten, unbekannten Ortspermutationen,
unterschiedlich vertrauten Regeln und längerer Erfahrung. Vor einer
Interpretation als Interesse müssen eigene Vorhersagen des Netzes
auf denselben zurückgehaltenen Übergängen vor und nach dem Lernen
besser werden. Dabei zählen auch Verschlechterungen. Erst danach
lässt sich prüfen, ob diese Veränderung die weitere Wahl erklärt.
