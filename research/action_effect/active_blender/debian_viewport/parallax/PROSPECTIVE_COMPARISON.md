# Lokale Vorhersagekonkurrenz bei gleichem Motorbudget

Im diagnostischen Blender-Replay wählte der native Motor in **3/4**
Bildpräfixen bei der ursprünglichen Erwerbsbindung den Anschluss mit
sichtbarer Wirkung. Bei vertauschter Erwerbsbindung wählte er in denselben
drei Präfixen den anderen Anschluss. Beim vierten Präfix wartete er in
beiden Armen. Der frühere reine Erregungspfad wartete in **4/4** Fällen
bei beiden Erwerbsbindungen. [Versuchsplan](PROSPECTIVE_COMPARISON_PLAN.md)

| Prüfkontext | Wirksamer Port | Vorhersagespikes P0 / P1, ursprüngliche Bindung | Lokaler Vergleich, ursprüngliche / vertauschte Bindung |
| --- | ---: | ---: | --- |
| Nah links, rechter Anschlag | 1 | 25 / 33 | 1 / 0 |
| Nah links, linker Anschlag | 0 | 29 / 25 | 0 / 1 |
| Nah rechts, rechter Anschlag | 1 | 26 / 33 | 1 / 0 |
| Nah rechts, linker Anschlag | 0 | 28 / 28 | Warten / Warten |

Beide Vergleichsarme reservieren **171.380 Zellen und 765.100 Kontakte**
mit demselben Layout. Beide sahen dieselben 24 Erwerbsfolgen pro Start.
Die Ortszuordnung, Vorbereitungszeiten und Vorhersagespikezahlen waren in
allen geprüften Zuständen gleich. Die neue Ausführung verwendet pro
Vorhersageereignis einen erregenden Weg zum eigenen Anschluss und einen
gleichzeitig ankommenden hemmenden Weg über eine Spiegelzelle zum
Konkurrenten. Erregung und Schwelle wurden gemeinsam mit der Hemmung
geändert. Der Vergleich prüft damit die kombinierte Änderung.

In den drei Wahlfällen erreichte der gewählte Anschluss sein Quorum bei
**22.000 µs** und der andere bei **38.000 µs**. Bei gleicher Ereigniszahl
lag der gemessene Nettoeingang unter der frühen Schwelle. Beide Anschlüsse
erreichten ihr spätes Quorum bei **38.000 µs**. Ein Schnitt der motorischen
Vorhersagekontakte erhielt in beiden Erwerbsarmen die Vorbereitung und
die Vorhersagespikezahlen. Er entfernte das frühe Quorum in allen drei
Wahlfällen. Eingefrorene Gewichte und fehlende sensorische Bestätigung
führten jeweils zu vier Warteentscheidungen. Die Programmausgabe nutzt
weiterhin ausschließlich die nativen Quorumzeiten. Zwei vollständige
Replays je Modus ergaben bytegleiche Ergebnisdateien.
[Lokaler Vergleich](step_confirmation/results/prospective_balanced.json) · [Gleich große Erregungskontrolle](step_confirmation/results/prospective_or_matched.json)

Das separate Replay auf den vier Präfixen aus der Quellfamilie ergab
**4/4** paarweise Umschläge. Diese Familie lieferte die Erfahrungen für die
Motorprobe. Sie dient als technische Prüfung des Pfads.
[Rust-Implementierung, Quell-Replay und Regressionsprüfungen](https://github.com/SirGator/NERVA_Modell/blob/3b77157eb87b24439871a7bea28ecc944fb9a599/research/action_effect/active_blender/local_motion/parallax_forecast/BALANCED_MOTOR.md)

Bei der Entscheidung zwischen den am Anschlag verfügbaren Ports entspricht
die wirksame Folgeansicht auf beiden sensorischen Rastern der vorherigen
Ansicht. Der andere Port lässt das aktuelle Bild unverändert. Drei Präfixe
sind zusätzlich auf RGB-Ebene für beide physischen Anschlüsse gepaart.
Im Fall „nah rechts, rechter Anschlag“ stimmen die tatsächlich eingespeisten
Rezeptorimpulse überein, obwohl sich die RGB-Aufnahmen geringfügig
unterscheiden. Unter den drei vollständig RGB-gematchten Paaren gelang
der Umschlag in **2/3** Fällen. Für die Diagnose wurden die vier bereits
ausgewerteten Präfixe verwendet. Der vorab geforderte vollständige
Umschlag wurde verfehlt. Eine neue Reizfamilie, eine bislang ungesehene
Folgeansicht und eine längere freie Handlungsfolge bleiben getrennte Tests.

## Gegenhemmung bei unveränderter Erregung und Schwelle

Mit deaktivierten hemmenden Spiegelkontakten, unveränderter
Erregungsstärke **0,125** und unveränderter Schwelle **0,18** erreichten
beide Anschlüsse in allen gelernten Fällen gleichzeitig **22.000 µs**.
Beide Erwerbsbindungen warteten in **4/4** Situationen. Mit aktiver
Gegenhemmung blieben die **3/4** gepaarten Umschläge erhalten. Ihre
Ausgaben waren bis auf den Build-Hash mit dem vorherigen Replay identisch.
Gelieferte Erregungsbeträge, Vorbereitungszeiten, Vorhersagespikezahlen
und Zell- und Kontaktzahl wurden in allen Vergleichen exakt abgeglichen.
Die sieben Rust-Einzeltests und der Kaltstarttest bestanden. Zwei
vollständige Läufe reproduzierten das komprimierte Archiv bytegleich.
Das isoliert den Beitrag der Gegenhemmung für diese vier vorhandenen
Präfixe bei den gewählten Schwellen und Eingangsstärken.
[Vorabplan und Rust-Host](https://github.com/SirGator/NERVA_Modell/blob/b44344973d523046305808b5beae9d103918cca3/research/action_effect/active_blender/local_motion/parallax_forecast/MIRROR_ABLATION_PLAN.md) · [Einzelantworten der Hemmungskontrolle](step_confirmation/results/prospective_mirror_ablation.json.gz)

## Wiederholung

Den verlinkten Host mit `cargo build --release --locked` erstellen. Die
Auswertung läuft ab `NERVA_Modell/research`. Der SHA-256-Wert identifiziert
den benutzten Build. Bei einem abweichenden lokalen Build-Hash den Wert
des selbst erstellten Binaries angeben und die Abweichung dokumentieren.
Für die exakte Prüfung enthält der erwartete Bericht auch den Build-Hash.
Er ist beim Vergleich eines abweichenden Builds der einzige Metadateneintrag,
der zusätzlich separat geprüft werden muss.

```bash
lab=action_effect/active_blender/debian_viewport/parallax
for mode in balanced or; do
  expected=prospective_balanced.json
  if [ "$mode" = or ]; then expected=prospective_or_matched.json; fi
  python3 -B -m action_effect.active_blender.debian_viewport.parallax.prospective_choice \
    --source "$lab/step_transfer/results/observations.json.gz" \
    --confirmation "$lab/step_confirmation/results/observations.json.gz" \
    --binary /pfad/zum/nerva-active-blender-parallax-forecast \
    --binary-sha256 ae81efe346cf7a22485bb1517fa4fa1659dec7d879ea952a6057b25704b39a08 \
    --motor-readout "$mode" --output "/pfad/zur/neuen/$expected" \
    --verify-against "$lab/step_confirmation/results/$expected"
done
```

Für die Einzelkontrolle mit dem separat verlinkten Host und einer neuen
Ausgabedatei ausführen.

```bash
lab=action_effect/active_blender/debian_viewport/parallax
python3 -B -m action_effect.active_blender.debian_viewport.parallax.mirror_ablation \
  --source "$lab/step_transfer/results/observations.json.gz" \
  --confirmation "$lab/step_confirmation/results/observations.json.gz" \
  --binary /pfad/zum/nerva-active-blender-parallax-forecast \
  --binary-sha256 f38be7e3cb2346404bba357d208d4e1123f9b6c919f05144107b8a2ae32a313e \
  --output /pfad/zur/neuen/mirror-ablation.json.gz \
  --verify-against "$lab/step_confirmation/results/prospective_mirror_ablation.json.gz"
```
