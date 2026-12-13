# H245 · Warum beim Wechsel von „first“ zu „last“ dieselben vertrauten Muster bleiben

[Plan](H245.md) · [Berechnung](https://github.com/SirGator/NERVA_Modell/blob/34d8b738ca7e19b8849492dca2232580a1419a16/research/intrinsic/duplicate_fields.py) · [Tests](test_duplicate_fields.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/7fa5b582e9627bddfbc62e27b5b164c05ff7d32d/research/validation/CheckDuplicateFields.lean)

**Der Austausch von „first“ durch „last“ verändert 9 107
Graupixel. Trotzdem bleibt die Menge der vertrauten Muster
in allen vier Bildpaaren exakt gleich.** In beiden Fragen
steht weiter hinten „first folder name“. An dieser zweiten
Stelle bleiben die vertrauten Muster des ersetzten Wortes
sichtbar. Die neun neu hinzukommenden Muster sind dem
untersuchten Vorhersagezweig unvertraut.

| Aufgabe | Wortlaut |
|---|---|
| 34 | Type the **first** letter of the first folder name. |
| 40 | Type the **last** letter of the first folder name. |
| 42 | Write the initial of the first folder name. |

Die nachträgliche Prüfung verwendet zwölf gesperrte
Vorschaubilder aus [H243](H243-results.md). Innerhalb jedes Vergleichs
blieb die Liste im Terminal gleich. Bei Afern, Bfern und
Cfern stand der neue Ordner zuerst. Bei Dfern stand Desktop
davor. Damit wäre dort bei Aufgabe 40 ein p gefragt, bei den
anderen drei Listen ein n. Außerhalb der Aufgabenzeile änderte
sich in keinem Vergleich ein Graupixel.

## Welche Information bleibt erhalten?

Der in H239 gelernte und in H242 ergänzte Bildweg verwendet
die Muster des aktuellen Vollbildes ohne Ortsangabe. Sein
gespeicherter Zustand enthält 24 056 vertraute Codes. Für
jeden waren im Unterricht mindestens zwei Vorkommen in
verschiedenen Eingabefenstern registriert worden. Die
folgende Zählung untersucht dagegen, wie oft derselbe Code
**innerhalb eines einzelnen Bildes** vorkommt.

| Messung je Bildpaar | 34 gegen 40 | 34 gegen 42 |
|---|---:|---:|
| Veränderte Graupixel | 9 107 | 11 104 |
| Geänderte Feldwerte am selben Ort | 21 862 | 26 465 |
| Vertraute Codes verschwunden | 0 | 879 |
| Vertraute Codes hinzugekommen | 0 | 0 |
| Unvertraute Codes hinzugekommen | 9 | 488 |
| Vertraute Codes mit geänderter Häufigkeit | 1 344 | 3 285 |
| Davon bei Zählung bis zwei unterscheidbar | 470 | 1 662 bis 1 663 |

Bei 34 gegen 40 ändern sich in allen vier Paaren dieselben
470 begrenzten Zähler in derselben Richtung. 123 Muster kommen
zuerst zweimal und dann einmal vor. 347 wechseln von einmal zu
mindestens zweimal. Bei der Umformulierung ergeben sich 1 663
Änderungen für Cfern und 1 662 für die drei anderen Listen.

Die aufgezeichneten Erregungszahlen, Pflichtvergleiche und
Ruhesignale dieses Zweigs stimmen für 34 und 40 paarweise
überein. Bei 42 ändern sich die Messwerte in allen vier Fällen.
Die strenge Filterung lässt in keiner der zwölf Vorschauen
einen Buchstabenvorschlag dieses Zweigs durch. Der Befund
betrifft den Vergleich vertrauter Muster. Ortsgebundene
Sensorwerte und die Gesamtzahl verschiedener aktiver Codes
können die Bilder unterscheiden.

## Kontrolle am Wort

Wir trennen die dunklen Schriftspalten bei einem Abstand
über 14 Pixeln und berücksichtigen sieben Randpixel auf jeder
Seite. Die beiden „first“-Ausschnitte aus 34 und jeweils einer
aus 40 und 42 sind bei jeder Liste als Graubilder und als
8 × 8 Feldwerte identisch. Für „first“ ergeben sich 3 850
Feldpositionen, davon 2 504 mit einem von null verschiedenen
Code. Für „last“ sind es 3 115 und 2 167.

Nach Abzug der beiden „first“-Vorkommen in 34 und von „last“
und „first“ in 40 stimmen die übrigen 422 640 Vorkommen mit
Code ungleich null jeweils vollständig überein. Nehmen wir
bei „last“ den vorhandenen Leerraum bis zur gleichen
Ausschnittbreite wie bei „first“ hinzu, kommen 735 reine
Nullfelder dazu. Jetzt stimmt die gesamte verbleibende
Häufigkeitsverteilung einschließlich der Nullfelder überein.

Damit trifft die in Lean untersuchte Zerlegung in zwei
Wortausschnitte und einen gemeinsamen Rest auf die gezählten
Felder zu. Der Beweis zeigt auch die Grenze der Zählung.
Eine Vertauschung zweier vollständiger Ausschnitte mit
unverändertem Rest erhält alle Häufigkeiten, selbst wenn
sich die geforderte Antwort ändert. Eine Zählung könnte hier
zur Unterscheidung beitragen. Ob das Netz daraus eine passende
Handlung lernt, wurde in H245 nicht geprüft.

## Reproduktion

Die Messung verwendet die geprüften Archive von H242 und H243
ohne weiteren Gastlauf. Ab `research/` mit freiem Ausgabepfad
und dem lokalen Archivverzeichnis in `INTR` genügen diese Befehle.

```sh
python -B -m unittest intrinsic.test_duplicate_fields
OPENBLAS_NUM_THREADS=1 python -B -m intrinsic.duplicate_fields "$INTR"
```

Alle fünf Tests bestanden. Die Datei `H245/results.json`
hat SHA-256 `921d01ef140b6f8fc54079bbda52527d9b34b45b18f36ac83b443470591e63e6`.
Das verwendete `H243/tests/audit.json` hat SHA-256
`486314b6291a6ae94758ffee89de102d7562c708d9cab6a95179781c804cdcdc`.
