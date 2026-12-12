# H100 · Ein zusammenhängender Kern mit bis zu 100 Millionen Neuronen

**Der größte Lauf gelang.** Auf einem Ryzen 9 7900X mit 61 GiB nutzbarem
RAM brauchte der Prozess 4,61 GB. 40 ms Modellzeit kosteten im Mittel
1,80 s. Bei vertauschten Seiten wählte das große Netz sechsmal die
regelmäßige Bewegung, neunmal die pseudozufällige und blieb neunmal
still. Für eine höhere kognitive Leistung mit wachsender Zellzahl
gibt es hier keinen belastbaren Anhaltspunkt.

[Versuchsplan](H100.md) · [Modell](../examples/hundred.rs) ·
[Serieller Vergleich](../examples/hundred/reference.rs) ·
[Nachprüfung](hundred_audit.py) · [Unterricht und Blindtest](H101.md)

## 14 reale Verläufe in Debian 13

Jede Zeile enthält ein Paar mit vertauschten Seiten. Je 12 Eingabebilder
zu 40 ms Modellzeit. A bewegt das linke Licht, D das rechte. Externe
Einrichtung über F1 bzw. F2 vor Übergabe. Danach keine Eingabe durch
den Versuchsleiter. Die beiden Läufe jeder Größe beginnen neu mit
demselben Seed 71. Ein einzelnes Netz umfasst jeweils den gesamten
Kern sowie 260 zusätzliche Ein- und Ausgabezellen.

| Kernzellen | Zyklus | Zufall | Stille | Zyklus erste / zweite Hälfte | Erste abweichende Wahl¹ | Übertragungen zwischen Bereichen in Mio. |
|---:|---:|---:|---:|---:|---:|---:|
| 100 000 | 11 | 9 | 4 | 5 / 6 | 3 | 2,94 |
| 1 Mio. | 11 | 8 | 5 | 6 / 5 | 4 | 29,42 |
| 5 Mio. | 5 | 9 | 10 | 2 / 3 | 6 | 148,11 |
| 10 Mio. | 9 | 13 | 2 | 4 / 5 | 2 | 292,73 |
| 25 Mio. | 9 | 10 | 5 | 6 / 3 | 7 | 728,91 |
| 50 Mio. | 8 | 12 | 4 | 4 / 4 | 3 | 1 472,72 |
| 100 Mio. | 6 | 9 | 9 | 4 / 2 | 4 | 2 927,25 |

¹ Erstes unterschiedliches Fenster im Paar, ab 1, Stille zählt als Wahl.
Die zugrunde liegenden Bildfolgen unterscheiden sich jeweils spätestens
dort. Nach der ersten abweichenden Handlung verändern die Netze selbst
ihre weitere Erfahrung. In allen 39 stillen Fenstern lagen motorische
Impulse vor, deren Zahl und erster Zeitpunkt auf beiden Seiten gleich
waren. Insgesamt 59 Wahlen des Zyklus und 70 Wahlen der Zufallsseite.
Die 168 Fenster sind zeitlich abhängig und keine unabhängigen Stichproben.

Bei 100 Mio. feuerten im ersten Verlauf 98 889 527 und im zweiten
98 865 741 verschiedene Kernzellen mindestens einmal. Zusammen 1 497 130 404
Kernimpulse, 5 854 499 320 zugestellte rekurrente Signale, 3 417 546 039
Gewichtszunahmen und 3 223 261 855 Abnahmen. Wiederholte Änderungen
derselben Synapse zählen mehrfach. Es gibt keine semantische Bewertung
in der Rückkopplung. Der Vorgang belegt weder Vorhersage noch Interesse,
Gedächtnisleistung oder funktionale Spezialisierung.

## Zeit, Speicher und Fortsetzung

Dezimale MB, echte Prozess-Spitze je Paar über alle vier gestarteten
Prozesse, größte einzelne Datei. Pro Fenster vier Takte inklusive
Messzählern. Die Anfrage umfasst zusätzlich Lesen des schon erfassten
Bildes, Kodierung und Prozesskommunikation. Speichern und Wiederanlauf
sind Mittel über vier bzw. zwei Vorgänge. Der Dateicache war aktiv.

| Kernzellen | RSS MB | Datei MB | Berechnung ms | Anfrage ms | Speichern s | Laden s |
|---:|---:|---:|---:|---:|---:|---:|
| 100 000 | 48,71 | 4,72 | 3,89 | 8,15 | 0,026 | 0,004 |
| 1 Mio. | 54,92 | 44,32 | 24,82 | 29,21 | 0,056 | 0,027 |
| 5 Mio. | 239,63 | 220,32 | 107,09 | 111,24 | 0,243 | 0,109 |
| 10 Mio. | 469,77 | 440,32 | 204,61 | 208,92 | 0,442 | 0,217 |
| 25 Mio. | 1 160,87 | 1 100,32 | 480,45 | 484,60 | 1,043 | 0,533 |
| 50 Mio. | 2 310,84 | 2 200,32 | 907,39 | 911,20 | 2,052 | 1,107 |
| 100 Mio. | 4 608,18 | 4 400,32 | 1 798,44 | 1 802,44 | 3,709 | 2,515 |

Im größten Netz entsprechen 0,96 s Modellzeit in zwei Verläufen 43,16 s
Berechnung. Etwa Faktor 45 bis Echtzeit, noch ohne GUI und Sicherung.
Die 61 GiB reichen für dieses feste Profil. Der bestehende volle
Objekttyp belegt hier 224 Byte pro Neuron und 200 Byte je Synapse.
Bei exakt derselben Anschlusszahl ergäben allein 100 000 260 Objekte und
500 000 384 Kontakte 122 400 135 040 Byte (113,99 GiB). Hinzu kämen
Indizes, Ereignisse und weitere Lernzustände. Eine Maschine mit 128 GiB
wäre damit für die volle dynamische Simulation keineswegs abgesichert.
Der [frühere Millionenversuch](../observatory/MILLION.md) hat ein anderes
Lern- und Wachstumsprofil und ist kein direkter Geschwindigkeitsvergleich.

Der kompakte Kern verwendet 24 Byte für Zellzustände und 20 Byte für
vier Gewichtsbeträge und fünf gepackte Zeitspuren, also anteilig 5 Byte
je rekurrentem Kontakt einschließlich gemeinsamer Zielspur. Zwei Bytes
je Kernzelle speichern die wechselnden Impulspuffer. Die Anschlüsse
sind implizit. Visuelle Quelle und Stärke folgen aus Index und Seed.
Inhibitorische Quellen haben feste Gewichte. Alle erregenden
rekurrenten Verbindungen verwenden lokale Paar-STDP. Bei 100 Mio.
sind das 320 Mio. plastische Verbindungen. Ohne Eingang entfällt die
Integration. Etwa 58 % der Zellbesuche führten zur Integration,
die Suche nach Eingängen benötigt weiterhin einen vollen Durchgang.
Der normierte Durchsatz bei einem Durchgang über 46 Byte pro Zelle
und Takt beträgt 10,23 GB/s. Das ist keine Messung des DRAM-Verkehrs.

[Lean](https://github.com/SirGator/NERVA_Math/blob/41d956905b52b79bb9cd45ee467319102b2b3ae3/research/validation/CheckHundredMillion.lean)
belegt den Zusammenhang und die Aufteilung an allen sieben Größen.
Ein einzelner Ausgangspunkt erreicht auf den rekurrenten Wegen in
höchstens vier Schritten einschließlich sich selbst höchstens 41 Orte.
Ohne weitere Einspeisung bräuchte man im größten Ring mindestens
2 439 025 anfangs betroffene Orte, um alle Zellen zu erreichen.
Ein visueller Kanal kann gleichzeitig viele Orte ansprechen. Die
Schranke betrifft daher keine Mindestzahl von Rezeptoren.

## Prüfungen gegen Referenz und Aufnahme

* Die unkomprimierte serielle Simulation mit 4 096 Kernzellen auf
  genau demselben Zeitraster und 16 Zeitpunkten reproduzierte
  65 536 Zellzeitpunkte, 262 144 Gewichte und 327 680 Alterswerte.
  Synthetische Bilder, Dunkelphase und Tastenkopien prüfen den
  Rechenweg. Der Vergleich gilt für dieses Profil. Er liefert keine
  Gleichwertigkeit mit kontinuierlichen Verzögerungen, struktureller
  Plastizität, chemischen Feldern oder zusätzlicher Homöostase.
* Nach Fenster sechs jeder realen Aufnahme Neustart aus der Datei.
  Offline folgten alle 14 Läufe nochmals jeweils ohne Unterbrechung.
  Alle 168 Entscheidungen und alle ausgegebenen Messfelder außer
  Laufzeiten stimmten überein. Alle 14 letzten Zustandsdateien waren
  jeweils bytegleich gemäß SHA-256. Der letzte reale Tastenbefehl
  ist ein gesonderter Teil der Wiederherstellung aus dem Journal.
* 301 protokollierte Geräte- und Übergabeereignisse, alle Lichtpositionen
  inklusive Schlussbilder und jeder regionale Ausgang gegen die
  vier zugehörigen Zustellungen im nächsten Takt geprüft. Lokale
  Vollaufnahme 179,7 s mit 1 797 Bildern bei 10 Hz. 25 wiederholte
  Kamerabilder beim Speichern. Keine ausgelassene Entscheidung.
* Bei einem identischen I01-Eingangsverlauf über zwölf Fenster und
  sechs Wiederholungen je Konfiguration waren acht Threads bei 100 000
  und 1 Mio. Zellen 4,40- bzw. 5,16-mal schneller als ein serieller
  Durchlauf über dieselben acht Bereiche. Mit Bild und Kommunikation
  2,63- und 4,58-mal. Bis auf Zeiten identische Ergebnisse und
  bytegleiche Endstände.
* Die vier Hardwaretests der CUDA-Bibliothek auf einer RTX 3060 mit
  12 GiB bestanden. Bei 8 192 Testzuständen waren alle 825 Impulse
  identisch, maximale numerische Abweichung 0,00003052 bei der
  Integration. Bei kleiner synchronisierter Last mit CPU-Ereignisplanung
  und GPU-Zellrechnung betrugen die Mediane von sechs Paaren für 32
  Batches bei 8, 128 und 2 048 Zellen auf CPU jeweils 0,19, 4,67 und
  123,16 ms, hybrid 2,58, 8,17 und 142,79 ms. Alle 21 Paare inklusive
  Aufwärmen stimmten in Berichten und Ereignissen überein. H100 selbst
  lief auf der CPU. Eine resident auf der GPU laufende Version des
  Rings einschließlich lokaler STDP wurde hier nicht gemessen.

## Kontrollen mit festgehaltenen Bildern und Tastenkopien

Die zwölf Eingaben des ersten Verlaufs wurden ohne VM an alle sieben
Größen gegeben. Die abweichenden Entscheidungen hatten in dieser
Kontrolle keine Folgen. Bei identischen 2 825 visuellen Impulsen
feuerten je nach Größe 98,8690 bis 98,8740 % der Kernzellen mindestens
einmal. Die neuen Folgen unterschieden sich gegenüber dem jeweiligen
eigenen Live-Durchlauf in 0, 6, 8, 4, 2, 8 und 6 von 12 Fenstern in
aufsteigender Größenfolge. Bei identischer Vorgeschichte über alle
Größen entfällt der Einfluss verschiedener besuchter Bildfolgen.
Motorstichprobe und relative Verbindungsdichte ändern sich weiterhin.

Bei 100 000 und 1 Mio. Zellen wurde dieselbe Folge achtmal mit
fortlaufendem Modellzustand wiederholt. Die erste Tastenkopie jeder
Wiederholung ist wie im Original leer. Bis Fenster 73 bzw. 87
feuerte jede Zelle mindestens einmal. Der Poisson-Zustand läuft
ebenfalls fort. Kumulative Aktivierung allein sagt wenig über Lernen.

| Einzelne Änderung bei 100 000 Zellen | Andere Tasten oder Pausen in 96 Fenstern | Kernimpulse |
|---|---:|---:|
| Unverändert | 0 | 6 114 741 |
| Übertragene Gewichte eingefroren | 0 | 6 112 308 |
| Abstände ±17 statt ±12 517 bei gleichem Grad | 45 | 6 114 552 |
| Nur ±1, halbe Kontaktzahl | 39 | 5 684 718 |
| 8 × 8 visuelle Mittel auf dieselben 256 Kanäle verteilt | 59 | 6 143 712 |

Die eingefrorene Kontrolle veränderte bereits in Fenster 3 die
Kernimpulszahlen, in Fenster 49 die Ankünfte am Motor und in Fenster
78 den Zeitpunkt eines Motorimpulses. Die letzte Wahl blieb jeweils
gleich. Bei ±17 bleiben auch Vorzeichen und Startgewichte erhalten.
Nur ±1 reduziert zugleich die anfängliche rekurrente Gewichtssumme
auf 49,966 %. Die gröbere Abtastung bindet je vier Rezeptoren an
denselben Helligkeitswert. Diese Kontrollen ändern Empfindlichkeit
und Aktivität. Sie bewerten keine Güte einer Lösung.

## Offene technische und kognitive Fragen

Die wichtigsten Grenzen sind die geringe Reichweite pro Takt und die
Verdichtung auf zwei Ausgänge. Ein Mechanismus für Strukturwachstum
müsste neue Kontakte und Verzögerungen neben dem festen Ring mit
begrenztem Zusatzspeicher führen, beim Speichern einschließen und
gegen den seriellen Planer prüfen. Schon ein zusätzlicher Kontakt
von acht Byte pro Zelle würde 0,8 GB beanspruchen, vor Zeitspuren
und Warteschlangen. Ein gröberes Raster oder das Entfernen lokaler
Lernregeln wäre ein anderes Experiment. Für einen GPU-Vergleich
sollten Zustände und Impulspuffer über viele Takte auf dem Gerät
bleiben. Die bisherigen kleinen Transfers messen diesen Fall nicht.

Für eine mögliche Schwelle sind weitere unabhängige Startwerte,
längere aktive Lernphasen, mehrere Aufgaben und getrennte Prüfungen
zur Erinnerung erforderlich. Ein höherer Durchsatz oder ein
größerer Kern genügt nicht als Kriterium. Der [Folgeversuch](H101.md)
verwendet die Endstände der ersten und letzten Größenstufe im
Unterricht und bei gegensätzlichen schriftlichen Aufgaben.

## Reproduktion der Eingabekontrollen

Nach dem [vollständigen Audit](hundred_audit.py) aus research mit
denselben lokalen Archiven und derselben Binärdatei starten. Das
[Kontrollprogramm](hundred_controls.py) prüft vor der Ableitung
temporärer Modellvarianten die genauen Quellen. Die große Serie
erfordert eine Gruppe mit höchstens 8 GiB und deaktiviertem Swap.

```bash
python -m intrinsic.hundred_controls "$H100" "$BIN" --check-only --cpu-archive "$I01" --max-cells 100000000
python -m intrinsic.hundred_controls "$H100" "$BIN" "$PRIVATE/controls" --cpu-archive "$I01" --max-cells 100000000
```

Der zweite Aufruf erzeugt ein neues lokales Ziel. Ohne Größenangabe
bleibt die Kontrolle bei 100 000 Zellen. Ohne I01-Archiv wird auch
für den CPU-Vergleich die erste H100-Folge benutzt. Die portable
Fassung wurde gegen die ursprünglichen fünf 96-Fenster-Kontrollen
bei 100 000 Zellen erneut geprüft.
