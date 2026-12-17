# Umlernen mit nativer Bestätigung durch die Motorkopie

Das [vorab festgelegte Kriterium](PLAN.md) wurde verfehlt. Mit der lokalen Ankunftsbestätigung war am Ende der ersten 48 Blöcke in allen zwölf Netzstarts die gleiche Tastenzuordnung abrufbar, die zweite blieb stumm. Nach der anschließenden Umkehr erreichten alle zwölf Netzstarts ein korrektes Paar. Nach Wiederherstellung der ursprünglichen Zuordnung waren ebenfalls alle zwölf Paare korrekt. Die chronologische Kontrolle benötigte ebenfalls bis zur Messung nach Block 72, um beide Zuordnungen abzurufen.

| Bedingung | Paar ursprünglich bei 48 | Paar umgekehrt bei 96 | Paar wiederhergestellt bei 120 | Doppelquoren bei 96 |
| --- | ---: | ---: | ---: | ---: |
| Paarlernen | 12/12 | 0/12 | 0/12 | 24/24 |
| Lokale Ankunftsbestätigung | 0/12 | 12/12 | 12/12 | 0/24 |
| Motorleitung unterbrochen | 0/12 | 0/12 | 0/12 | 0/24 |
| Eingefroren | 0/12 | 0/12 | 0/12 | 0/24 |

Alle Bedingungen verwendeten konstante Schwellen, das ursprüngliche Gewicht der Motorkopie und dieselbe Ausgangsverschaltung je Netzstart. Die Bestätigung lief in der vorhandenen synaptischen Regel des Frameworks. Der Host spielte nur die ausgeführten Ports und die aufgezeichnete Wahrnehmung ein. Er schaltete die Erregbarkeit während des Lernens nicht um. Bei der Prüfung liefen die Stimuli auf verworfenen Zustandskopien. Alle Warteproben endeten ohne exklusives Motorquorum.

Das Ergebnis stützt die lokale Entkopplung von Vorhersageaktivität und Gewichtsänderung. Der Ersterwerb war für einen Test des vollständigen Umlernens zu langsam. Eine vorab auf mindestens 72 Blöcke verlängerte Erwerbsphase mit neuen Netzstarts könnte prüfen, ob der anschließende Wechsel tatsächlich zwei bereits abrufbare Zuordnungen ersetzt. Die sichtbaren Folgen stammen aus dem Debian-Kontrollversuch. Die Vertauschung erfolgte im Replay.

[Auswertung aller Messzeitpunkte](results/summary.json) · [Antwortspuren und Quellenprüfsummen](results/observations.json.gz)

Aus `NERVA_Modell/research` ausführen.

```bash
CARGO_TARGET_DIR="$PWD/target" cargo build --offline --locked --release --manifest-path action_effect/debian_goal_choice/arrival/Cargo.toml
python3 -B -m action_effect.debian_goal_choice.arrival.study replay
```
