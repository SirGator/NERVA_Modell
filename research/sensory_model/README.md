# NERVA Sensory lokal trainieren und wieder laden

[Zusammenspiel der vier Funktionen](../REGIONEN_ZUSAMMENSPIEL.md) ·
[Hemmung, Vorhersage und Kontextdauer im Experiment](../REGIONEN_TEST.md) ·
[Forschungsüberblick mit Messgrößen und Gegenproben](forschung.md) ·
[Reguläres visuelles Modell](../../Modell/README.md)

Das Modell übt eine Entscheidung an **einzeln gezeigten Zeichen**.
Im Test sieht es ein Fragebild und danach zwei Zeichen. Welches
Zeichen die Bewegung bestimmen soll, hängt von der Übung ab.
Das Programm verarbeitet vorzeichenbehaftete RGB-Änderungen aus den
[Debian-Aufnahmen](../sensory_field/README.md) oder eigenen Dateien.
Alle Versuche laufen lokal ohne Desktopzugriff. Die Ausgabe beschreibt
die Motorzellen. Sie löst keine externe Aktion aus.

Mit [`placement`](visual_placement.md) lassen sich die Bildantworten
des **regulären visuellen Modells** mit kortikalem oder
hippocampalem Profil prüfen. Nach dem Rücksetzen aller Gewichte
weichen die Kernimpulse im hippocampalen Profil zunächst bei
219 von 1.152 Bildern von der Kontrolle ab. Nach fünf Sekunden
Ruhe stimmt die gesamte geprüfte Impulsfolge in beiden Profilen
mit der Kontrolle überein.
Beim [Zurücksetzen der kurzfristigen Freisetzung](visual_release.md)
auf beiden Seiten ändern sich viele einzelne Antworten.
Nach 100 ms bleiben 200 der 219 Unterschiede im Kern
bestehen. Bei 20 anderen Bildern kommt einer hinzu.
Beim [Übertragen kurzzeitiger Zellzustände](visual_cell.md)
reichen Ströme und Schwellenanpassung im hippocampalen Profil
aus, um bei 177 von 220 unterschiedlichen Bildern die gesamte
Kernimpulsfolge des Spenders zu reproduzieren. Allein mit der
Spannung sind es 37. Im kortikalen Profil genügt die Spannung
für alle 16 Unterschiede.

Mit [`rules`](visual_rules.md) lässt sich prüfen, wie sich die Lernregel
in einer Pause ohne neue Impulse auswirkt. Bei aktiver Neuromodulation
ändert die Dreifaktorregel in der zusätzlichen halben Sekunde in
beiden Profilen Gewichte. Nach Entfernen der Lernspuren bleibt jedes
Gewicht unverändert. Bei den anschließenden 2.304 Bildprüfungen weichen
drei Kernimpulsfolgen und keine Tasten voneinander ab.

Mit [`hemispheres`](visual_hemispheres.md) lassen sich die
ursprüngliche Schaltung und 13 Varianten im regulären Sehmodell
vergleichen. Bei vier Teilen bleiben im kortikalen Profil 17 von
288 Bildreaktionen eindeutig der ersten Übung zuordenbar, bei
einem Teil elf. Im hippocampalen Profil sind es 18 und 15.
Keiner der vier geplanten Vergleiche erreicht die vorab
geforderte Verbesserung.

Die Befehle `hemispheres` und `rules` unterstützen dieselbe
Regelwahl wie das [reguläre Modell](../../Modell/README.md#welche-lernregel-ist-aktiv).
Die früheren Versuchseinstellungen bleiben erhalten. Bei
`hemispheres` ist die Paarregel voreingestellt, bei `rules` die
automatische Wahl. Beide Versuche schalten die Neuromodulation
nur mit `--neuromodulation` ein. Mit `--rule three` und
`--rule three-accumulated` lässt sich der
[Einfluss von Restbeträgen](visual_carry.md) untersuchen.
Bei 2.304 gepaarten Bildprüfungen wichen elf Impulsfolgen im
Verarbeitungskern voneinander ab. Die gewählten Tasten blieben
in allen Paaren gleich.
Beispiele für das Verzeichnis `NERVA_Modell/research` sind

```sh
python3 -B -S -m sensory_model.build --offline --test --visual-placement
python3 -B -S -m sensory_model rules --seed 31899 --architecture hippocampal --neuromodulation --rule three-accumulated
python3 -B -S -m sensory_model hemispheres --seed 31899 --architecture cortical --hemispheres 4 --clusters 4 --neuromodulation --rule three-accumulated
```

Der [Gastversuch](visual_guest.md) zeigt an einem Start, wie sich
eine fehlende Neuromodulation und ein Rundungsverlust unterscheiden
lassen. Mit der vorhandenen Restbetragsrechnung änderten sich 524
Endgewichte. Die Tastenauswahl blieb in allen 40 Fenstern gleich.
Am [ersten Bild des Gastes](visual_frame.md) lässt sich mit dem
regulären Modell auch ohne QEMU prüfen, was bei 24 neuen Starts
mit der Speicherung, den Impulszeitpunkten und den Tasten geschieht.
Der [Wachstumsversuch mit 288 Sitzungen](visual_growth.md) zeigt
für die räumliche Referenz und sieben Hemisphärenzahlen, welche
Verbindungen bestehen bleiben und wohin neue Kontakte wachsen.

Mit `--continuous` lässt sich auch die gelernte Bedeutung der
Fragebilder umkehren und anschließend zurücklernen. Die
[Anleitung mit drei Modellständen](continuous.md) zeigt den
gesamten Ablauf mit gespeicherten Dateien. Auf
[24 weiteren Starts](reversal.md) gelingen 420 von 432 Fällen
in allen drei Phasen.

Mit [zwei unterschiedlichen Fragepaaren](question_memory.md)
sollen beide gegensätzlichen Regeln nach dem Weiterlernen
gleichzeitig abrufbar bleiben. Bei [24 weiteren Starts](question_confirmation.md)
gelingen nach 96 neuen Übungen 330 von 432 Fällen für beide
Regeln. Nach 192 neuen Übungen sind es 216. Bei gleicher
erlaubter Gewichtssumme an den Zielzellen gelingt dann keiner.
Die [Anleitung mit gespeicherten Modellen](question_model.md)
zeigt, wie man mit `--question-memory source` zuerst w und g
und anschließend mit `--questions uf` die neuen Fragen übt.
Mit [wechselnden Übungsblöcken](question_model.md#den-übungsabstand-ändern)
lassen sich sieben weitere Fragepaare testen und dieselben
Beispiele in anderer Reihenfolge zeigen.
Im [ersten Versuch mit u und f](question_spacing.md) bleiben
bei großen Blöcken 102 von 108 Fällen für beide Regeln erhalten.
Beim einzelnen Wechsel in der zweiten Hälfte sind es 78.
Auf [sieben weiteren Fragepaaren](question_practice.md) liegt
der Einzelwechsel mit 615 von 1.008 Fällen vor den großen
Blöcken mit 552. Reines Weiterlernen mit neuen Fragen erreicht
bei gleicher Übungsdauer 444.
Im [direkten Vergleich aller sieben Paare auf denselben Starts](question_forms.md)
gewinnt der Einzelwechsel bei kn 102 von 432 Fällen hinzu. Bei
oq verliert er 144. Über alle sieben Paare verfehlt er die
vorab festgelegten Grenzen für einen allgemeinen Vorteil.
Wenn [beide Sehfelder auch die Fragewege versorgen](question_dual.md),
gelingen bei abwechselnden Eingängen zunächst alle 108 Fälle.
Nach 96 weiteren Übungen bleiben 36.
Bei [gleicher mittlerer Lernrate](question_rank.md) erreichen
die langsamen unteren Schwellenränge nach 96 neuen Übungen
787 statt 565 von 864 gemeinsamen Erfolgen. Der Vorsprung
entsteht beim ersten Lernen und fällt beim Vergleich der
anfangs von beiden Varianten gelösten Fälle weg.

Mit der großen Zielgrenze kehren bei einem
[Eingriff ohne weitere Übung](question_recall.md) 219 alte
Antworten zurück. 156 davon hängen nachweisbar von der ersten
Übung ab. Sie verteilen sich auf 19 von 24 Starts und eine
von drei Ansichten.

Mit [`--prediction-shift` und `--gate-shift`](thresholds.md)
lassen sich am gespeicherten Modell die Schwellen auf einer
Kopie ändern. Im gezeigten Versuch mit zwei entgegengesetzten
Vorgeschichten kehrt die jeweils eigene Auswahl zurück.
Alle 20.192 Gewichte der Kopie stimmen mit dem Original überein.
In der [offenen Suche](question_shift.md) kehren bei einer
Anhebung um 0,55 an den Vorhersagezellen 33 alte Fälle zurück.
18 bestehen die Gegenprobe.
Auf [24 neuen Starts](question_shift_confirmation.md) bestehen
225 von 864 Fällen und 112 von 432 Übertragungen die Gegenprobe.
Die neue Regel bleibt dabei in keinem Fall in beiden
Vorgeschichten gleichzeitig verfügbar.
Mit [`recall --question-cap 1.3`](question_cap.md) lassen sich
beide Eingriffe an denselben RGB-Bildern und Lernständen
getrennt prüfen. Die Ausgabe zeigt auch, in welchen Fällen
beide oder nur einer der Eingriffe hilft.
Im [direkten Vergleich](question_paths.md) an denselben
864 Fällen helfen die Schwelle allein in 189, die Gewichtsgrenze
allein in 81 und beide getrennt in 15 Fällen.

Beim [Wiederlernen nach Gegenübungen](reacquisition.md) hilft
die frühere Erfahrung gegenüber derselben Gegenübung ohne
Vorerfahrung. Ein frisches Netz lernt im Zeitmittel schneller.
Bei vertauschten Bewegungen bleiben alle 432 inneren Auswahlen
intakt, selbst wenn alle ursprünglichen Fälle scheitern.

Durch einen [gezielten Tausch gelernter Kontakte](exchange_confirmation.md)
lässt sich dieser Vorteil auf ein zweites Netz übertragen. Nach
96 erneuten Übungen löst es mit der Vorhersage des erfahrenen Netzes
265 von 432 Fällen. Ohne Eingriff gelingen 126. Beim Wechsel der
Bewegungen wandert der Vorteil mit den Motorverbindungen.
Nach [4.608 Gegenübungen](persistence.md) ist dieser Vorsprung
bei der Rückkehr in den Prüfungen nicht mehr erkennbar.
Bei der [Rückkehr an neun Zwischenständen](return_curve.md)
stimmen ab 1.152 Gegenübungen sämtliche gemessenen Prüfimpulse
auch während des Wiederlernens überein.

Mit `--selective` erhält jede Zelle des ausgewählten Bildes beim
Abruf eine gemeinsame Grenze für ihre Motorverbindungen.
Diese Versuchsvariante soll bei Zeichen ohne geübte Bewegung
still bleiben. In der [Prüfung auf 24 Starts](selectivity.md)
gelingt das für acht von neun Kombinationen aus Zeichen und Ansicht.
Bei y in der Ansicht `joint` reagiert das Netz weiterhin.
Beim [Wechsel aller 35 Gruppen geübter Zeichen](roles.md) erzielt
die Ausgangsgrenze im Mittel beider Rollen 83,22 %. Einfach
erhöhte Schwellen erreichen dort 87,33 %.

Mit `--buffered` erhält die Schaltung zum Weiterlernen eine
[zusätzliche Zeitregion](pacing.md). Auf 24 neuen Starts
bleiben bei Verschiebungen um bis zu 400 µs alle 426 vorher
gelösten Fälle erhalten. Die Zeitregion kann gemeinsam mit
`--selective` verwendet werden.

Der [Vergleich von einer bis sechzehn Hemisphären](orienting.md)
untersucht einen verteilten Fragebeginn nach einem Störimpuls.
In der Vorserie sind die Zeiten für das Auslösen, Speichern und
Erholen wichtiger als die Anzahl der Hemisphären.
Mit `--fragmented` bleiben in der [anschließenden Prüfung](window.md)
alle 423 zuvor gelösten Fälle bei bis zu zwölf frühen Eingängen
erhalten. Bei 13 Eingängen löst der Takt zu früh aus.

Mit [`--full-cue` und `--show-timing`](full_cue.md) lässt sich
am gespeicherten Modell verfolgen, wann die verzögerte Hemmung
die frühe Störung ausgleicht. Im Beispiel kommen bei 22 frühen
Eingängen alle drei Bilder an. Bei einer abgebrochenen Frage
bleibt die Freigabe aus. Bei 23 Eingängen wird das falsche
Zeichen gewählt.

Bei [24 weiteren Starts](time_gate_confirmation.md) bleiben
alle 7.488 Impulsfolgen mit 22 frühen Eingängen nach Zeitabgleich
identisch. Die [Aufteilung in sieben verschiedene Anzahlen
von Hemisphären](time_suppression.md) verändert bei 16 frühen
Elektroden die Aktivität im Gewebe. Der Auslösezeitpunkt
bleibt in allen sieben Varianten gleich.

Mit [`--timing-parts` und `flashes`](timing_tissue.md) lässt sich
die innere Verschaltung der Zeitregion am gespeicherten Modell
untersuchen. Bei der Beispielfrage wählen alle drei Modelle
denselben Motor. Erst beim Abbruch sieht man, ob die unvollständige
Frage bereits an die nächste Region gelangt.
In der [Vorserie](timing_pairs.md) verbessert lokales Lernen
bei einem hemmenden Gewicht von 0,10 den Auslösezeitpunkt.
Bei 0,13 löst dieselbe Schaltung in 123 von 468 Fällen zu spät aus.
Auf [20 neuen Starts](timing_pairs_confirmation.md) bestätigt
sich die Umkehrung. Bei 22 gleichzeitigen Störimpulsen hilft
Lernen bei 0,10 auf allen 20 Starts. Bei 0,13 erreichen die
festen Kontakte auf allen 20 Starts häufiger den richtigen Zeitpunkt.
Beim [Verschieben gelernter Gewichte](timing_weights.md)
auf einer Kopie fallen 144 von 935 rechtzeitigen Auslösungen
in der Bilanz weg, wenn sich die Zuordnung am Eingang ändert.
Beim Verschieben im Inneren sind es vier.

Für räumliche Bildmuster untersuchen wir in der Vorstufe die
[Wirkung einzelner Störpixel](retinal_field.md).
[Zwei zusätzliche Schichten](retinal_support.md) erhalten
bei einem oder zwei entfernten Störpixeln alle 63 Bilder.
An einer bereits gelernten Cursorposition kann zusätzliche
Plastizität die Störanfälligkeit erhöhen. Mit
[größerem Umfeld](retinal_span.md) und veränderter
Bewegungskorrektur bleiben auf denselben Vorlagen auch bei
acht entfernten Zusatzpixeln alle 63 Muster erhalten.
Bei [96 neuen Vorlagen](field_transfer.md) bleiben alle Muster
mit acht entfernten Zusatzpixeln erhalten. Bei acht hellen
Pixeln direkt am Rand gelingen nur vier. Die
[lokale Hemmung aus der Vorhersage](field_focus.md) hebt
diesen Wert auf 96. Ein echtes Zeichen, das über den
gelernten Rand reicht, verliert dabei ebenfalls Pixel.

Lernt die Vorstufe mehrere Cursororte, kann die gemeinsame
Vorhersage Bilder von anderen Orten einblenden. Die
[örtliche Freigabe mit `--regional`](question_model.md#die-vorhersage-auf-aktive-bereiche-begrenzen)
hebt bei drei gleichzeitig gespeicherten Orten die ersten
vollständigen Fälle von 1 auf 18. Sie lässt sich auch mit
der Zeitregion und beiden Bildfeldern verwenden. An
[sechs gelernten Orten](field_regions.md) rekonstruiert sie
alle 252 bewegten Bilder je Lernreihenfolge. Beim gemeinsamen
Beginn gelingt keines.

Mit `--retina paired` gelten die [kalibrierten Schwellen](retinal_calibrated.md)
für eine breite und eine schmale Karte. Bei [14 neuen Buchstaben](glyph_roles.md)
steigt das Mittel aus richtigen Bewegungen und Stille gegenüber
der lokalen Messung um 9,84 und 21,31 Prozentpunkte. Im
[Fettschnitt des k](glyph_release.md) liegt die richtige Bewegung
unter der Auslöseschwelle. Die Senkung der Schwelle hilft beim k
und löst häufiger Bewegungen für ungeübte Zeichen aus.

Mit [zwei Bildfeldern](dual_transfer.md) teilen sich verschiedene
Messungen dieselben 4.096 lernenden Motorverbindungen. Beim fetten m
gelingen so 448 zuvor verfehlte Entscheidungen. Der Gewinn hängt
von der Zeichengruppe ab.

## Direkt ausprobieren

Neben `NERVA_Modell` liegt das Git-Repository `NERVA` mit dem
Framework. Die folgenden Befehle beginnen im Hauptverzeichnis
von `NERVA_Modell`. Für das Programm genügt nach dem Rust-Build
die Python-Standardbibliothek.

[Der Build für Sensory](build.py) liest den
[getesteten Stand von NERVA main](https://github.com/SirGator/NERVA/commit/4f2a8de084ebab9c90eb8ce10b8d6f9ae9946d51)
direkt aus der lokalen Git-Historie. Cargo erhält die Quellen
für diesen Aufruf in einem temporären Verzeichnis unter
`research/target`. Dadurch bleiben der ausgecheckte Zweig und
eigene Änderungen im Nachbarordner erhalten. Falls dieser Commit
lokal fehlt, lässt er sich mit `git -C ../NERVA fetch origin main`
vom Hauptverzeichnis des Modellprojekts aus abrufen.

~~~sh
cd research
python3 -B -S -m sensory_model.build --test
python3 -B -m sensory_model demo
python3 -B -m sensory_model demo --regulator
python3 -B -m sensory_model demo --continuous
python3 -B -m sensory_model demo --selective
python3 -B -m sensory_model demo --buffered --offset-first=400 --offset-second=-400
python3 -B -m sensory_model demo --full-cue --timing-test lead22
python3 -B -m sensory_model memory
python3 -B -m sensory_model memory --questions ab --practice old96 --regional --motion 111
python3 -B -S -m sensory_model recall --seed 31301 --motion 111 --regional
~~~

Für bereits heruntergeladene Cargo-Abhängigkeiten gibt es
`python3 -B -S -m sensory_model.build --offline --test`.
Um stattdessen den gerade ausgecheckten Stand des Frameworks
zu testen, genügt im selben Verzeichnis
`cargo build --locked --release --example sensory_organization`.

`demo` trainiert zwei Netze mit gegensätzlichen Bedeutungen, lädt
beide in getrennten Prozessen und prüft sie auf denselben Bildfolgen.
Die temporären Dateien werden danach entfernt. Für eine dauerhafte
Kopie gibt es die folgenden Befehle. Mit `memory` lassen sich
[beide Fragepaare nach jedem Lernabschnitt](question_model.md)
auf den neu geladenen Modellen prüfen.

~~~sh
python3 -B -m sensory_model train results/mein-modell --view bold --world 0
python3 -B -m sensory_model sample wim --motion 101 --dx=-1 --dy=1 |
    python3 -B -m sensory_model predict results/mein-modell
python3 -B -m sensory_model sample gim --dx=1 --dy=-1 |
    python3 -B -m sensory_model predict results/mein-modell
~~~

Für eine zusätzliche [Region zur Vorhersage](regulation.md)
gibt es bei `train` und `demo` die Option `--regulator`. In der
Demonstration mit Start 30530 bleiben damit alle 16 Prüfungen mit
leerer Zielposition still. Ohne die Option sind es 9 von 16. Bei
vorhandenem Ziel treffen beide 16 von 16. Bei den ungeübten Zeichen
r und y liefern beide in vier von acht Versuchen eine eindeutige
Bewegung. Es gibt für diese Bewegungen kein vorgegebenes Ziel.

~~~sh
python3 -B -m sensory_model train results/mit-region --regulator
python3 -B -m sensory_model sample w-m |
    python3 -B -m sensory_model predict results/mit-region
python3 -B -m sensory_model sample g-m |
    python3 -B -m sensory_model predict results/mit-region
~~~

Mit Welt 0 fragt w nach der leeren ersten Position, g nach dem
vorhandenen m. Beim Laden und Weiterlernen übernimmt das Modell
die gespeicherte Schaltung. Die neue Variante verwendet Format 2
mit der Kennzeichnung `regulator`. Bisherige Stände bleiben in
Format 1 nutzbar. Format 3 speichert die Schaltung zum Umlernen,
Format 4 deren Variante mit zusätzlicher Ausgangsbegrenzung.
Format 5 enthält die Zeitregion und Format 6 zusätzlich die
Ausgangsbegrenzung. Die entsprechenden Stände mit der veränderten
Zeitregion für verteilte Fragen verwenden Format 7 und 8.
Format 9 ergänzt die Angabe der Bildmessung und behält die
Kennung der verwendeten Auswahlschaltung im Feld `circuit`.
Format 10 enthält die Einstellungen für zwei Fragepaare,
Format 11 die örtliche Bewegungsvorhersage. Die Schaltung mit
verzögerter Hemmung pro Elektrode verwendet 12 und mit
selektivem Abruf 13. Format 14 speichert die Aufteilung der
lernenden Zeitregion mit allen gewählten Zusatzfunktionen.
Alle Schalter gehören zum erlernten Stand.
`learn` übernimmt sie beim Laden.

## Ein räumliches Muster bei zusätzlichen Pixeln erhalten

Mit `--retina` wählt man eine [kalibrierte Bildmessung](GLYPH_THRESHOLDS.md)
für `train` und `demo`. Sie schließt `--continuous` ein.
`local` nutzt die bisherigen Nachbarschaften mit angepassten
Motorschwellen. Die räumlichen Varianten heißen `single`, `broad`,
`focal` und `paired`. Bei `supported` verarbeiten zwei weitere
Schichten die Restimpulse vor der gemischten Messung. Die
Hemmung der Ausrichtung beträgt dann 0,03. Die Option
`--selective` setzt bei allen Varianten ihre eigenen Motorschwellen
und eine Ausgangsbegrenzung ein.

~~~sh
python3 -B -m sensory_model demo --retina paired
python3 -B -m sensory_model demo --retina paired --pixels 8
python3 -B -m sensory_model demo --retina supported --pixels 8
python3 -B -m sensory_model demo --retina supported --pixels 9
python3 -B -m sensory_model demo --retina supported --pixels 8 --fragmented --timing-test edge
~~~

`--pixels` ergänzt an jedem nichtleeren Prüfbild bis zu 17 helle Pixel
in einem kleinen Block oben links. Mit `--near` liegt der Block
direkt links neben der verschobenen Cursorfläche. Diese Position
bleibt bei einem ruhenden Bild gleich. Übungsbilder bleiben unverändert.
Auf Start 30530 in der Ansicht bold ergeben sich für die obigen
fünf Läufe die folgenden Werte.

| Variante | Innere Auswahl exakt / 384 | Bewegung richtig / 384 |
|---|---:|---:|
| Gemischte Karten, sauber | 384 | 288 |
| Gemischte Karten, acht zusätzliche Pixel | 0 | 0 |
| Mit Nachbarschichten, acht zusätzliche Pixel | 384 | 288 |
| Mit Nachbarschichten, neun zusätzliche Pixel | 0 | 0 |
| Mit Nachbarschichten, acht zusätzliche Pixel und Zeitstörung | 384 | 288 |

Die saubere Referenz für die innere Auswahl verwendet bei
`supported` die gemischten Karten ohne Nachbarschichten.
Die Motorzellen bleiben bei einem ausgewählten m trotz richtiger
Weiterleitung still. Die zusätzlichen Nachbarschichten erhalten
diese Grenze der sauberen Messung. Die acht ungeübten Anforderungen
von r und y bleiben ebenfalls still. Mit `--selective` reagieren
die Motorzellen dagegen in allen acht Fällen.

~~~sh
d=$(mktemp -d)
python3 -B -m sensory_model train "$d/auge" --retina supported --fragmented
python3 -B -m sensory_model sample wim --pixels 8 --dx=1 --dy=-1 |
    python3 -B -m sensory_model predict "$d/auge" --timing-test edge
python3 -B -m sensory_model lessons --offset 2 |
    python3 -B -m sensory_model learn "$d/auge" "$d/weiter"
~~~

## Zwei Bildfelder und örtliche Hemmung kombinieren

Mit `--retina focused` hemmt die Vorstufe bei erkannter Verschiebung
zusätzlich die Antworten außerhalb der passenden
[Bewegungsvorhersage](field_focus.md). Die Hemmung je Widerspruch
bei der Ausrichtung beträgt 0,015. Mit `--retina dual` liest die
Schaltung die gemischte und die lokale Messung aus denselben
Restimpulsen. `--retina dual-focused` verbindet beide Erweiterungen.
Jede dieser Einstellungen lässt sich speichern und weitertrainieren.

Die Ausgabe `electrodes` enthält bei zwei Feldern die Adressen
0 bis 127 für die gemischte und 128 bis 255 für die lokale Messung.
Jedes Feld liefert bis zu 24 aktive Elektroden. Bei der Auswertung
müssen beide Mengen exakt mit der sauberen Referenz übereinstimmen.
Nur das erste Feld treibt die gemeinsame Zeitregion und die
Auswahl an. Beim Zeittest erhält das zweite Feld eine eigene
Streuung. Der Frühimpuls und alle Zeiten des ersten Felds bleiben
unverändert.

Die [Aufteilung der Motorverbindungen](dual_transfer.md) lässt
pro innerer Zelle 16 Kontakte übrig. Bei `--selective` beträgt
die Ausgangsgrenze dann 0,025 pro Zelle. Für ein einzelnes
Feld bleibt sie bei 0,05 für 32 Kontakte. Beide Varianten haben
somit dieselbe erlaubte Gewichtssumme.

~~~sh
python3 -B -m sensory_model demo --retina dual
python3 -B -m sensory_model demo --retina dual-focused --fragmented --timing-test edge --pixels 8
python3 -B -m sensory_model demo --retina dual-focused --fragmented --timing-test edge --pixels 8 --near
python3 -B -m sensory_model demo --retina dual-focused --selective --fragmented --timing-test varied
~~~

Die Tabelle verwendet Start 30530 und die Ansicht `bold`. Jede
Zeichenfolge kommt mit allen acht Kombinationen aus ruhendem
und bewegtem Cursor vor. Auch das Fragebild wechselt zwischen
den beiden Zuständen. Eine richtige Bewegung kann trotz einer
veränderten inneren Auswahl entstehen.

| Schaltung | Störung | Auswahl exakt / 384 | Bewegung richtig / 384 | Stille bei r und y / 8 |
|---|---|---:|---:|---:|
| dual | keine | 384 | 384 | 4 |
| dual-focused | keine | 384 | 384 | 4 |
| dual-focused mit Zeitregion | 8 fern und edge | 384 | 384 | 4 |
| supported | 8 am Rand | 0 | 0 | 8 |
| focused | 8 am Rand | 192 | 144 | 8 |
| dual-focused | 8 am Rand | 192 | 240 | 4 |
| dual-focused mit Zeitregion | 8 am Rand und edge | 192 | 240 | 4 |
| dual-focused | 16 fern | 96 | 144 | 4 |
| dual-focused | 17 fern | 0 | 0 | 8 |
| dual-focused mit Zeitregion und Ausgangsgrenze | varied | 384 | 384 | 8 |

Die leere Zielposition bleibt in allen zehn Läufen 16 von 16 Mal
still. In der [gesonderten Prüfung der Vorstufe](field_debian.md)
stimmen bei acht Randpixeln 63 von 63 bewegten Bildern und
eines von 63 ruhenden Bildern vollständig mit der Referenz überein.
Der letzte Lauf ist ein einzelnes Beispiel mit zusätzlicher
Begrenzung. Die Ergebnisse können sich mit anderen Buchstaben und
Netzstarts ändern.

~~~sh
d=$(mktemp -d)
python3 -B -m sensory_model train "$d/felder" --retina dual-focused --fragmented --selective
python3 -B -m sensory_model sample wim --pixels 8 --near --dx=1 --dy=-1 |
    python3 -B -m sensory_model predict "$d/felder" --timing-test edge
python3 -B -m sensory_model lessons --offset 2 |
    python3 -B -m sensory_model learn "$d/felder" "$d/weiter"
~~~

## Helle Flecken bei ruhendem und bewegtem Cursor

`--retina contrast` ergänzt die örtliche Hemmung um eine
[Kontrastschicht](field_contrast.md) für ruhende Bilder.
`--retina dual-contrast` verwendet dieselbe Schicht vor beiden
Bildmessungen. Die Schaltung hemmt helle oder dunkle Flecken
mit vielen starken Nachbarn und wenigen starken Impulsen im
äußeren Ring. Sobald das Netz eine Verschiebung auswählt, hemmt
es diesen zusätzlichen Weg. Ein echtes kleines Quadrat kann
dabei im Stillstand ebenfalls verschwinden.

~~~sh
python3 -B -m sensory_model demo --retina contrast --pixels 8 --near
python3 -B -m sensory_model demo --retina dual-contrast --pixels 8 --near
python3 -B -m sensory_model demo --retina dual-contrast --pixels 8 --near --selective --fragmented --timing-test edge
python3 -B -m sensory_model demo --retina dual-contrast --pixels 8 --near --selective --fragmented --timing-test varied
python3 -B -m sensory_model demo --retina dual-contrast --pixels 16
~~~

| Variante in der Ansicht bold, Start 30530 | Störung | Auswahl exakt / 384 | Bewegung richtig / 384 | Stille bei r und y / 8 |
|---|---|---:|---:|---:|
| contrast | 8 am Rand | 384 | 288 | 8 |
| dual-contrast | 8 am Rand | 384 | 384 | 4 |
| dual-contrast mit Zeitregion und Ausgangsgrenze | 8 am Rand und edge | 384 | 384 | 8 |
| dual-contrast mit Zeitregion und Ausgangsgrenze | 8 am Rand und varied | 384 | 384 | 8 |
| dual-contrast | 16 fern | 96 | 144 | 4 |

Die beiden Läufe mit Zeitstörung lösen alle sechs Zeichenpaare
in allen acht Bewegungskombinationen und beiden Bedeutungen.
Bei einzelnen Zeichen gelingen jeweils alle 16 Bewegungen mit
Ziel und alle 16 leeren Ziele bleiben still. Bei 16 entfernten
Pixeln bleibt die Lücke der früheren Schaltung bestehen. Die
Werte beschreiben dieselbe Ansicht und denselben Start wie oben.

Mit `--retina edges` oder `--retina dual-edges` werden
[vier Richtungen gleichzeitig geprüft](field_edges.md).
Bei den fünf Zeilen der Tabelle bleiben alle Werte gleich.
Bei verschobenen, farbigen Störungen erhält die neue Schaltung
2.544 von 2.544 Feldern. Sie schützt auch volle Quadrate.
Isolierte Formen aus sieben oder acht Pixeln gehen weiterhin
verloren, selbst wenn sie als eigenes Zeichen gemeint sind.

~~~sh
python3 -B -m sensory_model demo --retina dual-edges --pixels 8 --near --selective --fragmented --timing-test edge
~~~

## Wenn zwei Bilder zeitlich näher zusammenrücken

Im folgenden Beispiel erscheint das erste Zeichen 400 µs später
als üblich und das zweite 400 µs früher. Der Abstand sinkt
von 1.200 auf 400 µs. Die beiden Schalter verändern nur die
Zeitpunkte in den Testbildern. Die Übung bleibt unverändert.

~~~sh
python3 -B -m sensory_model demo --continuous --offset-first=400 --offset-second=-400
python3 -B -m sensory_model demo --buffered --offset-first=400 --offset-second=-400
python3 -B -m sensory_model demo --buffered --selective --offset-first=400 --offset-second=-400
~~~

Mit Start 30530 in der Ansicht bold liefert der erste Lauf 0 von
384 richtigen Bewegungen. Die beiden anderen erreichen 384 von
384 und bleiben 16 von 16 Mal bei leerem Ziel still. Bei den
ungeübten Zeichen r und y erzielt die Kombination mit der
Ausgangsbegrenzung acht von acht Ruheentscheidungen. Die reine
Zeitregion erzeugt vier eindeutige Bewegungen und vier Gleichstände.
Diese Demonstration verwendet RGB-Bildfolgen eines einzelnen Starts.
Die [größere Prüfung](pacing.md) beginnt an den Elektroden.

~~~sh
d=$(mktemp -d)
python3 -B -m sensory_model train "$d/zeit" --buffered --selective
python3 -B -m sensory_model sample wim --offset-first=400 --offset-second=-400 |
    python3 -B -m sensory_model predict "$d/zeit"
~~~

`--buffered` schließt `--continuous` ein. Die Zeitregion sammelt
ankommende Impulse in 128 Zellen pro Bildfeld und liest sie gemeinsam aus.
Der Beginn der Frage und die beiden erwarteten Zeitabstände sind
in diesem Versuch verlässlich. Die Schaltung kennt die spätere
Zeichenfolge beim Auslösen des ersten Impulses noch nicht.

## Eine Frage mit Vorimpuls und verteiltem Beginn

`--fragmented` wählt eine Zeitregion mit längerer Integration,
kürzerer Sperrzeit und höherer Auslöseschwelle. Das Modell
lernt mit ungestörten Bildern. Der separate Schalter
`--timing-test` erzeugt beim Abruf eine kontrollierte Störung
zwischen der RGB-Vorstufe und der Auswahl. Er verteilt die 24
Eingänge des ersten Bildes auf drei Zeitpunkte, verschiebt
die Eingänge der beiden Zeichen einzeln und fügt vorab einen
kurzen Störimpuls hinzu. Kein Zeitsignal nennt die richtige
Position. Ohne diesen Testschalter erhält das Modell vollständig
die Zeiten aus den gelieferten Bildern.

~~~sh
python3 -B -m sensory_model demo --buffered --timing-test edge
python3 -B -m sensory_model demo --fragmented --timing-test edge
python3 -B -m sensory_model demo --fragmented --selective --timing-test varied
python3 -B -m sensory_model demo --fragmented --timing-test overload
~~~

Die vier Läufe mit Start 30530 und Ansicht bold erreichen
nacheinander 0, 384, 384 und 0 richtige Entscheidungen von 384.
Die Variante `edge` verwendet zwölf frühe Eingänge und um 330 bis
400 µs verfrühte Zeichen. `varied` und `overload` streuen die
Zeichen um bis zu 400 µs in beide Richtungen. Der Unterschied
liegt im Vorimpuls mit ein bis zwölf beziehungsweise 13 Eingängen.
Bei `varied` und zusätzlicher Ausgangsbegrenzung bleiben alle
acht Entscheidungen für die ungeübten r und y still.

~~~sh
d=$(mktemp -d)
python3 -B -m sensory_model train "$d/zeit" --fragmented
python3 -B -m sensory_model sample wim --motion 101 |
    python3 -B -m sensory_model predict "$d/zeit" --timing-test edge
~~~

Der Zeittest setzt das erste Bild bei 0 µs voraus und akzeptiert
weitere Bilder bei 2.400 und 3.600 µs. Vollständig leere Folgen
bleiben leer. Die Störung hängt vom Netzstart und der Position
in der Eingabeliste ab. Die [Tests](test_fragmented_model.py)
prüfen auch das Weiterlernen nach dem Laden.

## Ein ungeübtes Zeichen verarbeiten

~~~sh
d=$(mktemp -d)
python3 -B -m sensory_model train "$d/auswahl" --view bold --selective
for s in wri gri wyr w-m
do
    python3 -B -m sensory_model sample "$s" --motion 101 |
        python3 -B -m sensory_model predict "$d/auswahl"
done
~~~

Mit dem voreingestellten Start 30530 fordert w die erste
Position an, g die zweite. Bei `wri` kommt r im inneren Feld
an, die Motorzellen bleiben still. Bei `gri` wählt das Netz i
und aktiviert Ausgang 3. Auch bei `wyr` bleibt die Motorik
still. Das innere Feld enthält die Elektroden von y. Bei
`w-m` bleibt zusätzlich das innere Feld leer. In der
Demonstration bezeichnen `silent`, `tie` und `active` die
Anzahl vollständig stiller, unentschiedener und eindeutiger
Antworten bei r und y.

Die Schaltung verwendet Schwellen von 0,042 bis 0,09 und
begrenzt die Summe der Motorverbindungen je visueller Zelle
auf 0,05. Diese Grenze gilt nur auf einer Kopie beim Abruf.
Der [Integrationstest](test_selective_model.py) prüft, dass
nach einer Messung und weiteren Übungen dieselben Dateien
entstehen wie bei ununterbrochenem Lernen. `learn` übernimmt
die Einstellung des gespeicherten Modells. Die übrigen
Varianten bleiben getrennt verfügbar.

## Ausgabe der Motorik

Bei Start 30530 und Welt 0 liefert die erste Folge Ausgang **3** für
i mit den Stimmen `[1, 0, 2, 4]`. Die zweite liefert Ausgang **1** für
m mit `[1, 4, 1, 0]`. Welt 1 kehrt die Fragebedeutung um. Die vier
Ausgänge werden mit jedem Start neu verteilt. `motor` bleibt bei
Schweigen oder Gleichstand leer. `state` unterscheidet `silent`,
`tie` und `active`. `electrodes` enthält die im gemeinsamen inneren
Feld weitergegebenen Elektroden, auch bei ausbleibender Bewegung.

Der Hilfsbefehl `sample` erzeugt ausschließlich Bilddaten und Zeiten.
Die Bits von `--motion` bestimmen für jedes Bild einzeln, ob der Cursor
sich bewegt. Ein Bindestrich im Zeichentripel lässt ein Bild leer.
Die Auswahl der Ansicht bei `train` bestimmt die unbeschriftete
Eingewöhnung an ein h. Sie muss zur späteren Aufnahme passen. Der
[Vergleich der Bildlagen](../sensory_organization/alignment.md)
überbrückt einen Pixel in jede Richtung. Bei größeren Änderungen
kann die Leistung vollständig ausfallen.

## Eigene Folgen und Weiterlernen

`predict --input folgen.json` liest eine Liste von Fällen. Fehlt
`--input`, liest das Programm von der Standardeingabe. Ein Fall
besteht ausschließlich aus `frames`. In diesem kleinen Formatbeispiel
wird ein Pixel heller und einer dunkler. Die leere Folge prüft Ruhe.

~~~json
[
  {"frames": [
    {"at": 0, "changes": [[307581, [255, 255, 255]], [307582, [-120, -120, -120]]]},
    {"at": 2400, "changes": [[307584, [88, 88, 88]]]}
  ]},
  {"frames": []}
]
~~~

`at` bezeichnet aufsteigende ganzzahlige Mikrosekunden ab Beginn des
Falls bis 10.000. Die [zeitlichen Wege][paths] wurden für 0, 2.400
und 3.600 µs ausgelegt. Wiederholte Elektroden benötigen mindestens
300 µs Abstand. Jede Adresse entspricht `1280 * y + x` in einem
1280 × 800 großen Bild. Jeder geänderte Pixel erscheint einmal mit
drei vorzeichenbehafteten Differenzen im Bereich −255 bis 255.
Das Modell mittelt die Farbkanäle und ist für dünn besetzte Änderungen
entwickelt. Dichte Vollbilder können sehr viel Speicher benötigen.

Zum Weiterlernen ergänzt man **pro Fall** das Feld `effect`.
Ein Wert von 0 bis 3 löst die jeweilige Demonstration aus, `null`
lässt sie aus. Das letzte Bild muss vor 6.200 µs liegen. Die Liste
enthält die Übungsfälle in der gewünschten Reihenfolge. Dieses
Beispiel übt die erste Position mit einem Einzelzeichen.

~~~sh
python3 -B -m sensory_model sample wi- --motion 000 |
    python3 -c 'import json,sys; print(json.dumps([dict(x,effect=3) for x in json.load(sys.stdin)]))' |
    python3 -B -m sensory_model learn results/mein-modell results/nach-uebung
~~~

Für eigenes Training ab dem Anfang liest `train ziel --input datei.json`
ein Objekt mit zwei Feldern. `exposure` enthält eine Liste von reinen
`changes`-Listen für die Eingewöhnung und `lessons` die Übungsfälle mit
`effect`. Das Fragebild, die Positionen und die Zuordnungen werden
bei der Vorhersage nicht übergeben. Jedes Zielverzeichnis muss neu
sein. Zum Laden sollten nur eigene lokale Modellstände verwendet werden.

## Wie die zwei Schaltungen gekoppelt sind

- Die [lokale Vorstufe](../sensory_organization/spread.md) lernt aus
  einem bewegten Bild pro Ansicht. `field.nerva` enthält nur veränderte
  Gewichte mit ihren Pixeladressen und die Schaltungseinstellungen.
  Bei neuen Pixeln wird das Feld bei Ruhe neu aufgebaut. Erreicht ein
  Impuls den berechneten Rand, startet der Versuch mit größerem Rand
  vom selben Ausgangszustand.
- Jede verschiedene RGB-Änderung durchläuft eine eingefrorene Kopie.
  Zur [visuellen Auswahl](../sensory_organization/competition.md)
  gelangen aktive Elektroden und Zeiten. Bei der Übung kommen die
  getrennten Demonstrationsimpulse hinzu. Die Stufen laufen als zwei
  Simulationen. Es gibt keine Rückprojektion von der Motorik zur Vorstufe.
- `selection.nerva` speichert den vollständigen nativen Zustand der
  640 Auswahl- und Motorzellen und der gewählten Zusatzregionen
  samt Uhr und Lernregel. Prüfungen
  laufen auf eingefrorenen Kopien. `learn` setzt den ursprünglichen
  Lernstand fort und lässt die Vorstufe bestehen.
- `model.json` verbindet beide Dateien über Prüfsummen, Formatversion
  und Startnummer. Es enthält keine Übungsbilder, Welt oder
  Antworttabelle. Das [Speicherformat][format] prüft zusätzlich
  Version, Länge und CRC. Die [Rust-Tests][resume] vergleichen
  unterbrochenes und fortlaufendes Training einschließlich Spikezeiten.

## Was bisher gemessen wurde

Mit `--seed 30530` treffen in jeder der sieben Ansichten 384 von
384 Entscheidungen und ebenso viele intern weitergeleitete Muster.
Je Ansicht werden sechs Zeichenpaare, beide Reihenfolgen, beide
Fragen, beide Bedeutungen und acht Kombinationen der Cursorbewegung
getestet. Die drei Bilder werden zusätzlich in verschiedene Richtungen
verschoben. Der Versuch verwendet 96 Übungen pro Bedeutung in drei
ruhigen Trainingsansichten. Für die Vorstufe ist die Übungsaufnahme
der jeweiligen Ansicht nötig. Es handelt sich um einen einzelnen
Netzstart mit wiederverwendeten Bildern. Die Zahl misst keine
allgemeine Fähigkeit zum Lesen. In der [Prüfung mit 24 weiteren
Starts](validation.md) gelingen 429 von 432 Paaren. Bei einer leeren
Zielposition bleiben nur 795 von 1.152 Prüfungen still.

Beim [Vergleich der Schaltungen auf 36 weiteren Starts](regulation.md)
erreicht die zusätzliche Region 645 von 648 kombinierten Fällen.
Die kleinere Schaltung erreicht nach erneuter Einstellung 559.
Für diesen Vergleich beginnen die Messungen an den Elektroden.
Jeder Fall verlangt sowohl die richtige Auswahl als auch Schweigen
bei leerem Ziel.

Im [direkten Vergleich mit RGB-Eingaben](regulation_reload.md) auf
24 weiteren Starts gelingen beiden Schaltungen alle 432 Paare. Bei
leerem Ziel bleibt das Netz mit Vorhersage in 1.152 von 1.152
Prüfungen still, die Grundschaltung in 668. Bei ungeübten Zeichen
bleibt die Motorik beider Netze häufig aktiv.

In der [Untersuchung zum Weiterlernen](retention.md) gelingen
nach 96 Übungen 429 von 432 Fällen. Weitere 48 Übungen mit
derselben Regel kosten 417 dieser Erfolge. Eine lokale Begrenzung
allein an der Vorhersage stellt auf einer Kopie 403 davon ohne
neues Training wieder her. `learn` schreibt den neuen Stand in
ein eigenes Verzeichnis. Ein erfolgreicher Abschluss des Befehls
sagt nichts über die Güte der nächsten Entscheidung aus.

Die [Tests](test_model.py) laufen mit `python3 -B -m unittest
sensory_model.test_model`. Für abweichende Build-Verzeichnisse
akzeptiert das Programm `CARGO_TARGET_DIR` oder
`NERVA_SENSORY_BINARY`. Alternativ steht `--binary PFAD` vor dem
Unterbefehl.

[paths]: ../sensory_organization/visual_limits.md
[format]: ../../Modell/src/model/checkpoint.rs
[resume]: ../examples/sensory_organization/timed_visual/tests.rs
