# H195 · Zusätzliche Festigung verzögert die Korrektur

[Vorab festgelegter Vergleich](H195.md) · [Berechnung](positive_contact.py) · [Tests](test_positive_contact.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/f24ccddc2e51cba3da0c3177356c337cbcbf2239/research/validation/CheckPositiveContact.lean) · [Bildzeitpunkt](H193-results.md)

**Eine positive Zusatzfestigung veränderte die Gewichte, aber
keinen der Buchstabentreffer in den vier Vergleichen.** Bei einem
gezielt erzeugten Wechsel zwischen zwei Zeichen brauchte die Zelle
in 644 von 650 Fällen eine weitere Beobachtung, um nur noch auf
das neue Zeichen anzusprechen. In nur sechs Fällen blieb sie durch
die Festigung nach zwei abweichenden Beobachtungen allein für das
alte Zeichen ansprechbar.

## Welche Erfahrung wurde bestätigt?

Wir variierten nur die Lernregel der lokalen visuellen Kontakte.
Jede Bahn empfängt die Kopie der zugehörigen eigenen Taste. Tritt
dabei ein Bildmuster auf, bildet der beteiligte Kontakt eine Spur.
Bei einem erneuten gemeinsamen Auftreten im nächsten oder übernächsten
Fenster wächst das Gewicht zusätzlich um eins, bis höchstens vier.
Der zweite Treffer muss die Spur schon vorfinden. Ein einzelner
Treffer kann sich daher nicht selbst bestätigen.

Das Modell erhält keine Information über den Erfolg oder die Herkunft
eines Bildwechsels. Ohne eigene Taste nimmt die Spur ab, die Gewichte
bleiben unverändert. Der ursprüngliche lokale Abbau bei einer eigenen
Taste ohne das bisherige Bildmuster bleibt in beiden Bedingungen
erhalten. Es gibt keine externe Strafe, kein Urteil über den Auftrag
und keine Auswertung der Antwort im Lernweg. Die Zeitkonstante ist
eine Versuchsentscheidung.

## Gemessene Lernfolgen aus der VM

Wir spielten die aufgezeichneten Bilder und eigenen Tastenkopien
aus H135 an den visuellen Kontakten erneut ab. „Früher“ verwendet
die zusätzlich aufgezeichnete tatsächliche Tastenwirkung **vor**
dem Wechsel der Aufgabe wie in H193. Die unveränderte Rechnung
reproduzierte für alle vier Bedingungen das Ergebnis aus H193
einschließlich der Antriebe und leitenden Kontaktzahlen.

| Verlauf und Bild | Gemeinsame Wiederholungen mit Spur | Davon zusätzlicher Schritt trotz Obergrenze | Andere Endgewichte | Zusätzlich leitend am Ende | Eindeutig richtig Basis → Zusatz |
|---|---:|---:|---:|---:|---:|
| C ursprünglich | 3997 | 739 | 69 | 0 | 9 → 9 |
| C früher | 4150 | 751 | 81 | 0 | 14 → 14 |
| M ursprünglich | 451 | 346 | 210 | 16 | 21 → 21 |
| M früher | 451 | 346 | 181 | 0 | 23 → 23 |

Die ersten beiden Zahlenspalten zählen Ereignisse an einzelnen
Kontakten. Die nächsten beiden zählen verschiedene Kontakte am Ende.
Wir prüften jeweils alle 26 Kleinbuchstaben. Kein Treffer ging verloren,
keiner kam hinzu. In drei Bedingungen stimmten sogar zu jedem Zeitpunkt
alle leitenden Verbindungen mit der Kontrolle überein. Das erklärt sich
aus der Leitung ab Gewicht eins. Mehr Gewicht an einem schon leitenden
Kontakt hat erst dann eine Wirkung, wenn er sonst verstummen würde.

In M mit dem ursprünglichen Bild blieben 16 weitere passende Kontakte
für f leitend. Dadurch stieg der Antrieb von −3932 auf −3676. Alle
84 passenden Muster waren jetzt vorhanden, daneben 235 unpassende.
Zum Feuern wären acht Einheiten nötig gewesen.

## Wann hilft das Behalten einer früheren Erfahrung?

Für diese Kontrollrechnung kombinierten wir die tatsächlichen
Bildmuster aus H136 in synthetischer Reihenfolge. Eine einzelne,
anfangs unbelegte Bahn erlebte mit ihrer Tastenkopie zweimal das
alte Muster und anschließend viermal ein neues. Die 26 × 25
geordneten Paare decken alle verschiedenen Kleinbuchstaben ab.
Sie sind keine 650 unabhängigen Versuchspersonen. Die Auswertung
fragte jeweils beide Muster getrennt bei unverändertem Gewicht ab.

| Nach so vielen neuen Beobachtungen | Basis nur alt | Basis nur neu | Zusatz nur alt | Zusatz nur neu | Zusatz beide | Zusatz keines |
|---|---:|---:|---:|---:|---:|---:|
| 0 | 650 | 0 | 650 | 0 | 0 | 0 |
| 1 | 6 | 6 | 6 | 6 | 2 | 636 |
| 2 | 0 | 650 | 6 | 6 | 2 | 636 |
| 3 | 0 | 650 | 0 | 650 | 0 | 0 |
| 4 | 0 | 650 | 0 | 650 | 0 | 0 |

Bei h und n in beiden Richtungen sprach die Bahn nach der ersten
Änderung auf beide Muster an. Diese Fälle zählen bei der Korrektur
erst, wenn die alte Antwort verschwindet. Nach zwei abweichenden
Beobachtungen war in 636 Fällen keine der beiden Zuordnungen
nutzbar. Ein höheres Kontaktgewicht allein ist daher ein schwaches
Maß für den Erhalt abrufbaren Wissens.

Zwei leere Fenster zwischen den beiden alten Beobachtungen ließen
die Spur ablaufen. Dann stimmten bei allen 650 Paaren die Antriebe
beider Regeln zu allen fünf Messzeitpunkten überein.

## Was Lean absichert

- Nur ein aktueller gemeinsamer Treffer mit vorheriger positiver Spur
  und Gewicht unter drei kann zusätzliches Wachstum auslösen.
  Die Spur reicht genau zwei Schritte zurück. Für beliebig lange
  Folgen bleiben das Gewicht zwischen null und vier und die Spur
  zwischen null und zwei.
- Bei identischer Eingabefolge bleibt jedes Gewicht mindestens so
  hoch wie in der Kontrolle. Nach zweimal U und zweimal X leiten
  in der Kontrolle die Kontakte von X, mit Zusatz die von U ∪ X.
  Das gilt auch bei überlappenden Mustern. Vier zusätzliche Kontakte
  reichen bei 64 passenden Mustern, um den Antrieb von 64 auf null
  zu senken.
- Das dritte X beseitigt im Versuch diesen Unterschied. Allgemeiner
  löschen vier eigene Kopien ohne das zugehörige Muster jeden gültigen
  Zustand dieses Kontakts. Bloßes Warten löscht sein Gewicht nicht.

## Grenze des Bestätigungssignals

Die gleiche Bildfolge kann eine echte Änderung oder eine vorübergehende
Störung darstellen. Die lokale Regel erhält in beiden Deutungen
denselben Eingang. Auch eine wiederholt irreführende Rückmeldung
erfüllt ihre Bedingung. Ein Schutz vor Manipulation folgt daraus
nicht. Die Regel behandelt nur die Wirkung einer eigenen Taste.
Für die in [H194](H194-results.md) beobachtete Unterdrückung einer
verfügbaren Taste gibt es hier keine eigene Spur.

Die Grundregel bleibt die Kontrolle für weitere Versuche. Die
Zusatzfestigung wird nach diesem Ergebnis nicht standardmäßig im
Gastbetrieb aktiviert. Die Nachrechnung erzeugte keine Gasttasten.
Die Motorik, das Interesse und die langfristige Exploration des
Gesamtnetzes wurden hier nicht gemessen.

## Wiederholung

Die private Archivstruktur enthält H135, H136 und die versiegelte
Ausgabe von H193. Für die Ergebnisdatei einen neuen Pfad verwenden.

```bash
python -B -m unittest intrinsic.test_positive_contact
python -B -m intrinsic.positive_contact "$INTR" "$INTR/setup-H195/positive.json"
```

SHA-256 von `positive.json`
`e527e18c6a73c5306576e9e7cf8096b69d2b8d00a546d2779ee92a910b604389`.
