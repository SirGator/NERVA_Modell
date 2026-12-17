# Schrittweite und relativer Tiefenrang im selben Gewebe

In einem gemeinsamen nativen Gewebe blieb der erlernte Betragsweg bei
**15/15** realen Paaren mit ungleichen Schrittweiten richtig. Der
parallele Weg mit lokal erhaltenem Vorgängerbetrag traf auf den neuen
Blender-Formen **8/8** relative Tiefenordnungen und **4/4** gesamte
Tiefentausche. Beide Wege nutzen dieselben erworbenen Routen. Sie
erreichen unterschiedliche lokale Empfänger. [Vorabplan](DUAL_PLAN.md) · [Antworten des gemeinsamen Gewebes](results/native-dual.json.gz) · [Kontrolle mit getrenntem Parallelweg](results/native-dual_sham.json.gz)

| Prüfung | Erlernter Betragsweg | Paralleler Weg |
| --- | ---: | ---: |
| Größeren Schritt vorhersagen, früheres Archiv | 15/15 | 4/15 |
| Richtung und Tiefenordnung bei bekannten Innenansichten, Rückkehr | 1/6 | 5/6 |
| Richtung und Tiefenordnung bei bekannten Innenansichten, Fortsetzung | 1/6 | 5/6 |
| Richtung und Tiefenordnung auf neuen Formen | 4/8 | 8/8 |
| Vollständig richtige Tiefentausche auf neuen Formen | 0/4 | 4/4 |

In der älteren Aufnahmeprüfung entsprachen die vollständigen Antworten
in **42** blinden Proben, **42** Proben mit späterer Aufnahme und **96**
Erwerbsepisoden den separat ausgeführten nativen Referenzen. Bei den
neuen Formen blieben in jedem Vergleich alle **54** Hauptantworten aus
drei Erwerbsarmen und 18 Proben genau gleich. Die 54 Parallelantworten
entsprachen exakt der einzelnen Betragsweitergabe. In der
Scheinkontrolle verschwanden ausschließlich die Parallelantworten.
Beide Gewebe hatten **205.676 Zellen, 631.204 Kontakte und 40 Felder**.
Mit eingefrorenen Gewichten, getrennter sensorischer Bestätigung oder
geschnittenem Vorgängerpfad fehlte die blinde Tiefenvorhersage. Die
Wartefenster blieben stumm. Die Drehpaare mit identischer Eingabe
erzeugten identische Vorhersagen.
[Rust-Host, ältere Replay-Paare und Regressionsprüfungen](https://github.com/SirGator/NERVA_Modell/blob/4f6d9c00cfd48961946436bc5c3e302a85330c55/research/action_effect/active_blender/local_motion/parallax_forecast/DUAL_READOUT.md)

Damit sind die Informationen gleichzeitig in einem nativen Netz
verfügbar. Die Bewertungen der beiden Pfade blieben außerhalb des
Gewebes. Die Sichtweisen wurden während der Datenerfassung durch ein
vorgegebenes Programm erzeugt. Eine nachgelagerte Auswahlhandlung auf
Grundlage beider Pfade wurde in diesem Replay nicht geprüft.

## Laufzeit und Speicher

Je zwei lokale Prozesse erhielten dieselben 96 Erwerbsepisoden und 18
blinden Formproben. Der einzelne Betragsweg benötigte **36,3 bis 37,6 s**
reale Laufzeit und maximal **663 MiB** Speicher. Das gemeinsame Gewebe
benötigte **36,1 bis 37,0 s** und maximal **772 MiB**. Die gleich große
Scheinkontrolle lag bei **33,6 bis 36,1 s** und maximal **768 MiB**.
Der Vergleich misst den Host-Prozess einschließlich Graphinitialisierung,
Prüfkopien und Ergebnisausgabe. Pro Konfiguration stimmte die native
Ausgabe in beiden Läufen bytegenau überein. Die Zeiten stammen aus
zwei Messungen auf demselben lokalen Rechner.
[Rohmessungen und Ausgabeprüfsummen](results/dual-bench.json)

## Wiederholung

Die SHA-256 des verwendeten Binaries ist
`5c66ce2179874a23b9e89267448903fb469dd8e850a6112275219874d48e0062`.
Die folgenden Programme laufen ab `NERVA_Modell/research`.

```bash
lab=action_effect/active_blender/debian_viewport/parallax
for mode in dual dual_sham; do
  python3 -B -m action_effect.active_blender.debian_viewport.parallax.shape_transfer.native \
    --source "$lab/step_transfer/results/observations.json.gz" \
    --capture "$lab/shape_transfer/results/observations.json.gz" \
    --binary "$host" --magnitude-relay "$mode" \
    --dual-binary-sha256 5c66ce2179874a23b9e89267448903fb469dd8e850a6112275219874d48e0062 \
    --reference-sham "$lab/shape_transfer/results/native-sham.json.gz" \
    --reference-carry "$lab/shape_transfer/results/native-carry.json.gz" \
    --output "/pfad/zur/neuen/native-$mode.json.gz" \
    --verify-against "$lab/shape_transfer/results/native-$mode.json.gz"
done
```
