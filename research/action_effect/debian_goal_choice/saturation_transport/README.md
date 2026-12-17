# Gerettete Sättigungseffekte erreichen native Empfänger und Effektzellen

Die sechs **unveränderten phasischen Rettungspulse** erreichten in allen
**36/36 gehaltenen Wirkungsproben** drei zusätzliche Relaiszellen, drei
Empfängerzellen und drei nachgeschaltete native Effektzellen. Die
**108/108** Kontrollen mit wirkungsloser gleicher Taste, Warten und Idle
blieben in diesem Frame vollständig stumm. Diese Route lieferte keine
zusätzlichen Cortexzellen. Die vorab festgelegte Cortexprüfung mit der im
Pilot ausgewählten tonischen Beimischung wurde verfehlt.

[Vorabplan](PLAN.md) · [Primärentscheidung](results/decision.json) · [Stufenvergleich](results/summary.csv) · [Trial-Daten](results/trials.csv) · [Native Raster](results/observations.json.gz)

## Brauchbarer nativer Effektpfad

Der erste Frame blieb in allen Proben der normale Baby-1-Kontrast des
vollständigen Vorbilds. Der phasische zweite Frame enthielt ausschließlich
die publizierten Rettungspulse. Gleiche Taste, Warten und Idle erzeugten
keine phasischen Eingangspakete. Im gehaltenen Panel ergeben sich
folgende beobachtete IDs und Latenzen ab diesem zweiten Frame.

| Stufe | Positiver Effekt | Negativer Effekt | Früheste Zeit je Wirkung |
| --- | --- | --- | --- |
| Rezeptoren | 372, 374, 376 | 373, 375, 377 | 1.353 µs |
| Relay | 756, 758, 760 | 757, 759, 761 | 1.983–1.999 µs |
| Empfänger | 1140, 1142, 1144 | 1141, 1143, 1145 | 2.773–2.789 µs |
| Effektzellen | 1939, 1941, 1943 | 1940, 1942, 1944 | 3.323–3.339 µs |

Der letzte beobachtete Empfängerspike lag spätestens bei 3.989 µs und der
letzte Effektspike bei 4.539 µs. Die beiden physisch wirkungsvollen
Tastenfolgen aktivierten unterschiedliche native Träger. Das unterstützt
die Verwendung der Empfänger- oder Effektpopulation als Beobachtungspfad
für einen späteren lokalen Bestätigungsversuch. Der jetzige Graph misst
die Beobachtung und erhält währenddessen keine Aktionsquittung.

## Cortex und tonische Fortsetzung

| Zweiter Frame, gehaltene Proben | Wirkung mit mindestens zwei neuen Cortexzellen | Kontrollen mit mindestens zwei neuen Cortexzellen |
| --- | ---: | ---: |
| Ursprüngliche phasische Differenz ×8 | 0/36 | 0/108 |
| Sechs echte Rettungspulse allein | 0/36 | 0/108 |
| Ursprünglicher Kontrast des tatsächlichen Nachbilds | 12/36 | 0/108 |
| Sechs Rettungspulse plus gleichzeitiger Vorbildkontrast | 12/36 | 0/108 |

In der Screening-Szene Muster/a×48 rekrutierte die tonische
Fortsetzung mit echten Rettungspulsen in 8/12 Fällen mindestens zwei neue
Cortexzellen. Künstliche zusätzliche Wiederholung derselben Adressen
verbesserte diesen Screening-Wert weder mit Tonus noch im rein phasischen
Frame. Die vorab definierte Regel wählte deshalb die unveränderten sechs
Pulse mit gleichzeitig weiter eingespeistem Vorbildkontrast. Im
gehaltenen Panel bestanden nur die Fälle Licht/a×48. Bei Muster/b×48
und Licht/b×48 erreichte die Variante je Start höchstens eine neue
Cortexzelle. Das vereinbarte 75-Prozent-Kriterium und der Erfolg in allen
drei gehaltenen Kontexten wurden verfehlt.

Allgemeine Aktivität war im tonischen Frame kein zuverlässiger
Effektindikator. Mit gleichzeitiger tonischer Fortsetzung erzeugten
72/108 wirkungslose Kontrollfälle ohnehin ein natives Motorquorum.
Beim rein phasischen Frame entstand in keiner Wirkung oder Kontrolle ein
Motorquorum. Innerhalb jedes gepaarten Vergleichs stammten alle Forks aus demselben
Vorbildzustand. Die alte räumliche Kontrastantwort stimmte anhand
der regionalen Rasterprüfsummen und Motorquorumzeiten exakt mit dem
unveränderten RGB-Host überein.

Die Messung verwendet den [physischen Sättigungskorpus](../saturation/README.md)
und das [unabhängige Sensor-Replay](../saturation_detail/README.md). Die
36 Wirkungsproben kombinieren drei je viermal wiederholte
Kontext-Wirkungspaare mit drei Netzstarts. Sie enthalten zwei signierte
physische Effektraster. Der Wechsel zwischen zwei seriellen Hintergründen
ersetzt keinen unabhängigen Gaststart oder eine native Nutzung der
Effektaktivität. Die Zell-, Kontakt- und Gewichtsbudgets waren in allen
Armen gleich. Das 32×20-Raster wurde wegen seiner anderen Rezeptorzahl
hier nicht auf die 384 bestehenden Adressen umgelegt.

## Reproduktion

Im Verzeichnis `research`:

```sh
CARGO_TARGET_DIR="$PWD/target" cargo test --offline --locked --manifest-path action_effect/debian_goal_choice/saturation_transport/Cargo.toml
CARGO_TARGET_DIR="$PWD/target" cargo build --offline --locked --release --manifest-path action_effect/debian_goal_choice/saturation_transport/Cargo.toml
PYTHONPATH=. python3 -m action_effect.debian_goal_choice.saturation_transport.study verify
PYTHONPATH=. python3 -m action_effect.debian_goal_choice.saturation_transport.study replay --private PFAD
```

Der zweite Vergleich verwendet die unveränderte
`target/release/examples/baby1_copy` und die privaten RGB-Aufnahmen der
ursprünglichen Sättigungsreihe. Er startet keine Debian-VM und archiviert
keine Checkpoint- oder Bilddateien.
