# H148 · Die gemischte Kontrolle trifft genauso oft

[Plan](H148.md) · [Berechnung](dendrite.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/3bbbbca589cc43a97e17e0a465bd1ac3a05de086/research/validation/CheckDendriticCovariance.lean)

Wir haben dieselben 54 Testanfänge aus [H145](H145-results.md)
mit vier lokalen Zuständen nachgerechnet. Die ersten 162
Entscheidungen der unveränderten Variante, die Impulse, die
Ladungen und die Motorströme stimmen mit dem Original überein.
Für die drei neuen Varianten lernten nur die lokalen Zähler
aus je 96 kombinierten Sensorbildern. Jeder Nachlauf endete
mit der ersten freien Entscheidung. Es gab keine neue Bedienung
der VM und keine Übernahme eines nachgerechneten Zustands.

| Vorführung | Taste wie Vorlage bei A | Stille bei B | Beides für dieselbe Vorlage | Umgekehrt |
|---|---:|---:|---:|---:|
| Unverändert | 8/26 | 17/26 | 0/26 | 0/26 |
| Passend | 8/26 | 25/26 | 8/26 | 0/26 |
| Verkehrt | 0/26 | 17/26 | 0/26 | 8/26 |
| Gemischt | 8/26 | 25/26 | 8/26 | 0/26 |

Bei H blieb in beiden Anweisungen die Rücktaste erhalten.
Die leere Kontrolle blieb durchweg still. Die acht
umschaltbaren Buchstaben sind B K N P Q W X Z. Die letzten
vier wurden hier nie vorgeführt, waren aber bereits in H145
abrufbar. Die 26 Vorlagen teilen sich dasselbe Netz und
denselben Bildschirmaufbau.

## Woher kommt der Erfolg bei gemischten Vorführungen?

84 der 4096 Helligkeiten änderten sich. Je 1260 von
118784 Kontakten hatten einen von null verschiedenen
zentrierten Koeffizienten. Eine zweite Rechnung mit der
gesamten Bildfolge bestätigte alle Koeffizienten.

Für die Zelle B ergibt sich folgende nachträgliche Zerlegung
der Erregungssumme bei A abzüglich der Summe bei B.

| Vorführung | Auftragsbeginn | Vorlage und Löschung | Zweite Anzeige | Zweite Löschung | Letztes Leerbild | Summe |
|---|---:|---:|---:|---:|---:|---:|
| Passend | 94 | 0 | 664 | 400 | 0 | 1158 |
| Verkehrt | 94 | 0 | −664 | −400 | 0 | −970 |
| Gemischt | 94 | 0 | 0 | 0 | 0 | 94 |

In der gemischten Gruppe bleibt die Differenz ausschließlich
beim Auftragsbeginn übrig. Das Vorzeichen reicht schon zum
Umschalten. Beim Bild der Vorlage B unter A beträgt der
Ablesewert dort 857436984 gegenüber 9243867960 bei passender
Vorführung. Beide wählen dieselbe Abklingzeit. Für die Zelle W
beträgt der Beitrag des Auftragsbeginns 96. Diese Zerlegung
betrifft die Eingangsaktivität. Die wechselnde Helligkeit
der Eingabezeile geht zusätzlich in die Ablesung ein.

Die Umkehr zeigt eine Wirkung der Vorführung. Der Vergleich
mit der gemischten Kontrolle lässt keinen Vorteil durch
passenden Unterricht erkennen. Als Nächstes sollen beide
Auftragsreihenfolgen und neue gleich lange Formulierungen
in der echten VM geprüft werden.

## Reproduktion

Mit dem versiegelten H145-Archiv und dem Motorprüfer in
dessen Nachbarverzeichnis setup-H144 aus research aufrufen.

    python -B -m intrinsic.dendrite /privat/H145 /privat/H148.json

H145-Manifest im Versuch

    ac540a57cc89779fe3a8bad3fd47346d0bd64a7198c0b7a0592c7ca8f3c04427
