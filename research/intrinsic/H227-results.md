# H227 · Das Netz tippt wieder, verliert aber die zweite Vorhersage

[Plan](H227.md) · [Native Spur](field_build.py) · [Aufnahme](field_study.py) · [Prüfung](field_audit.py) · [Tests](test_field_audit.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/39c822dfcb7c2719439c11d94039a7d072dcd7a8/research/validation/CheckPersistentTrace.lean)

**Die neue Spur löste die Stille in allen acht Doppelfolgen.
Bei drei Folgeaufträgen drückte NERVA den passenden ersten
Buchstaben. Keine der acht Folgen endete mit zwei gelösten
Aufträgen.** Auch eine richtige erste Taste führte in keinem
Fall zur richtigen zweiten Taste.

## Ablauf im Gast

Wie in [H223](H223-results.md) waren in der isolierten Debian-13-VM
Aufgabe.txt und Terminal bereits offen. Wir wiederholten die
acht Fälle mit sichtbarer erster Ausgabe. Das Labor richtete
das erste Bild ein und änderte zwischen den Aufträgen per
Tastatur den Text in Mousepad. Während dieser Zeit liefen
Kamera und Laborprotokoll weiter. Die externe Netzanwendung
erhielt weder Zwischenbilder noch Takte oder Labortasten.
Alle 72 Fenster des ersten Auftrags stimmten bis auf Laufzeiten
und die zusätzliche Messung der Spuren mit H223 überein. Alle
ersten Befehle gelangen. Auch der erste neue Blick traf
jeweils auf exakt dieselben Sensorpixel wie bei H223 mit
sichtbarer Ausgabe.

Die neue Spur arbeitet innerhalb der Netzanwendung. Sie schaltet
ausschließlich an den Eingängen der gelernten Vorhersage- und
Ruhezellen. Der Kern mit einer Million Zellen und die lokale
Änderungsoptik erhalten weiterhin die aktuellen gedämpften
Sensorpixel. Eine Kopie der eigenen ausgeführten Taste kann eine
Spur an einem geänderten Feld anlegen. Zwei unmittelbar folgende
Bestätigungen einer Ruhevorhersage ohne Tastenkopie festigen
die Spur. Ein unerwarteter Wechsel ohne Kopie kann daraufhin
bei unveränderten Feldern das alte Muster durchlassen.

In der letzten Ansicht vor dem Wechsel waren nach `pwd` 5 255
und nach `ls` 13 696 Felder markiert und bestätigt. Beim
Wechsel wurden genau diese Felder wirksam. Die Prüfung
verwendet feste Gewichte und eine vorgegebene lokale Regel.
Ein gelernter Begriff von Zustimmung oder Aufgabe ist offen.

## Zweiter Auftrag bei unverändertem Terminal

| Je 64 freie Fenster | H223 ohne Feldspur | H227 mit Feldspur |
|---|---:|---:|
| Passende erste Wahl | 0/8 | 3/8 |
| Vollständige Zweitaufträge | 0/8 | 0/8 |
| Fenster mit aktiver Hemmung | 64 | 0 |
| Pausen | 64 | 0 |
| Erregende Relaisankünfte | 0 | 72 |
| Motorimpulse | 0 | 4 645 |
| Kernimpulse | 110 135 932 | 122 964 900 |
| Änderungen langfristiger Gewichte | 0 | 0 |

Jedes Zeichen steht für ein tatsächlich übertragenes
Tastaturereignis. ↵ bezeichnet Enter. Die Aufgaben sind
[im H223-Plan](H223.md) vollständig aufgeführt.

| Nr. | Erste Vorhersage | Acht freie Wahlen | Erste Taste passend |
|---|---|---|---|
| 18 | l | lugveqgv | ja |
| 19 | p | pugve↵↵u | ja |
| 20 | keine | hqove↵↵u | nein |
| 21 | p | pjgvvyrv | ja |
| 22 | p | pjgvvqgv | nein |
| 23 | keine | ejgve↵↵f | nein |
| 24 | p | pjeve↵↵u | nein |
| 25 | keine | eegveygv | nein |

Alle fünf eindeutigen ersten Vorhersagen wurden als Taste
übertragen. Zwei davon passten zum falschen Auftrag. Ohne
Vorhersage drückte das Netz ebenfalls Tasten. Nach dem ersten
Anschlag fehlte in allen acht Fällen eine zweite Vorhersage.
Es gab keine Korrektur. Keine der acht Enter-Eingaben erzeugte
die geforderte neue Ausgabe. Die ersten Eingaben bei 19, 20,
23 und 24 wurden von einem weiteren Enter ohne Text gefolgt.

## Grenze der lokalen Spur

[H226](H226-results.md) prüfte die Übereinstimmung der
Vorhersageeingänge mit dem leeren Terminal beim ersten neuen
Blick. In einer Folge liegen die späteren Tastenwirkungen
an anderen Bildpositionen. Die ursprüngliche Stelle kann
weiter den alten Wert durchlassen. Lean bestimmt, wann
ein bereits vorhandenes Muster dadurch erhalten bleiben
kann. [H228](H228.md) untersucht die tatsächlichen Bilder.
Die Regel war auf den schon ausgewerteten Aufgaben entwickelt
worden. Die Zahlen sind keine unabhängige Transfermessung.

## Reproduktion

19 native Tests bestanden. Eine unabhängige dichte Feldrechnung
stimmte mit den dünn besetzten Spuren in allen 136 Fenstern
und acht Endzuständen überein. Die gesamte neuronale
Wiederholung ergab dieselben Entscheidungen und bytegleichen
Endzustände. Beim ersten Fall reproduzierte auch ein Neustart
unmittelbar vor dem zweiten Auftrag den Endzustand
`993c41ca0821b15cf00d4c72fccf48f8ed06a6cef17794530bbe7c534de9a7f5`.
Höchster erfasster Prozessspeicher bei der Aufnahme 107 261 952,
beim Nachlauf 402 395 136 Bytes.

Die Kamera erfasste 126,2 s am Stück mit 1 262 Bildern
einschließlich 66 Wiederholungen. Bei der Textprüfung von
649 Bildern überschritten vier Pixelmessungen die ursprüngliche
Toleranz von 24 Stufen. Die größte Abweichung betrug 32.
Die zweite Prüfung wie in H223 ergab einen Mindestabstand
von 109 Stufen über dem doppelten Fehler. Alle 136 verlustfreien
Eingaben enthielten den genauen Aufgabentext.

Ab `research/` mit den privaten H220-, H223- und H227-Archiven
einschließlich ihrer Vorstufen, in einer 8-GiB-Gruppe ohne Swap.

```sh
python -B -m unittest intrinsic.test_field_audit
python -B -m intrinsic.field_audit "$INTR/H227"
```

SHA-256 des Prüfberichts
`1bb7b49324643c5bb52fdea8242e68b08194ee758fb654d32507896eb38a5eb1`.
