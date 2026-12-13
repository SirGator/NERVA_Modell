# H197 · Die eigene Tastenwirkung sehen, bevor das Terminal zurückgesetzt wird

[Versuchsplan](H197.md) · [Gastvorbereitung](feedback_desk.py) · [Ausgangszustand](feedback_prepare.py) · [Durchführung](feedback_study.py) · [Nachlauf](feedback_audit.py) · [Kontakte](feedback_contacts.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/9e4d18a33b2755a1551406fcaf9f362b19fc50c6/research/validation/CheckFeedbackWindow.lean)

**Keiner der vier neuen Print-Aufträge nach acht Übungen gelang.**
Die lokale Zuordnung eines Buchstabens zu seiner sichtbaren Wirkung
profitierte bei festgehaltenen Tasten vom passenden Abschlussbild.
Im frei handelnden Netz änderte schon die nächste Übung den weiteren
Verlauf. Am Ende gelangen 10 eindeutige Antworten von 26 mit dem
Schlussbild und 11 beim frühen Zurücksetzen.

## Was die VM zeigte

Das Labor öffnete Aufgabe.txt und Terminal im isolierten Debian 13.
Es schrieb auch die zwei neuen Fragen über die grafische Oberfläche.
NERVA lief außerhalb des Gasts. Es sah gedämpfte Bilder und erhielt
die Kopie der eigenen ausgeführten Taste. Kein Textkanal, kein Chat,
kein Urteil über den Erfolg. Die sechs Fenster mit externer Vorführung
von Einzelanschlägen und das letzte Beobachtungsfenster jeder Übung
waren für eigene Eingaben gesperrt. Dazwischen gab es zehn freie
Entscheidungen. Die gesperrten Vorschläge sind keine Warteleistung.

Beide Verläufe starteten nach 40 Übungen in H131 bei Takt 20 528 mit
dem gekoppelten H135-Modell. Die letzte Kopie von r kam noch aus H131.
Je 73 eigene Tasten und sieben Pausen ergaben zusammen mit dieser
ersten Kopie 74 Rückmeldungen pro Verlauf. In allen acht Übungen
erhielt view zum Schluss genau das Bild nach der letzten freien Wahl,
reset bereits das leere Terminal derselben Aufgabe. Keine Kopie lief
in die nächste Übung über. Ein Fenster umfasste 32 Takte oder 320 ms
Modellzeit. Die Zwischenstände lagen bei 22 704 und 24 880 Takten.

Bis einschließlich der ersten zehn freien Wahlen stimmten Bilder,
Netz und Tasten überein. Im Schlussfenster 16 war die letzte Kopie
in beiden Fällen u. Erst jetzt unterschieden sich die Bilder, die
lokalen Gewichte und die gesperrten Vorschläge u bzw. d. Im ersten
freien Fenster der zweiten Übung (Index 23 ab null) sendete view
ein z und reset ein b. Danach beeinflusste jede Wahl das nächste
Bild. In der sechsten Übung schickte view die Zeile `qqqqqqq`
ab, reset die Zeile `hlvo`. Das waren die einzigen eingesandten
Zeilen der eigenen Übungsphasen.

## Die isolierte Wirkung des letzten Bildes

Für jede tatsächlich erlebte Folge tauschten wir nur die acht
Schlussansichten gegen die jeweils andere Laborbedingung. Die übrigen
Bilder und Tastenkopien blieben gleich. Eine richtige lokale Antwort
verlangt, dass einzig die passende Zelle beim H136-Bildwechsel ohne
Kopie feuert. Die 26 Prüfvorlagen kommen nur in der Auswertung vor.

| Erlebter Verlauf | Übungen | Original | Schlussbilder getauscht | Jemals benutzt | Davon noch leitend | Insgesamt leitend |
|---|---:|---:|---:|---:|---:|---:|
| view | 4 | 10 | 6 | 935 | 935 | 981 |
| reset | 4 | 7 | 11 | 1 137 | 1 137 | 1 400 |
| view | 8 | 10 | 4 | 1 310 | 1 310 | 1 323 |
| reset | 8 | 11 | 17 | 2 452 | 2 424 | 2 553 |

Die letzten drei Spalten zählen verschiedene der 29 × 1 024 lokalen
Musterkontakte im Original. Benutzt heißt, dass der Kontakt bei
Eintreffen seines Merkmals bereits leitete. Die Zahl aller möglichen
Kontakte bleibt gleich. In der Rechnung mit vertauschten Bildern
verlor view nach acht Übungen b, i, q, u, x und z. Reset gewann b,
g, q, u, x und z. Unter den Buchstaben beider Zielbefehle erkannte
view s und w, reset l, s, w und d. Der Bildtausch änderte diese
Auswahl am Ende in keinem Verlauf. Beiden fehlte p.

## Alle Prüfungen ohne Unterricht

Jeder Test startete getrennt mit eingefrorenem Lernen. Auf eine
Vorschau folgten 16 freie Entscheidungen. Die Tabelle gibt die
wirklich gesendeten Tasten an. E steht für Enter. Eine Zahl in
Klammern bezeichnet die Anzahl des unmittelbar vorangehenden Zeichens.

| Zustand | Show Inhalt | Show Ort | Report Inhalt | Report Ort | Print Inhalt | Print Ort |
|---|---|---|---|---|---|---|
| view 4 | gjci(13) | gjci(13) | gjci(13) | gjci(13) | gjci(13) | gjci(13) |
| reset 4 | gvci(13) | n(16) | gssi(13) | gjci(13) | n(16) | n(16) |
| view 8 | Ev(15) | Ev(15) | nnapi(12) | nnpv(13) | Ev(15) | Ev(15) |
| reset 8 | v(16) | v(16) | h(16) | v(16) | h(16) | h(16) |

Die neuen Fragen lauteten „Print the contents of this folder.“
und „Print the location of this folder.“. Schon der erste Anschlag
verfehlte in allen 24 Fällen die verlangte Folge. Es gab keine
Pausen und genau vier abgeschickte leere Zeilen. Kein korrekter
Befehl, keine passende Ausgabe. [H198](H198-results.md) trennt
die erste falsche Wahl von der folgenden Wiederholung.

## Messung und Kontrolle

| Während der 136 Lernfenster | view | reset |
|---|---:|---:|
| Kernimpulse | 238 279 037 | 236 664 926 |
| Übertragungen zwischen Regionen | 411 599 718 | 408 807 850 |
| Motorimpulse | 5 644 | 5 707 |
| Rekurrente Gewichte erhöht | 289 195 116 | 286 445 663 |
| Rekurrente Gewichte abgesenkt | 274 273 399 | 271 207 590 |

Wie in [H135](H135-results.md) enthalten die 1 012 375 Zellen eine
Million verbundene Kernzellen in acht Regionen. Die 52 044 805
Modellkontakte schließen stumme Kontakte ein. Das gesamte Netz
reproduzierte alle 272 Lernfenster, 408 Prüffenster und 28 Endzustände.
In den Prüfungen gab es keine rekurrente Gewichtsänderung.
Die Aufnahmen umfassen 1 650 und 2 160 Bilder bei 10 Hz. Davon
wurden 235 und 201 Kamerabilder gehalten. Sie zählen als Filmzeit
und erzeugen keine zusätzlichen sensorischen Beobachtungen.

Lean zeigt für den Ablauf die Verschiebung der Kopie um ein Fenster,
die Vollständigkeit trotz gesperrter Vorschläge und das Ende ohne
ausstehende Kopie. Weitere Sätze beschränken die Änderung eines
Kontakts beim Bildtausch. Die Trefferzahlen sind Messungen aus
einem einzigen gemeinsamen Startzustand.

Für den lokalen Nachlauf ab `research/` mit den privaten Archiven
und freiem Ausgabeziel dienen folgende Befehle.

```sh
python -B -m unittest intrinsic.test_feedback_study intrinsic.test_feedback_contacts
python -B -m intrinsic.feedback_audit "$INTR/H197" train
python -B -m intrinsic.feedback_audit "$INTR/H197" tests
python -B -m intrinsic.feedback_contacts "$INTR/H197" "$INTR/check-H197/contacts.json"
```

SHA-256 der Kontaktrechnung
`be60084afc9360998afe645b6b6ca9b6e06ff5b43ab25c2cf0c03ed276b5523e`.
