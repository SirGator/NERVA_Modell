# H248 · Was das Netz während der Demonstration speicherte

[Versuchsplan](H248.md) · [Lehrfilm im Gast](role_desk.py) · [Lernmechanismus](role_build.py) · [Prüfung](role_course.py) · [Quellstand](https://github.com/SirGator/NERVA_Modell/tree/c7262fc9ddb6dedec1d6673d33ba093984ef1815/research/intrinsic)

**Am Ende des Unterrichts waren acht Kontakte für
Buchstaben und acht für die unmittelbar folgende Ruhe
bestätigt.** Alle Tastendrücke im Lehrfilm stammen aus dem
Labor. Das Netz war während des Unterrichts von der Tastatur
getrennt. Seine Anwendung auf neue Ordner prüft [H249](H249.md).

## Was im Gast zu sehen war

| Erster und letzter Ordner | Erste Frage und gezeigte Taste | Zweite Frage und gezeigte Taste |
|---|---|---|
| Arenx und Xvale | 38 → x | 40 → x |
| Areny und Xvale | 40 → y | 38 → x |
| Arenx und Yvale | 40 → x | 38 → y |
| Areny und Yvale | 38 → y | 40 → y |

Frage 38 verlangt den ersten Buchstaben des letzten Namens,
Frage 40 den letzten Buchstaben des ersten Namens. Die
sichtbaren Fragen stammen aus H237. Alle acht ursprünglichen
Einträge stehen zwischen den neuen Namen. Das Labor prüfte die
Buchstaben in der Eingabezeile gegen das unabhängig angezeigte
Alphabet aus H136. Nach Thunar unterschied sich die Fensterleiste
in 269 Pixeln vom anfänglichen Desktop. Die vier vorbereiteten
Ausgangsbilder stimmten miteinander vollständig überein.

Die vorhandene optische Erkennung ordnete jede der acht
sichtbaren Tastenwirkungen in beiden Durchgängen dem passenden
Ausgang zu. Die externen Tasten wurden nicht als eigene
Tastenkopien übergeben. Weder Fragekennungen noch erwartete
Antworten gelangten als Lernsignal zum Netz. Das Labor wählte
die gezeigten Bildzeitpunkte. Eine selbstständige Auswahl der
Lerninhalte ist damit nicht geprüft.

## Wie die Kontakte entstehen

Ausgangspunkt ist der vollständige Lernstand von [H242](H242-results.md)
mit einer Million Kernzellen. Der neue Weg verwendet die
bisherige Dunkelschwelle 71 auf der Summe der drei gedämpften
Farbkanäle. Jeder Ort behält seinen eigenen Eingang. Die
optische Antwort eines vorhandenen Ausgangs oder das Ausbleiben
einer gemessenen Bildänderung ermöglicht die Zuordnung zum
unmittelbar vorausgehenden Bild. Für jede verschiedene solche
Ansicht entsteht eine eigene Einheit. Sie speichert ihre
Eingänge verlustfrei als Unterschiede zu einer Referenzansicht.
Nur an Orten, die zwischen diesen Ansichten beide Zustände
annehmen, wird die Übereinstimmung beim Abruf verlangt.

Der erste gemeinsame Auftritt erzeugt einen vorläufigen
Kontakt zum beobachteten Ausgang. Der zweite bestätigt ihn.
Eine Einheit kann mehrere Ausgänge bestätigen. Die Schaltung
enthält keine bevorzugten Bildschirmbereiche oder Wortgrenzen.
Ihre vollständige Prüfung der wechselnden Bildstellen ist
eine konstruierte lokale Lernregel. Sie kann ganze Ansichten
wiedererkennen und ist anfällig für Lageänderungen.
Der Versuch begrenzt das Wachstum auf 32 Einheiten und
240 000 gespeicherte Abweichungen. Bei Überschreitung bricht
der Beobachter ab. Die Langzeitskalierung ist offen.

| Messung | Erste 24 Ansichten | Zweite 24 Ansichten |
|---|---:|---:|
| Passende Einheit vor der Aktualisierung | 5 | 24 |
| Gewichtsschritte | 16 | 16 |
| Einheiten am Ende | 16 | 16 |
| Wechselnde Stellen am Ende | 3 676 | 3 676 |
| Bestätigte Ausgangskontakte am Ende | 0 | 16 |
| Eigene Vorschläge des neuen Wegs vor der Aktualisierung | 0 | 0 |

Die Auslese erfolgt vor jedem Lernschritt. Das Wiedererscheinen
einer Ansicht im zweiten Durchgang bestätigt erst den Kontakt.
Auch ein passendes Bild ist daher noch keine erfolgreiche Wahl.

## Warum zwei Fragen allein keine Rollen beweisen

[Lean zur vollständigen Kreuzung](https://github.com/SirGator/NERVA_Math/blob/8053a607194311fcd3db5de3c9b6700bdd3a74d7/research/validation/CheckCrossedRoles.lean)
beweist für die acht Fälle maximal 4/8 bei Verwendung allein
der Frage und höchstens 6/8 beim Ignorieren der Frage oder
einer der zwei Zeichenstellen. Eine einzelne Schwelle auf der
Summe eines Fragewerts und eines beliebigen Listenwerts erlaubt
höchstens 7/8. Unter den dort angegebenen Voraussetzungen
trennen auch Vereinigung und Schnitt isolierter Merkmale die
beiden Ausgänge nicht. Gemeinsame Aktivierung kann genügen.

[Lean zum Vergleich wechselnder Stellen](https://github.com/SirGator/NERVA_Math/blob/8053a607194311fcd3db5de3c9b6700bdd3a74d7/research/validation/CheckVariableContacts.lean)
zeigt, warum eine feste Maske am Ende des Kurses die
Unterscheidbarkeit seiner Bilder erhält. Neue Unterschiede
an bisher konstanten Stellen können vollständig verloren
gehen. Ein Gegenbeispiel liefert dadurch sogar ausschließlich
die falsche Antwort. Die Maske wird während der Entwicklung
aufgebaut. Der Beweis über den abgeschlossenen Bildsatz
belegt keine unveränderte Auslese während dieses Aufbaus.

## Reproduktion

Der Gastfilm enthält 1 316 Bilder in 131,6 Sekunden mit
19 Wiederholungen. Im zweiten Durchgang werden dieselben
24 Messbilder erneut gezeigt. Die Fortsetzung nach einem
Neustart bei Schritt 24 reproduzierte alle 48 Netzantworten
und den Endzustand bytegenau. Der H242-Beobachter ohne den
neuen Weg erhielt denselben Bildstrom. Alle bisherigen
Netzfelder sowie der gesamte bisherige Zustand einschließlich
der Kernzellen blieben im Vergleich gleich. Die neue Messung
und ihre gespeicherten Kontakte sind davon ausgenommen.
Eine unabhängige Rechnung aus vollständigen binären Bildern
prüfte die Abweichungslisten, Zähler und Lesesignale.
Der gespeicherte Zustand wuchs von 73 694 291 auf 74 256 598
Bytes. Der höchste gemessene Prozessspeicher lag bei
372 277 248 Bytes.

Ab research mit den privaten Vorgängern, separatem Gast
und freiem Zielordner dienen zur Wiederholung diese Aufrufe.

```sh
export OPENBLAS_NUM_THREADS=1
python -B -m intrinsic.role_desk "$GUEST" "$INTR/H248/setup"
python -B -m intrinsic.role_build "$INTR/H248"
python -B -m intrinsic.role_course "$INTR/H248"
```

| Privater Nachweis | SHA-256 |
|---|---|
| Gastfilm | `4cae58c50237f833e840254b24be124a2c410c5431b1a18d01bd37e203f2a6da` |
| Messverlauf | `ac4fc53fa75b5f9cd0ec5768b5b2cd897efc9e8253276adfa44192a15e74afd1` |
| Lernstand | `292185638be8b0273769f1b32fbf3e1c5dcc36d0343178a9a324f8d28d79a530` |
| Versuch | `3d83628c7a59348098cadd0749b5ebc77e64f888d43f6103303a5c998a58a5da` |
