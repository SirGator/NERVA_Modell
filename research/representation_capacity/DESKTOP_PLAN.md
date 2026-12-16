# LR-0090-E · Vorabplan für den Debian-Transfer

Wir vergleichen die Antwortcodes von Rezeptoren, Relay, Empfängerbank
und Cortex auf gespeicherten Debian-Bildpaaren. Verwendet werden die
vier bekannten LR-0090-B-Aufnahmefamilien 90091 bis 90094 mit je sechs
Referenzen und sechs Prüfvarianten. Die Netzstarts 90251 und 90252
werden mit allen Aufnahmen und Varianten gekreuzt. Die Bilder sind
Archivmaterial. Das Experiment umfasst keinen neuen VM-Lauf.

## Bild und Modell

Die 1.280×800-Aufnahme wird auf 8×8 oder 16×8 RGB-Blockmittelwerte
abgebildet und auf ganze Kanalwerte gerundet. Das grobe Raster fasst
160×100 Pixel in einer Zelle zusammen, das feine Raster 80×100.
Die Reihenfolge der Pixel im Block, seine Textur und sichtbare
Details unterhalb der Blockauflösung gehen bei der Mittelung
verloren. Eine zusätzliche 16×8-Kontrolle dupliziert jeweils den
gerundeten 8×8-Wert horizontal. Sie enthält dieselbe Bildinformation
wie das grobe Raster. Die Kontrast-zu-Latenz-Transduktion aus
[strukturierten Stimuli](stimuli.py) verwendet RGB 128 als Neutralwert.
Sie erzeugt zwei Ereignisse pro nichtneutralem Kanal und
Vorzeichenadresse. Jedes Bild wird viermal unverändert eingespielt.
Zeitliche Änderungen eines echten Desktopstroms werden dabei
nicht gemessen.

Die Cortex-Populationen A und C erhalten grobe Eingaben. D erhält
duplizierte und echte feine Eingaben. E nutzt echte feine Eingaben
mit räumlichem Kontaktlayout. F und G haben dieselbe feine Eingabe
mit kontinuierlicher, variabler synthetischer Exposition. Jeder
Arm verwendet dieselbe projizierte Startgewichtsmasse von 21 pro
Zielzelle. Die Zahl der afferenten Kontakte hängt von der jeweiligen
Population und Auflösung ab. Der native Rezeptorimpuls beträgt
immer 1,125. Die nominale Ladung des Encoders wird separat erfasst.
Duplikate haben nominal dieselbe Ladung und doppelt so viele
Ereignisse. Reale Subzellen können wegen Mittelung, Rundung und
Vorzeichenwechsel auch die nominale Ladung verändern.

Die lernenden Varianten erleben dieselben 64 synthetischen
Trainingsframes wie ihre jeweilige E-Bedingung. Reizorte stammen
aus neuen Belegungsseeds. Desktopbilder gelangen erst in die
Prüfung. Das Frontend bleibt eingefroren. Die äußere Reihenfolge
der sechs Referenzen und Prüfvarianten wird ausschließlich
für die Messung der Zuordnung verwendet.

## Messung

Pro Stufe erfassen wir beobachtete Codes, Rekrutierung, Aktivität,
strikte Zuordnung und den festen Ähnlichkeitsschnitt 0,85 aus den
Zellmengen, Spikehäufigkeiten und 250-µs-Zeitbins. Hauptmessung
für Architekturvergleiche ist die strikte Zuordnung aus Häufigkeiten.
Jede aktive Variante wird mit demselben Netzstart, derselben
Aufnahme und ihren eingefrorenen Gewichten verglichen. Die
zusätzlichen Vergleiche betreffen Zellzahl, Duplikate, reale
Subzellen, räumliches Layout und fortgesetzte Exposition. Die
Intervalle resampeln Netzstarts und Aufnahmefamilien gekreuzt.
Die kleine Stichprobe dient der Transferdiagnose.
