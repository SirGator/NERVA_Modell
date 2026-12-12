# Wie die Xfce-Uhr eine Tastenausgabe veränderte

**In den beiden untersuchten [Dateiversuchen](DOCUMENT.md) blieben die
Eingangsimpulse aller unbeteiligten Kanäle zeitlich identisch.** Ein kleiner
Unterschied im Bild verschob die Impulse der betroffenen Sensoren. Die
Unterschiede breiteten sich im rekurrenten Netz aus. Diese nachträgliche
Diagnose prüft den Übertragungsweg, ohne einen Lernerfolg vorauszusetzen.

## Messung

Der [Nachlauf](channel_contrast.py) prüft Journal, Bildhashes, Übergabe und
ausgeführte Aktionen. Das [Rust-Beispiel](../examples/channel_contrast.rs)
verwendet denselben Modellaufbau wie der Beobachter. Es teilt den Lauf direkt
vor dem ersten Bildunterschied in zwei vollständige Kopien. Die Rückmeldungen
der zuvor ausgeführten Tasten sind bis einschließlich der ersten abweichenden
Entscheidung identisch. Hier endet der Vergleich. Die Wiedergabe beider Arme
bestätigte sämtliche Motorzählungen und dekodierten Tasten bis zu diesem
Punkt. Das Labor sendete keine Eingabe an einen Gast.

Jede Zelle zählt einmal pro Fenster, wenn sich ihre **vollständige Folge von
Spikezeiten** unterscheidet. Die aufgezeichneten Zeitpunkte vor dem
Eingangsnerv (Root) und nach der Sensorzelle werden getrennt geprüft.
Das Audit erfasst alle 4.096 visuellen Kanäle, 256 Kernzellen und 105
Motorzellen. Ein geänderter Zeitpunkt kann bei gleicher Spikezahl auftreten.

| Paar und Schritt | Pixel | Raten | Root | Sensor | Kern | Motor | Motorzählungen | Andere gesendete Eingabe |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Uhr 40 | 46 | 1 | 1 | 1 | 1 | 0 | 0 | nein |
| Uhr 41 | 46 | 1 | 1 | 1 | 8 | 0 | 0 | nein |
| Uhr 42 | 46 | 1 | 1 | 1 | 12 | 0 | 0 | nein |
| Uhr 43 | 0 | 0 | 1 | 1 | 62 | 15 | 0 | nein |
| Uhr 44 | 0 | 0 | 1 | 1 | 220 | 73 | 7 | ja |
| Anwendungsfinder 90 | 31.496 | 208 | 188 | 156 | 249 | 87 | 6 | nein |
| Anwendungsfinder 91 | 0 | 0 | 197 | 180 | 252 | 96 | 20 | ja |

Die Uhr veränderte nur Kanal 121 (nullbasiert). Sein erster Root-Impuls in
Schritt 40 kam nach 1.957.204 bzw. 1.957.189 µs Modellzeit. Bei gleichem Bild
in Schritt 44 waren die sechs Impulse noch um 319 bis 320 µs versetzt.
Die [Poisson-Quelle](https://github.com/SirGator/NERVA/blob/f4339acbc8cfcd32f06a99567bfa9272f8cd6322/src/transduction/poisson.rs)
führt für jeden Kanal einen eigenen Zufallszustand und die verbleibende
integrierte Wartezeit. Eine Ratenänderung wirkt auf diese Restzeit.
Ein Vergleich mit identischem Seed allein kontrolliert die Vorgeschichte
nicht. Gemessen wurde die Gleichheit aller Zeiten bei Kanälen, deren
gesamter Ratenverlauf gleich war. In beiden Paaren gab es dort null Abweichungen.

## Eingriffe in getrennten Kopien

* Vollständige visuelle Blockade unterdrückt auch einen hypothetischen
  Fehler durch gekoppelte Zufallsströme. Deshalb sperrt eine zweite Kontrolle
  ausschließlich die Ausgänge der Sensoren, deren Raten sich unterschieden.
  Diese Auswahl wird retrospektiv bestimmt. Alle Eingriffe erfolgen an
  eingefrorenen Kopien und entfernen auch ausstehende Übertragungen der
  getrennten Synapsen.
* Beim Einfrieren vor dem ersten Bildkontrast genügte es, vier bzw. 832 der
  16.384 visuellen Kanten zu trennen. Danach blieben sämtliche Kern- und
  Motorzüge innerhalb jedes Paars gleich. Bei Sperre ebenso vieler
  unbeteiligter Kanten unterschieden sich am Endpunkt 201 bzw. 254 Kernzüge
  und jeweils die Tasten. Die Vergleichskanten werden nach absteigender
  Kanalnummer zyklisch vor dem ersten betroffenen Kanal ausgewählt.
  Ihre Zahl ist kontrolliert, ihre Zielzellen und Gewichte können abweichen.
* Spätes Einfrieren mit Sperre erst ab dem wieder gleichen Bild (43 bzw. 91)
  ließ am Endpunkt 214 bzw. 236 verschiedene Kernzüge übrig. Ohne Sperre
  bei gleichem Einfrierzeitpunkt waren es 220 bzw. 252. Bereits übertragene
  Aktivität und Änderungen des Netzzustands bleiben mögliche Ursachen.
* Separate Einzelpixelprobe auf dem ersten Verlauf. Nur in Bild 40 wurde
  Pixel (1145, 15) auf Schwarz oder Weiß gesetzt, alle Folgeframes waren
  paarweise gleich. Nur Kanal 121 änderte die Root-Zeiten. In Schritt 44
  änderten sich mit Plastizität 72 Kern- und 16 Motorzüge, eingefroren 24
  und 4. In beiden Varianten blieben sämtliche Motorzählungen und Tasten
  gleich. Diese Beobachtung lässt sich nicht auf beliebige Pixel übertragen.

## Reproduktion

Aus `NERVA_Modell/research`, mit `OUT` als lokalem Aufnahmeverzeichnis.
Der Standardpfad für das Beispiel ist `target/release/examples/channel_contrast`.
Ein anderer Build lässt sich mit `--binary` angeben. Die Ausgabe enthält
auch die SHA-256-Werte beider Journale, des ursprünglichen Beobachters
und des Diagnoseprogramms. Die Bilder bleiben lokal.

```bash
cargo test --locked --release --example channel_contrast
cargo build --locked --release --example channel_contrast
python3 -m observatory.channel_contrast "$OUT/names54" "$OUT/path54" --pixel 1145 15
python3 -m observatory.channel_contrast "$OUT/fixednames54" "$OUT/fixedpath54"
```
