# H240 · Die zusätzliche Vorhersage verdrängt den Befehl

[Plan](H240.md) · [Unterricht](H239-results.md) · [Gastlauf](folder_study.py) · [Bildwertung](folder_lines.py) · [Nachprüfung](folder_audit.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/01de468a8fe3bc84f4ce3666434e0a8fa428f49f/research/validation/CheckVisibleSource.lean)

**Keine der 16 Buchstabenfragen wurde gelöst.** Bei
getrennter Zusatzleitung zeigte das Netz achtmal die richtige
Verzeichnisliste. Sobald die neue Bildvorhersage mit der
Motorik verbunden war, erschien sofort ein c. Damit fiel
auch die zuvor beherrschte Verzeichnisanzeige aus.

## Zwei Bedingungen aus demselben Lernstand

Der externe Aufbau erzeugte über Thunar einen Ordner im
isolierten Debian-13-Gast. Das Netz erhielt währenddessen
weder Bilder noch Tastenkopien. Aufgabe.txt war bereits
geöffnet. Das Netz sah eine Vorschau ohne Zugriff auf die
Tastatur, danach hatte es zweimal acht eigene Gelegenheiten
zur Eingabe. Das Labor wechselte nur den Aufgabentext.
In beiden Bedingungen blieben die Kontakte der neuen
Vorhersage fest. Der Name frozen bezeichnet hier die
abgetrennte Weiterleitung. Die alten sensorischen und
motorischen Wege liefen in beiden Bedingungen mit.

| Beobachtung | Getrennt | Verbunden |
|---|---:|---:|
| Verzeichnisinhalt richtig angezeigt | 8/8 | 0/8 |
| Eigene erste Taste | 8-mal l | 8-mal c |
| Neue Eingabe nach der Frage | 8/8 | 0/8 |
| Vollständige Folge bei bekannten Namen | 0/4 | 0/4 |
| Vollständige Folge bei neuen Namen | 0/4 | 0/4 |

## Wo sich die Wege trennen

In allen acht Paaren waren die ersten beiden Sensorbilder
pixelgleich. Schon in der Vorschau meldete der neue Weg
a, b, c und d zugleich. Bei Verbindung erreichten diese
Signale zusätzlich zur bisherigen l-Vorhersage das Relais.
Die Vorschau selbst konnte keine Taste an den Gast senden.
Bei der ersten freien Entscheidung unterschieden sich
die Wahlen l und c. Erst das Folgebild unterschied sich.
Die Abweichung ist unter diesen Bedingungen auf die
veränderte Weiterleitung zurückzuführen. Später unterscheidet
sich auch die erlebte Vorgeschichte.

- **Getrennt.** Nach l, s und Eingabetaste stand der richtige
  Name sichtbar an erster Stelle. Beim Wechsel zur Frage
  meldete der getrennte Weg in allen acht Fällen genau den
  jeweils passenden Anfang. Die tatsächliche Eingabe war
  jedes Mal `hqezeteu`. Nur der Ordnername unterschied die
  acht Fragebilder. Die sichtbare Zuordnung allein gelang.
- **Verbunden.** Nach der ersten Taste c blieb die
  Quellhemmung wirksam. Es gab in den 64 Gelegenheiten nach
  der Frage keine weitere Eingabe. Bei Carch und Cblue
  entsprach das bereits vor der Frage sichtbare c zufällig
  dem Ziel. Beide Fälle zählen als Fehlschläge. In diesen
  Durchgängen gab es keine Liste als Informationsquelle.
  Bei Bblue änderte sich zusätzlich nach der Frage die
  XFCE-Leiste, außerhalb von Aufgabenzeile und Terminal.

Ein Nachweis freiwilligen Wartens fehlt. Die beobachtete
Hemmung könnte eine vorhandene Handlung blockiert haben.
Ihre zeitliche Übereinstimmung mit dem Verstummen allein
belegt keine absichtliche Entscheidung. Ebenso wenig zeigt
die Aufgabe freiwilligen Informationsabruf. Der erste Auftrag
verlangte die Liste ausdrücklich. [H241](H241.md) untersucht
zunächst die verfrühte Erregung und Hemmung getrennt im Nachlauf.

## Aufnahme und Überprüfung

Ein zusammenhängender Kameralauf erfasste 406,1 Sekunden
mit 4 061 Bildern einschließlich 158 zeitbedingter
Wiederholungen. Die Prüfung umfasst 2 432 protokollierte
Ereignisse und 96 eigene Tastendrücke mit Freigabe. Die
Terminalansichten vor und nach den 272 Schritten wurden mit
dem Film abgeglichen. Der strenge Helligkeitstest der
komprimierten Aufgabenzeile scheiterte in Kamerabild 620
an 14 Bildpunkten. Die größte Abweichung betrug 32 bei
einer Grenze von 24. Im zweiten Vergleich aller 42 möglichen
Texte blieb die Aufgabe auf allen 1 359 geprüften Kamerabildern
eindeutig. Die 272 verlustfreien Eingabebilder enthielten
jeweils den richtigen Text.

Alle 272 Schritte und alle 16 Endzustände wurden aus den
aufgezeichneten Sensorbildern und eigenen Rückmeldungen exakt
reproduziert. Der höchste gemessene Prozessspeicher betrug
169 910 272 Bytes bei der Aufnahme und 490 717 184 Bytes im
Nachlauf. Die acht Fälle variieren den sichtbaren Namen.
Alle starten vom selben Lern- und Zufallszustand. Die
Wiederholungen erlauben keine Aussage über die Häufigkeit
bei anderen Initialisierungen.

Ab `research/` mit den privaten Vorstufen und einem frischen
Ausgabeverzeichnis, je in einer 8-GiB-Gruppe ohne Swap.

```sh
python -B -m intrinsic.folder_study "$INTR/H240" --prepare
python -B -m intrinsic.folder_study "$INTR/H240" --guest "$GUEST"
OPENBLAS_NUM_THREADS=1 python -B -m intrinsic.folder_audit "$INTR/H240"
```

| Privater Nachweis | SHA-256 |
|---|---|
| Aufbau und Zustand | `f66622900e2f5c4eaf9d8bbcb390ed61e2d414dff5f3f1714dc6b48cef637e80` |
| Aktions- und Messverlauf | `f6b64fc2044a5caf105686d6e81f6731ba06700bb73c408ec28e4f169111bc8e` |
| Gastfilm | `0d232c63a64028c0598bd122519822fc625cd01c2cb0411e87691df4f8955506` |
| Nachprüfung | `bb384f1bd3554a14e78c3613c53b9ec59941665b081422cf08f907831c9f742d` |
