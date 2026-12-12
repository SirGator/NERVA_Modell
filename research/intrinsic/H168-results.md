# H168 · Von der lokalen Rate zur ersten freien Wahl

[Plan](H168.md) · [Rechnung](rate_profiles.py) · [Tests](test_rate_profiles.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/1b9b75d7109cc3a77a0745493ff15ac4cd57f854/research/validation/CheckRateProfiles.lean) · [Wiederholung](H166-reproduction.md)

## Wie lässt sich eine Zelle von den übrigen trennen?

[H160](H160-results.md) hatte bei einem früheren Versuch alle
29 lokalen Ströme auf einmal ausgetauscht. Hier prüfen wir,
welche Rolle allein die Zelle des sichtbaren Buchstabens während
der Vorlage spielt. Nur die Auswertung kennt diesen Buchstaben.
Der Motor erhält wie im Original seine lokalen Impulse und die
Ankünfte aus dem Kern. Wir halten für jeden H166-Anfang diese
Ankünfte, die Startzustände und das Ausbleiben eigener Rückmeldung
bis zur ersten freien Wahl fest.

In jedem der drei Fenster gibt es zwei mögliche Raten pro Zelle.
Das ergibt 2⁸⁷ Belegungen. Die Motoren entwickeln sich bis zur
Auslesung getrennt. Deshalb genügen pro Versuch acht Rechnungen
für die acht zeitlichen Verläufe einer Zelle. Wir entnehmen
für jede der 29 Zellen aus diesen acht Rechnungen die jeweils
passende Spalte. Die Auswahl der Taste erfolgt aus dem gemeinsamen
Impulsmuster aller 29 Zellen.

Lean beweist die Gleichheit der spaltenweisen Rekonstruktion unter
diesen Voraussetzungen. Der Beweis erfasst auch die Ordnung der
Ränge nach Impulszahl, Zeitpunkt des ersten Impulses und Zahl
der Ankünfte aus dem Kern. Bei gleichem Spitzenrang oder ohne
Motorimpuls bleibt die Ausgabe leer. Für jede vorgegebene Rate
an einer Zelle bleiben 2⁸⁶ Belegungen übrig. Wir zählen die eindeutigen
Gewinner durch ein Produkt über die jeweils schwächeren Alternativen
an den anderen Zellen. Dadurch entfällt das einzelne Durchspielen
aller Belegungen.

## Gemessene Entscheidungen und Gegenprobe

Die Rekonstruktion aus den acht Profilen lieferte in allen
288 Fenstern die ursprünglichen Impulszüge, Ströme und Ladungen
sowie die gesperrten Vorschläge und die erste freie Wahl. Der
unveränderte vollständige Simulator hatte zuvor sämtliche 576
Fenster und 96 Endzustände im H166-Nachlauf bestätigt.

**Bei allen 96 Anfängen bestimmte die Abklingrate einer einzigen
Zelle im zweiten Fenster die erste freie Wahl.** Hielten wir
die Rate der Vorlagenzelle bei sichtbarem Buchstaben langsam,
ergaben sämtliche 2⁸⁶ Belegungen eine Kopie. War sie schnell,
blieben sämtliche Belegungen ohne Motorimpuls. Es gab in dieser
Rechnung keinen Gleichstand an der Spitze.

| Im Gast zuerst | Fälle | Nur diese Rate in der Nachrechnung gewechselt |
|---|---:|---|
| w | 5 | 5 Pausen |
| x | 5 | 5 Pausen |
| Pause bei w | 43 | 43 Mal w |
| Pause bei x | 43 | 43 Mal x |

Das deckt sich mit der im Gast gemessenen Restladung zu Beginn
des ersten freien Fensters. In zehn Fällen betrug sie 40 209,
in den übrigen 86 Fällen 1 041. Zu den 86 Fällen gehören alle
48 Versuche mit neuer Satzstellung. Die [Ablesung aus der
Vorschau](H167-results.md) führte dort jedes Mal zur schnellen
Abnahme.

## Wie weit reicht die Aussage?

Wir änderten nur die Rechnung im archivierten Motorteil. Wir
übertrugen keine der alternativen Tasten in den Gast. Die erste
Wahl hängt hier außerdem von einer bereits kopierbaren Vorlage,
dem zugehörigen lokalen Impuls und den jeweiligen Ankünften aus
dem Kern ab. Ein anderer Buchstabe, ein anderer Motoranfang oder
eine andere Bildfolge kann den Befund ändern. Die Rechnung
beweist weder eine alleinige Funktion dieser Zelle für das Lesen
noch die Erreichbarkeit aller Belegungen aus tatsächlichen Bildern.

Die Daten zur Nachprüfung enthalten alle acht Ränge je Motor,
das Originalprofil und die Anzahlen der Belegungen mit jeder Taste,
fehlender Aktivität oder Gleichstand. Die Datei
`setup-H166/profiles.json` hat SHA-256
`9c2be3126f1870b17f50690562789c0d916822f9dbd3fbf7c7b508ed41218df6`.
