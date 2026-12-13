# H250 · Welche Bildstellen den Abruf bestimmen

[Plan](H250.md) · [Berechnung](role_factors.py) · [Tests](test_role_factors.py) · [Quellstand](https://github.com/SirGator/NERVA_Modell/tree/155d5c0de68af2aabef0a55b5f0221bc83f90d3f/research/intrinsic)

**Alle 16 Fragebilder aus [H249](H249.md) stimmen an jeder
verglichenen Stelle mit genau einem Unterrichtsbild überein.**
Pro Bild unterscheiden sich 255 binäre Werte von dieser Vorlage.
Sie liegen sämtlich an Orten, die sich im Unterricht nie
veränderten und die der Zusatzweg beim Abruf deshalb auslässt.
Das erklärt die Übertragung auf die neuen Namen, ohne eine
neue Zuordnung von Frage und Buchstaben vorauszusetzen.

## Die 3 676 wechselnden Orte

Wir haben alle 48 Unterrichtsbilder aus [H248](H248-results.md)
erneut auf die aufgezeichnete Dunkelschwelle 71 geprüft. Die 16
verschiedenen gespeicherten Vorbilder, ihre optischen Nachfolger
und die Maske stimmen mit der Zustandsdatei überein. Acht Bilder
zeigen eine Frage vor der Antwort, acht die Eingabezeile nach dem
vorgeführten Zeichen. Die Messung betrachtet 1 024 000 binäre
Rezeptoren je Bild.

| Größe | Was sich am Bildschirm unterscheidet | Zahl der Stellen | x-Bereich | y-Bereich |
|---|---|---:|---|---|
| Q | Frage 38 oder 40 | 3 240 | 204–683 | 88–115 |
| A | Anfang des letzten Namens | 27 | 642–649 | 306–316 |
| B | Ende des ersten Namens | 38 | 272–278 | 290–300 |
| R | Eingabezeile leer, x oder y | 371 | 381–400 | 321–339 |

Die Koordinaten beginnen bei null und enthalten hier beide
Endpunkte. Sie umschließen die betreffenden Stellen. Die
Einteilung entstand nachträglich aus den beobachteten Werten
ohne vorgegebene Bildausschnitte. Pro Rezeptor genügte genau
eine der vier Größen, um seinen Wert über die 16 Bilder zu
beschreiben. Die gezeigte Antwort selbst hing von Frage und
Ordnern ab. 329 Stellen unterschieden lediglich die leere
von der belegten Zeile. 24 weitere reagierten nur auf x,
18 nur auf y.

Bei den acht Fragen ohne Antwort blieben das Eingabefeld und
alle übrigen Bildstellen bis auf Q, A und B gleich. Gruppiert
man diese Fragen nach dem vorgeführten Buchstaben, stimmen
die Vereinigungen der aktiven Rezeptoren für x und y überein.
Auch die Schnittmengen stimmen überein. Das ist der Fall aus
[Lean zu den gekreuzten Rollen](https://github.com/SirGator/NERVA_Math/blob/8053a607194311fcd3db5de3c9b6700bdd3a74d7/research/validation/CheckCrossedRoles.lean).
Die gespeicherten Vorbilder erhalten dagegen die gemeinsame
Belegung der einzelnen Stellen.

## Übertragung auf die neuen Namen

Für jedes Paar steht zuerst der Name am Listenanfang. Die
Tabelleneinträge geben den in Schritt 9 erkannten Buchstaben
und in Klammern den zugehörigen H248-Bildindex ab null an.
Die Zuordnung ist in beiden Prüfarmen gleich.

| Neue Liste | Unterrichtsliste | Frage 38 | Frage 40 |
|---|---|---|---|
| Brinx und Ymint | Arenx und Yvale | y (15) | x (12) |
| Briny und Ymint | Areny und Yvale | y (18) | y (21) |
| Brinx und Xmint | Arenx und Xvale | x (0) | x (3) |
| Briny und Xmint | Areny und Xvale | x (9) | y (6) |

In beiden Armen erzeugte NERVA die Verzeichnisliste in allen
acht Fällen. Bis einschließlich Schritt 9 waren die tatsächlichen
Sensorbilder je Paar gleich. In diesem Schritt unterschieden sich
erstmals die Weiterleitung und die Tastenwahl. Im abgetrennten
Arm tippte NERVA jeweils d. Mit angeschlossenem Zusatzweg folgte
jeweils genau die passende Taste und der Buchstabe blieb sichtbar
und ungesendet. Erst im folgenden Bild unterschieden sich die
Sensoren. Diese Handlungen stammen aus dem Gastversuch.

Die neuen Namensbestandteile änderten den Vergleich auf der
gespeicherten Maske in keinem Fall. Das entspricht dem
[Lean-Nachweis zu wechselnden Stellen](https://github.com/SirGator/NERVA_Math/blob/8053a607194311fcd3db5de3c9b6700bdd3a74d7/research/validation/CheckVariableContacts.lean).
Alle acht Kombinationen der beiden Buchstaben und der Frage
waren schon im Unterricht vorhanden. Die Befunde zeigen deshalb
keine Übertragung auf eine unbekannte Kombination oder einen
neuen Wortlaut.

## Vergleich ohne einzelne Merkmale

Wir verglichen jede der acht Fragen mit ihren drei Nachbarn,
bei denen sich jeweils eine der Größen Q, A oder B änderte.
Das ergibt zwölf verschiedene Paare. Wir ließen die wechselnden
Stellen jeweils in beiden Seiten des Bildvergleichs weg. Die
anderen Eingänge und die gespeicherten Kontakte blieben erhalten.

In jedem Paar wechselten genau die Stellen der betreffenden
Gruppe. Nach ihrem Auslassen passten beide Vorbilder. Bei sechs
Paaren waren die geforderten Zeichen verschieden. Dann erschienen
beide Vorhersagen gemeinsam. Bei den übrigen sechs Paaren war der
Buchstabe gleich. Auch die folgende Gruppenrechnung ergibt bei
den acht Lehrfragen sowie in jedem der beiden Prüfarme dieselben
Werte.

| Ausgelassene Stellen | Nur richtiges Zeichen | Beide Zeichen | Zeichen und Ruhe | Kein Vorbild |
|---|---:|---:|---:|---:|
| Keine | 8 | 0 | 0 | 0 |
| Nur Q | 4 | 4 | 0 | 0 |
| Nur A | 4 | 4 | 0 | 0 |
| Nur B | 4 | 4 | 0 | 0 |
| Zwei oder drei aus Q, A und B | 0 | 8 | 0 | 0 |
| Nur R | 0 | 0 | 8 | 0 |
| Alle vier | 0 | 0 | 0 | 8 |

Ohne Q werden gerade die vier Fälle mit widersprüchlichen
Buchstaben mehrdeutig. Ohne A betrifft dies alle Fragen 38,
ohne B alle Fragen 40. Ohne R passt zusätzlich die bereits
beantwortete Ansicht, deren bestätigter Nachfolger Ruhe ist.
Bei einer vollständig leeren Maske sperrt die Regel den Abruf.

## Mathematische Grenze des exakten Vergleichs

Die nächstgelegene andere Vorlage unterscheidet sich auf der
Maske jeweils an 27 Stellen. Für den jeweils anderen Buchstaben
beträgt der kleinste Abstand bei Frage 38 genau 27 und bei Frage
40 genau 38 Stellen. Die nächste Ruhevorlage liegt für x 353
Stellen und für y 347 Stellen entfernt.

Diese Abstände erlauben eine reine Rechnung. Kehrt man genau
ein Bit innerhalb der Maske um, geht die bisherige exakte
Übereinstimmung verloren. Jede andere Vorlage weicht dann noch
an mindestens 26 Stellen ab. Ein exakter Vergleich würde also
kein Vorbild finden. Das ist keine Messung mit einem gestörten
Gastbild. Wie eine Bildstörung auf den gesamten Beobachter wirkt,
ist damit offen.

Eine mehrdeutige optische Vorhersage ist keine bestimmte Taste.
Die Auslassungen wurden ausschließlich nachträglich beim
Vergleich berechnet. Ob eine erneute Motorintegration eine
Korrektur, eine falsche Taste oder eine Pause ergeben hätte,
bleibt dabei offen.

## Reproduktion

Mit den privaten Archiven H248 und H249 ab `research/`.
Der zweite Befehl erzeugt die Ergebnisdatei einmalig. Für
die getrennte Prüfung des Unterrichts steht `--lesson` zur
Verfügung.

```sh
python -B -m unittest intrinsic.test_role_factors
OPENBLAS_NUM_THREADS=1 python -B -m intrinsic.role_factors "$INTR"
```

Alle fünf Tests bestanden. Das lokale Ergebnis
`H250/results.json` hat SHA-256 `0011b05901529512dd7fff8563e8fbf35e13f3db1d076a93f739b0245220a971`.
Die Vergleichsdaten stammen aus `H249/tests/audit.json`
mit SHA-256 `1cee785cc0436b2094aec2e58ce47202f97aec39abb5fdb218d6e53718834f9d`.
