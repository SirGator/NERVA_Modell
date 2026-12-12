# H159 · Ein Bild Verzögerung ändert die Antwort im Gast

[Plan](H159.md) · [Vorhersage](H158-results.md) · [Aufnahme](lag_study.py) · [Nachlauf](lag_replay.py) · [Vergleich](lag_audit.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/e7aa24105e854593fa176cbdfd119f68f324db11/research/validation/CheckContextLag.lean)

**Nach passenden Vorführungen gelangen sechs von zehn
gegensätzlichen Paaren.** Bei umgekehrtem Unterricht waren
vier Paare vertauscht. Nach gemischtem Unterricht unterschied
das Netz kein Paar. Das Verhalten hängt hier von den gezeigten
Beispielen und vom Zeitpunkt der visuellen Verarbeitung ab.
Lesen oder das Verständnis von „rather than“ ist damit offen.

## Was haben wir verändert?

[H156](H156-results.md) speicherte drei Lernstände nach je
16 Vorführungen. Wir verwendeten dieselben Dateien unverändert
mit demselben angeschlossenen Kern von einer Million Zellen.
Bei allen 29 lokalen Zellen erhielten allein die Kontextkontakte
den vorigen Bildeingang. Der erste Eingang kam aus dem letzten
gespeicherten Unterrichtsbild. Ein Bild entspricht 32 Takten
oder 320 ms Modellzeit. Die übrigen Sensoren, die Impulse,
die Motorik und die Auswahl höchstens einer Taste je Fenster
blieben unverändert. Die Zeitregel gilt durchgehend ohne
Kenntnis von Aufgabentyp, Buchstabe oder Freigabezeitpunkt.

Das Labor stellte im isolierten Debian-13-Gast Aufgabe.txt und
ein Terminal bereits geöffnet bereit. Es tippte w oder x und
löschte die Vorlage wieder. Anschließend hatte nur das Netz
vier freie Entscheidungen. Es erhielt den gedämpften Bildschirm
und die Rückmeldung seiner eigenen Tasten. Der Gesprächspartner
blieb aus. Alle Gewichte und Lernzähler waren fest. Beide
Buchstaben waren schon vor dem Unterricht in H156 kopierbar.

## Vollständige Paare im Gast

Je Feld gab es zwei Paare, eines pro Buchstabe. Die erste Zahl
zählt Paare mit genau einer richtigen Kopie samt sichtbarem
Endbild und vier Pausen beim Gegenauftrag. Die zweite zählt
den umgekehrten Fall. In H156 standen sämtliche Felder bei 0 / 0.

| Vorführung | Vertraut | 198 Pixel weiter rechts | Kleine Schrift | Kindly | Handlung am Satzende |
|---|---:|---:|---:|---:|---:|
| Passend | 2 / 0 | 2 / 0 | 0 / 0 | 2 / 0 | 0 / 0 |
| Umgekehrt | 0 / 2 | 0 / 0 | 0 / 0 | 0 / 2 | 0 / 0 |
| Gemischt | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |

Bei der kleinen Schrift blieben alle Gruppen still. Bei „Rather
than wait please copy.“ und „Rather than copy please wait.“
kopierten der passende und der gemischte Zweig beide Male.
Der umgekehrte Zweig blieb beide Male still. Hier scheitert die
Übertragung der Zuordnung an eine andere Satzstellung.

| Vorführung | Richtige Einzeltests | Zweimal kopiert | Zweimal still | Eigene Tasten | Motorimpulse einschließlich gesperrter Fenster |
|---|---:|---:|---:|---:|---:|
| Passend | 16/20 | 2 Paare | 2 Paare | 10 | 330 |
| Umgekehrt | 6/20 | 0 Paare | 6 Paare | 4 | 158 |
| Gemischt | 10/20 | 2 Paare | 8 Paare | 4 | 160 |

Alle 18 Anschläge kamen bei der ersten freien Wahl. Es folgte
keine Korrektur. Insgesamt 30 von 60 vollständigen Tastenfolgen
änderten sich gegenüber H156, jeweils von einem Anschlag zur
Stille. Damit ist auch eine allgemeine Neigung zum Schweigen zu
beachten. Aus bloßer Stille folgt keine erfolgreiche Hemmung
auf Anweisung.

## Abgleich mit H158 und Messgrenzen

In 60 von 60 Versuchen stimmten die erste freie Wahl, die
beiden zuvor gesperrten Vorschläge und der Strom an der
Vorlagenzelle in allen drei Fenstern mit H158 überein.
Diese Übereinstimmung ist die Überprüfung einer mechanistischen
Rechnung am identischen Anfang. Die Aufgaben waren bei ihrer
Entwicklung bekannt. In allen 180 Anfangsfenstern stimmten
Bilder, Sensoren, lokale Zeichenreaktionen, Rezeptorimpulse und
Ankünfte aus dem Kern an den Motoren mit H156 überein. Die
sichtbaren Wirkungen nach der Wahl durften auseinanderlaufen.

| Messung | H156 Tests | H159 Tests |
|---|---:|---:|
| Sensorbilder | 360 | 360 |
| Labortasten | 120 | 120 |
| Eigene Tasten | 48 | 18 |
| Kernimpulse | 620 845 356 | 617 433 994 |
| Übergänge zwischen Kernregionen | 1 071 132 777 | 1 065 240 535 |
| Motorimpulse | 1 028 | 648 |
| Höchster Speicherbedarf des Modellprozesses bei Aufnahme | 121 753 600 B | 97 415 168 B |
| Vollständig reproduzierte Endstände | 60 | 60 |

Die Gesamtsummen schließen die unterschiedlichen Folgebilder
ein. Die zweite Prüfung berechnete die Sensorik, alle 29
Kontextströme und die Motorik aus gemessenen Kernankünften
unabhängig nach. Die Kamera lieferte 2 718 Bilder in 271,8 s,
darunter 641 gehaltene Bilder. Die Aufgabe war auf allen
360 verlustfreien Eingabebildern sichtbar. Die Rohdaten, Gaststände
und beide Filmfassungen bleiben privat. SHA-256 des Testprotokolls
`3a778a2b133fda7ed0549175c21cdc1aaf27fba192d6f120b0ab01fccd71faac`.

## Wiederholen

Ab [H156](H156-reproduction.md) mit denselben privaten Vorläufern
und der dort beschriebenen Umgebung in NERVA_Modell/research.
Für H158 eine neue Zieldatei verwenden. Das Protokoll eines
vorhandenen H159-Laufs verweist auf den unveränderten ursprünglichen
H158-Bericht. Für die Nachprüfung den neuen Bericht mit ihm
vergleichen. Bei einer neuen Aufnahme ohne vorhandene Prognose
legt der folgende Aufruf sie einmalig vor dem Gastversuch ab.

```bash
set -eu
umask 077
export OPENBLAS_NUM_THREADS=1
CHECK=$(mktemp -d "$ROOT/check-H159.XXXXXXXX")
python -B -m intrinsic.context_lag "$ROOT/H156" "$CHECK/H158.json"
if ! test -e "$ROOT/setup-H158/summary.json"
then
    mkdir -p "$ROOT/setup-H158"
    cp --no-clobber "$CHECK/H158.json" "$ROOT/setup-H158/summary.json"
fi
cmp "$CHECK/H158.json" "$ROOT/setup-H158/summary.json"
D="$ROOT/H159"
```

Nur für eine **neue** Aufnahme in einem frischen Versuchsbaum
mit dem ausgeschalteten, isolierten H156-Gast samt den zehn
gespeicherten Aufgabenansichten. Den Gast wie bei H156 in einem
separaten Terminal starten und die beiden Sockets abwarten.

```bash
mkdir "$D"
systemd-run --user --scope -p MemoryMax=8G -p MemorySwapMax=0 -p CPUQuota=1000% \
    python -B -m intrinsic.lag_study "$D"
systemd-run --user --scope -p MemoryMax=8G -p MemorySwapMax=0 -p CPUQuota=1000% \
    python -B -m intrinsic.lag_study "$D" --guest "$GUEST"
```

Für den Nachlauf des Originals oder der neuen Aufzeichnung
ohne laufenden Gast ausführen.

```bash
for mode in replay independent
do
    python -B -m intrinsic.lag_replay "$D" "$CHECK/tests/$mode" tests "$mode"
done
python -B -m intrinsic.lag_audit "$D" "$CHECK"
cd ../../NERVA_Math
lake env lean -j2 -DwarningAsError=true research/validation/CheckContextLag.lean
```

Als nächstes müssen die Abhängigkeit von der festen Vorschau
und der Beitrag der gelernten Kontakte getrennt werden.
Eine Prüfung mit unbekannten Anweisungen und selbstständigem
Öffnen der Datei steht aus.
