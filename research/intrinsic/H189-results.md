# H189 · Warum entstehen zusätzliche Tasten?

[Bestätigung](H188-results.md) · [Berechnung](confirmation_pair.py) · [Tests](test_confirmation_pair.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/5700da9fd69e195a15bc20061e8208b98278e5bf/research/validation/CheckConfirmationPair.lean)

**Der Zusatz aus H188 verschiebt die Ströme beider Gegenaufträge
in Richtung einer Taste.** Ein kleinerer Teil der Kontakte wirkt
dieser Verschiebung bei manchen Aufträgen entgegen. Die Trennung
ist eine nachträgliche Diagnose. Das Netz erhält keinen Zugang
zum Gegenauftrag, zu dessen Merkmalen oder zur Auswertung.

## Eingriff beim Einblenden

Zu jedem gemessenen Bild aus H186 gehört ein zweites mit
vertauschten Wörtern copy und wait. Unterricht, Abstand,
Satzreihenfolge und vorgeführter Buchstabe stimmen jeweils
überein. Für beide Bilder teilen wir die Zusatzbeiträge pro
Kontakt anhand der zwei Vorzeichen des zentrierten Bildwerts auf.

- **Gleich** umfasst Kontakte mit in beiden Bildern gleichem
  Vorzeichen. Ihr Beitrag q B s ist auf beiden Seiten gleich.
- **Verschieden** umfasst die übrigen Kontakte. Ist nur eines der
  Vorzeichen null, kann der Kontakt auf einer Seite wirkungslos sein.

Die Grundkoeffizienten bleiben unverändert. Wir nehmen für
sämtliche Bahnen im zweiten Fenster mit sichtbarem Buchstaben
jeweils eine der beiden Gruppen heraus. Im ersten und dritten
Fenster bleibt bei diesen beiden Eingriffen der vollständige
Zusatz erhalten. Die ursprüngliche Motorik läuft bis zur ersten
freien Entscheidung. Basis und vollständige Spur reproduzieren
die entsprechenden Ströme und Entscheidungen aus H188.

| Bedingung | Richtig kopiert | Richtig gewartet | Zusammen | Geänderte Wahlen gegenüber Basis |
|---|---:|---:|---:|---:|
| Basis ohne Zusatz | 18/24 | 22/24 | 40/48 | 0 |
| Vollständige Spur | 24/24 | 12/24 | 36/48 | 16 |
| Beim Einblenden nur gleiche Beiträge | 24/24 | 2/24 | 26/48 | 26 |
| Beim Einblenden nur verschiedene Beiträge | 18/24 | 22/24 | 40/48 | 0 |

Mit den gleichen Beiträgen allein entstehen 20 neue Fehler
und sechs bisher fehlende Kopien. Die verschiedenen Beiträge
verhindern im Zusammenspiel zehn dieser Fehler. Allein bringen
sie keine erste Entscheidung über die Schwelle. Ihre Wirkung
auf die Ströme ist dennoch messbar.

## Beispiel aus dem weiten Test mit NN

Der bejahte Satz steht am Ende. Die Tabelle zeigt das Achtfache
des Stroms an der aktiven Bahn, identisch für p und z.

| Auftrag | Grundstrom | Gleicher Zusatz | Verschiedener Zusatz | Gesamt |
|---|---:|---:|---:|---:|
| Kopieren | −591264 | 3145674 | 292511 | 2846921 |
| Warten | −647712 | 3145674 | −275711 | 2222251 |

Hier liefern 1411 Kontakte einen gleichen, von null verschiedenen
Beitrag. 91 weitere mit wirksamem Zusatz haben verschiedene
Vorzeichen, einschließlich einseitiger Nullen. Der gleiche
Zuschlag ist größer als 647712 und hebt beide Grundströme über
null. Der Abstand allein entscheidet die beiden Aufgaben nicht.

Lean zeigt, warum sich die gemeinsamen Beiträge bei der Differenz
genau aufheben und ab welcher Größe sie beide negativen Werte
über die Schwelle heben. Die gemessenen gemeinsamen Beiträge
liegen in allen Paaren zwischen +2825707 und +4263298 in Achteln.
Die Aufteilung hängt vom gewählten Vergleichsbild ab. Ein
Entfernen anhand des anderen Prüfauftrags wäre eine versteckte
Hilfestellung. Als nächster lokaler Ansatz bietet sich an, die
Wiederholung eines konstanten Hintergrunds getrennt von einer
neu eintretenden Wirkung zu untersuchen.

## Reproduktion

```bash
export OPENBLAS_NUM_THREADS=1
python -B -m unittest intrinsic.test_confirmation_pair
python -B -m intrinsic.confirmation_pair "$INTR/H186" \
    "$INTR/setup-H188/confirmation.json" "$INTR/setup-H189/ablation.json"
cd ../../NERVA_Math
lake env lean -j2 -DwarningAsError=true research/validation/CheckConfirmationPair.lean
```

SHA-256 der lokalen Rechnung
`084a4d012fabe418eb0440b9fdbb5dec2a4d2976bfee8b9346d99dfb03c640fb`.
