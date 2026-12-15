# NDM-0 · Ein Gewebe für Sehen, Handeln und Weiterlernen

**LR-0085, 15. Dezember 2026.** NDM-0 läuft mit einem fortgesetzten
neuronalen Zustand im Rasterlabor und am isolierten Debian-Desktop.
In der kleinen Laborwelt kann es neue Wirkungen erwerben, während
alte abrufbar bleiben. **Den gemeinsamen Starttest für die
Baby-Simulation bestand keine der 24 Sitzungen.** Der deutlichste
Engpass war die Erkundung. Die lernenden Netze erreichten dieselben
sieben Möglichkeiten wie die eingefrorenen, im Mittel etwas später.

[Hauptversuch](ndm0/README.md) · [Späte Wirkungen](ndm_late/README.md) ·
[Debian](ndm_desktop/REPORT.md) · [Beobachtung und Übernahme](ndm_desktop/README.md) ·
[Mathematisches Modell](https://github.com/SirGator/NERVA_Math/blob/main/research/investigations/LR-0085.md)

![Lesende Forschungsansicht aus der Offline-Sitzung, Schritt 100](ndm-preview.png)

## Was die Startprüfung ergeben hat

Die beiden Serien umfassen jeweils vier Graphen mal drei Belegungen.
Für jede Messung müssen dieselben Sitzungen und dieselben frühen
Zuordnungen über die Zeit verfolgt werden. Der [Vorabplan](ndm0/PLAN.md)
legt die Grenzwerte für dieses Experiment fest.

| Kriterium in derselben 60-s-Sitzung | Serie I | Serie II |
|---|---:|---:|
| Aktivität in allen Zeitabschnitten innerhalb der Grenzen | 12/12 | 12/12 |
| Zusätzlich verdeckte visuelle Änderungen wiedererkannt | 10/12 | 10/12 |
| Zusätzlich mindestens zwei frühe Handlungswirkungen erworben und erhalten | 10/12 | 10/12 |
| Zusätzlich eine weitere Wirkung in der zweiten Hälfte neu erworben | 3/12 | 2/12 |
| Zusätzlich mehr Vielfalt als beide Referenzen | **0/12** | **0/12** |

[Gemeinsame Schnittmengen](ndm0/results/cumulative.csv) ·
[Einzelergebnisse und Kontrollen](ndm0/results/summary.csv)

### Zusammen lernen

In Serie I waren zur Halbzeit 72 von 84 Handlungswirkungen abrufbar,
in Serie II 81 von 84. Alle 153 blieben bei 45 und 60 s abrufbar.
Bei eingefrorenen Gewichten gelang am Ende keine der Zuordnungen,
bei zufälliger Wirkung 2 und 3 von 84. Eine motorische Probe misst,
ob die neuronale Aktionskopie die passende visuelle Zielgruppe vor
dem sensorischen Rücklauf aktiviert. Eine zielgerichtete Auswahl
der Handlung bleibt offen.

Die visuelle Erkennung verdeckter Änderungen stieg von 22 auf 57
und von 26 auf 68 unter je 84 Proben. Bei festen Gewichten endeten
beide Serien bei 20. Der Beobachter wertet Antwortmengen per
Jaccard-Ähnlichkeit aus. Die Zellen erhalten keine Trefferinformation.
Die Flächen bleiben ortsfest. Verschiebungsinvarianz, Buchstaben
und semantisches Verstehen wurden damit nicht geprüft.

### Was passiert, wenn eine neue Wirkung wirklich erst später möglich wird?

Bei allen 24 Hauptläufen waren alle sieben Möglichkeiten schon in
der ersten Hälfte ausprobiert worden. Im [Zusatzversuch](ndm_late/README.md)
sperrte die Umwelt zunächst zwei der sieben Wirkungen. Nach 30 s
wurde derselbe gespeicherte Zustand mit geänderter Umgebung fortgesetzt.
Bei Öffnung aller Funktionen behielten die Netze **100 von 101**
erworbenen Zuordnungen und lernten **42 der 48** möglichen späten
Wirkungen. Vier davon wurden nie ausgelöst, zwei trotz Auslösung
nicht erworben. Alle 24 Sitzungen erreichten mindestens zwei alte und
eine neue Zuordnung. Bei fortgesetzter Sperre blieben alle 24 ohne
gemeinsamen Erfolg, ebenso bei von Beginn an festen Gewichten.

Dies ist eine getrennte, nach der ersten Diagnose geplante Prüfung.
Sie entkräftet den negativen Explorationstest nicht. Auch das Öffnen
neuer Möglichkeiten war ein Eingriff der Umwelt.

### Was verhindert dauerhafte Erkundung?

Im Mittel brauchten die lernenden Netze 20,75 und 21,58 Aktionen
bis zur ersten vollständigen Abdeckung. Bei festen Gewichten
genügten 17,33 und 17,92. Die Verteilung benachbarter Aktionspaare
war in keiner Sitzung vielfältiger als beide Referenzen. Der zweite
Vergleich verwendet den analytischen Erwartungswert unabhängiger,
gleichverteilter Aktionen gleicher Anzahl. Die Umgebungen enthalten
nur sieben direkt erreichbare Funktionen. Die Messung kann einen
Vorteil durch zielgerichtetes Ausprobieren komplexer Kombinationen
nicht nachweisen.

## Wie die Integration funktioniert

Der experimentelle [Rust-Host](examples/ndm0.rs) verwendet einen
`Simulation<PairStdp>`-Zustand des bestehenden NERVA-Kerns. Dieser
Versuch erfordert keine Änderung an den allgemeinen Kernregeln.
Die Mechanismen aus [LR-0084](LR-0084.md) laufen im selben Graphen.

* 242 Gewebezellen, sieben motorische Antriebszellen und sieben Zellen
  für die Aktionskopien. Insgesamt 256 stationäre Zellen mit 16 048
  Ausgangskontakten zu Beginn. Räumliche Gradienten variieren Membranzeit,
  Schwellenanpassung und lokale Budgets. Nähe beeinflusst die anfänglichen
  Stärken. Unter den zufälligen Kontakten sind auch Fernkontakte möglich.
  Die Kopiezellen haben je 16 feste, zufällig gewählte Zielzellen.
  Diese Nervenanbindung ist vorgegeben. Die Wirkung einer Aktion auf
  das Bild ist dem Graphen unbekannt.
* [Sensorik](examples/ndm0/senses.rs) nimmt vollständige RGB8-Bilder
  entgegen. Pro Pixel werden die drei Differenzen zum letzten Bild
  gebildet. Vorzeichen und Kanal beeinflussen feste lokale
  Empfindlichkeiten. Anschließend erfolgt eine starke Verdichtung auf
  ein 16 × 16-Raster mit schwach überlappenden Feldern. Die letzten
  14 Positionen teilen ihre Ziele mit der vorherigen Zeile. Die
  lokale Anregung sättigt. Das erste Bild wird gegen Schwarz verglichen,
  unveränderte Folgeframes ergeben keine neue sensorische Anregung.
  Die verlustfreie Archivierung der Bilder impliziert keine verlustfreie
  neuronale Projektion. Der Umgebungsseed variiert im Rastertest auch
  die Empfindlichkeiten.
* In jedem 100-ms-Takt bestimmt die letzte motorische Entladung den
  Ausgabekanal. Gleichzeitige Konkurrenten heben sich auf. Ohne
  Entladung ruht der Antrieb. Der nächste Takt enthält die Kopie des
  beabsichtigten Impulses bei 1 µs und die neue Bildanregung bei
  2001 µs. Die Kopie erreicht ihre Ziele nach 500 µs. Über eine weitere
  Synapse kann sie 500 µs vor dem Reiz eine Antwort hervorrufen.
  Diese Latenzen sind Modellparameter. Die tatsächlich verstrichene
  Zeit im Desktop wird getrennt protokolliert.
* [Entwicklung](examples/ndm0/development.rs) begrenzt alle 200 ms
  zuerst die ausgehenden, dann die eingehenden Kontaktbeträge je
  Zelle. Feste Kontakte bleiben geschützt. Die relativen Faktoren
  über die Höhe des Gewebes sind 1,5 bis 1,8 am Ausgang und 1,1 bis
  1,4 am Eingang. Zwischen den Grenzen bleibt die Paar-STDP aktiv.
  Eine langsame Synapsenspur folgt dem momentanen Gewicht jede
  Sekunde zu einem Achtel. Ab 0,30 kann sie ein abgesunkenes Gewicht
  teilweise wiederherstellen. Auch anfänglich starke Kontakte können
  diese Grenze erreichen. Ohne Wachstum und Stabilisierung lagen die
  Enderfolge nahe am gemeinsamen Modell. Der eigenständige Nutzen
  dieser Regel ist noch ungesichert.
* Nach vier lokalen zeitlichen Bestätigungen in verschiedenen Takten
  kann eine zusätzliche erregende Verbindung entstehen. Die hier
  untersuchte Familie erlaubt höchstens zwei neue Kontakte pro
  Empfänger und einen pro Sekunde. Unter gleichzeitig geeigneten
  Quellen gewinnt die kleinste ID. Das kann die Ortsverteilung
  verzerren. Es gibt hier weder Zellbewegung noch erneuten Abbau.
* [Prüfforks](examples/ndm0/lab.rs) bleiben vom Lernverlauf getrennt.
  [Checkpoints](examples/ndm0/stream.rs) enthalten den Graphen,
  die Ereignisschlange, die lokalen Spuren, Kontaktmöglichkeiten,
  Reizempfindlichkeiten, das letzte Bild, die Uhr und die ausstehende
  Aktion. Nur vertrauenswürdige lokale Dateien verwenden. Der
  Integritätswert erkennt beschädigte Daten und leistet keine
  Authentifizierung. Der Gastzustand gehört nicht zum Modellcheckpoint.

Das ist eine vorstrukturierte Referenz mit durchgehendem Gewebe.
Spezialisierte Regionen, neuronale Filter und die Weitergabe an
einen funktionalen Thalamus müssen über gezielte Eingriffe noch
nachgewiesen werden. Die verwendeten Gradienten sind keine
biologischen Funktionszuweisungen.

## Vorversuche und Laufzeit

Bei der technischen Kalibrierung auf 85000 × 8500 erreichte Variante A
361 von 600 gesättigte Takte. Für B wurden die örtlichen Anfangsstärken
stärker gewichtet, die Schwellenanpassung erhöht, Potenzierung,
STDP-Fenster und Maximalgewicht verringert und beide Budgets enger
gewählt. B hatte im selben Start keine gesättigten Takte. Die Änderung
betrifft mehrere Faktoren. Keine einzelne Anpassung ist als Ursache
isoliert. Bei der anschließenden Wiederaufnahmeprüfung zeigte sich,
dass die Uhr am letzten Ereignis vor dem eigentlichen Fensterende
stehen bleiben konnte. Die endgültige Variante schließt auch einen
ereignislosen Rest des Taktes explizit ab. Erst dann begannen die
beiden Hauptserien. Die [Pilotdaten und Versionsunterschiede](ndm_late/pilot/)
bleiben separat.

| Dauer | Prüfstand |
|---|---|
| 60 s | 144 gepaarte Sitzungen, dazu ein technischer Start |
| 600 s | Separater Start, kein vollständiger Stillstand und keine Sättigung |
| 3600 s | Derselbe 600-s-Verlauf, insgesamt 36 000 Takte ohne Stillstand oder Sättigung |
| 86 400 s | Offen, rund 132 reale Minuten nach der ersten Stundenmessung |
| Dauerbetrieb | Offen |

Alle 147 Haupt- und Technikläufe wurden einschließlich ihrer
Zustandsprüfsummen reproduziert. Im Stundenlauf blieben an allen
vier Folgeprüfungen sechs von sieben Handlungswirkungen abrufbar.
Ein Kanal wurde nur in den ersten fünf Takten ausgegeben. Die letzten
neuen Kontakte entstanden nach 17 s, während die Gewichte weiter
wechselten. Aktivität umfasst auch intrinsisch aktive Motorzellen.
Das globale Aktivitätskriterium garantiert keine Versorgung aller
Teilpopulationen.

## Erste geschlossene Schleife in Debian

Der [separate Debian-Live-Gast](ndm_desktop/README.md) lief ohne
Netzwerk und ohne persönlichen Datenträger. Alle 200 passiven
Vergleichsbilder waren identisch. 148 von 200 neuronalen Ausgaben
veränderten das Folgebild. Die 52 übrigen lagen am Bewegungsrand.
Alle 200 Antworten sowie die Zustände bei Schritt 100 und 200
ließen sich mit den archivierten Bildern exakt reproduzieren.
Das ist ein Test der Kopplung und des Modellneustarts. Eine
Wiedererkennung unbekannter Desktopzustände und das Lernen ihrer
Ursachen sind offen.

Die Testumgebung enthält einen lokalen Textkanal, ein begrenztes
Aktionsangebot, Pause, manuelle Übernahme und eine lesende Ansicht.
Bei Übernahme kann der Bediener die Ausgabe eines bereits berechneten
Befehls abfangen. Der vorgeschlagene Impuls bleibt im Modell erhalten.
Der separate Übergabeversuch protokolliert diese Unterscheidung.
Freie Desktopsteuerung, ein dauerhaftes Gastabbild für diese Sitzung,
ein allgemeiner Messenger, Browser, Terminal und VS Code sind keine
Bestandteile dieses Tests. Es läuft keine autonome Baby-Simulation.

## Reproduktion und nächster Schritt

Im Ordner `NERVA_Modell/research` mit Rust, Python, NumPy, Pillow,
DejaVu Sans und lokal verfügbarem Cargo-Cache ausführen.
Die Skripte für den Desktop verwenden hier ausschließlich das Archiv.

```bash
python3 -m ndm0.audit
bash ndm0/verify.sh
bash ndm_late/verify.sh
bash ndm_desktop/verify.sh
python3 -m ndm_desktop.view ndm_desktop/results --step 100 --snapshot /tmp/ndm100.png
```

`LONG=1 bash ndm0/verify.sh` ergänzt die gemessenen langen Laufzeiten.
Ein separater Lauf der noch offenen Tagesstufe lässt sich mit
`python3 -m ndm0.study /tmp/ndm-day day --workers 1 --limit 14400`
ansetzen. Dafür ein neues Ziel wählen. Das Modell speichert die
Ergebnisse dieses Langversuchs erst nach erfolgreichem Abschluss.

**Vorgeschlagener Folgetest.** Dieselbe erreichbare Veränderung zuerst
frei ausführen, dann am verschobenen Bildschirmrand zeitweise verhindern
und schließlich an anderer Stelle wieder zulassen. Von gleichen
Checkpoints aus die Wahl der nächsten Bewegung bei wirksamer,
wirkungsloser und extern nachgespielter Rückmeldung vergleichen.
Primär Zeit bis zur ersten anderen wirksamen Bewegung, daneben Erhalt
der früheren Zuordnungen und Zahl neu erreichter Zustände. Die
Kontrollen mit festen Gewichten und ohne Kopie vor Öffnen der neuen
Sitzungen festlegen. Diese Prüfung trennt bloße Aktivität von einer
erfahrungsabhängigen Änderung der Auswahl.
