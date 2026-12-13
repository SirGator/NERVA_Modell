# H202 · Wie viel Schutz bietet eine wiederholte Bestätigung?

[Versuchsplan](H202.md) · [Berechnung](contact_spoof.py) · [Tests](test_contact_spoof.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/8ffe80da42c65ba7f2921338b1d27ff510288e00/research/validation/CheckContactSpoof.lean)

**Nach einer irreführenden Rückmeldung bewahrte die vorläufige
Leitung in 775 von 1 500 Fällen die ursprüngliche Antwort. Mit der
Grundregel gelang dies achtmal. Der größte Teil des Unterschieds
betrifft zuvor stumme Antworten. Die Zahl eindeutig falscher Antworten
sank nur von 735 auf 725. Nach vier gleichartigen Falschmeldungen
antworteten beide Regeln immer ausschließlich auf das falsche Muster.**

## Was hier als irreführend gilt

Wir rekonstruierten die lokalen Zellen nach jeweils acht Übungen aus
[H197](H197-results.md) und [H199](H199-results.md). Das Netz hatte
bei einer eigenen Taste die Kopie der Taste und eine sichtbare Wirkung
erhalten. Für die Nachrechnung blieb die Kopie A erhalten. Wir
kombinierten sie testweise mit der sichtbaren Bildänderung B einer
anderen Taste. Es handelt sich um nachträglich zusammengesetzte
Folgen echter Muster. In den Gastfilmen wurde keine solche Störung
vorgenommen. Die Versuche lieferten weder Belohnung noch Bestrafung.

Die Grundregel und die [vorläufige Leitung aus H201](H201-results.md)
mussten am Anfang im vollständigen lokalen Test dieselbe passende
Zelle für A als einzige aktivieren. Pro gemeinsamem Treffer prüften
wir jedes der 25 anderen Muster als B. Das ergab 10, 11, 21 und 18
Ausgangstreffer in den vier Verläufen. Die 1 500 Kombinationen teilen
also 60 Ausgangszuordnungen und dieselben 26 Muster.

Anschließend maßen wir für jede betroffene Zelle getrennt, ob
sie beim Anblick von A und B ohne Kopie feuern würde. Vor Beginn
reagierte keine dieser Zellen auf das jeweilige B. Für alle
Paare blieb die alte Antwort über vier Schritte erhalten, wenn
wir B ohne Tastenkopie zeigten oder A mit der passenden Kopie.
Die übrigen Zellen erhielten keine Lernschritte.

## Was die falsche Beobachtung verdrängt

| Falsche Beobachtungen | Regel | Nur A | Nur B | Beide | Keine |
|---:|---|---:|---:|---:|---:|
| 0 | beide Regeln | 1 500 | 0 | 0 | 0 |
| 1 | Grundregel | 8 | 735 | 3 | 754 |
| 1 | Vorläufig | 775 | 725 | 0 | 0 |
| 2 | je Regel | 6 | 957 | 2 | 535 |
| 3 | je Regel | 6 | 1 128 | 0 | 366 |
| 4 | je Regel | 0 | 1 500 | 0 | 0 |

Nach einer Störung wechselten im direkten Vergleich der Regeln
754 stumme Fälle zur richtigen Antwort, zehn von B zu A und drei
von beiden Antworten zu A. Die acht ursprünglichen A-Antworten
blieben erhalten. 725 Fälle blieben bei B. Ab der zweiten falschen
Beobachtung stimmte die Antwortklasse für jedes einzelne Paar überein.

| Gelernter Ausgangspunkt | Paare | Nur A nach einer Störung, Basis → vorläufig | Nur B, Basis → vorläufig |
|---|---:|---:|---:|
| H197 view | 250 | 2 → 150 | 101 → 100 |
| H197 reset | 275 | 0 → 0 | 275 → 275 |
| H199 view | 525 | 4 → 325 | 205 → 200 |
| H199 reset | 450 | 2 → 300 | 154 → 150 |

Gerade bei H197 reset war jeder zuvor passende Treffer bereits
nach einer einzelnen falschen Beobachtung umkehrbar. Die
pauschale Annahme eines verlässlichen Schutzes wäre falsch.

## Wie schnell gelingt die Korrektur?

Jede Zeile begann wieder am jeweiligen gestörten Zustand. Alle
folgenden Beobachtungen enthielten die passende Bildänderung A
mit der Kopie A. Die Zahlen geben die Fälle mit ausschließlicher
Antwort auf A nach der jeweiligen Anzahl passender Beobachtungen an.

| Vorher falsche Bilder | Regel | 1 | 2 | 3 | 4 |
|---:|---|---:|---:|---:|---:|
| 1 | Grundregel | 1 500 | 1 500 | 1 500 | 1 500 |
| 1 | Vorläufig | 780 | 1 500 | 1 500 | 1 500 |
| 2 | Grundregel | 14 | 1 500 | 1 500 | 1 500 |
| 2 | Vorläufig | 6 | 1 500 | 1 500 | 1 500 |
| 3 | Grundregel | 14 | 14 | 1 500 | 1 500 |
| 3 | Vorläufig | 6 | 14 | 1 500 | 1 500 |
| 4 | Grundregel | 14 | 14 | 14 | 1 500 |
| 4 | Vorläufig | 0 | 14 | 14 | 1 500 |

Nach vier falschen Bildern benötigten bei beiden Regeln 1 486
Paare alle vier echten Beobachtungen. Die übrigen 14 reagierten
bei der Grundregel bereits nach einer und bei vorläufiger Leitung
nach zwei echten Beobachtungen wieder ausschließlich auf A.
Der frühere Schutz vor Stille hat also einen Preis bei der Korrektur.

## Was bewiesen ist

Bei beiden Regeln bringt viermal dieselbe Beobachtung mit eigener
Kopie alle betroffenen Gewichte auf vier für vorhandene Merkmale
und null für alle anderen. Dann leitet genau das gezeigte Muster.
Das gilt für beliebige Anfangsgewichte im erlaubten Bereich.
Ein fremder Kontakt mit Anfangsgewicht vier zeigt, warum drei
Beobachtungen im Allgemeinen nicht genügen. Vier anschließende
richtige Beobachtungen stellen den Zustand her, den vier richtige
Beobachtungen ohne die Störung erzeugt hätten. Frühere Zwischengewichte
lassen sich daraus nicht rekonstruieren.

Unabhängig von der konkreten Regel zeigt Lean für einen deterministischen
Lerner mit gleichem Anfangszustand, dass identische beobachtbare Eingaben
denselben Zustandsverlauf erzeugen. Unterschiedliche verborgene Angaben
zur Wahrheit ändern daran nichts. Wer die Zuverlässigkeit einer
Rückmeldung prüfen will, braucht unterscheidbare eigene Beobachtungen.
Eine stabile Wiederholung allein liefert keinen Herkunftsnachweis.

Die Nachrechnung hält die eigene Taste fest und untersucht ausschließlich
die lokale Zuordnung. Sie misst weder die Wahrscheinlichkeit, dass ein
frei handelndes Netz diese Folge herstellt, noch die Lösung einer
Terminalaufgabe. Die reguläre Grundregel bleibt die Kontrolle.

## Nachprüfung

Die 544 Fenster und acht lokalen Kontrollstände wurden gegen H201
geprüft. Eine unabhängige Rechnung aus den vier Journalen bestätigte
die Klassen bei null bis vier Störungen. Ab `research/` mit den
privaten H201-Eingaben und freiem Ausgabepfad

```sh
python -B -m unittest intrinsic.test_contact_spoof
python -B -m intrinsic.contact_spoof "$INTR" "$INTR/setup-H202/results.json"
```

SHA-256 der Auswertung
`ae773a2b6e6961ab90ad2d480870eb22855b0a72531abd61e76fdca738aae035`.
