# Können frühere Nullkontakte wieder übertragen?

**Ja, wenn die lokale Messung auch Ankünfte ohne Amplitude erfasst und
die Gewichtsregel einen Schritt von null weg zulässt.** Bei zwei späten
Starts übertrugen damit alle 293 bzw. 243 vorher stummen Sehkontakte
wieder. Ihre Blockade beeinflusste viele neuronale Antworten. Ein
verlässlicher Gewinn beim Auslesen der helleren Bildhälfte blieb aus.

## Zwei getrennte Sperren

Für E ist der Messwert $x=s/(1+s)$ mit der Summe $s$ der absoluten,
in 50 ms am Kontakt eingetroffenen Amplituden. Bei einem Gewicht null
bleibt $s=0$, sofern keine früher ausgesendeten Impulse mit anderem
Betrag eintreffen. Starten Mittel und Evidenz bei null, bleibt die
Evidenz unabhängig von der Zielspannung null. In **Ecount** ersetzt die
Zahl der angekommenen Signale die Amplitudensumme in der Lernregel an
allen plastischen Kontakten. Für die tatsächliche Weiterleitung zählt
weiterhin die gewichtete Amplitude. Die erste Stichprobe initialisiert
das Mittel ohne Lernstoß.

Die Alternative **Esym** gewichtet die vorzeichenbehaftete Evidenz mit
$\min(w,W-w)$. Bei einem Gewicht null ist dieser Spielraum null.
**EsymCount** prüft, ob der reine Wechsel der Messung hier noch hilft.
Die [Beweise in Lean](https://github.com/SirGator/NERVA_Math/blob/bcf0bbe4fd17c6b0d65cc5545459117123a57212/research/validation/CenteredRecovery.md)
zeigen, warum beide Hindernisse getrennt auftreten. Bei zwei gleich
wahrscheinlichen Vorzeichen aus demselben lokalen Zustand hat jede
beschränkte Regel, die von null aus einen Anstieg von mindestens $r$
bei einem Vorzeichen erlaubt, eine bedingte mittlere Änderung von
mindestens $r/2$. Für die beiden gemessenen Verläufe wird keine
Symmetrie der Vorzeichen angenommen.

## Vergleich auf zwei späten Kopien

[Vorab festgelegter Zusatzversuch](INTRINSIC_PLAN.md#zusatzversuch-zur-regeneration)
auf dem ursprünglichen `free01` nach Abschnitt 4 und 5. Beide Starts
haben eine Vorgeschichte mit Paar-STDP und stammen aus derselben Linie.
Sie gehören **nicht** zur seit Fenster 2.853 lernenden Reihe A–H.
Jede Kopie erhielt die nächsten 1.000 aufgezeichneten 50-ms-Fenster
inklusive der realisierten Handlungen der Referenz. Alle neu hinzugefügten
Spuren begannen am Abzweig. Die unveränderte Kontrolle behielt auch ihre
Strukturregel. In den sieben anderen Varianten ist die Struktur fest und
die visuelle Kurzzeitfreisetzung identisch. Nutzen und Homöostase laufen
weiter. Keine der hier getesteten Lernregeln steuerte einen Gast.

Die Tabelle zählt nach [Kontakt-ID](intrinsic-revival.json.gz) die bei
Start exakt null gewichteten Sehkontakte. **Signal** bedeutet mindestens
eine nach der Abzweigung ausgesendete und mit Betrag größer null
eingetroffene Übertragung. **Ende** zählt davon unabhängig Kontakte
mit positivem Gewicht im letzten Fenster. In jedem Arm trafen an jedem
dieser Kontakte Ereignisse ein. Unterwegs befindliche Impulse mit
positivem Betrag aus der Vorgeschichte gab es für diese Kontakte keine.
Die letzten beiden Spalten stammen aus eingefrorenen Kopien mit der
bisherigen Kalibrierung pro Zustand. Die Originalbilder waren schon
Teil der Erfahrung.

| Startfenster | Arm | Signal | Ende | Ende ≥ 0,01 | Summe am Ende | Hell /48 | Folge /96 |
|---:|---|---:|---:|---:|---:|---:|---:|
| 38.853 | Referenz | 206 | 104 | 0 | 0,00304 | 31 | 47 |
| | A | 83 | 39 | 0 | 0,00072 | 28 | 49 |
| | B | 83 | 83 | 0 | 0,02748 | 28 | 49 |
| | C | 0 | 0 | 0 | 0 | 29 | 47 |
| | E | 0 | 0 | 0 | 0 | 29 | 54 |
| | Esym | 0 | 0 | 0 | 0 | 29 | 51 |
| | Ecount | **293** | 293 | 270 | 8,20784 | 29 | 45 |
| | EsymCount | 0 | 0 | 0 | 0 | 28 | 52 |
| 50.853 | Referenz | 69 | 48 | 0 | 0,00275 | 30 | 50 |
| | A | 13 | 11 | 0 | 0,00041 | 30 | 52 |
| | B | 13 | 13 | 0 | 0,00402 | 30 | 53 |
| | C | 0 | 0 | 0 | 0 | 31 | 52 |
| | E | 0 | 0 | 0 | 0 | 29 | 50 |
| | Esym | 0 | 0 | 0 | 0 | 29 | 53 |
| | Ecount | **243** | 243 | 224 | 10,33967 | 30 | 45 |
| | EsymCount | 0 | 0 | 0 | 0 | 29 | 52 |

Auch Paar-STDP kann manche dieser Kontakte kurzzeitig reaktivieren.
Bei A am ersten Start übertragen fünf davon trotz eines Gewichts von
null an **allen** 1.000 Fensterenden. Eine reine Bestandsaufnahme in
diesem Takt unterschätzt die Wirkung der Ereignisregel.

Für Ecount entfallen von der Veränderung **aller** Sehgewichte am
ersten Start +16,94 auf den vorzeichenabhängigen Anteil und +29,55 auf
die [Gewichtsgrenzen](INTRINSIC.md#warum-stiegen-die-gewichte). Beim
zweiten sind es +25,89 und +44,69. Das spricht für erhebliche Drift.
Die Ankunftszahl verändert die Skala auch an noch funktionsfähigen
Kontakten. Ein Vergleich der Gesamtnetze isoliert die reaktivierte
Gruppe also nicht.

## Tragen die reaktivierten Kontakte zur Bildantwort bei?

Im [akuten Vergleich](intrinsic-revival-probe.json.gz) werden nur die
Gewichte der anfangs stummen Gruppe nach jedem gemeinsamen Hintergrund
auf einer eingefrorenen Kopie geändert. Zellzustände, Kurzzeitfreisetzung
und bereits laufende Impulse bleiben erhalten. **Stumm** setzt die
Beträge auf null. **Übertragen** setzt sie auf die erlernten Beträge von
Ecount. **Umgekehrt** ordnet dieselben Beträge in umgekehrter Reihenfolge
der Kontakt-IDs zu. Die Eingriffe mit den eigenen Beträgen reproduzieren
die Ausgangsantworten. Die Rezeptorantworten stimmen pro Bild überein.

Die Tabelle zählt die 48 Testorientierungen mit veränderter Antwort
im ersten 50-ms-Fenster. Der Abstand summiert die absoluten Änderungen
je Kernzelle und Testorientierung. Die feste Auslese behält die
Kalibrierung des Empfängers bei, die neue kalibriert auf 24 separaten
Bildpaaren mit demselben akuten Eingriff.

| Start | Empfänger | Eingriff | Geändert /48 | Abstand | Kernimpulse vorher → nachher | Fest /48 | Neu /48 |
|---:|---|---|---:|---:|---:|---:|---:|
| 38.853 | Ecount | stumm | 31 | 74 | 2.556 → 2.486 | 27 | 28 |
| | Ecount | umgekehrt | 17 | 32 | 2.556 → 2.538 | 28 | 28 |
| | E | übertragen | 26 | 44 | 2.360 → 2.402 | 28 | 30 |
| | C | übertragen | 11 | 12 | 2.190 → 2.202 | 29 | 28 |
| 50.853 | Ecount | stumm | 27 | 45 | 2.224 → 2.193 | 29 | 28 |
| | Ecount | umgekehrt | 16 | 31 | 2.224 → 2.205 | 28 | 31 |
| | E | übertragen | 23 | 31 | 2.016 → 2.041 | 31 | 30 |
| | C | übertragen | 11 | 16 | 1.881 → 1.895 | 31 | 30 |

Beim Stummschalten sinkt die neu kalibrierte Trefferzahl in Ecount
von 29 auf 28 bzw. von 30 auf 28. Die paarweisen Tauschwerte über die
24 Bilder betragen 1 und 0,727. Die erhöhte Übertragung beeinflusst
also die neuronale Antwort, ihr Nutzen für das geprüfte Merkmal bleibt
unsicher. Eine wiederhergestellte frühere Fähigkeit ist damit offen.
Die beiden Stichproben sind weder unabhängige Starts noch ein Beleg für
dauerhafte Erholung.

## Nachrechnung

Die beiden parallelen Replays benötigten 24,07 und 14,07 s reale Zeit
für jeweils 50 s Modellzeit, ohne Auslese. Die ersten Befehle ab
`research/` prüfen veröffentlichte Daten ohne Bildschirmaufnahmen.

```sh
python3 -B -m observatory.intrinsic_revival
python3 -B -m observatory.intrinsic_revival_probe
python3 -B -m unittest observatory.test_intrinsic_revival
```

Eine Neumessung benötigt das private Archiv, das native Lesepaar aus
`observatory.intrinsic_information` und ein neues Zielverzeichnis.
Sie aktualisiert die beiden Ergebnisdateien in dieser Reihenfolge.
Die Dauer und die Binärprüfsummen können sich ändern.

```sh
root=../../.nerva-runs/free01
dest=target/revival-reproduction
export OPENBLAS_NUM_THREADS=1
python3 -B -m sensory_model.build --intrinsic-line --offline --test
python3 -B -m observatory.intrinsic_revival --collect "$root" "$dest"
python3 -B -m observatory.intrinsic_revival_probe --build --collect "$root" "$dest"
```
