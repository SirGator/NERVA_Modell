# H230 · Gelernte Bildfolgen setzen auch falsche Anfänge fort

[Plan](H230.md) · [Nachrechnung](optical_successor.py) · [Tests](test_optical_successor.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/32a6182a08398d12d3b31166b045b06a8aeca7e9/research/validation/CheckOpticalSuccessor.lean)

**Nach einem passenden ersten Buchstaben sagte die neue Regel
in beiden Bedingungen dreimal die benötigte zweite Wirkung
voraus.** Bei sichtbarer alter Ausgabe wich das tatsächlich
folgende Bild in allen drei Fällen davon ab. Die Regel lief
ausschließlich in der Nachrechnung und hatte keinen Einfluss
auf die Tasten im Gast.

## Sechs bestätigte Verbindungen

Wir rekonstruierten die 48 Vorführbilder des [H220-Kurses](H220-results.md)
aus [H211](H211-results.md). Die Änderungsmerkmale und die
optischen Antworten vor dem Abzug für die eigene Tastenkopie
stimmten mit dem Kursprotokoll überein. Das erste Bild eröffnete
die Folge. Keine Information über Aufgaben, externe Tasten oder
Erfolge ging in die neuen Kontakte ein.

Jede aktive optische Zelle konnte sich mit jeder Antwort des
Folgebilds verbinden. Bei vollständig leerer Änderungsoptik
war das Ziel Ruhe. Eine sichtbare Änderung ohne erkannte
Wirkung hatte kein Ziel. Nach zweimaligem gemeinsamem Auftreten
war ein Kontakt bestätigt und gesättigt. Im direkten Zeitversatz
entstanden die sechs Verbindungen

- `l → s` und `s → Enter`
- `p → w`, `w → d` und `d → Enter`
- `Enter → Ruhe`

Die Buchstaben benennen die optischen Antworten auf die
sichtbare Wirkung. Die Regel konnte alle bestätigten Nachfolger
zugleich aktivieren.

## Wiedererkennen im Kurs

Nach dem Lernen prüften wir alle drei festen Kontaktmengen
an denselben 47 direkten Übergängen. Eine Übereinstimmung
verlangte exakt die gesamte Antwortmenge des Folgebilds.

| Lernversatz | Lernpaare | Bei aktiver Quelle | Erkannte Wirkung als Ziel | Ruhe als Ziel | Alle Übergänge |
|---|---:|---:|---:|---:|---:|
| Ein Bild | 47 | 28/28 | 20/28 | 8/12 | 35/47 |
| Gleichzeitig | 47 | 0/28 | 0/28 | 0/12 | 7/47 |
| Zwei Bilder | 46 | 8/28 | 0/28 | 8/12 | 15/47 |

Die letzte Spalte enthält in jeder Zeile sieben leere
Vorhersagen bei sichtbaren, unerkannten Wechseln. Auf diese
Wechsel folgten neue Befehlsanfänge. Ohne aktive Quelle konnte
die Regel keinen davon vorhersagen. Auch Ruhe selbst war keine
Quelle für einen weiteren Schritt.

## Zweiter Auftrag im Gast

Für [H227](H227.md) und die zurückgesetzte Ansicht aus
[H223](H223-results.md) prüften wir die erste Tastenwirkung
in Fenster 10 und das tatsächlich folgende Sensorbild in
Fenster 11. Die Nummerierung beginnt bei null.

| Direkter Zeitversatz | Ausgabe bleibt | Gast zurückgesetzt |
|---|---:|---:|
| Vorhersage vorhanden | 5/8 | 6/8 |
| Übereinstimmung mit dem Folgebild | 0/8 | 5/8 |
| Benötigte Fortsetzung bei richtigem Anfang | 3/3 | 3/3 |
| Fortsetzung des falsch begonnenen Befehls | 2/2 | 3/3 |

Bei 18, 19 und 21 passte der Anfang. Erwartet wurden `s`,
`w` und `w`. In H227 sah die Optik anschließend `u`, `u`
und `j`. Nach dem Zurücksetzen trafen alle drei Erwartungen
ein. Beide Zeitkontrollen verfehlten in beiden Bedingungen
alle acht Folgebilder und alle drei benötigten Fortsetzungen.

Bei 22 und 24 sowie nach dem Zurücksetzen auch bei 20 begann
die Eingabe mit `p`, obwohl `ls` verlangt war. Die Regel
ergänzte stets das zu `pwd` gehörende `w`. Bei 22 und 24
nach dem Zurücksetzen passte das sogar zum Folgebild. Für
die übrigen Anfänge `e` und `h` gab es keinen Nachfolger.

Lean zeigt, warum dieselbe optische Quelle allein zwei
unterschiedliche Fortsetzungen nicht jeweils eindeutig
auswählen kann. Ein bestätigter Kontakt bleibt auch bei
widersprechenden Beobachtungen bestehen. Die Ergebnisse
belegen weder eine Korrektur des Anfangs noch das Verständnis
der Aufgabe. Kurs und Gastfolgen waren bereits bekannt.

## Wiederholung

Ab `research/` mit den privaten H211-, H220-, H223- und
H227-Archiven in einer auf 8 GiB begrenzten Prozessgruppe
ohne Swap. Für die Ergebnisdatei einen freien Pfad verwenden.

```sh
python -B -m unittest intrinsic.test_optical_successor
python -B -m intrinsic.optical_successor "$INTR" "$INTR/setup-H230/results.json"
```

SHA-256 der Auswertung
`e1c74d85def5f75a767c76284ade00599526b5e9206b8dd353753f23806b3268`.
