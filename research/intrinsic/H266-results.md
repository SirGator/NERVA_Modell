# H266 · Der Unterschied zwischen linkem und rechtem Bildrand

[Plan](H266.md) · [Berechnung](https://github.com/SirGator/NERVA_Modell/blob/1a972fd684fc8506905c22ba91ce9e5f2efa5c0b/research/intrinsic/margin_contrast.py) · [Gruppenkontrolle](https://github.com/SirGator/NERVA_Modell/blob/78943d50f8bfe43f4dd828c0b09ca541325450bb/research/intrinsic/contrast_groups.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/04c6ea1a518b5a25f4b698c926614977b544edf6/research/validation/CheckMarginContrast.lean)

**Auf den 16 ersten Fragebildern von H262 blieb jeweils allein
der richtige Vorschlag übrig.** Das gelang bereits mit den
Grenzen aus H249. Die Regel entstand nach Kenntnis der
Tauschfehler. Sie wurde nur auf Aufnahmen geprüft. Im
[echten Gast H262](H262-results.md) bleiben es 14 von 16
gelösten Doppelaufgaben.

## Seitenauswahl

Wir berechnen für jede Gruppe mit linkem Grenzwert L und
rechtem Grenzwert R die Breiten 2 + max(L − R, 0) und
2 + max(R − L, 0). Ein Beispiel aus der örtlichen Kalibrierung
von [H265](H265-results.md) veranschaulicht die Wirkung.

| Gruppe | Grenzen H249 | Verwendet | Grenzen H249 und H257 bei eindeutiger Lage | Verwendet |
|---|---|---|---|---|
| Frage | 16, 16 | 2, 2 | 16, 16 | 2, 2 |
| Erster Name | 12, 16 | 2, 6 | 4, 16 | 2, 14 |
| Eingabezeile | 16, 16 | 2, 2 | 2, 16 | 2, 16 |
| Letzter Name | 16, 2 | 16, 2 | 16, 2 | 16, 2 |

Die Auswertung benennt die Gruppen nach ihrer Bildlage.
Die Breiten ergeben sich für alle Gruppen aus derselben
Regel. Die Kalibrierung verwendet keine Sollzeichen.
Lean beweist, dass der Tausch der Eingangsseiten die beiden
Ausgangsbreiten tauscht. Die Breiten bleiben zwischen dem
Grundrand und den jeweiligen beobachteten Grenzen. Damit
bleibt jede tatsächlich zur Kalibrierung herangezogene
Lage zulässig. Die Aussage gilt nicht automatisch für
ausgelassene Beobachtungen oder neue Bilder.

## Was die acht Kalibrierungen leisten

Die Zahlen geben die Anzahl der Fragen mit allein richtigem
Vorschlag an. H257 und H261 besitzen dieselben ersten
Fragebilder. Die vier H249-Verfahren haben identische
Grenzen. Die Verfahren mit zusätzlicher Erfahrung aus H257
stimmen darin nicht überein.

| Kalibrierung | Verfahren | Rand erster Name | H257 und H261 je | H262 |
|---|---|---|---:|---:|
| H249 | Alle vier | 2, 6 | 12/12 | 16/16 |
| H249 und H257 | Alle Lagen, lokal oder vollständig | 2, 2 | 10/12 | 12/16 |
| H249 und H257 | Eindeutig bei vollständigem Treffer | 3, 2 | 10/12 | 12/16 |
| H249 und H257 | Örtlich eindeutig | 2, 14 | 12/12 | 16/16 |

Die fehlenden eindeutigen Antworten waren jeweils konkurrierende
Vorschläge. Bei den erfolgreichen Varianten verschwand die
Lage +10 in den Tauschpaaren. Bei +20 passten in Durchgang
9 und 10 nun die Vorlagen 14 und 8, in Durchgang 12 und 15
die Vorlagen 4 und 2. Die jeweilige Reihenfolge der Ausgänge
lautete y, x. Im Gast erreichten zuvor jedes Mal beide
Vorschläge das Relais.

Auf H249, H252 und H255 erhielten alle acht Varianten 8/8,
8/8 und 12/16 richtige Einzelvorschläge. Bei 66 Pixeln
lagen die vier fehlenden Treffer weiterhin außerhalb des
Suchradius. Bei allen 55 direkt auf eine richtige erste
Taste folgenden Bildern blieb ausschließlich Ruhe aktiv.
Bei allen 648 Bildern vor einer zweiten Frage blieb der
Zusatzweg ohne Vorschlag.

## Was die gespiegelte Kontrolle misst

Das Vertauschen der beiden Ränder in **allen** Gruppen
löschte in allen acht Varianten sämtliche Vorschläge auf den
72 Fragebildern. Diese Kontrolle allein kann die Auswahl
am ersten Namen nicht isolieren. Daher prüften wir nachträglich
alle 16 Teilmengen zu spiegelnder Gruppen für jede der
beiden örtlich eindeutigen Kalibrierungen.

- Allein die Spiegelung am letzten Namen beseitigte bereits
  sämtliche Treffer auf den Fragebildern beider Kalibrierungen.
- Allein die Spiegelung am ersten Namen ließ bei H249 als
  Kalibrierung auf H262 vier richtige Vorschläge und zwölf
  Ausfälle zurück. Bei den H261-Fragen blieben sechs richtige,
  zwei falsche und vier fehlende Vorschläge. Nach Einbezug von
  H257 in die Kalibrierung fielen bei dieser Spiegelung alle
  Fragebilder aus.
- Die Spiegelung an der Eingabezeile änderte die Zahl der
  eindeutigen richtigen Vorschläge auf den Fragebildern in
  keinem dieser Vergleiche. Der Rand der Frage war symmetrisch.

Die Bedingung, unter der das gemeinsame Auftreten beider
Buchstaben unproblematisch ist, bleibt eng. Der günstigere
Rand könnte einen vertrauten Freiraum hinter einem Zeichen
wiedererkennen. Als nächster unabhängiger Test bieten sich
andere vorangehende Zeichen, Wiederholungen und veränderte
Abstände zur nächsten Spalte an. Eine Regel für „letztes
Zeichen“ oder eine neue Fähigkeit des Kerns ist damit offen.

## Prüfung und Wiederholung

Für jede Ausgangslage wurde die maximale Reichweite
je Seite gemessen und anschließend pro Lage geschnitten.
Auf 180 verschiedenen Sensorbildern stimmten alle 2 340
Vergleiche der Vorlagen und Versätze mit den explizit
erweiterten Feldern von H264 und H265 überein. Das prüft
die Berechnung der Randbedingung. Die Ausgangslagen und
Bildquellen nutzen gemeinsame Routinen.

Ab research mit privaten Vorgängern und freiem H266.

```sh
export OPENBLAS_NUM_THREADS=1
python -B -m unittest intrinsic.test_margin_contrast
python -B -m intrinsic.margin_contrast "$INTR"
python -B -m intrinsic.contrast_groups "$INTR"
```

| Privater Nachweis | SHA-256 |
|---|---|
| H266/results.json | `e25dd2e7ce2c902f0465bd68d8cbd6d65eef1e67ccccc159b179b2543f75b72e` |
| H266/groups.json | `921fb83459454d3172cbefeb4b144f16faec43a5bebac96dd9f9520f4fec2a01` |
