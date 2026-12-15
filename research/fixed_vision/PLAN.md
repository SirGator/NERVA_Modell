# LR-0079 · Vorabfestlegung des Debian-Teilversuchs

Wir prüfen, ob bei gleichem Zell- und Kontaktbudget eine geometrisch
angelegte Nebenpopulation das Trennen zweier Darstellungen unter
wachsender Konkurrenz unterstützt. Ein zweiter Test fragt, ob ihr
anatomischer Rückweg dazu beiträgt. Die Anordnung ist eine
Versuchshypothese. Eine selbst entstandene Anatomie, Aufmerksamkeit und
ein funktionaler Thalamus folgen daraus nicht.

## Feste Eingaben

Sechs Paare 81–86 und LR-0078-Basisbilder in unveränderter Reihenfolge.
Je Motiv neue Debian-Aufnahmen mit Versatz (−13,+7), gleichem Versatz
und zusätzlichem Text ` q` bzw. ` qs`, gleichem Versatz und vier
Zoomaktionen sowie separater Schriftwahl über den vorhandenen
Liberation-Mono-Dialog bei (0,0). Diese Aufnahmen beginnen vor der
neuronalen Versuchsreihe. Sie verwenden eine eigene netzlose
Laborkopie und keine Nutzersitzung. Leerbilder mit gleicher
Cursorposition, native Differenzen, ganzflächige Gegenprüfung.
Weitere Störungen sind eine feste Ausblendung jeder vierten
Bildspalte (x mod 4 = 0) im verschobenen Bild und Ausfall jedes
vierten elektrischen Eingangskanals der Basis. Dies prüft strukturierte
Teilverdeckung bzw. Eingangsausfall, keinen natürlichen Verdeckungstyp.

1280 × 800 und 640 × 400 mittels gerundetem 2×2-Mittel der
vorzeichenbehafteten Differenzen. Gleiche Rezeptorfamilie
TiledBranches, feste Wirksamkeiten, 64 Ziele, Seed Netzstart + 710000.
Dosis je Rasterpunkt wie LR-0078 (0,3305686925982451) mal Blockfläche,
keine Normierung nach aktuellem Bild. Die Raster ändern auch die
physikalische Größe der rezeptiven Felder. Bei jeder Übersetzung
müssen die projizierten Ströme von der Basis verschieden sein. Alle
Paarungen und Stromdifferenzen einschließlich Kollisionen ausweisen.
Ein Wirkungsnachweis setzt zusätzlich unterscheidbare neuronale
Antworten voraus.

## Vier Anatomien

Netzstarts 79001–79006 gekreuzt mit den sechs Paaren. 256 Orte,
vier Wolken à 64 Zellen auf einem Gitter mit den gleichen vier
Querschnitten. Kennungen S, I, T und C bezeichnen die Initialisierung
und die äußere Messung. Je Ziel acht verschiedene Eingänge. Zwei
werden immer frei aus dem Gesamtgewebe gezogen. Alle Zellen teilen
dieselben Regeln. Keine funktionalen Ports im Innern. Bei S nur
zufällige Verbindungen. Sonst variieren die sechs weiteren Plätze.

| Arm | Ziel I | Ziel T | Ziel C |
|---|---|---|---|
| flat | frei | frei | frei |
| chain | 6 S | frei | 6 I |
| relay | 6 S | 2 S + 4 I | 3 I + 3 T |
| feedback | 6 S | 2 S + 2 I + 2 C | 3 I + 3 T |

`flat` ist der zufällige Vergleich und `chain` die einfachere
mehrstufige Anordnung. Ohne gerichtete Nebenpopulation bleibt ihre
Zellmasse diffus verbunden. Freie Kanten können alle Vorzugswege
umgehen. Im letzten Arm werden probeweise je T-Zelle die zwei
vorgesehenen C-Zuflüsse oder die zwei gespiegelten I-Zuflüsse
stillgelegt. Gleiches Ziel, gleiches Vorzeichen, gleicher Abstand,
gleiche Laufzeit und gleiches Anfangsgewicht. Gewichte und
Quellaktivität nach Erfahrung separat berichten. Nur künftige
Sendungen betroffen. Keine Änderung der Lernhistorie.

Schwelle 1, Membran 4 ms, Sperre 6 ms. Etwa 20 % hemmende Quellen.
Gewichte anfangs 0,48 mit räumlicher Dämpfung 5, Leitungszeiten
1–3,5 ms in 0,5-ms-Schritten. Lokales Pair-STDP wie LR-0078.
Kein Ressourcenlimit, keine Änderung von Positionen, Laufzeiten
oder Kontaktbestand.

## Erfahrung und Messung

Je Anatomie und Auflösung drei Arme. Regulär acht Wiederholungen
des ersten Motivs und acht des anderen, eingefroren mit derselben
Folge, Kontrollwiederholung 16-mal erstes Motiv bei aktiver
Plastizität. Erste Identität nach gerader/ungerader Summe aus
Paar und Netzstart. Alle Reize einmal bei 1 ms in je 32 ms, keine
Zusatzpulse. Vorab und nach 16 Bildern plus zwei ruhigen Fenstern
je eine eigene, nichtlernende Kopie pro Ansicht und Einzelreiz.
Nach den ersten acht Wiederholungen aktuelles und bisher nicht
gezeigtes Motiv vom identischen Zustand prüfen. Dies misst eine
Antwortdifferenz, keine gezielte Neuheitserkennung. Bei feedback
zusätzlich beide Unterbrechungen am Endzustand. Zwei Auflösungen
× vier Anordnungen × drei Erfahrungsarme × 36 Fälle = 864 Sitzungen.

Externe Primärmessung in C. Je (Zellkennung, 4-ms-Zeitbin)
binäre Aktivität, acht Bins, letzter einschließlich 32 ms. Für jedes
Bildpaar die Merkmale bilden, die jeweils genau bei X oder genau
bei Y auftreten. In der Basis und in der Probe müssen **beide**
Mengen nichtleer sein. Für jede Basisrichtung muss ein strikt
größerer Anteil der entsprechenden Merkmale in der Probe die
Richtung bewahren als wechseln. Beide Bedingungen zusammen ergeben
einen Erfolg. Keine Suche nach einem Auslesefenster, kein
trainierter Klassifikator. Zusätzlich Rohmengen, Zuordnungswechsel,
Kollision, Hamming-Abstand, Stille und Rekrutierung aller vier
Zellgruppen. Sättigung ab 58/64 rekrutierten Zellen. Kein Signal
dieser Auswertung gelangt in das Netz.

## Gates

Primär volle Auflösung, reguläre Erfahrung, Konkurrenz mit zwei
Nachbarzeichen. Relay-Vorteil verlangt mindestens +10 Prozentpunkte
`relay − chain`, untere 95-%-Grenze > 0. Für die gerichtete
Rückwirkung zusätzlich `feedback − relay` mindestens +10 Punkte
mit unterer Grenze > 0 sowie positiver unterer Grenze für
`I-Sperre − C-Sperre` bei feedback. Für einen Erfahrungsgewinn
bei feedback zusätzlich positive untere Grenzen gegen eingefrorene
Erfahrung und gegen Wiederholung sowie in der Vorher/Nachher-
Differenz. Keine Interpretation bloßer Aktivitätszunahme als Gewinn.
Gekreuzter gepaarter Bootstrap mit 4000 gemeinsamen Ziehungen von
Netzstarts und Paaren, Seed 7907, Perzentile 2,5 und 97,5.
Alle übrigen Ansichten, Lasttrends und Auflösungsvergleiche
explorativ, alle Sitzungen einschließlich Stille berichten.
Abbrüche protokollieren. Vollständiges deterministisches Replay
der Eingabe- und Antworthashes. Keine klinische oder biologische
Gültigkeitsbehauptung.
