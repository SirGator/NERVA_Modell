# NDM-2 · Messdaten und Wiederholung

[Ergebnisse und Grenzen](../NDM-2.md) · [Vorabplan](PLAN.md) ·
[Zusatzversuch](OFFSET.md) · [Referenzarchiv](../baby_reference/README.md) ·
[Getrennte Verdrahtungsstudie](../sensor_transfer/README.md)

## Prüfungen ohne Gast

Aus `NERVA_Modell/research` bei benachbartem `NERVA` ausführen.
Die gespeicherten Werte sind an die gemessenen Quellstände gebunden.
Die Zusatzprüfung der natürlichen Zählungen setzt das benachbarte
`NERVA_Math` mit vorbereitetem Lake-Projekt voraus. Erforderlich sind
die vorhandenen Cargo-Abhängigkeiten sowie Python mit NumPy und Pillow.

```bash
bash ndm_context/verify.sh
bash ndm_choice/verify.sh
bash sensor_transfer/verify.sh
(cd ../../NERVA_Math && bash check.sh)
```

Der erste Befehl erzeugt das Release-Beispiel, prüft Protokoll,
Spurgleichungen, Detach, Wiederaufnahme und Archivgrenzen und leitet
die Tabellen erneut aus den Rohdaten ab. Er greift weder auf einen
aktiven Gast noch auf einen lokalen Benutzerbildschirm zu. Für eine
vollständige native Wiederholung der synthetischen Versuche zusätzlich

```bash
FULL=1 WORKERS=6 bash ndm_context/verify.sh
```

Der bisherige Durchlauf enthält 168 Hauptsitzungen und 72
Helligkeitssitzungen. Je 720 Schritte, 100 ms simulierte Zeit pro
Schritt. Beide Versuche wurden frisch wiederholt. Verglichen wurden
sämtliche Hauptausgaben einschließlich Zustands- und Spikeprüfsummen
sowie die 72 Folgen der Zusatzmessung. Laufzeiten bleiben außen vor.
Für die Hauptsitzungen lag der Median der gemessenen Wanduhrzeit bei
3,741 s, das höchste gemessene Prozessmaximum bei 29.480 KiB.
Prozessgrenzen 240 s und 2.048 MiB virtueller Adressraum im Hauptlauf.
Der Zusatzversuch verwendet das lokale Streamprotokoll mit 60 s
Antwortfrist pro Bild. Ein Wechsel der Toolchain oder ein anderer
Buildpfad kann die Identitätsprüfung der Binärdatei verletzen.

## Datenformate

* [Manifest](results/manifest.json.gz) enthält Basiscommits der drei
  Repositories, Quelldateihashes einschließlich des neuen Einstiegs,
  Binärhash, CPU-Backend, Compiler, Seeds und Versuchsplan. Neue Dateien
  sind über die Hashes festgehalten. Der Basiscommit allein enthält sie
  noch nicht. Gemessen wurde mit rustc 1.100.1.
* [Hauptläufe](results/trials.json.gz) enthalten je Auftrag Kosten,
  Ausgabe und SHA-256 der kanonischen JSON-Ausgabe. Jede Zeile in
  `result.steps` speichert in Reihenfolge Bildgruppe, Motorindex
  (−1 bei Warten), Markierungsbits nach der Handlung, geänderte
  Eingangspixel seit der vorigen Aufnahme, aktive Zellen, Spikes,
  Gewichtsereignisse, Wachstum, Spikeprüfsumme, fehlende und zusätzliche
  Anregung sowie Strom des kopierten Pols. Auftrag und Layout genügen,
  um die Folge der Reize zu rekonstruieren. Die Rohspikes bleiben im
  Modell. Die schnellen 64-Bit-Prüfsummen dienen dem Vergleich
  deterministischer Läufe, nicht der Authentifizierung.
* [Sitzungen](results/sessions.csv), [Summen](results/summary.csv),
  [Effekte](results/effects.csv), [Interventionen](results/interventions.csv)
  und [Kriterien](results/gates.csv) stammen aus `analysis.py`.
  `hits`, `issued`, `pairs` und `states` beziehen sich auf die letzten
  240 Takte. `early` und `middle` zählen Wirkungen in den ersten bzw.
  mittleren 240 Takten. Stille (0 aktive Zellen), Sättigung (mindestens
  90 %), Gewichtsanpassung und Wachstum beziehen sich auf alle 720 Takte.
  `hits_a` und `hits_b` in den Effekten sind auf 120 Takte, `return4`
  auf vier normiert. Gezählt werden im Labor umgeschaltete Lichtpunkte,
  in Debian tatsächlich ausgelöste Funktionen. Das sind getrennte Ziele.
* Die Intervalle verwenden je Serie 10.000 gepaarte Ziehungen mit
  Zurücklegen auf beiden gekreuzten Achsen. Netz und Belegung bilden
  die Stichprobeneinheiten. `effects.csv` enthält Differenzen
  gemeinsames Modell minus Kontrolle. Die Kontrollarme mit
  eingefrorenem Körper und die beiden Zeitvarianten erlauben eine
  Trennung der lokalen von der graphweiten Plastizität und des
  passiven Vergessens. Der gemeinsame Zweig ist die kontextlose Kontrolle.
* [Helligkeitsfolgen](results/offset.json.gz) enthalten je Takt
  Motorindex (7 bei Warten), Spikeprüfsumme, geänderte Pixelzahl und
  Zweigzahlen. [Einzelmessungen](results/offset.csv) zählen Abweichungen
  des Paars aus Aktion und Spikeprüfsumme über alle 720 Takte.
  [Kontraste](results/offset_effects.csv) bewerten das letzte Drittel.
* [Debian-Journale](results/desktop.json.gz) enthalten nur die
  Protokolldaten der isolierten Testgäste. Die [Gasttabelle](results/desktop.csv),
  [Paarvergleiche](results/desktop_pairs.csv) und [Kriterien](results/desktop_gates.csv)
  sind daraus unabhängig berechenbar. Für die spätere
  [Ähnlichkeitsmessung](results/geometry.csv) sind die [Skalarprodukte](results/geometry.json.gz)
  der Schlussbilder mit den Journal-Prüfsummen verbunden. Die reguläre
  Prüfung vergleicht Zähler und Zuordnung. Nur mit dem lokalen Archiv
  kann sie die Bildwerte neu ermitteln.

## Zusätzliche Gastprüfungen im privaten Debian-Labor

Das lokale [Baby-0-Labor](../baby0/README.md) muss einsatzbereit sein.
Die ursprünglichen zwölf Zustände benötigen zusammen etwa 19 GiB.
Alle Wiederholungen verwenden neue Ordner, je drei Gäste laufen
gleichzeitig. Die laufende Referenz und ihr Checkpoint bleiben separat.
Die Gäste laufen im Batchbetrieb ohne Netz und ohne manuelle Eingaben.
Frische Aufnahmen sind neue Messungen. Insbesondere der Zeitpunkt
eines Bildwechsels und das Verhalten des Desktops können abweichen.

```bash
set -eu
umask 077
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
cargo build --offline --locked --release --example ndm2 -j 3
run=$(mktemp -d ../../Messungen/ndm2-XXXXXXXX)
install -m 700 target/release/examples/ndm2 "$run/ndm2"
bash ndm_context/guests.sh "$run"
python3 -m ndm_context.desktop --capture "$run" --output "$run-audit"
python3 -m ndm_context.desktop --output "$run-audit"
```

Für die lokale Rekonstruktion aus genau den zwölf Originalzuständen

```bash
python3 -m ndm_context.geometry --private ../../Messungen/NDM-2
python3 -m ndm_context.replay --private ../../Messungen/NDM-2
```

Beim [explorativen Wiedergabetest](results/replay.json.gz) erhalten
zwei neue Modellinstanzen die zwölf Schlussbilder in lexikographischer
Reihenfolge der Sitzungsnamen, sechsmal hintereinander. Netz 87601
und Sensor 8761 sind in beiden Instanzen gleich. Die Motorimpulse
werden im Gewebe kopiert. Sie verändern kein einziges Folgebild.
Die Messung prüft die Gleichheit der nach außen gemeldeten Antworten
für eine feste Bildfolge. Sie ist kein weiterer geschlossener Gastlauf.

Das Streamformat `NDM2` Version 1 umfasst das validierte NDM-0-Format,
Felder, Spuren, Ermüdung und beide Zufallszustände. Die letzte vollständige
Aufnahme im inneren Zustand liefert den Kontext einer noch offenen
Kopie. Das Abtrennen einer eigenen Ausgabe vor manueller Übernahme
verhindert die Zuordnung der folgenden fremden Handlung. Kein Format
wird in ein anderes umbenannt oder stillschweigend migriert.
