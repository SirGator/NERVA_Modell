# H256 · Löst ein einzelner Ortswechsel tatsächlich eine andere Taste aus?

[Plan](H256.md) · [Nachlauf](https://github.com/SirGator/NERVA_Modell/blob/ae0a1c35ec9b070d75f6ef89094ce1cb08c6c523/research/intrinsic/shift_control.py) · [Sieben Tests](test_shift_control.py) · [Abrufregel](H254.md)

**Bei einem oder zwei Leerzeichen änderte der Programmwechsel
in allen acht Vergleichen die erste Antwort.** Die feste Auslese
lieferte c oder d. Die räumliche Suche führte jeweils zum
passenden x oder y. Ohne Einrückung und bei drei Leerzeichen
stimmten beide Programme bis zum Ende überein. Bei drei
Leerzeichen scheiterten beide.

## Zwei Richtungen unter derselben Vorgeschichte

Die acht verbundenen Versuche aus [H249](H249-results.md)
und die acht gültigen aus [H252](H252-results.md) liegen mit dem
ursprünglichen Programm vor. Wir haben dieselben Sensorbilder
mit dem Programm H254 abgespielt. Umgekehrt haben wir auf den
16 Aufnahmen aus [H255](H255-results.md) das unveränderte
Programm H252/joined eingesetzt. Beide Programme starteten
jeweils am gleichen Lernstand bei Takt 33 840 aus [H248](H248-results.md).
Das Netz erhielt die verlustfreien, gedämpften Bilder und die
Kopie der jeweils eigenen letzten Taste. Nur die Auswertung
kannte den gesuchten Buchstaben.

Die Vorschau ist gesperrt. Nach acht freien Schritten zur Anzeige
erscheint die zweite Aufgabe in Fenster 9 ab null. Wenn die
beiden Programme verschiedene Tasten liefern oder nur eines
eine Taste liefert, endet der Nachlauf nach dieser Wahl.
Spätere Bilder wären Folgen der ursprünglichen Handlung.

## Was aus H249 und H252 erhalten blieb

Die zwölf früher vollständig gelösten Aufgaben blieben in
allen 204 Fenstern gleich. Für den Vergleich der alten Messfelder
entfallen nur die Rechenzeiten und das neue Protokoll der Lagen.
Auch die zwölf Endzustände sind bytegleich. Auf den sieben Bildern
nach jeder richtigen Antwort, zusammen 56 aus H249 und 28 aus
H252, meldete der Zusatzweg ausschließlich Ruhe. Alle 84 Male war
die Hemmung aktiv und keine Motorzelle feuerte. Die Notwendigkeit
der Hemmung für jede einzelne Pause folgt daraus nicht.

In den vier ursprünglich gescheiterten H252-Versuchen blieb
die gesamte Vorgeschichte bis einschließlich Fenster 8 gleich.
In Fenster 9 traf genau eine Vorlage. Nur die Gruppe des
Fragetextes benötigte +22 Pixel. Für die anderen beiden Gruppen
war der einzige Versatz null. Die ursprüngliche Auslese hatte
jeweils keinen Vorschlag. Die Hemmung blieb in beiden Varianten
aus. Die Tabelle zeigt den Rang der gesuchten Taste unter allen
29 Motorzellen und die jeweilige erste Wahl zur Frage.

| H252 ab null | Gesucht | Ursprünglicher Rang | Wahl mit fester Lage | Wahl mit Suche |
|---:|:---:|---:|:---:|:---:|
| 4 | x | 22 | d | x |
| 5 | y | 21 | c | y |
| 6 | x | 22 | c | x |
| 7 | y | 23 | d | y |

Über das Relais traf an der Zielzelle in Takt 1 bis 8 ab null
je ein zusätzlicher Impuls ein. Schon in Takt 1 änderte sich
ihre Antwort. Der erste eigene Impuls kam einen Takt früher.
Die Zelle stieg mit 19 statt 15 Impulsen jeweils auf Rang 1.
Die Gesamtzahl der Motorimpulse stieg von 427 auf 431.
Hier endet der Nachlauf. Die übrigen 28 Bilder aus den
Fehlerfolgen gingen in diese Gegenrechnung nicht ein.

## Gegenrichtung auf den Aufnahmen von H255

Die Tabelle vergleicht H254 im Gast mit H252 auf denselben
Bildern. Die vier Aufgaben je Lage verwenden zwei Listen und
zwei Fragen mit je zwei unterschiedlichen Zielzeichen. A fragt
nach dem Anfang des letzten Namens, B nach dem Ende des ersten.
„Passend“ bewertet hier nur die erste Taste in Fenster 9.

| Leerzeichen | Passend im Gast | Passend im Nachlauf | Andere Taste | Geprüfte Fenster | Gleiche Endzustände |
|---:|---:|---:|---:|---:|---:|
| 0 | 4/4 | 4/4 | 0/4 | 68 | 4/4 |
| 1 | 4/4 | 0/4 | 4/4 | 40 | – |
| 2 | 4/4 | 0/4 | 4/4 | 40 | – |
| 3 | 0/4 | 0/4 | 0/4 | 68 | 4/4 |

Bei den acht Unterschieden traf die Textgruppe mit +22 oder
+44 Pixeln. Die übrigen Gruppen lagen bei null. Der
Zusatzweg des festen Programms blieb stumm. Es wählte bei
einem Leerzeichen d für A und c für B. Bei zwei Leerzeichen
wählte es immer c. Der Zielkanal hatte im Gast jeweils
19 Impulse ab Takt 1, im Nachlauf 15 ab Takt 2. Die Hemmung
blieb aus. Die erste Abweichung im Vorschlag, Relais,
Motorimpulsmuster und Tastendruck fiel jeweils in Fenster 9.

Von 216 erreichten Fenstern stimmten 208 in den gemeinsamen
Messungen überein. Bei null und drei Leerzeichen stimmen
die acht Endzustände bytegenau. Der Strich in der Tabelle
bezeichnet den früheren Abbruch bei anderer Taste. Von den
84 Pausen nach richtigen Antworten im Gast waren im Nachlauf
noch 28 auf derselben Vorgeschichte prüfbar, alle ohne Impuls
und Taste. Diese 28 stammen aus dem Block ohne Einrückung.

Die beiden Richtungen treffen sich bei den schon in H252
erfassten Ansichten mit null und einem Leerzeichen. Ordnet
man die Einträge in den beiden Ergebnisdateien nach Ordnerpaar
und Aufgabennummer, stimmen alle 108 verglichenen Sensorhashes
überein. Auch die Felder `recorded` und `replay` sind beim
Tausch der Richtung jeweils gleich. Diese Übereinstimmung
ist eine Kontrolle derselben Situationen.

## Grenzen

Die örtliche Suche verwendet die drei in [H253](H253-results.md)
gefundenen Gruppen und eine vorab gewählte Reichweite von 64 Pixeln.
Der Programmwechsel betrifft den Abruf bei festem Lernstand.
Die Wirkung gilt für diese Vorgeschichten, zwei vertraute
Satzformen und dieselbe Schrift. Eine selbst gelernte räumliche
Unabhängigkeit oder ein Verständnis der Wortrollen ist damit offen.
Die Gegenrechnung erzeugt weder neue Gastbilder noch neue Tasten
im Terminal. Die sichtbaren Folgen dokumentieren die Gastversuche.

[Lean zur Reichweite](https://github.com/SirGator/NERVA_Math/blob/fb596cdfb5303f27ac114f473079fe54a90aea94/research/validation/CheckDisplacementBound.lean)
begründet die geometrische Grenze für eine gegebene Kopie.
[Lean zum gleichlaufenden Zustandsmodell](https://github.com/SirGator/NERVA_Math/blob/441d69f88939380784eeeb7f53f67e37ff556604/research/validation/CheckGatedTransfer.lean)
zeigt unter den dort genannten Voraussetzungen, wann eine
abweichende Entscheidung ein geändertes übertragenes Signal
erfordert. Die konkreten Tasten sind Messwerte.

## Wiederholung

Ab research mit den privaten Archiven H248, H249, H252, H254 und H255
und freiem Zielverzeichnis H256. Der native Nachlauf lief in einer
Linux-Kontrollgruppe mit höchstens 8 GiB und ausgeschaltetem Swap.
Alle sieben synthetischen Tests bestanden.

```sh
export OPENBLAS_NUM_THREADS=1
python -B -m unittest intrinsic.test_shift_control
python -B -m intrinsic.shift_control "$INTR" --regression
python -B -m intrinsic.shift_control "$INTR"
```

| Privater Nachweis | SHA-256 |
|---|---|
| Gemeinsamer Lernstand | `292185638be8b0273769f1b32fbf3e1c5dcc36d0343178a9a324f8d28d79a530` |
| H252/joined | `1cd6c36f394c90068156635e11987e93883e49704f6535a0adeb6550b60bc062` |
| H254/joined | `ac7f6a4b5efe551dd45e405127090c6699384eef0d941f3f3c9bce1022cdc985` |
| H256/regression.json | `b859b6d00bdb3451b6f25d4a30ee933b98886aacdc77de1fd4b94947000a3846` |
| H256/results.json | `91d7f240b9f4f8d1740d8e65317976b8199ded528ec1d49a832079c6fe532274` |
