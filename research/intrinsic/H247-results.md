# H247 · Eine zweite Beobachtung im selben Bild verhindert drei falsche Vorschläge

[Plan](H247.md) · [Berechnung](https://github.com/SirGator/NERVA_Modell/blob/140fc2c62d5d4eb0fc425941e8ae6be7ab4653f6/research/intrinsic/order_contacts.py) · [Tests](test_order_contacts.py) · [Lean zu Schwellen](https://github.com/SirGator/NERVA_Math/blob/b599dcf3f46b5a450e3726548f753b18315b2647/research/validation/CheckGatedTolerance.lean) · [Lean zur Reihenfolge](https://github.com/SirGator/NERVA_Math/blob/4013256f6d6fae5449d2822f0accd1481042ced5/research/validation/CheckFieldOrder.lean)

**Bei der bisher geprüften Toleranz acht blieben alle acht
passenden Anfangsvorschläge aus H242 erhalten. Bei Afern,
Bfern und Cfern entstand ebenfalls der richtige Vorschlag.
Auf die Frage nach dem letzten Buchstaben verschwanden
alle drei falschen Anfangsvorschläge. Keine Endfrage wurde
dadurch gelöst.** Dieser Befund gilt für den zusätzlichen
Eingang bei einer zweiten Musterstelle im selben Bild.

Das ist eine Nachrechnung des erregenden Bildwegs vor
Hemmung und Motorwahl. Alle anderen Netzwege bleiben
außerhalb dieser Rechnung. [H244](H244-results.md) zeigte
bereits, dass ein richtiger Vorschlag im Gast unterdrückt
werden kann und auch ohne Vorschlag eine Taste möglich ist.

## Vergleich mit demselben optischen Unterricht

Wir haben für jede Variante alle 48 Lernschritte aus
[H239](H239-results.md) in derselben Reihenfolge ausgewertet.
Die Referenz reproduzierte alle 24 056 Eingangs- und 90 705
Kontaktzähler des erregenden Wegs, seine 89 188 geforderten
Muster über alle Ausgangsbahnen und die Schwellen in allen
24 H242- und H243-Prüfbildern. Die Zahlen in den letzten vier
Spalten betreffen jeweils Toleranz acht.

| Eingänge | Verschiedene Muster | Bestätigte Kontakte | H242 richtig | H243 A–C richtig | Desktop richtig | H243 falsche Vorschläge bei Endfragen |
|---|---:|---:|---:|---:|---:|---:|
| Einzeln | 24 056 | 90 705 | 8/8 | 3/3 | 0/1 | 3/4 |
| Einzeln und zweites Vorkommen | 32 508 | 124 113 | 8/8 | 3/3 | 0/1 | 0/4 |
| Gerichtet, Abstand 32 | 56 964 | 212 010 | 8/8 | 3/3 | 0/1 | 3/4 |
| Gerichtet, Abstand 128 | 57 100 | 214 634 | 4/8 | 1/3 | 0/1 | 0/4 |
| Ungerichtet, Abstand 128 | 49 035 | 182 675 | 8/8 | 3/3 | 0/1 | 0/4 |

Bei der strengen ursprünglichen Toleranz null sinken die
H242-Treffer mit dem zweiten Vorkommen auf 5/8, mit jeder
Paarvariante auf 4/8. Die Referenz behält 8/8. Die zusätzliche
Unterscheidbarkeit hat also Kosten. Die gleiche absolute
Toleranz entspricht je nach Zahl der Kontakte unterschiedlich
großen Anteilen. Die Kontaktzahlen bezeichnen ausschließlich
den untersuchten Zusatzweg.

## Wie weit sich die Bedingungen gemeinsam erfüllen lassen

Wir verlangen genau den passenden Anfangsvorschlag in allen
acht Bildern aus H242 und den jeweils angegebenen neuen
Bildern aus H243. In den zugehörigen H243-Endfragen darf
keine der gelernten Bahnen feuern. Das ergibt über alle
nichtnegativen ganzzahligen Toleranzen folgende Intervalle
einschließlich beider Grenzen.

| Eingänge | A bis C plus H242 | Zusätzlich Desktop vor Dfern |
|---|---:|---:|
| Einzeln | kein Wert | kein Wert |
| Einzeln und zweites Vorkommen | 7 bis 120 | 9 bis 120 |
| Gerichtet, Abstand 32 | kein Wert | kein Wert |
| Gerichtet, Abstand 128 | 10 bis 263 | kein Wert |
| Ungerichtet, Abstand 128 | 7 bis 263 | kein Wert |

Die zweite Stelle erzeugt einen eigenen Eingang. Damit
bleibt der Unterschied zwischen einem und mehreren Vorkommen
eines vertrauten Musters erhalten. In A bis D erfordert der
passende Anfang die Toleranzen 6, 7, 6 und 9. Beim Wechsel
zur Endfrage braucht der erste beliebige Vorschlag nun 129,
125, 127 und 132. Ab 121 erscheint in H242 bereits eine
konkurrierende Bahn. Diese Grenzen sind nachträglich
bestimmt und noch keine unabhängig geprüfte Parameterwahl.

Bei D steht Desktop vor Dfern. Die beiden Varianten mit
Abstand 128 bräuchten für das dortige d mindestens 623
beziehungsweise 616 Einheiten. Schon ab 264 konkurriert
ein falscher Ausgang in den früheren Bildern. Die Position
der beiden Namen im Terminal hat sich mit der Sortierung
geändert. Gerade diese Bedingung zeigt, wie empfindlich
die Paarmerkmale sein können.

## Wo die Unterscheidung scheitert

Bei der umformulierten Frage und bei fehlender Liste ergibt
keine Variante mit Toleranz acht einen Vorschlag. Das gilt
auch für alle acht H237-Ansichten. Bei der Vertauschung von
„first“ und „last“ in [H246](H246-results.md) haben die
Einzelmuster, die begrenzte Zählung und die gerichteten Paare
mit Abstand 32 exakt gleiche Schwellen je Ausgang. Bei den
Paaren mit Abstand 128 unterscheiden sich die Schwellen.
So beträgt das Minimum in den beiden Listenbildern für
gerichtete Paare 6 765 und 7 153. Keine dieser Messungen
zeigt, dass die Wörter den richtigen Objekten zugeordnet
wurden. Der verwendete Unterricht hat in diesem Weg nur
die vier Buchstaben a, b, c und d bestätigt. Damit fehlen
bereits die für diese beiden Fragen nötigen Ausgänge v und p.

Der nächste Test braucht gezeigte Wirkungen für beide
Zielpositionen und unterschiedliche sichtbare Namen am
Anfang und Ende der Liste. Für die spätere Prüfung müssen
Wörter, Positionen und geforderte Zeichen neu kombiniert
werden. Nur die Unterdrückung einer Antwort wäre dabei
kein Erfolg.

## Reproduktion

Die folgende Nachrechnung benötigt die geprüften Archive.
Die Zuordnung der Aufgaben erfolgt ausschließlich bei der
Auswertung. Sie verändert keinen gespeicherten Zustand.

```sh
python -B -m unittest intrinsic.test_order_contacts
OPENBLAS_NUM_THREADS=1 python -B -m intrinsic.order_contacts "$INTR"
```

SHA-256 der lokalen Auswertung
`0303ed31c91483911c2a487efdcc2ab9350b0393d0c2d88cb714d1c013b5090e`.
