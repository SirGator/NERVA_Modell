# Vom Listenprogramm zur Navigation in Debian 13

[Ungekürzter Film beider Durchgänge, 86,9 Sekunden](desktop.mp4) ·
[Erster Durchgang](first/trace.json) · [Vertauschte Tasten](second/trace.json) ·
[Prüfsummen](SHA256SUMS)

Die kleine Schaltung erreichte im ersten Durchgang 8/8 Ziele und nach
Vertauschen von A und D erneut 8/8. Bei jeder der acht Aufgaben
wechselte die erste Taste. Alle 20 Testschritte führten näher ans Ziel.
Beide Durchgänge stammen aus derselben fortlaufenden Aufnahme mit
869 Bildern. Alle 68 sichtbaren Cursor- und Zielstellungen wurden
unabhängig aus dem Film gelesen und mit den Protokollen verglichen.

| Zeitpunkt | Vorgang |
|---|---|
| 00:04,7 | Erste Erkundung mit vorgegebenen Tasten |
| 00:21,8 | Erste acht Aufgaben mit gelernter Tastenwirkung |
| 00:47,8 | Neue Erkundung nach dem Tausch der Tasten im Gast |
| 01:05,0 | Weitere acht Aufgaben mit neu gelernter Tastenwirkung |

## Was übertragen wurde

Die [Mengen- und Listenversuche](../../README.md) erzeugten vorab ein
Listenprogramm, das den größten Wert findet. Die Steuerung lädt dieses
Programm unverändert. Für jede Taste sagt ein separat gelerntes Modell
die nächste Position vorher. Das Listenprogramm wählt den größten der
beiden negativen Zielabstände. Die gewählte Position bestimmt die Taste.

Der Versuchsaufbau legt die Erkennung der beiden Farben, die sieben
Positionen, die Tasten, die Erkundungsfolgen und den Wunsch nach einem
kleineren Abstand fest. Die Steuerung liest ausschließlich die beiden
Markierungen aus Bildpunkten. Die Beschriftung der Tastenbelegung,
die angezeigten Zahlen und die Trefferzahl sind für die Entscheidung
nicht zugänglich. Der Starter kennt den Modus beim Öffnen des Fensters.
Die [Suche](../../navigation.py) erhält nur beobachtete Tripel aus
Position, Taste und Folgeposition.

Für jede Taste sind 7 feste Positionen und 13 mögliche Verschiebungen
zugelassen. Die 400 Kombinationen belegen 802 NERVA-Zellen einschließlich
Referenz. In jedem Durchgang beginnt das Bewegungsmodell bei null
Beobachtungen. Die vier Erkundungsfolgen liefern zwölf Bewegungen
mit sechs unterschiedlichen Situationen. Aus den Beobachtungen bleiben
nacheinander 40, 4, 2 und 1 Kandidat übrig. Zwei weitere Beobachtungen
bestätigen ihn. Im [ersten Speicher](first/transition.json) hat A die
Wirkung −1, im [zweiten](second/transition.json) die Wirkung +1.

Damit ist die Wiederverwendung des Listenprogramms in einer anderen
Umgebung gezeigt. Die Zielvorgabe und die Einteilung des Bildes sind
vorprogrammiert. Die Schaltung ist getrennt vom [Millionennetz](../../../dokumentation/million-20261211/)
und nutzt keine seiner Testantworten. [Lean](https://github.com/SirGator/NERVA_Math/blob/main/research/validation/CheckDiscovery.lean)
prüft unter Annahme der
gelernten Einzelschritte, dass die Auswahl in beiden Tastenbelegungen
den Abstand um eins verkleinert. Die Erkennung der Bildpunkte und die
Tastenübertragung sind empirisch geprüft.

## Wiederholen

Aus `NERVA_Modell/research` mit vorbereitetem [Debian-Gast](../../../dokumentation/gui-skalierungsversuch.md),
1280 × 800 Bildpunkten und freiem Xfce-Desktop. Dem Gast muss beim
ersten Start `--navigation-task` mitgegeben worden sein. Das Skript
sendet Tastendrücke ausschließlich an die angegebene Test-VM.
`STATE` bezeichnet den Ordner mit den QMP-Sockets dieser VM.
Pillow, FFmpeg und FFprobe werden benötigt.

```bash
cargo build --offline --locked --release --example coincidence
python3 gui-pilot/discovery-desktop.py "$STATE" /tmp/nerva-transfer discovery/results/memory.json
python3 gui-pilot/check-transfer.py /tmp/nerva-transfer discovery/results/memory.json
```

Die veröffentlichte Aufnahme lässt sich auch ohne VM prüfen

```bash
python3 gui-pilot/check-transfer.py discovery/results/debian discovery/results/memory.json
```
