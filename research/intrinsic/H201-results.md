# H201 · Eine erste Erfahrung vorläufig abrufen

[Versuchsplan](H201.md) · [Berechnung](provisional_contact.py) · [Tests](test_provisional_contact.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/281a60ede2a75d2f7d2a7de8a8bbfd8519e1c194/research/validation/CheckProvisionalContact.lean)

**Über die vier aufgezeichneten Lernverläufe ergab die vorläufige
Leitung nach acht Übungen 66 von 104 eindeutigen Antworten. Die
Grundregel erreichte 60, die strenge Bestätigung aus H200 nur 37.
Keiner der sechs hinzugekommenen Buchstaben gehörte zu den beiden
gesuchten Terminalbefehlen.**

## Was vorläufig heißt

Eine lokale Zelle prüft vor der Gewichtsänderung, ob mindestens
einer ihrer eigenen 1 024 Musterkontakte bereits Gewicht zwei
erreicht hat. Solange alle darunter liegen, leitet nach einer eigenen
Tastenkopie jeder positive Kontakt. Sonst greift die Schalthysterese
aus [H200](H200-results.md). Bei Gewicht eins bleibt dann der vorige
Schaltzustand erhalten. Die Zelle prüft die Bedingung jedes Mal neu.
Die Gewichte ändern sich bei allen drei Vergleichsregeln gleich.
Ein externer Beobachter entscheidet zu keinem Zeitpunkt über die
Bestätigung. Die Regel kann auch auf eine Störung ansprechen.

## Was an den aufgezeichneten Erfahrungen messbar ist

Die Nachrechnung bestätigte zunächst H200 an sämtlichen 544 Fenstern
und acht gespeicherten Zuständen der lokalen Bahnen. Die Spalten
zählen für jede Regel die richtigen Einzelantworten auf 26
H136-Bildwechsel nach vier und acht Übungen. In allen übrigen
Prüfungen blieb die vorläufige Variante stumm.

| Verlauf | Grundregel | Strenge Bestätigung | Vorläufig | Schritte vorläufig / mit Hysterese bis Übung 8 |
|---|---:|---:|---:|---:|
| [H197](H197-results.md) view | 10 → 10 | 4 → 6 | 10 → 10 | 20 / 54 |
| H197 reset | 7 → 11 | 3 → 5 | 10 → 16 | 26 / 48 |
| [H199](H199-results.md) view | 13 → 21 | 5 → 13 | 13 → 21 | 40 / 27 |
| H199 reset | 15 → 18 | 7 → 13 | 15 → 19 | 41 / 28 |

Die letzte Spalte zählt Aktualisierungen bei tatsächlicher Kopie
einschließlich der ankommenden Kopie aus H131. Bei sichtbarem
Abschlussbild änderte sich die Auswahl der richtigen Antworten
gegenüber der Grundregel überhaupt nicht. Beim frühen Zurücksetzen
gewann H197 nach vier Übungen b, u und z, nach acht b, q, u, x und z.
H199 gewann nach acht Übungen t. Kein Basistreffer ging verloren.
Die Zuordnungen für l, s, p, w und d blieben an allen acht
Messpunkten gleich.

Die vier Verläufe teilen einen Anfangszustand. Ihre Tasten und
Bildwechsel waren in der Nachrechnung fest. Die vorläufige Leitung
hat in diesen Versuchen keine Taste an Debian gesendet. Die Wirkung
auf eine später frei gewählte Folge ist offen.

## Schutz, Wechsel und eine Störquelle

Die synthetischen Kontrollen verwenden dieselben H136-Muster in
unterschiedlicher Reihenfolge an einer anfangs leeren Zelle. Eine
einzige Beobachtung von A genügte bei 26/26 Buchstaben zur späteren
Antwort auf A. Bei den 650 geordneten Paaren antwortete die Zelle
nach A A B immer nur auf A und nach A A B B immer nur auf B.
Nach A A B A B A blieb in allen Paaren A abrufbar.

Bei A B A B reagierte sie 642-mal auf keines der beiden Muster,
je dreimal nur auf A oder nur auf B und zweimal auf beide. Alle
650 Paare der Aufzeichnung teilten 57 bis 96 Merkmale. Die geplante
Gruppe ohne gemeinsame Merkmale war leer. Bei zwei künstlichen
Mengen mit je 64 disjunkten Merkmalen blieb nur B abrufbar. Ein
einziges gemeinsames Merkmal brachte beide Antworten zum Verstummen.

Lean beweist die zugrunde liegende Unterscheidung. Nach A B A B
leitet bei Überschneidung genau der gemeinsame Teil, sonst B.
Der Schutz nach A A B setzt ein nichtleeres A voraus. Für die
Folge A A B B gilt die Aussage ohne diese Einschränkung.

Ein Gegenbeispiel betrifft ein neues Merkmal C. Dreimal sah die
Zelle zuerst einzelne Merkmale in der Reihenfolge A A B. Dann
konnte C mit Gewicht eins sofort leiten. Ergänzte man bei A A B
stets dasselbe vierte Merkmal, blieb C bei gleicher neuer Erfahrung
und demselben Gewicht stumm. Die Bestätigung gilt für die eigene
Zelle, ein anderer Eingang derselben Zelle kann also die Aufnahme
verhindern. [H202](H202.md) prüft gezielt falsche Bestätigungen
an bereits gelernten Kontakten.

## Nachprüfung

Ab `research/` mit den privaten H200-Eingaben, der geprüften
H200-Auswertung und freiem Ausgabepfad

```sh
python -B -m unittest intrinsic.test_provisional_contact
python -B -m intrinsic.provisional_contact "$INTR" "$INTR/setup-H201/results.json"
```

SHA-256 der Auswertung
`e07dfcb93e55dcd60da6e85990be9c74ac4f9c09faa767f53b58ba791101f8b1`.
