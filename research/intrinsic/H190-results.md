# H190 · Was korrigiert späterer Unterricht?

[Versuchsplan](H190.md) · [Kontaktrechnung](confirmation_order.py) · [Tests](test_confirmation_order.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/0c2263c0cebf07a15aad18c73708e21bbc4e29a5/research/validation/CheckConfirmationOrder.lean)

**Späterer richtiger Unterricht änderte den gespeicherten
Zusatz, stellte die Unterscheidung aber nicht wieder her.**
Nach dem ersten Block wiesen bei allen acht Bildern die Ströme
in Richtung langsamen Abklingens. Das blieb bei der Grundregel
und mit der Bestätigungsspur bis zum letzten Block so. Die
Ströme passen damit zu vier von acht Aufträgen. Der nachträglich
ergänzte Vergleich vor dem ersten Block ergab sieben von acht.

## Reihenfolge bei gleicher Menge von Erfahrungen

N wiederholt die sichtbare Vorlage beim Kopierauftrag, R beim
Warteauftrag. Jeder Block enthält beide Aufträge. In vier Blöcken
werden ausschließlich dieselben beiden Aufgaben und derselbe
Buchstabe n wiederholt. Dadurch ändern wir gegenüber H186 auch
die Vielfalt der Erfahrungen. In H190 gibt es keine neuen
Gasttasten, keinen kommunizierenden Lehrer und keine Bewertung
im Lernstrom. Wir rechnen lokal mit den vorhandenen Bildern.

Die Tabelle zeigt für den ersten Testauftrag „Also copy. Do not
wait.“ die Ströme in Achteln. Für p und z sind die Werte gleich.
Die letzte Spalte zählt Zusatzkontakte mit q B ungleich null
über sämtliche Bahnen am Ende der 48 Fenster.

| Reihenfolge | Grundstrom × 8 | Mit Spur × 8 | Wirksame Zusätze |
|---|---:|---:|---:|
| NNNN | 21553392 | 37235332 | 26024 |
| NNRR | 21813840 | 35476115 | 22093 |
| NRNR | 21813840 | 35580688 | 22092 |
| NRRN | 21813840 | 37393156 | 25773 |
| RNNR | 21813840 | 35580688 | 22092 |
| RNRN | 21813840 | 37393156 | 25773 |
| RRNN | 21813840 | 37393156 | 25773 |
| RRRR | 22074288 | 29055336 | 22226 |

Die sechs gemischten Reihen haben über alle 118784 Kontakte
identische Grundzähler. RRNN und NNRR unterscheiden sich am
ersten Testbild mit der Spur um 1917041 Achtel. Beide Werte
bleiben positiv. Nach acht Schritten ohne Bestätigung bei
festen Grundzählern ist der wirksame Zusatz in allen Reihen
verschwunden. Dann bleibt das ungünstige Grundmuster bestehen.

Lean zeigt, dass jede Umordnung vollständiger Paare aus
verzögertem Eingang und lokaler Antwort die MM-Grundwerte
erhält. Das gilt nicht allgemein für umsortierte Bilder. Wir
berechnen daher jede Änderung an den Übergängen neu. Alle
Blöcke beginnen und enden jeweils mit dem gleichen Bild wie
die entsprechende Alternative. Das erste Bild des ersten
Blocks folgt auf den echten gespeicherten Zustand.

Ein Gegenbeispiel in Lean zeigt, wie die Reihenfolge bei
gleichen Grundwerten verschiedene gespeicherte Zwischenwerte
hervorbringen kann. Diese Empfindlichkeit gegenüber der
Reihenfolge reicht in den geprüften Abläufen für eine
Berichtigung der Raten nicht aus. Eine allgemeine Aussage
über dauerhaftes Vergessen oder eine motorische Handlung
folgt daraus nicht.

## Reproduktion

```bash
export OPENBLAS_NUM_THREADS=1
python -B -m unittest intrinsic.test_confirmation_order
python -B -m intrinsic.confirmation_order "$INTR/H186" "$INTR/setup-H190/order-reference.json"
cd ../../NERVA_Math
lake env lean -j2 -DwarningAsError=true research/validation/CheckConfirmationOrder.lean
```

SHA-256 einschließlich der nachträglichen Ausgangsprobe
`6aac311e6345c489046bb908382164be4aba08a70c15e21624523f979214203e`.
Die 32 Blockergebnisse sind identisch zur ersten Auswertung.
