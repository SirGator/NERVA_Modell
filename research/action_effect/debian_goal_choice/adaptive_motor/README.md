# Erfahrung verändert den nächsten nativen Motorvorschlag

Das [vorab festgelegte Replay](PLAN.md) bestand in beiden Hintergründen. In zwölf neuen Netzstarts wählte das lernende Gewebe jeweils **24/24** nützliche Vorschläge auf eingefrorenen Ausgangszuständen mit verworfener Fortsetzung. In beiden sichtbaren Ausgangslagen war die jeweils andere Taste nützlich. Nur der Motorweg der im betreffenden Kontext wirkungslosen Taste wurde gehemmt. Das gleiche physische Zeichen blieb im jeweils anderen Kontext nutzbar.

| Zustand nach dem Replay-Erwerb | Nützliche Entscheidungen Muster | Nützliche Entscheidungen Licht | Hemmung der nützlichen Taste je Hintergrund |
| --- | ---: | ---: | ---: |
| Lokale Bestätigung der ausgebliebenen Wirkung | 24/24 | 24/24 | 0/24 |
| Eingefroren | 10/24 | 10/24 | 0/24 |
| Motorankunft unterbrochen | 10/24 | 10/24 | 0/24 |
| Ursprünglicher stummer Differenzweg | 12/24 | 12/24 | 24/24 |
| Verspätete Sensoreingabe | 12/24 | 12/24 | 24/24 |

Die lokale Regel sieht lediglich ihre drei Eingangsleitungen. Tonische Merkmale und verspätete Effektspikes bleiben getrennt. Der phasische Eingang durchläuft den vorhandenen sensorischen Relay- und Empfängerpfad. Die wirkungsvollen Tastenbeobachtungen lösten in allen **216** Lernfenstern des lokalen Arms native Effektaktivität aus. Alle 216 wirkungslosen Trainingsfenster blieben am Beobachtungseingang stumm. Verspätete Eingaben erreichten diesen Eingang ebenfalls in 216 Fällen. Sie kamen nach dem zulässigen Fenster und verhinderten die unspezifische Hemmung daher nicht. Der Kopie-Unterbruch und der eingefrorene Arm erzeugten keine Gewichtsänderungen.

Alle Bedingungen hatten **26.997 Zellen und 87.952 Kontakte**. Die Lage der Zellen und die Verschaltung wurden beim Lernen beibehalten. Die Funktionsprobe verbindet den echten sensorischen Pfad mit einer experimentellen kontextgebundenen Hemmung und den intrinsischen Motorpopulationen. Im Erwerb wurden die quittierten Tastenabfolgen kontrolliert vorgegeben. Licht verwendet eine zurückgehaltene Aufnahme desselben Versuchsaufbaus mit vertrauten lokalen Merkmalen. Die Modellgrenzen betreffen insbesondere Umgang mit sichtbarer Fremdbewegung, Gedächtnisinterferenz über längere Phasen sowie den selbst erzeugten Erwerb in fortlaufenden Gastläufen.

**Reproduktion.** Alle 60 fortlaufenden Verläufe und ihre Probe-Forks waren exakt wiederholbar. [Beobachtungen](results/observations.json.gz) · [Rohzählungen](results/summary.json)

```bash
CARGO_TARGET_DIR="$PWD/target" cargo test --offline --locked --release --manifest-path action_effect/debian_goal_choice/adaptive_motor/Cargo.toml
CARGO_TARGET_DIR="$PWD/target" cargo build --offline --locked --release --manifest-path action_effect/debian_goal_choice/adaptive_motor/Cargo.toml
python3 -B -m action_effect.debian_goal_choice.adaptive_motor.study replay
```

## Fortsetzung nach einem Prozessneustart

`save` speichert den Zustand erst nach einem vollständig quittierten
`feedback`. Zwischen `propose` und `feedback` bleibt das Speichern
gesperrt. Der Checkpoint enthält die gesamte native Simulation einschließlich
zukünftiger intrinsischer Spikes, noch ankommender Pakete, Gewichte,
Kontaktkontext und offener bestätigter oder unbestätigter Kopien. Die
Speicherung bei Abschluss der äußeren Gelegenheit wartet nicht auf eine
weitere interne Kontextankunft, die eine offene Gewichtsänderung übernimmt.

```json
{"op":"save","path":"/tmp/motor-18.bin","expected_completed":18}
```

Die Antwort meldet unter anderem den Zustand der Gelegenheitszählung,
Zeit, Inventar, offene Kontakte und ihren Anteil mit beobachtetem Effekt
sowie `checkpoint_hash`. Der Host schreibt zunächst eine private temporäre
Datei, synchronisiert sie und veröffentlicht sie atomar unter dem neuen
Zielnamen. Ein belegter Zielname führt zu einem Fehler. Die Datei enthält
eine Formatkennung, Längenfeld und Prüfsumme und ist auf 64 MiB begrenzt.
Die Prüfsumme schützt gegen Übertragungs- und Speicherfehler. Sie setzt
eine vom Labor vertrauenswürdig verwaltete Datei und Quittung voraus.

Ein frischer Prozess kann anstelle von `init` einen Checkpoint laden.
Die erwartete Nummer muss aus dem bestätigten physischen Sitzungsjournal
stammen. `checkpoint_hash` ist der unveränderte Wert der Speicherquittung.
Der Host prüft Zeit, Phase, Regel, Struktur, feste Gewichte, lokale
Evidenz sowie die Bindung an Seed, Modus und Motorgruppen vor der Übernahme.

```text
{"op":"resume","path":"/tmp/motor-18.bin","seed":94051,"mode":"local","motor_groups":{"a":[0,1,2,3,4,5,6,7],"b":[8,9,10,11,12,13,14,15]},"expected_completed":18,"checkpoint_hash":"<Speicherquittung>"}
```

Die in `resume` angegebenen Gruppen müssen denen der gespeicherten
Sitzung entsprechen. `next_opportunity` bezeichnet ihre nächste
Gelegenheit. Für einen gekoppelten Treiber können sowohl `propose` als
auch `feedback` ein Feld `expected_opportunity` mit derselben Nummer
pro Gelegenheit verwenden. Eine veraltete Nummer ändert den Zustand
nicht. Der physische Treiber muss die Quittung und sein Sitzungsjournal
vor Fortsetzung abgleichen. Wenn der Gast seit dem Checkpoint bereits
eine weitere Handlung ausgeführt hat, muss er diesen Zustand zuerst
abgleichen. Die Datei ordnet einem Gast allein keinen exklusiven
Steuerprozess zu.

Der strenge historische Replay einschließlich Quellen- und Binaryhashes
gehört zum unveränderten Stand `d8b56d4`. Der neue Vergleich lässt die
historischen Archive unverändert und prüft stattdessen jede beobachtete
Antwort exakt gegen das Archiv. Zusätzlich vergleicht er gespeicherte
Zustände unabhängiger Prozesse byteweise vor und nach einem Kaltstart mit
Kontextwechsel. Alle fünf vorhandenen Modi wurden in acht Läufen mit
288 vollständigen Gelegenheiten geprüft. 149 Gelegenheiten lagen nach dem
Kaltstart. Im lokalen Arm blieben über den Neustart je 155 offene Kontakte,
davon 148 bis 155 mit bestätigter Rückmeldung, sowie 16 ausstehende native
Ereignisse erhalten.

Aus `NERVA_Modell/research` mit einem eigenen Build-Ziel:

```bash
build_dir=$(mktemp -d)
cargo test --offline --locked --release --manifest-path action_effect/debian_goal_choice/adaptive_motor/Cargo.toml --target-dir "$build_dir"
cargo build --offline --locked --release --manifest-path action_effect/debian_goal_choice/adaptive_motor/Cargo.toml --target-dir "$build_dir"
python3 -B -m action_effect.debian_goal_choice.adaptive_motor.verify_checkpoint --binary "$build_dir/release/nerva-contextual-motor"
```
