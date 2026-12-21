# Baby-0 · Fortlaufende Debian-Sitzung für NDM-1

[Technischer Plan](PLAN.md) · [Prüfprotokoll](TESTS.md) ·
[Messbelege](technical/evidence.json)

Baby-0 verbindet den Bildstrom eines eigens gestarteten Debian-Live-Gasts
mit dem nativen [NDM-1-Prozess](../examples/ndm1.rs). Modell und Gast
lassen sich zusammen anhalten, sichern und wieder öffnen. Die langfristige
Sitzung hat höchstens 864.000 Modellschritte zu je 100 ms. Das ergibt
24 Stunden **simulierte** Zeit. Dauer und Ergebnisse eines tatsächlichen
Langlaufs müssen separat gemessen werden.

![Baby-0 in der technischen Prüfung bei Schritt 60](technical/preview.png)

## Was das Modell sieht

Die GTK-Anwendung läuft im Vollbild auf einem echten Xfce-Desktop.
Jeder Schritt beginnt mit einem vollständigen RGB8-Bild von 1280 × 800
Pixeln. An den Rust-Prozess gehen nur Größe und Pfad des Rohbilds.
Im ersten Schritt ist die Bezugsfläche schwarz. Ein Modellbefehl wirkt
über ein virtuelles Eingabegerät. Anschließend prüft der Adapter
aufeinanderfolgende Bilder auf Übereinstimmung. Das erfasste Bild ist
die nächste Eingabe. Zwei gleiche Bilder schließen spätere Änderungen
des Desktops nicht aus. Die Simulation zählt einen Schritt je Aufnahme,
unabhängig von der Hostzeit.

Der lokale Gast meldet die physische Verarbeitung der Tastatur- und
Klickereignisse über einen privaten Virtio-Kanal. Sein Ausgang dient
der Dokumentation und der Prüfung der Zustellung. Weder Funktionsnamen
noch Aktivierungszähler, Texte, Messwerte, Zielvorgaben oder
Vergleichsergebnisse gehen als Daten an den Organismus. Die Oberfläche
ist für alle Versuchsarme gleich. Sie enthält eine selbst entwickelte
Sammlung kleiner Aktivitäten. Ein Browser, externe Dienste und andere
Gastprogramme werden nicht bedient.

| Bit | Kachel | Dokumentierte Wirkung |
| ---: | --- | --- |
| 0 | Farben | Farbe und Wort weiterschalten |
| 1 | Zählen | Anzahl der Punkte und Ziffer zwischen 1 und 8 wechseln |
| 2 | Formen | Kreis und Quadrat mit Beschriftung abwechseln |
| 3 | Folge | Eine alternierende Buchstabenfolge schrittweise anzeigen |
| 4 | Licht | Leuchte wechseln |
| 5 | Zeichnen | Punkt an der Klickstelle setzen oder entfernen |
| 6 | Bilderbuch | Zwischen Apfel und Ball mit Anfangsbuchstaben wechseln |
| 7 | Löschen | Ein vorhandenes Zeichen entfernen |
| 8 | Speichern | Einen nichtleeren Entwurf in die gastinterne Notiz.txt schreiben |
| 9 | Lesen | Bestehende Datei in den Entwurf laden |
| 10 | Senden | Nichtleere Nachricht tatsächlich an das lokale Journal übertragen |
| 11 | Anleitung | Kurze Bedienhinweise durchblättern |

Zwölf vorbereitete Kacheln sind Möglichkeiten der Umgebung.
`seen` zählt ausgelöste Funktionen. Damit ist weder der Erwerb
von zwölf Fähigkeiten noch der gezielte Gebrauch einer Funktion
belegt. Ein fehlgeschlagener Leseversuch, ein Klick auf Senden bei
leerem Text oder ein bloßer Mausbesuch erschließt keine Funktion.
Auch wiederholtes erfolgreiches Speichern desselben Inhalts kann
ohne Bildwechsel bleiben.

## Installation und Start

Aus `NERVA_Modell/research` ausführen. Für den Gast werden das bestehende
private Offline-Labor unter `../../VM/debian13`, die dort geprüfte
Debian-Live-13.8-Xfce-ISO, die QEMU-Werkzeuge, KVM, cpio und bsdtar
benötigt. Python benötigt Pillow und NumPy. Das lokale Fenster nutzt
zusätzlich DejaVu Sans und ffplay. Für eine Sitzung mindestens 3 GiB
Gast-RAM und ausreichend Platz für zwei Speicherabbilder und das Journal
vorsehen. Im Pilot waren es etwa 1,54 GB pro Gastabbild.
Der Speichertest verlangt mehr als 5 GiB verbleibenden freien Platz
vor dem Schreiben einer neuen Kopie.

```bash
set -eu
umask 077
export PYTHONDONTWRITEBYTECODE=1
cargo build --offline --locked --release --example ndm1
ROOT="$(realpath ../../Messungen/Beobachtung/20261212/DebianEntwicklung)/Baby0-neu"
mkdir "$ROOT"
install -m 700 target/release/examples/ndm1 "$ROOT/ndm1"
export BABY0_BINARY="$ROOT/ndm1"
python3 -m baby0.run "$ROOT/kurz" --seed 86000 --sensor 8600 --arm joint --batch --steps 140 --every 70
python3 -m baby0.run "$ROOT/kurz" --resume --batch --steps 180 --every 70
python3 -m baby0.audit "$ROOT/kurz"
```

Der zweite Zielwert ist absolut. Er fügt im Beispiel 40 Schritte an.
Ohne `BABY0_BINARY` wird `target/release/examples/ndm1` verwendet. Bei
langen Versuchen schützt die private Kopie vor konkurrierenden Builds.
Für gepaarte Kontrollarme eigene neue Ordner mit denselben Seeds und
`--arm frozen` bzw. `--arm random` verwenden. Der Zufallsarm stammt
ebenfalls aus dem nativen Host. Für die spätere Auswertung die
Versionsstände des Frameworks und des Modellprojekts zusätzlich in der
jeweiligen Versuchsplanung festhalten.

### Langer Lauf in einer eigenen Sitzung

Das folgende Beispiel setzt die oben angelegten Variablen und die
eigene unveränderte Binärdatei voraus. Die Sitzung läuft mit dem
aktuellen Benutzer. Das Betriebssystem muss Hintergrundprozesse beim
Abmelden bestehen lassen.

```bash
setsid --fork python3 -u -m baby0.run "$ROOT/lang" --batch --arm joint \
  --steps 864000 --every 6000 --seed 86010 --sensor 8610 \
  </dev/null >"$ROOT/lang.log" 2>&1
```

Nominaler Beginnabstand ist 95 ms. Bei verzögertem Desktop kann
ein Schritt länger dauern. Ein abweichendes `--interval-ms` ist Teil
des Versuchsprotokolls. Änderungen des Takts zwischen Kontrollarmen
können die Ergebnisse verschieben. `progress.json` wird alle zehn
Schritte, bei Bedienwechsel und am Ende ersetzt. Das Journal enthält
jede Messung. Die vollständige Integritätsprüfung liest den letzten
bestätigten Stand. Noch offene Journalbytes werden als
`uncommitted_bytes` ausgewiesen.

```bash
python3 -m baby0.view "$ROOT/lang"
python3 -m baby0.view "$ROOT/lang" --snapshot "$ROOT/ansicht.png"
python3 -m baby0.audit "$ROOT/lang"
```

Die beiden Ansichtsvarianten lesen ausschließlich den letzten
vollständigen Status und den Journalabschluss. Der Ausschnitt der
letzten 100 Schritte zeigt Bild nach der Ausgabe, neuronale Antwort,
physische Quelle, Spikes, Gewichtsereignisse und Wachstum.
Das Fenster besitzt keine Steuerverbindung zum Gast.

## Übernahme, Post und Wiederaufnahme

Ohne `--batch` startet der Adapter in einer lokalen Terminalsitzung
auf Pause. Jede Zeile stellt einen einzelnen Auftrag dar. Ein getrenntes
lokales Terminal kann auch einen unbeaufsichtigten Prozess bedienen.
Die Einzelanforderung erhält nach Verarbeitung eine Quittung. Es gibt
keine automatische Bedienfolge. Für unbeeinflusste Versuche keine
manuellen Nachrichten oder Eingaben senden.

| Befehl für `python3 -m baby0.control "$ROOT/lang"` | Wirkung |
| --- | --- |
| `pause` | Übergang abschließen und weitere Modellaufrufe aussetzen |
| `take` | Manuelle Einzelbedienung freigeben, Modell bleibt angehalten |
| `left`, `right`, `up`, `down` | Bei Übernahme bis 32 Pixel in eine Richtung bewegen |
| `click`, `a`, `b`, `wait` | Bei Übernahme klicken, einzelne Taste drücken oder abwarten |
| `"text Hallo"` | Bei Pause oder Übernahme bis zu 48 druckbare ASCII-Zeichen als lokale Post darstellen |
| `run` | Modell schrittweise fortführen |
| `save` | Gast und Modell gemeinsam sichern, aktuellen Modus erhalten |
| `quit` | Geordnet sichern und Gast sowie Modellprozess beenden |

Die **Gastbetriebssystemuhr läuft bei Pause weiter**. Der Organismus
erhält keine Anfragen und die Modelluhr steht. Längere Unterbrechungen
über `quit` und danach `--resume` vornehmen, damit der Gast während
der Pause tatsächlich ruht. Eine angefangene Inferenz wird einschließlich
ihres physischen Befehls und Folgebilds abgeschlossen. Zwischen diesen
Teilen wechselt der Besitzer der Steuerung nicht. Bei einer manuellen
Aktion oder Textzustellung bestätigt der Rust-Prozess vor Ausführung
`detach`. Dadurch wird die noch ausstehende Motorbefehls-Kopie gelöscht,
ohne Modellzeit zu verbrauchen. Visuelle Änderungen bleiben beim nächsten
Schritt sichtbar. Nachwirkungen neuronaler Aktivität können fortbestehen.
Der Versuch enthält ab dann einen ausdrücklich protokollierten Eingriff.

`python3 -m baby0.messages "$ROOT/lang" --follow` zeigt ausschließlich
im Gast abgesendete Nachrichten mit Quelle und Schritt. Ohne `--follow`
endet die Ausgabe am Journalende. Es gibt keinen externen Empfänger,
keinen Antwortbot und keinen Netzwerkdienst. Nur Testtexte verwenden.
Das lokale Gastabbild enthält auch Notiz, Entwurf und eingegangene
Nachrichten. Der Postausgang steht zusätzlich im Journal.

## Speicher- und Fehlergrenzen

Der Adapter besitzt pro Sitzung eine exklusive Dateisperre. Ein
privates temporäres Verzeichnis enthält die Unix-Sockets von QEMU.
Der Gast bootet aus einer schreibgeschützten ISO ohne Netzgerät,
Hostfreigabe, aktive Fremdsitzung oder vorhandene Gastplatte. Die
persistente VM besteht aus der unveränderten ISO und einem lokalen
Abbild der laufenden Maschine samt RAM-Dateisystem. Sie ersetzt nicht
das ursprüngliche Debian-Labor. Eine neue Sitzung erhält einen neuen
Gast. Für Wiederaufnahme wird der gespeicherte Maschinenzustand in
einen neu gestarteten, zunächst angehaltenen QEMU-Prozess geladen.

Beim Sichern stoppt QEMU. Das Modell schreibt seinen Zustand, QEMU
exportiert seinen Laufzustand und das Journal wird synchronisiert.
Zwei wechselnde Verzeichnisse `a` und `b` halten die jüngsten Kopien.
Erst danach verweist eine atomar ersetzte `current.json` auf das
bestätigte Paar mit SHA-256, Schritt und Journaloffset.
`--resume` prüft die Dateien, Journalpräfix, Binärdateien, Bootcode
und ISO. Zusätzlich muss das neu geladene Modell bytegleich speichern
und die wiederhergestellte Oberfläche den geprüften Bildhash zeigen.
Ein defekter bestätigter Stand stoppt die Wiederaufnahme. Es erfolgt
kein stiller Rückgriff auf eine ältere Generation.

Bei Prozessabbruch geht maximal die seit dem letzten bestätigten Stand
neu berechnete Entwicklung verloren. Ein nicht bestätigter Journalrest
wird bei Wiederaufnahme in `interrupted.jsonl` getrennt gehalten
(jeweils letzter Rest). Vor der ersten vollständigen Sicherung gibt es
keinen wiederherstellbaren Stand. Das laufende Bild wird regelmäßig
überschrieben. Gespeichert bleiben die Bilder der beiden Sicherungen,
der aktuelle Status und der begrenzte Ereignisstrom von höchstens 2 GiB.
Eine Aufnahme sämtlicher RGB-Vollbilder findet nicht statt. Ein
vollständiger Sensor-Replay eines beliebigen Langlaufs ist damit offen.
Die Zustandsprüfung gilt für dasselbe Labor und die geprüfte QEMU-
und Modellversion. Sie garantiert keine Wiederherstellung auf anderer
Hardware.

### Journalfelder

`kind=live` zählt eine Modellentscheidung. `step` beginnt mit 1.
`start_us`, `applied_us`, `captured_us` und `us` sind relative
Hostzeiten in Mikrosekunden. Sie schließen Start- und Sicherungszeiten
der Prozesse ein, ohne die Zeit zwischen dem Beenden und erneutem Start
als Modellzeit zu behandeln. `result` ist die unveränderte Rust-Antwort.
`rgb` und `after` sind die beiden Bildprüfsummen. `result.pixels`
vergleicht die aktuelle Eingabe mit der davor gesehenen Eingabe und
`changed` erfasst die Wirkung zum Folgebild. `reads` zählt die
Folgebildabtastungen. `applied` erfasst die ausgesandte Aktion,
`xy` den integrierten Sollpunkt. `clipped` umfasst jede Begrenzung,
`blocked` vollständigen Stillstand durch das Erreichen des Rands.
`event` quittiert Tasten oder Kacheln. `used` kennzeichnet die im
Gast ausgeführte Funktion. `new` nennt die erstmals ausgelöste Kachel,
`seen` die kumulative Bitmaske. Bei einer verspäteten Veränderung am
Sicherungsrand dokumentiert `kind=settled` den zusätzlichen Bildwechsel.
`control`, `manual`, `checkpoint` und `start` sind keine Modellschritte.

## Gepaarte Probe nach einer Cursorverschiebung

`baby0.transfer` lädt den Gast aus dem bestätigten
`joint`-Checkpoint. Die Modellseite stammt je nach Arm aus
dem passenden `joint`-, `frozen`- oder `random`-Checkpoint.
`initial` erzeugt ein neues lernendes Modell mit demselben
Modell- und Sensorseed. Gast und Modelle behalten ihre
ursprünglichen Dateien. Die Proben schreiben in neue Ordner.

```sh
python3 -m baby0.transfer "$SOURCE" "$PROBE" \
  --arm joint --direction left --moves 8 --target page --steps 60
```

Der Gast muss vor der kontrollierten Bewegung das
gespeicherte Bildschirmbild exakt reproduzieren. Die
Bewegung verändert die Zeigerposition. Vor dem ersten
Modellschritt wird die noch offene Aktionskopie gelöscht.
Anschließend kommen alle Aktionen vom jeweiligen Modell.
Die Zielfunktion dient ausschließlich der Auswertung
bestätigter Gastaktionen. `probe.json` enthält den ersten
Treffer, die Zahl der Treffer und die vollständige
Schrittfolge mit Bildprüfsummen. Eine fehlende Zielauslösung
bis zum Ende ergibt `first_hit: null`.

Für einen gepaarten Vergleich müssen Startbild,
Zeigerposition und Gastprüfsumme bei allen Armen eines
Seeds und einer Bewegungsrichtung übereinstimmen. Mit
`--start-frame=SHA256` wird das erwartete Bild nach der
Verschiebung vor dem ersten Modellschritt erzwungen.
Die lernenden Arme bleiben während der Probe plastisch.

Die Auswertung liest pro Start alle vier Arme. Wenn die
Probeordner beispielsweise `86000-left-joint`,
`86000-left-initial`, `86000-left-frozen` und
`86000-left-random` heißen, genügt ihr gemeinsames Präfix.

```sh
python3 -m baby0.compare_transfer --steps 60 "$RUNS/86000-left" "$RUNS/86000-up"
```

Der JSON-Bericht enthält bestätigte Zieltreffer,
Aktionszählungen und die Prüfsumme jeder Rohprobe. Die
Auswertung prüft die Schrittbudgets, Bildketten, das
Modellalter und die gepaarten Startbedingungen. Eine
unvollständige oder abweichende Paarung bricht die
Auswertung ab.
