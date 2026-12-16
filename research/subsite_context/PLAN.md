# LR-0090-F · Vorabplan für feine Cortexlaufzeiten im D-Abruf

Die vorangegangene [Cortex-Zeitdiagnose](../cortex_timing/PLAN.md)
prüft ±80 µs feste afferente Laufzeitvariation zwischen
physischen Suborten. Der folgende kleine Anschluss
verwendet unveränderte Spikes aus diesem Versuch. Er
prüft, ob die zusätzlichen Unterschiede in einem zweiten
nativen Graphen als Kontext für gelernte Folgen nutzbar sind.

Die Stichprobe ist vorab auf die ersten beiden Netzstarts
90331 und 90332 mit den vier Reizbelegungen 90341–90344
festgesetzt. Verwendet werden die Szenen 0 und 1, die sich
im ersten Subdetail unterscheiden. Aus dem bestätigten
Archiv stammen jeweils die Arme mit anfänglichen
Cortexgewichten `baseline` und `delay_lane` und
die zugehörigen separaten Referenz- und Probebilder.
Anfängliche Cortexgewichte, Kontaktpaare und aktive
Kontakte werden geprüft. Die Cortex-Arme verwenden exakt
dieselben Empfänger-Spikefolgen.

Die 96 Cortexadressen werden je Paar fest und zufällig
auf 96 verschiedene D-Portadressen gelegt. Beide
Cortex-Arme verwenden dieselbe Zuordnung, denselben
D-Graphen (256 Zellen und 16.384 Kontakte), dieselbe
Cue und dieselben physischen Folgegruppen. Der
bereits [geprüfte D-Host](../temporal_context/README.md)
verwendet Membranzeitkonstante 4 ms und STDP-Fenster
2,2 ms. Während zwölf Darbietungen je Kontext treffen
die archivierten Cortexspikes der Referenzbilder vor
der Cue ein. Darauf folgt die jeweilige sensorisch
dargebotene Folge. Nach 576 ms Ruhe prüft das Replay
die separat erzeugte visuelle Probevariante und die
identische Cue auf dem eingefrorenen Zustand.
Die physische Folge wird beim Abruf ausgelassen.

Primär werden sämtliche Spikes der ersten 4 ms
wiedergegeben. Eine vorab festgelegte zweite
Auswertung umfasst die ersten 24 ms der vier visuellen
Frames bis zum Nachlauf. In beiden Fällen endet
das Fenster 250 µs vor der gemeinsamen Cue.
Die relativen Zeiten und Zelladressen im jeweiligen
Fenster bleiben erhalten. Die längere Probe verändert
Zeitverlauf und Gesamtdosis gemeinsam. Weder
Codebuch noch Klasseninformationen bestimmen,
welche Spikes in D ankommen.

Primär zählt die strikte Zuordnung beider Folgen je
Paar. Als vorab festgelegtes Kriterium gilt mindestens
4/8 im `delay_lane`-Arm mit lernendem D und ein
Vorsprung von mindestens zwei Sitzungen gegenüber
dem gleich verdrahteten Referenzarm und dem D-Frozen.
Die untere Grenze des gepaarten 95-%-Intervalls
muss in beiden Vergleichen positiv sein.
Für einen strengeren konjunktiven Nachweis müssen
mindestens vier Sitzungen außerdem bei beiden isolierten
Kontexten, der isolierten Cue und dem Leerreiz
uneindeutig bleiben. Die Kontrollproben mit identischem
Spike-Replay für beide Ausgabeerwartungen prüfen
den Einfluss der unterschiedlichen Kontextpulse.
Das größere Zeitfenster ist eine getrennte Diagnose
und kann das primäre Kriterium nicht ersetzen.
