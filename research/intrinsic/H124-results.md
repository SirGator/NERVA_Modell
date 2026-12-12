# H124 · Mehr Tasten und eine Reaktion auf die Schrift

**0 von 24 Übungen und 0 von 18 Prüfungen gelöst.** Nach der
lokalen Regelung änderte sich bei jedem der sechs Aufgabenpaare
mindestens eine eigene Wahl, wenn im Auftrag „contents“ durch
„location“ ersetzt wurde. Ohne Regelung blieben alle drei Paare
gleich. Bei keiner Prüfung kamen alle für die jeweilige Antwort
nötigen Tasten vor, selbst wenn man ihre Reihenfolge ignoriert.

[Plan](H124.md) · [Ausgangspunkt H120](H120-results.md) ·
[Motorrechnung H123](H123-results.md) · [Kontrollversuch H125](H125.md)

## Drei Fortsetzungen desselben Netzes

Der Start war der vollständige Zustand von shift nach acht
Übungen in H120 bei Takt 4.144. Eine Million verbundene Kernzellen
in acht Regionen, insgesamt 1.012.346 Neuronen und 52.014.848
logische Kontakte. Alle drei Varianten erhielten weitere acht
Übungen, zusammen nun 16 pro Verlauf mit 81,92 Sekunden Modellzeit
für die Übungen. Es gab einen Ausgangszustand mit Startwert 71.

Im isolierten Debian-13-Gast waren Aufgabe.txt und Terminal bereits
geöffnet. Das Labor demonstrierte in sechs Fenstern mit gesperrter
Ausgabe die Befehle `ls` oder `pwd` mit Eingabetaste. Es stellte
anschließend den leeren Prompt wieder her. In zehn Fenstern zu
je 320 ms entschied das Netz selbst. Ein externer Vergleich der
Motorimpulse gab höchstens eine von 29 physischen Tasten frei.
Das Modell erhielt das gesamte Bild als Helligkeit sowie Zu- und
Abnahme mit je 64 × 64 Kanälen und die Kopie der eigenen letzten
Taste. Der Rückweg der Kopie erreichte 256 Zellen je Taste.
Auftrag, Demonstrationstasten und Bewertung hatten keinen separaten
Eingang. Navigation und selbstständiges Öffnen bleiben ungeprüft.

In den beiden aktiven Varianten regelte jede Motorzelle alle
100 ms ihren Strom anhand der eigenen Vorgeschichte. Die Uhr
startete beim Einschalten. Die lokale Paarplastizität der
rekurrenten Verbindungen lief in allen Übungen. Die Topologie
blieb fest. Im Test waren Gewichte und Motorströme fest, die
Wartung aus. Vor jeder der sechs Prüfungen einer Variante
wurde ihr Endzustand bei Takt 8.240 neu geladen. Es gab eine
gesperrte Vorschau und acht eigene Entscheidungen ohne Unterricht
oder Gesprächspartner. Die Prüfungen wiederholen H120. Sie waren
keine Vorführungen, aber der Versuchsleitung bereits bekannt.

## Abseits der Bildschirmwechsel

Je 72 freie Übungsfenster nach Ausschluss der ersten Entscheidung
direkt nach jeder der acht Wiederherstellungen. Stille bedeutet
null Motorimpulse. Ein unaufgelöster Gleichstand führt ebenfalls
zu keiner Taste.

| Rate | Stille | Gleichstand | Anschläge | Tastenarten | Häufigste | Impulse | Median pro Fenster |
|---|---:|---:|---:|---:|---|---:|---:|
| aus | 53 | 0 | 19 | 11 | i × 5 | 29 | 0 |
| 0,1 | 17 | 1 | 54 | 22 | i × 10 | 477 | 2,5 |
| 1 | 22 | 0 | 50 | 22 | u × 7 | 1.163 | 11 |

Im früheren shift-Verlauf von H120 waren in derselben Auswahl
63 von 72 Fenstern still. Schon die Fortsetzung ohne Regelung
änderte diesen Wert. Mit Rate 1 entstanden mehr als doppelt so
viele Impulse wie mit Rate 0,1, aber vier Anschläge weniger.
Die acht unmittelbar auf Wiederherstellungen folgenden Fenster
lieferten zusätzlich 1.033, 1.241 und 1.183 Motorimpulse und in
jeder Variante acht Anschläge.

Einmal schickte das Netz mit Rate 0,1 in der siebten weiteren
Übung für den Pfad die Zeile `wivowepu` ab. Debian meldete den
unbekannten Befehl. Die nächste Wahl war T. Auf dieses Fenster
entfielen 136 der 477 Impulse. Es folgte keine Korrektur.
Ohne Regelung begann ein Pfadversuch mit dem passenden P.
Die nächste gedrückte Taste war Q.

| Rate | Kernimpulse | Zwischen Regionen | Erhöhungen | Absenkungen | Mittlerer Strom nach 4 / 8 weiteren Übungen |
|---|---:|---:|---:|---:|---:|
| aus | 219.373.340 | 378.938.101 | 264.498.410 | 250.419.590 | 0 / 0 |
| 0,1 | 226.724.656 | 391.619.024 | 276.743.963 | 263.601.639 | 3,195 / 4,232 |
| 1 | 224.520.588 | 387.816.410 | 272.743.477 | 259.274.520 | 5,215 / 4,957 |

Die Tabelle umfasst alle 128 Fenster je Fortsetzung einschließlich
der Vorführungen. Ein Kontakt kann mehrfach aktualisiert werden.
Bei beiden aktiven Raten gab es je 409 Änderungen pro Motor,
insgesamt je 11.861. Kein Strom erreichte ±25. Am Ende lagen
die 29 Werte bei 1,644 bis 6,206 bzw. 1,214 bis 7,973.

## Was änderte sich bei anderem Wort?

Erste abweichende eigene Wahl pro Aufgabenpaar, ab eins gezählt.
Die erste Angabe gilt für den Ordnerinhalt, die zweite für den Pfad.
Die Sätze waren „Display the contents of this folder.“ bzw.
„Show the contents of this folder.“ mit jeweils einer Alternative
mit „location“. In der letzten Spalte erschien Show erst zur
ersten eigenen Entscheidung.

| Rate | Display, bereits sichtbar | Show, bereits sichtbar | Show nach leerer Vorschau |
|---|---|---|---|
| aus | gleich | gleich | gleich |
| 0,1 | 2 · Enter / L | 2 · Enter / O | 5 · W / still |
| 1 | 7 · Q / P | 7 · O / P | 4 · P / still |

Bis einschließlich dieser Entscheidung stimmten die vorherigen
Handlungen und alle Bildpunkte außerhalb der Wortdifferenz
überein. Im Gast unterschieden sich jeweils 2.032 Pixel und im
Sensorbild 2.000. Die [Kontrolle](regulate_keys.py) schließt
die gesperrten Vorschauen ein. Die leeren Vorschauen waren
pixelgleich. Das ist eine Wirkung des Schriftbilds auf die Wahl.
Ein bloßer Unterschied im visuellen Muster kann dafür genügen.

| Rate | Eigene Testfenster | Anschläge | Arten | Motorimpulse | Anschläge ab zweiter Entscheidung | Leere Eingaben mit Enter |
|---|---:|---:|---:|---:|---:|---:|
| aus | 48 | 2 | 1 | 511 | 0 / 42 | 0 |
| 0,1 | 48 | 25 | 9 | 856 | 19 / 42 | 9 |
| 1 | 48 | 41 | 9 | 885 | 35 / 42 | 4 |

Alle 13 abgeschickten Zeilen in den Prüfungen waren laut
Tastenverlauf und sichtbarem Folgebild leer. Bei Rate 0,1
kamen L und W je einmal bei der jeweils anderen Aufgabe vor.
Bei Rate 1 fiel die Wahl fünfmal auf P, davon dreimal bei
Pfadaufträgen. S und D gewannen in keinem der 144 freien
Testfenster, obwohl ihre Motorzellen in jeder Variante feuerten.
Es fehlt bereits die passende Auswahl einzelner Tasten.

Die Gruppen teilen die Vorgeschichte, und nach der ersten
abweichenden Eingabe können sich ihre weiteren Erfahrungen
unterscheiden. Der Vergleich isoliert daher weder die späteren
Gewichtsänderungen noch die Verteilung der Endströme. Es gibt
keinen Nachweis eines erlernten Befehls, einer Übertragung auf
neue Formulierungen oder einer Schwelle der Netzwerkgröße.

## Prüfung und Wiederholung

[Lean](https://github.com/SirGator/NERVA_Math/blob/738c0bd46e42e54882bb7bbca9257b5e3fc847d6/research/validation/CheckTerminalRegulation.lean)
begrenzt im idealen Modell das Gleichgewicht ohne synaptischen
Eingang auf höchstens 0,5 bei Schwelle 1. Ein unterschwelliger
Start kann unter den angegebenen Voraussetzungen allein durch
diese Regelung keinen Impuls auslösen.

Alle 546 Fenster mit 17.472 Takten und 24 vollständigen
Endständen ließen sich reproduzieren. Die [Rezeptorprüfung](regulate_check.py)
bestätigte die Impulszahlen und Übertragungen je Ebene.
Die [separate Motorrechnung](regulate_motors.py) reproduzierte
alle 506.688 Motorproben mit Strom und Impulsen, die Wahlen und
696 vollständige Motorzellzustände an den Speicherpunkten.
Die Kernzeit betrug 89,27 Sekunden, der höchste Speicherstand
des Modellprozesses bei der Erhebung 81.018.880 Byte.
Die beiden Aufnahmephasen ergeben ungekürzt 404,3 Sekunden,
3.125 Kamerabilder und 918 Wiederholungen. Alle Filme bleiben lokal.

Aus `NERVA_Modell/research` mit dem H120-Gast Q, leerem B neben
dem geprüften Archiv H120 und getrennten privaten Ordnern W und M.

```bash
umask 077
python3 -B -m intrinsic.regulate_build "$B"
python3 -B -m intrinsic.regulate_motors "$B" "$M" build
for phase in train tests
do
  python3 -B -m intrinsic.regulate_study "$Q" "$B" "$phase"
  python3 -B -m intrinsic.regulate_audit "$B" "$phase" --quick
  python3 -B -m intrinsic.regulate_check "$B" "$phase" "$W/sensor-$phase.json"
  python3 -B -m intrinsic.regulate_audit "$B" "$phase"
  python3 -B -m intrinsic.regulate_motors "$B" "$M" "$phase"
  python3 -B -m intrinsic.regulate_keys "$B" "$phase" "$W/keys-$phase.json"
done
```
