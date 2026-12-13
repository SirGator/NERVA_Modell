# H239 · Das Netz unterscheidet den Buchstaben, reagiert aber zu früh

[Plan](H239.md) · [Einrichtung](folder_desk.py) · [Kurs](folder_build.py) · [Bildprüfung](folder_lines.py) · [Nachrechnung](folder_probe.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/01de468a8fe3bc84f4ce3666434e0a8fa428f49f/research/validation/CheckVisibleSource.lean)

**Alle vier neuen Ordnernamen führen zur richtigen einzelnen
Buchstabenvorhersage. Dieselbe Reaktion tritt bereits vor der
Frage auf.** Der Versuch belegt die Übertragung einer visuellen
Zuordnung bei fester Anordnung. Ob die Antwort jemals im Gast
ankommt, prüft [H240](H240.md).

## Was vorgeführt wurde

Im isolierten Debian-13-Gast legte das Labor über Thunar pro
Fall einen Ordner an. Aufgabe.txt war neben dem Terminal offen.
Das Labor tippte den Befehl für die Verzeichnisliste, stellte
die Frage nach dem ersten Buchstaben und demonstrierte bei
arch und bell die Antwort. Die vier Namen mit blue erhielten
keine Antwort. Bei allen 66 Paaren der zwölf vollständigen
Fragebilder beschränkt sich der Unterschied auf den Namen.
Die acht Antworten einschließlich des verschobenen Cursors
stimmen mit den Einzelzeichen aus H136 überein.

Die externe Kamera lief durchgehend 225,2 Sekunden mit 2 252
Bildern, davon 73 zeitbedingte Wiederholungen. Ein langsamer
Vorversuch mit Speicherung eines zusätzlichen Gastzustands
wurde nach einem Beispiel beendet und blieb separat. Er lieferte
keine Lehrbilder. In der Hauptreihe wurde der Ordner jeweils
neu über die Oberfläche angelegt.

Erst nach der Aufnahme sah das Netz zweimal dieselben acht
Beispielsequenzen. Sie bestanden aus dem Fragebild, der
sichtbaren Wirkung einer externen Taste und dem unveränderten
Folgebild. Die Wiedergabe enthält 48 Eingaben, darunter 16
verschiedene Vollbilder. Nur die gedämpften Bildpunkte
erreichten den Beobachter. Die Motorleitung zur VM war
abgetrennt. Es gab keine Tastenkopie, Namenskennung oder
Rückmeldung zur Richtigkeit. Die Zeitmarken im Film ordnen
den Nachlauf den tatsächlich gezeigten Reizen zu.

## Was sich veränderte

Der H233-Beobachter lief mit einer Million Kernzellen weiter.
Zusätzlich zur bisherigen räumlichen Projektion lernte dieselbe
Vorhersageregel an allen unveränderten überlappenden 8 × 8
Mustern. Die vorhandene Optik erkannte alle 16 vorgeführten
Anschläge und keine Anschläge bei den 16 Bildwechseln zur
Frage. Aus 24 056 Eingangsmerkmalen entstanden 90 705 zweimal
bestätigte Kontakte zu vier Ausgängen. Die alte räumliche
Vorhersage, zeitlichen Gewichte und lokalen optischen Kontakte
blieben erhalten. Das Netz speichert keine Trennung nach
Aufgabennummern. Die zusätzlichen Kontakte sind getrennt von
der bisherigen Zahl der Kernsynapsen zu zählen.

Eine Unterbrechung nach 24 Eingaben reproduzierte alle 48
Schritte bis auf Laufzeiten und den vollständigen Endzustand
bytegenau. Der Zustand wuchs von 67 316 608 auf 71 698 564
Bytes. Der größte gemessene Prozessspeicher beim Unterricht
betrug 112 971 776 Bytes.

| Bild bei festgehaltenen Kontakten | Vorhersage des neuen Weges |
|---|---|
| Leerer Prompt vor der Aufgabe | Alle vier Buchstaben gleichzeitig |
| Befehl ls vor der Eingabetaste | Ruhe |
| Liste vor der Buchstabenfrage | 12/12 passende Einzelbuchstaben |
| Frage zu arch oder bell | 8/8 passende Einzelbuchstaben |
| Frage zu blue | 4/4 passende Einzelbuchstaben |
| Vorgeführte Antwort | 8/8 Ruhe ohne Buchstabenvorschlag |

Die zwölf Anfangsbilder sind identisch, ebenso die zwölf
Befehlsbilder. Das sind je nur ein unterschiedlicher Reiz.
In den 144 früheren Bildern der ersten Aufgabe aus H237
würde der neue Weg an 32 Stellen vier Buchstaben gleichzeitig
und an 32 weiteren Stellen Ruhe melden. Diese Nachrechnung
ändert kein historisches Verhalten.

## Grenze des Befunds

Lean zeigt, warum bei ununterscheidbaren Bildern und einer
festen Wahl je Endung höchstens einer von vier Treffern möglich
wäre. Die vier neuen Namen variieren die Endung bei gleichen
Anfangszeichen, Schrift und Position. Weder das Erkennen der
Frage noch das Lesen an anderen Stellen ist damit belegt.
Eine gezielte Suche nach einer hilfreichen Quelle setzt noch
weitere Fähigkeiten voraus.

## Wiederholung und Herkunft

Ab `research/` mit den archivierten Vorstufen, dem [Bibliotheksstand](https://github.com/SirGator/NERVA/tree/b4f8fff1225ca80003b0cdf8163cae77b7f1d20e)
und einem privaten Gast auf dem Stand von H237. Für die
beiden letzten Befehle gelten 8 GiB ohne Swap. Das Archiv
muss neu sein. Die private Aufnahme gehört nicht ins Repository.

```sh
python -B -m intrinsic.folder_desk "$GUEST" "$INTR/H239/setup"
python -B -m intrinsic.folder_build "$INTR/H239"
python -B -m intrinsic.folder_probe "$INTR/H239"
```

| Lokaler Nachweis | SHA-256 |
|---|---|
| Einrichtung | `cd15e69a4e176b29233e2d3d5b79f49cc82afacb3cfe7d7c586802de4f8badb0` |
| Messreihe | `9e2c2fc71d42616369f33d2f8296007bb335f38293ec5e228a2d9cd7ce905d38` |
| Lernstand | `142ed04158e60b6bd138df86347db38b399da7c36c38f4ce7ea06e0fa15ff50b` |
| Nachrechnung | `a0014e7ec759db5cb9aa037bdd18aa0f7f79aa7a1b38173c97d94f1f679f0615` |
