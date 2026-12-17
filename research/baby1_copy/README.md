# Baby-1 · Quittierte Aktionskopien im nativen Gewebe

Der optionale [Rust-Host](../examples/baby1_copy.rs)
verwendet denselben graphischen Eingang und dieselbe
Motorwahl wie Baby-1. Der alte Einstieg `baby1_native`
bleibt auf seinem bisherigen Gewebe und Protokoll.
Die nachfolgende Quittung bedeutet, dass der Treiber
das ausgegebene Aktuatorkommando gesendet hat. Eine
spätere RGB-Änderung ist für diese Quittung irrelevant.
Auch ein am Rand wirkungsloser gesendeter Befehl zählt.

## Protokoll

```bash
target/release/examples/baby1_copy --stream 90601 color joint --action-copy immediate
```

Der Frame-Aufruf entspricht dem alten Host.
`{"width":1280,"height":800,"path":"screen.rgb"}`
liefert unter anderem `step`, `action` und `native`.
Nach dem physischen Senden eines ausgegebenen Kommandos
bestätigt der Treiber zum Beispiel
`{"ack":{"step":1,"action":"left"}}`. Der erste
passende Empfang liefert `{"acknowledged":true}`.
Ein anderer Schritt, ein anderes Kommando und ein
doppelter Empfang werden abgelehnt. Nach `wait` ist
keine Quittung fällig. Die Zuordnung benutzt die
physisch ausgegebene `action` aller Arme, einschließlich
der Zufallssteuerung. Die `native`-Motorwahl bleibt
separat beobachtbar.

Eine Quittung ändert zunächst den ausstehenden
Treiberzustand. Beim nächsten gültigen RGB-Frame
verbraucht der Host sie genau einmal. Im Modus
`immediate` aktiviert sie nach 250 µs vier
Efference-Zellen des physischen Ausgangs. Im
Modus `delayed` liegt der gleiche Pulszug
bei 10.250 µs. Im Modus `off` wird die Quittung
protokolliert und erzeugt keine neuronale Kopie.
Alle drei Modi des neuen Hosts beginnen mit
**1.951 Zellen und 38.372 aktiven Kontakten**.
Der Treiber leitet keine Bewertung oder visuell
ermittelte Handlungsbedeutung an das Modell weiter.

`copy` dokumentiert je Frame die vorherige
Quittungsstufe und ihre Aktion, den relativen
Auslösezeitpunkt, tatsächliche Kopiespikes
`[Zeit_us, Zell-ID]`, Effektspikezahl,
Effekthash und Eingänge der Effektprojektion in
das Assoziationsgewebe. Synaptische Änderungen des
Kopiewegs werden getrennt gezählt. Ohne neue
Effektspikes bleibt dieser Pfad abgesehen von
bereits unterwegs befindlichen Pulsen inaktiv.

## Native Pfade

Der reguläre physische RGB-Eingang bleibt erhalten.
Vom nativen Empfänger O führt pro Adresse ein
fester Kontakt zur zugeordneten Effektzelle
(Gewicht 1,25, Verzögerung 550 µs). Jede der
28 Efference-Zellen erreicht die Effektzellen
über native Pair-STDP-Kontakte (Anfangsgewicht
0,06, 600 µs). Aus jedem Effektort führt eine
schwache feste Kante (0,04, 950 µs) zur räumlich
nächstgelegenen Assoziationszelle. Die Kopie
erhält keine direkte Verbindung zur Motorwahl.

Die archivierte [Debian-Kampagne](../baby1_action_copy/PLAN.md)
prüft diese Aufnahme bei tatsächlich gesendeten
Aktionen. Im technischen RGB-Test erzeugte ein
farbiges 18×12-Raster vor der ersten Quittung
76 Effektspikes und ebenso viele native Ankünfte
im Assoziationsgewebe. Für das getrennte Folgebild
waren es im eingefrorenen Zufallsarm je 72.
Das Modell erzeugte nach bestätigter Aktion
vier Kopiespikes zur jeweils vorhergesagten
Zeit oder null in `off`. Mit identisch ausgelöster
Aktion im lernenden Test wurden in der frühen
Variante 220 Kopiekontakte verändert, in der
späten Variante null. Diese technische Prüfung
misst zeitlich mögliches Lernen am RGB-Pfad.
Eine selektive Wirkungserwartung wird separat
über [verworfene Probe-Forks](TRANSFER.md) untersucht.

## Checkpoints und Tests

`{"save":"model.ndm"}` sichert Graphzustand,
Zufallszustand, Modus und offenen oder bestätigten
Auftrag. `--resume model.ndm` setzt den neuen
Host fort. Sein Checkpoint hat ein eigenes
Versionskennzeichen. Die ursprüngliche Legacy-
Datei bleibt ein eigenes Format.

```bash
cargo build --offline --locked --release --example baby1_native --example baby1_copy -j 3
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest baby1_copy.test_stream -v
```

Geprüft sind identische Startbudgets aller Copy-Arme,
exakte RGB- und Kopiespikes, Ablehnung unpassender
und doppelter Quittungen sowie exakte Fortsetzung
vor und nach Quittung einschließlich des
Zufallszustands. Aus einem frischen, gleichmäßig
gefärbten Bildschirm entstanden weder Effektspikes
noch Eingänge an der neuen Projektion. In diesem
Fall lieferte der erweiterte Host bis auf die
Graphinventur dieselben Baseline-Messwerte.
