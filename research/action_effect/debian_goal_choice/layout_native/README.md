# LR-0090-I · Umkehr der Tastaturbelegung in einem Debian-Gast

**Bei unveränderten HID-Codes tauschten A und B ihre sichtbaren
Wirkungen und erhielten nach Rückstellung die ursprünglichen Wirkungen
zurück.** Alle zwölf Tastenproben trafen die erwartete RGB-Referenz.
Drei Wartefenster blieben unverändert. Die vollständige X11-Belegung
laut `xmodmap -pke` hatte nach der Rückstellung wieder denselben
SHA-256-Wert wie zu Beginn.

[Vorabplan](PLAN.md) · [Gastanbindung](lab.py) ·
[X11-Umschaltung](guest_layout.py) · [Versuchsablauf](study.py) ·
[Öffentliches Protokoll](results.json)

## Messung

Ein neuer Debian-Live-Gast durchlief in der Musterszene drei Abschnitte
mit jeweils der Folge A, B, Warten, B, A. Ein physischer Klick auf die
Löschkachel stellte nach jeder Taste die leere Ansicht wieder her.
Vor jedem Eingriff und nach dem Aufräumen stimmten alle sichtbaren
Startzustände mit der [früheren Musterszene](../../debian_trajectories/results/physical.json)
überein. Das Protokoll enthält je Eingriff den QEMU-Bericht, den
Hardwarecode von GTK, das gelieferte Zeichen und die Prüfsummen
aller 1.280×800 RGB-Pixel.

| Physische Taste | GTK-Hardwarecode | Zu Beginn | Getauscht | Wiederhergestellt |
| --- | ---: | --- | --- | --- |
| A | 38 | a · 1.152 Pixel | b · 1.295 Pixel | a · 1.152 Pixel |
| B | 56 | b · 1.295 Pixel | a · 1.152 Pixel | b · 1.295 Pixel |
| Warten | — | 0 Pixel | 0 Pixel | 0 Pixel |

Die Zahlen geben geänderte Pixel gegenüber dem unmittelbaren Vorbild
an. Die vollständigen Bildprüfsummen wurden zusätzlich mit den bereits
aufgenommenen Folgebildern verglichen. Dies prüft die technische
Umkehr einer bekannten Gastumgebung. Es gab keinen neuronalen
Lernlauf und nur einen Gast.

## Nutzung im Versuch

`lab.guest(folder, None, desktop.ORIGIN)` startet das vorhandene
Baby-0-Labor aus einem privaten temporären Verzeichnis mit
schreibgeschütztem ISO, ohne Datenträger für Schreibzugriffe und
ohne Netzwerkkarte. Die dauerhafte VM bleibt getrennt. Zur Laufzeit
des Gastes wird der frühere Textkanal durch zwei feste Schaltbefehle
ersetzt. Das Programm speichert beim ersten Aufruf die vollständigen
ursprünglichen Tastenzeilen und tauscht sie im X11-Server des Gastes.
Die normale GTK-Zeicheneingabe bleibt aktiv. Kein Bild und kein
erwarteter Buchstabe werden in den Gast eingefügt.

Die Steuerung ruft nacheinander `lab.set_layout(vm, False)`,
`lab.set_layout(vm, True)` und `lab.set_layout(vm, False)` auf.
`lab.key(vm, action)` verwendet in allen Abschnitten denselben physischen
QEMU-Code. Die Antwort enthält `hid` für die gesendete Taste,
`hardware` für die GTK-Eingabe und `key` für das registrierte Zeichen.
Für motorische Rückmeldungen ist die gesendete Taste maßgeblich.
Zeichen, Schaltzustand und erwartete Bildhashes dienen der externen
Kontrolle. Bei Warten wird keine Taste gesendet.

## Prüfung und Wiederholung

Ab `NERVA_Modell/research` prüfen diese beiden Befehle das öffentliche
Protokoll ohne Gaststart. Drei Tests schließen unter anderem eine
ersetzte physische Taste und eine fehlende Rückstellung aus.

```bash
python3 -B -m unittest action_effect.debian_goal_choice.layout_native.test_layout
python3 -B -m action_effect.debian_goal_choice.layout_native.study verify
```

Der folgende Abgleich liest zusätzlich die privaten RGB-Bilder,
prüft ihre Hashes und berechnet die Anzahlen geänderter Pixel erneut.
Alle 15 Eingriffe wurden damit bestätigt.

```bash
python3 -B -m action_effect.debian_goal_choice.layout_native.study verify --private ../../Messungen/LR-0090-I-layout-aba
```

Für eine neue unabhängige technische Wiederholung startet der
folgende Befehl einen frischen isolierten Gast. Das Zielverzeichnis
muss neu sein. Die archivierte Messung bleibt erhalten.

```bash
python3 -B -m action_effect.debian_goal_choice.layout_native.study repeat --private ../../Messungen/LR-0090-I-layout-aba-repeat
```
