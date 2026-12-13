# Ein Wort sehen und den Auftrag abwarten

Ein fortlaufender Bildstrom zeigt einzelne Buchstaben und
danach einen leeren Bildschirm. Erst anschließend erfährt der
Leser, was er mit dem Gesehenen tun soll. Die Ausgabe kommt aus
26 zusätzlichen Motorzellen. Sie bleibt im Laborprozess.
Es werden keine Tasten an einen Gast oder den Arbeitsplatz gesendet.

Die [Ergebnisse](RESULTS.md) umfassen kurze Wörter am Ring mit
100 Millionen Zellen und eine eigene Untersuchung zum aktiven
Sehen an deutlich kleineren Ringen. Der große Lauf verwendet
den ersten Leser und eine Kamera. Der zweite Blick ist ein
separater Versuch.

## Lokale Demo

Wenn die Messordner des gemeinsamen Arbeitsplatzes vorhanden
sind, lässt sich vom Verzeichnis `Project NERVA` aus starten.

```bash
./Messungen/Lernspeicher/arbeitsgedaechtnis.sh --wort NERVA
./Messungen/Lernspeicher/arbeitsgedaechtnis.sh --wort ECHO --schrift sans --zweiter-blick
./Messungen/Lernspeicher/arbeitsgedaechtnis.sh --wort WELLE --auftrag rueckwaerts --json
```

Der erste Aufruf lieferte mit dem voreingestellten Startwert
folgende Motorantworten.

```text
vorwaerts NERVA
rueckwaerts AVREN
still –
```

Es sind ein bis acht Zeichen A bis Z möglich. Die Option
`--auftrag` akzeptiert auch `vorwaerts`, `still` und `alle`.
`--warten` wählt 8 bis 16 leere Fenster, `--start` den
Zufallsstart. Die Demo nutzt normalerweise einen Ring mit
100 000 Zellen und den weitergelernten gemeinsamen Leser.
Mit `--zweiter-blick` sind es zwei Ringe mit je 100 000
Zellen und ein zusätzlicher Wähler. `--zellen 1000000`
vergrößert jeden verwendeten Ring. `--zellen 100000000` gilt
nur für den Einkamerabetrieb unter Linux mit einer begrenzten
systemd-Gruppe. Dieser Lauf braucht deutlich mehr Zeit und
Arbeitsspeicher. Er verwendet in der Demo die weitergelernten
Gewichte. Für die ursprüngliche Großmessung siehe unten.

Die Option `--bilder` akzeptiert stattdessen eine geordnete
Liste von PPM-Dateien für einen durchgehenden Versuch. Jedes
Bild besteht aus dem Kopf `P6\n1280 800\n255\n` und genau
3 072 000 RGB-Bytes. Auch die Leerfenster und der spätere
Hinweis müssen dann im Bildstrom liegen. Die JSON-Ausgabe
zeigt pro 40-ms-Hauptfenster den Motorbuchstaben oder die
leere Zeichenkette und ob eine Zusatzaufnahme angefordert
wurde. Die Zuordnung der drei sichtbaren Zeichen ist im
Unterricht `%` für vorwärts, `=` für rückwärts und `+`
für Verwerfen. Der Leser hat keine Korrektur anhand
bekannter Wörter.

## Eigenständig bauen und lernen

Vom Verzeichnis `NERVA_Modell/research` aus ausführen. Die
Verzeichnisse `NERVA` und `NERVA_Modell` liegen nebeneinander.
Erforderlich sind die in [build.py](build.py) geprüften
H100-Quellen, die Cargo-Abhängigkeiten im lokalen Cache,
Rust mit Edition 2024, Linux, Python mit NumPy und Pillow
sowie die beiden in [stimuli.py](stimuli.py) angegebenen
DejaVu-Schriften. Der Messlauf verwendete die Revisionen
`73c3e57` und `2393a3b` der beiden Repositories mit dem
hier beschriebenen Zusatzverzeichnis.

```bash
./working_memory/run.sh lernen
```

Das Skript schreibt in ein neues privates Verzeichnis unter
`TMPDIR` oder `/tmp`. Es baut die Beispiele in einer Kopie,
erzeugt Unterricht und Lernzustände, prüft das Fortsetzen,
trainiert beide visuellen Wege und startet die Tests und
eine Demo. Messdaten und Gewichte gehören nicht ins Repository.
Für die eigene Demo nach dem Aufbau ist `R` das ausgegebene
Verzeichnis.

```bash
export RING_BINARY="$R/bin/recall_memory" RING_POLICY="$R/second/policy.json"
export FOCUS_BINARY="$R/bin/focus_memory" FOCUS_POLICY="$R/focus"
./working_memory/demo.sh --wort SCHIFF --zweiter-blick --json
```

`./working_memory/run.sh pruefen` baut neu und führt zusätzlich
alle kleinen und mittleren Messungen aus. Der Modus
`./working_memory/run.sh gross` schließt die erste Großmessung
mit den ursprünglichen Gewichten ein. Dafür sind eine
systemd-Benutzersitzung, die Speichersteuerung über cgroup v2
und beim Start mindestens 10 GiB verfügbarer Arbeitsspeicher
erforderlich. Die Begrenzung auf 8 GiB ohne Swap ist eine
Vorsichtsmaßnahme dieses Versuchs.

## Aufbau und Prüfbarkeit

1. [Messstelle](build.py) und [Verbindung](connect.py) erzeugen
   in der Baukopie neue Beispiele aus dem unveränderten
   `hundred.rs`. Der Leser empfängt 256 Summen der Kernimpulse
   je Bild, nach primärem Sensoranschluss gruppiert. Die vier
   Einzelmessungen und die Rezeptorimpulse werden für die
   unabhängige Kontrolle aufgezeichnet.
2. [Unterricht](model.py) lernt 30 visuelle Klassen, darunter
   das leere Bild, sowie die Verbindungen von erkannten
   Hinweiszeichen zu drei konkurrierenden Freigabezellen.
   [Weiterlernen](adapt.py) speichert die ungerundeten Gewichte
   und die inverse regularisierte Korrelationsmatrix. Die
   Lehrsignale sind vorgegeben. Ein globaler Handlungsreward
   wird nicht verwendet.
3. [Rust-Schaltung](recall.rs) integriert die Beiträge in
   NERVA-Zellen, speichert je Platz 26 abklingende Potenziale
   und entnimmt bei der Wiedergabe pro Fenster einen Platz.
   Die stärkste Konkurrenz wird rechnerisch abgezogen.
   Kapazität, Zugriff von beiden Enden, Zeittakt und Sperrung
   während der Ausgabe sind konstruiert. Die ursprünglichen
   zwei H100-Motoren werden weiter beobachtet.
4. [Zweite Kamera](focus.rs) fordert ein neu zentriertes Bild
   nur bei widersprüchlichen Klassenvorhersagen an. Die
   [Kamera](focus.py) verwendet dafür die Begrenzung des
   hellen Bildbereichs. Der Wähler sieht keine Schriftkennung,
   die Kamera keine Zielbuchstaben. Der Versuch hat je Bild
   ein isoliertes Zeichen auf Schwarz. Diese Zentrierung ist
   keine allgemeine Objekterkennung.
5. [Wertung](score.py), [Spurenprüfung](audit.py),
   [Kamerakontrolle](score_focus.py) und
   [Wiederholungen](replication.py) prüfen Signale und
   Entscheidungen getrennt. Die Steuerung der Kontrollarme
   ist in Python nachgerechnet. Der Hauptarm jeder Messung
   erzeugt seine Ausgaben direkt in Rust.

Die Festlegungen stehen in [Plan](PLAN.md),
[Leserauswahl](READOUT.md), [Schriftwechsel](ADAPT.md),
[zweitem Blick](FOCUS.md) und [Wiederholung](REPLICATION.md).
Die formale Untersuchung ist im Nachbarprojekt unter
`NERVA_Math/research/investigations/WorkingMemory.md` zu finden.
