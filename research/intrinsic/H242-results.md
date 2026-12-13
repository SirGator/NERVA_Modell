# H242 · Erst die Liste, dann der richtige Buchstabe

[Plan](H242.md) · [Lernregel](required_build.py) · [Versuch](required_study.py) · [Prüfung](required_audit.py) · [Lean zur Regel](https://github.com/SirGator/NERVA_Math/blob/441d69f88939380784eeeb7f53f67e37ff556604/research/validation/CheckRequiredFields.lean) · [Lean zu Wahl und Transfer](https://github.com/SirGator/NERVA_Math/blob/441d69f88939380784eeeb7f53f67e37ff556604/research/validation/CheckGatedTransfer.lean)

**Mit der gefilterten Vorhersage gelangen alle acht Folgen im
Debian-Gast. Bei abgetrennter Leitung gelang der erste Auftrag
achtmal und der zweite keinmal.** NERVA drückte l, s und die
Eingabetaste selbst. Nach der Frage folgte jeweils ein einzelner
Kleinbuchstabe. Die Antwort blieb sichtbar, ohne abgesendet zu
werden. Beide Aufträge standen nacheinander in der bereits
geöffneten Datei Aufgabe.txt.

| Ordner | Im Unterricht | Getrennt | Verbunden | Erstes Kamerabild der richtigen Antwort |
|---|---|---|---|---:|
| Carch | ja | hqezeteu | c | 2145 |
| Ablue | nein | hqezeteu | a | 2387 |
| Bbell | ja | hqezeteu | b | 2629 |
| Dblue | nein | hqezeteu | d | 2871 |
| Aarch | ja | hqezeteu | a | 3113 |
| Cblue | nein | hqezeteu | c | 3361 |
| Dbell | ja | hqezeteu | d | 3610 |
| Bblue | nein | hqezeteu | b | 3858 |

Die Bildnummern beginnen bei null. Alle Buchstaben waren aus
dem Unterricht bekannt. Die Endung blue fehlte im Unterricht,
war jedoch schon vor der Entwicklung der Zusatzbedingung in
[H240](H240-results.md) und [H241](H241-results.md) geprüft
worden. Die Endung ist damit keine unabhängige Validierung
der neuen Regel.

## Wann die Veränderung wirkt

Die alte Vorhersage konnte schon bei einem fast leeren
Terminal gleichzeitig vier Buchstaben erregen. Der neue
Beobachter speichert für jeden Ausgang, welche Muster bei
jeder beobachteten Wirkung im vorangegangenen Bild aktiv
waren. Die Spur darf nach jeder weiteren Beobachtung kleiner
werden. Bei den Buchstaben und bei der Ruhe müssen nun auch
diese Muster vorliegen. Die Regel enthält keine Bezeichnung
eines Ordners, Aufgabenkennung oder zeitliche Vorgabe für
die Antwort.

- Im gleichen Unterricht aus [H239](H239-results.md) blieben
  alle 48 bisherigen Netzantworten und der gesamte bisherige
  Zustand einschließlich der Kernzellen erhalten. Allein die
  zusätzlichen lokalen Spuren erweiterten die gespeicherte
  Datei von 71 698 564 auf 73 694 291 Bytes. Ein Wiederanlauf
  nach 24 Eingaben reproduzierte den gesamten Verlauf und die
  Datei bytegenau.
- Die acht getrennten Kontrollen zeigen über alle 136 Schritte
  dieselben Sensoren, Aktionen und bisherigen Netzfelder wie
  die getrennten H240-Kontrollen. Die neue Messung und ihre
  gefilterte Vorhersage sind dabei ausgenommen.
- In allen acht neuen Paaren waren die Eingabebilder und
  Tastenkopien bis einschließlich Schritt 9 gleich, gezählt
  ab der gesperrten Vorschau bei 0. Die Liste erschien nach
  Schritt 3. Erst der erste Blick auf die Frage in Schritt 9
  erzeugte eine zusätzliche Erregung genau des passenden
  Ausgangs und eine andere Wahl. Im Sensorbild von Schritt
  10 unterschieden sich jeweils 67 bis 76 RGB-Pixel am Zeichen.
  Danach kamen pro Fall sieben zusätzliche Hemmungen und
  keine weitere Taste. Die 56 Hemmungen belegen für sich
  keine bewusste Entscheidung zu warten.

## Was offen bleibt

Der Befund betrifft die Kombination einer erlernten
Tastenfolge mit einer bildabhängigen Antwort unter gleichem
Wortlaut. Ein Netz, das nur die bekannte Frageansicht
wiedererkennt, könnte denselben Test bestehen. Lean zeigt
dafür ein Gegenbeispiel. Die erste Aufgabe verlangte die
Verzeichnisanzeige ausdrücklich. Der Versuch belegt keinen
freiwilligen Informationsabruf. [H243](H243.md) trennt diese
Fragen mit neuen Namen, einer fehlenden Liste, einer neuen
Formulierung und einer anderen Zielposition. Alle Wiederholungen
in H242 verwenden denselben Lern- und Zufallszustand.

## Nachvollziehbarkeit

Das Labor richtete jeden Ordner über Thunar ein und änderte
den Aufgabentext. Diese Zeiten sind in der durchgehenden
Aufnahme markiert. Währenddessen sah das Netz keine Bilder
und erhielt keine externen Tasten. Der externe Decoder
übertrug je freigegebenem Schritt höchstens eine Taste.
Alle 120 eigenen Tasten einschließlich ihrer Freigaben sind
erfasst. Der Film enthält 3 899 Bilder in 389,9 Sekunden,
davon 116 zeitbedingte Wiederholungen. Bei 28 Bildpunkten
in Kamerabild 3280 und 3778 überschritt die Helligkeitsabweichung
die Grenze 24 und erreichte maximal 32. Die zweite Prüfung
unterschied alle 42 möglichen Texte in den 1 246 geprüften
Bildern eindeutig. Die verlustfreien Eingaben zeigten durchweg
die richtige Aufgabe. Alle 544 Terminalansichten vor und nach
der Wahl wurden mit der Kamera abgeglichen.

Die unabhängige Nachrechnung reproduzierte alle 272 Schritte
und 16 Endzustände exakt. Der größte gemessene Prozessspeicher
betrug 114 925 568 Bytes im Unterricht, 169 041 920 bei der
Aufnahme und 498 458 624 im Nachlauf. Zur Wiederholung mit
den privaten Vorstufen ab `research/` in einer 8-GiB-Gruppe
ohne Swap und mit einem frischen Ausgabepfad dienen diese
Aufrufe.

```sh
export OPENBLAS_NUM_THREADS=1
python -B -m intrinsic.required_build "$INTR/H242"
python -B -m intrinsic.required_study "$INTR/H242" --guest "$GUEST"
python -B -m intrinsic.required_audit "$INTR/H242"
```

| Privater Nachweis | SHA-256 |
|---|---|
| Lernstand | `3da78bcbab1ed37e861bfc271e408674a572e3b6d16240bfe95ca00c4afe8158` |
| Messverlauf | `a988145ab65b610e1e95973b3188084f3fadbae6adc92a8555630de7897bd16e` |
| Gastfilm | `b1744ee8f35542a034628ac8a3790078b1953c4d513a7bc2a07a59736d988d05` |
| Prüfung | `0f0af96f8e474cc359994edb0043f075164d45ef8fb4f513a53b4f2d5e4963d2` |
