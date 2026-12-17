# Geschlossenes Politik-Replay mit Archivwirkungen aus Debian

## Aufgabe

Die [physische Sättigungsreihe](../saturation/README.md) stellt für beide
stabilisierten Muster-Kontexte echte quittierte A/B- und Wartewirkungen
bereit. Der [Sensor-Audit](../saturation_detail/README.md) erhält die
sichtbaren Effekte phasisch. Der unveränderte native Schaltkreis aus dem
[balancierten Vorversuch](../adaptive_motor/PLAN.md) bekommt pro
Gelegenheit das tonische Muster-Vorbild. Seine **eigene** Wahl bestimmt,
welche bereits real beobachtete Wirkung und welcher zugehörige
Motoranschluss anschließend eingespeist werden. Warten gibt die
tatsächliche stille Warteantwort. Der Treiber bekommt weder
Kontextnamen, Erfolg noch eine von außen gewählte Erwerbsaktion.
Dieses Replay ersetzt erneute physische Ausführung durch Nachschlagen
des entsprechenden gemessenen Bildpaars und stellt die Umweltsituation
zwischen Gelegenheiten wieder her.

## Design

Vierundzwanzig neue Seeds 94101–94124 durchlaufen je 48 Gelegenheiten
in zwei Abläufen. Für ungerade Starts ist X das gesättigte A-Bild,
für gerade das B-Bild.

| Ablauf | Kontextfolge | Anzahl X / Y |
| --- | --- | ---: |
| Geblockt | X für 16, Y für 16, X für 16 Gelegenheiten | 32 / 16 |
| Verschachtelt | 16-mal die Folge X, Y, X | 32 / 16 |

Startkontext, Endkontext und Kontextdosis sind innerhalb jedes
gepaarten Netzstarts gleich. Die Wechsel sind eine reine
Umweltintervention. Kein Ablauf plant Tasten, Tastenquoten oder
Nachtrainieren. Es zählen alle 48 Gelegenheiten einschließlich Warten.

Die Arme local, frozen, copy_off und legacy laufen jeweils als
selbstständige native Prozesse und erhalten im Replay die Wirkung
ihres eigenen Vorschlags. Die beiden Zufallskontrollen wählen
unabhängig in jeder Gelegenheit gleichverteilt aus A/B/Warten oder
aus A/B. Letztere kann im gegebenen Aufbau in Erwartung die Hälfte
aller Gelegenheiten wirksam nutzen und ist der stärkere
Zufallsvergleich. Beide Zufallsfolgen sind zwischen Kontextabläufen
gepaart und erhalten denselben Wirkungsprüfpfad.

Optional laufen für die vorab festgelegten sechs Seeds 94101–94106
zusätzliche frozen-, copy_off- und legacy-Arme auf identischer
Erfahrung. Nach dem eigenen kontrolliert entwickelten Vorschlag
erhalten sie im selben Slot exakt die Handlung, den Port und die
beobachtete Wirkung des lokalen Arms. Ihre Vorhersage wird getrennt
ausgewertet und ihre hypothetische Wirkung gilt in dieser Diagnose
nicht als ausgeführt.

Nach 48 Gelegenheiten erhält jeder native Prozess beide
Muster-Kontexte und beide Licht-Kontexte als verworfene
Terminalproben vom identischen Endzustand. Die Aufnahme der
Licht-Bilder stammt aus demselben physischen Gast. Die Terminalproben
sind eine separate Auswertung, keine Erweiterung der Erwerbshistorie.

## Auswertung

Wirkung zählt anhand der tatsächlichen Archivbilddifferenz nach
quittierter Taste. Ineffektive Tasten und Warten sind getrennte
Klassen. Nicht gewählte Alternativen beeinflussen die Regel nicht.
Aktualisierung und Quorum werden aus dem vollständigen nativen
Trace geprüft. Für jeden Seed veröffentlichen wir Häufigkeiten
pro Kontext, Abschnitt und unmittelbar nach einem Wechsel. Für
Wechsel wird die erste Gelegenheit separat von den bis zu drei
darauf folgenden Gelegenheiten im selben Kontextabschnitt
ausgewiesen. Auswertungen behandeln Gelegenheiten nicht als
unabhängige Wiederholungen.

Pro Ablauf verlangt der primäre technische Pilot mindestens
zusätzliche 6,25 Prozentpunkte sichtbarer Wirkung gegenüber
frozen und der starken Uniform-A/B-Kontrolle zusammengefasst
über alle Gelegenheiten. Beide Kontexte müssen jeweils mehr
erkennbare Wirkungen als beide Vergleichsarme aufweisen.
Unwirksame Tasten müssen je Kontext gegenüber frozen sinken.
Der lokale Warteanteil darf je Kontext höchstens 25 % betragen.
Mindestens 16/24 Seeds müssen bei local insgesamt mehr nützliche
Tasten aufweisen als bei beiden primären Kontrollen. Gepaarte
Seed-Bootstrapintervalle sind beschreibend und entscheiden dieses
Pilotkriterium nicht.

Dieses Experiment prüft geschlossene Entscheidungen unter stabilen,
bereits vermessenen Wirkungstabellen. Es zeigt keine physische
Wiederholung des adaptiven Verhaltens, keinen Erwerb weiterer
Bildzustände und keine eigenständige Zielbildung.
