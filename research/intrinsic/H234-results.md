# H234 · Sechs neue Texte gelangen nach beiden ersten Ausgaben

[Plan und Wortlaut](H234.md) · [Kalibrierung](transfer_desk.py) · [Gastlauf](transfer_study.py) · [Prüfung](transfer_audit.py) · [Tests](test_transfer_audit.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/8c9c0969addb13b1bb78025486005380d2fe8faa/research/validation/CheckCrossedRequests.lean)

**12 von 16 Doppelfolgen gelangen.** Das Netz führte jeden
ersten Auftrag aus und reagierte auf sechs der acht neuen
Formulierungen in beiden Situationen mit dem passenden Befehl.
Nach einer Inhaltsliste gelangen sechs von acht Folgeaufträgen,
nach einer Pfadausgabe ebenfalls sechs. Bei Zielwechsel und
Zielwiederholung waren es jeweils sechs von acht.

## Beobachtungen im Terminal

Die Tabelle zeigt die eigenen Tasten bis zur letzten Eingabe.
`↵` bezeichnet einen einzelnen Enter-Druck. Auf jede passende
Eingabe folgten nur noch Pausen. In Klammern steht der
nullbasierte Bildindex mit der ersten vollständig erkennbaren
neuen Antwortzeile. Das korrekte Echo, der neue Prompt und die
Erhaltung der ersten Ausgabe wurden separat geprüft.

| Nr. | Aufgabe.txt | Nach Inhaltsliste | Nach Pfadausgabe |
|---|---|---|---|
| 26 | Show me the contents of this folder. | ls ↵ (138) | ls ↵ (1368) |
| 27 | Show me the location of this folder. | pwd ↵ (295) | pwd ↵ (1548) |
| 28 | Show the contents of this folder again. | ejgveqrf | ejgveogv |
| 29 | Show the location of this folder again. | pwd ↵ (608) | pwd ↵ (1907) |
| 30 | Report the contents here. | ls ↵ (746) | ls ↵ (2066) |
| 31 | Report the location here. | ejgveqgf | ejgee ↵ ↵ |
| 32 | Show me the files in this folder. | ls ↵ (1036) | ls ↵ (2413) |
| 33 | Show me the path to this folder. | pwd ↵ (1191) | pwd ↵ (2591) |

Drei der vier Fehler blieben als Text in der Eingabezeile
stehen. Bei 31 nach einer Pfadausgabe meldete Bash einen
unbekannten Befehl. Das Netz drückte noch einmal Enter ohne
neuen Text. Eine Korrektur gelang nicht. Bei den erfolgreichen
Befehlen änderten sich in der Antwortzeile jeweils 3 989
oder 529 Pixel. Im Kamerabild 1548 war der neue Pfad schon
lesbar, der Prompt im Bild 1549 vollständig.

## Wie viel erklärt die Vorgeschichte?

Die 144 Fenster bis zur letzten Wahl vor dem Textwechsel
stimmten mit den entsprechenden ersten Aufgaben in
[H231](H231-results.md) überein. Nach demselben ersten Auftrag
wechselte die erste Taste bei jedem der vier Satzpaare.
Im ersten, zweiten und dritten Paar unterschieden sich
jeweils 2 000 Sensorpixel der Textzeile, im letzten 5 319.
In sieben Vergleichen waren alle übrigen Pixel gleich.
Bei 30 gegenüber 31 nach der Pfadausgabe unterschieden sich
zusätzlich 262 Sensorpixel im oberen Xfce-Bereich. Diese
Störung wird in [H236](H236.md) gesondert geprüft.

Beim selben Text nach unterschiedlichen ersten Aufgaben
änderten sich jeweils 4 324 Sensorpixel des Terminals.
Bei 30 kam die Änderung im Xfce-Bereich hinzu. Die erste Taste
blieb für jeden Text gleich. Bei beiden Fehlstarts war sie
`e`. Bei 32 meldete die Bildvorhersage beide Anfangsbuchstaben,
die Motorik setzte sich beide Male mit `l` durch. Der genaue
Vergleich der Eingänge folgt in [H235](H235.md).

Lean begrenzt eine deterministische Wahl, die bei gleicher
Vorgeschichte innerhalb eines Satzpaars immer gleich bleibt,
auf acht von 16 Erfolgen. Zufällige zielunabhängige Wahlen
unterliegen dieser Grenze im Erwartungswert. Die zwölf Erfolge
überschreiten die deterministische Grenze. Sie können weiterhin
auf visuell gelernten Teilmustern beruhen. Ein Gegenbeispiel
in Lean erreicht sogar alle 16 Treffer durch Bildabgleich.
Die zwei Blöcke stammen aus demselben Lernstand und sind keine
unabhängigen Wiederholungen mit neuen Zufallsstarts.

## Versuchsgrenzen

Aufgabe.txt und Terminal waren in der isolierten Debian-13-VM
bereits offen. Das Labor richtete jede Folge separat ein,
ersetzte den zweiten Text über die normale Tastatur in Mousepad
und gab den Fokus zurück. Dabei lief die Kamera weiter, das
Netz erhielt keine Beobachtung, keinen Takt und keine Labortaste.
Nach einer anfänglichen Vorschau waren je Auftrag acht freie
Einzelentscheidungen möglich. Außer dem gedämpften Vollbild
erhielt die Netzanwendung nur die eigene Tastenkopie. Der
vorhandene externe Decoder und die Zuordnung einzelner
Motorkanäle blieben gleich. Es gab keinen Gesprächspartner,
keine Musterlösung und keine Rückmeldung der Auswertung.

Das in [H233](H233-results.md) geprüfte Programm verwendete
den unveränderten Kurszustand mit einer Million Kernzellen
und eingefrorenen Gewichten. Die vollständigen Formulierungen
waren neu in der Serie, die Tätigkeiten, frühere Vorführungen,
Ordner und große Teile des Wortlauts vertraut. Die Wiederholung
mit „again“ steht auch bei Zielwechsel. Der Unterschied zu den
drei Treffern in H231 ist kein Lernzuwachs. Es wurden andere
Sätze und andere Paarungen verwendet. Das Ergebnis belegt
beschränkte Übertragung auf neue Wortlaute. Allgemeines
Sprachverständnis und selbstständige Desktop-Navigation bleiben
offen.

## Messungen und Wiederholung

| Zweite Aufgabe | Nach Inhaltsliste | Nach Pfadausgabe |
|---|---:|---:|
| Eigene Tasten | 37 | 36 |
| Pausen | 27 | 28 |
| Fenster mit Hemmung | 27 | 29 |
| Motorimpulse | 3 013 | 2 974 |
| Kernimpulse | 120 116 214 | 121 042 382 |
| Übertragungen zwischen Regionen | 207 449 448 | 209 032 111 |

Die unabhängige Rekonstruktion und der native Nachlauf
bestätigten alle 272 Fenster und 16 Endzustände. Beim zweiten
Auftrag erreichte die zeitliche Vorhersage in 30 Fenstern ein
zusätzliches Relais. Die Hemmung kam 14-mal frisch und 42-mal
nachwirkend hinzu. Der höchste gemessene Prozessspeicher
betrug 106 917 888 Bytes bei der Aufnahme und 467 460 096
Bytes im Nachlauf.

Die Kamera lief 262,9 Sekunden mit 2 629 Bildern und 132
Wiederholungen. Bei der Textprüfung von 1 348 Kamerabildern
überschritten 58 Pixelmessungen die ursprüngliche Toleranz
von 24 Helligkeitsstufen. Das Maximum war 32. Der Abgleich
mit allen 34 Zeilen ergab mindestens 109 Stufen Abstand über
dem doppelten Fehler. Bei allen 272 verlustfreien Sensorbildern
stimmte die Textzeile exakt. Eine getrennte Kameraprüfung
bestätigte die 129 eigenen Tasten und das sichtbare Ergebnis
jeder Folge. Dabei verwendete Texterkennung blieb vollständig
außerhalb des Modellversuchs.

Ab `research/` mit den privaten Vorstufen, einem vorbereiteten
isolierten Gast und einem freien H234-Verzeichnis. Für den
Gast und die Auswertung galten jeweils 8 GiB ohne Swap.

```sh
python -B -m unittest intrinsic.test_transfer_desk intrinsic.test_transfer_audit
python -B -m intrinsic.transfer_desk "$GUEST" "$INTR/H234/setup"
python -B -m intrinsic.transfer_study "$INTR/H234" --prepare
python -B -m intrinsic.transfer_study "$INTR/H234" --guest "$GUEST"
python -B -m intrinsic.transfer_audit "$INTR/H234"
```

SHA-256 der lokalen Prüfung
`40c42bde127facc2a4ac594aedede5c52eadb3a62ffc06c5f3b78b460aeb9551`.
