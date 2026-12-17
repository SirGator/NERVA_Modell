# LR-0090-I · Eine geänderte Tastaturbelegung im laufenden Gast erlernen

**In beiden Umkehrgästen wählte das Gewebe mit lokaler Bestätigung
die jeweils richtige physische Taste.** Nach der Umstellung wählte
es B für das sichtbare Ziel „a“ und A für „b“. Nach der Rückstellung
wählte es wieder A für „a“ und B für „b“. Alle 12 Tastenziele und
sechs Warteziele trafen das erwartete vollständige RGB-Bild. Im
unveränderten dritten Gast blieben alle sechs Tastenziele und drei
Warteziele korrekt. Die [vorab festgelegte Pilotprüfung](PLAN.md)
ist [bestanden](results/gate.csv).

Vor der ersten Erfahrung blieben alle sechs Tastenziele der bestätigten
Variante ohne Auswahl. Diese [Startprüfung](results/starts.csv)
erfolgte auf neuronalen Kopien. Die Entscheidungen an den drei
späteren Endpunkten wurden tatsächlich im Gast ausgeführt.

## Physische Umkehr und Kontrollen

In drei neuen Debian-Live-Gästen lief je eine fortgesetzte Sitzung.
Die Netzstarts 93911 und 93912 verwendeten die Musterszene und die
Lichtszene mit Umkehr. Netzstart 93913 verwendete die Musterszene
ohne Umkehr. Die [X11-Umschaltung](../layout_native/README.md)
vertauschte die vollständigen Tastenzeilen vor Block 73 und stellte
sie vor Block 97 exakt wieder her. Die von GTK gemeldeten
Hardwarecodes 38 und 56 und die daran gekoppelten Motorgruppen
blieben gleich.

| Variante | Richtige Tastenziele in den Umkehrgästen | Richtige Warteziele | Alle drei Abschnitte je Umkehrgast | Alle Abschnitte im stabilen Gast |
| --- | ---: | ---: | ---: | ---: |
| Lokale Bestätigung | 12/12 | 6/6 | 2/2 | 1/1 |
| Paarlernen | 4/12 | 6/6 | 0/2 | 1/1 |
| Getrennte Motorleitung | 0/12 | 6/6 | 0/2 | 0/1 |
| Eingefroren | 0/12 | 6/6 | 0/2 | 0/1 |
| Zufall | 8/12 | 2/6 | 0/2 | 0/1 |

[Einzelentscheidungen mit Stimmzahlen](results/trials.csv) ·
[Abschnitte](results/endpoints.csv) · [Gäste](results/histories.csv) ·
[Rohzählungen](results/accuracy.csv)

Die bestätigte Variante erreichte pro Tastenziel acht Stimmen der
richtigen und keine Stimme der anderen Gruppe. Das Paarlernen traf
beide Ziele vor dem Wechsel. Danach aktivierten bei beiden
Tastenzielen jeweils alle acht Zellen beider Gruppen, auch nach der
Rückstellung. Bei mehreren Quoren oder keinem Quorum führte das
Labor Warten aus. Die Zufallskontrolle zog für jede Probe unabhängig
aus den drei möglichen Aktionen.

## Was während der Erfahrung ins Gewebe gelangte

Jeder Gast durchlief 120 Blöcke mit je einer vorgegebenen A-, B- und
Warteaktion in vorab determinierter Reihenfolge. Die [vier nativen
Prozesse](../arrival_live_native/README.md) pro Gast begannen mit
demselben Graphen aus 1.952 Zellen und 14.608 Kontaktplätzen. Alle
erhielten dieselbe ausgeführte motorische Aktivität und die direkt
aus den vollständigen Vorher- und Nachherbildern gewonnenen
Differenzimpulse mit Faktor 8. Das empfangene Zeichen, die Belegung,
Bildhashes und Erfolgswerte blieben außerhalb des Lernaufrufs.

Der [lokale Mechanismus](../arrival/README.md) verwendet die verzögerte
Ankunft der Motoraktivität an der jeweiligen Planmotorzelle, ein
Zeitfenster von 8.000 µs und Schritte von 0,030 und 0,022 für
Verstärkung und Abschwächung. Bei den Prüfungen nach 72, 96 und 120
Blöcken erhielten verworfene, eingefrorene Kopien ausschließlich die
früher gemessenen visuellen Zielimpulse. Die ausgelöste Handlung
wurde im laufenden Gast ausgeführt und extern mit dem archivierten
SHA-256-Wert des vollständigen Zielbildes verglichen. Physische
Löschklicks stellten zwischen Erfahrungen und Tests die gemeinsame
Ausgangsansicht wieder her. Die Proben und Aufräumaktionen wurden
nicht als zusätzliche Lernerfahrungen eingespielt.

[Alle Sitzungen](results/sessions.csv) endeten regulär. Die 1.080
Lernfenster und 135 Zielproben blieben in den Nennern. Die Auswertung
würde bei Abbruch fehlende Proben als Misserfolge zählen. Die zwei
Umkehrgäste sind die Einheiten des engen Vergleichs. Der Versuch
verwendet wiederholt dieselben zwei Wirkungsformen an der leeren
Textzeile. Er belegt weder selbst gewählte Übungsfolgen noch
Transfer auf neue Schreiborte oder den Erhalt weiterer unabhängiger
Fähigkeiten. Eine zeitversetzte Motorspur und wechselnde Positionen
wären gesondert zu prüfen.

## Reproduktion

[Aufzeichnung](capture.py) · [Externe Auswertung](analysis.py) ·
[Ereignisarchiv ohne RGB oder Gastzustand](results/observations.json.gz)

Ab `NERVA_Modell/research` prüfen vier Tests und der erneute Vergleich
aller sieben Tabellen das öffentliche Protokoll. Die folgenden
Zusatzbefehle wiederholen sämtliche nativen Verläufe aus den
archivierten Impulsen ohne Gaststart.

```bash
bash action_effect/debian_goal_choice/arrival_live/verify.sh
cargo build --offline --locked --release --manifest-path action_effect/debian_goal_choice/arrival_live_native/Cargo.toml --target-dir target
python3 -B -m action_effect.debian_goal_choice.arrival_live.analysis replay
```

Der folgende vollständige Abgleich nutzt zusätzlich die privaten
Bildarchive und Sitzungsjournale. Er prüft die Transduktion für jedes
unterschiedliche Bildpaar und alle zugehörigen Eingaben. Die vier
Rust-Tests bestanden. Alle 4.320 Erfahrungsspuren und 144 nativen
Einzelproben stimmten im Replay exakt überein.

```bash
bash action_effect/debian_goal_choice/arrival_live/verify.sh ../../Messungen/LR-0090-I-physical-aba
```

Eine neue physische Wiederholung benötigt eine separate Arbeitskopie
ohne bereits vorhandenes `arrival_live/results`, beide gebauten
Programme, das unveränderte Live-ISO und ein neues privates
Zielverzeichnis. Dieser Aufruf startet drei frische netzlose Gäste.

```bash
cargo build --offline --locked --release --example baby1_sensor
python3 -B -m action_effect.debian_goal_choice.arrival_live.capture --private ../../Messungen/LR-0090-I-physical-aba-repeat
python3 -B -m action_effect.debian_goal_choice.arrival_live.analysis write
```
