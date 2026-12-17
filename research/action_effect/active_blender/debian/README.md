# Blender-Aufnahmen auf einem isolierten Debian-Bildschirm

Ein GTK-Bildbetrachter im Debian-Live-Gast zeigte fünf in Blender
4.5.3 LTS gerenderte Kameraansichten der ursprünglichen Szene bei
seitlicher Verschiebung. Alle fünf über QEMU ausgelesenen Bilder
stimmten **in sämtlichen 3.072.000 RGB-Kanalwerten pro Bild** mit der
jeweils dekodierten PNG-Datei überein. Die Kameraansichten wurden
vor dem Start gerendert. Der Gast wechselte zwischen diesen Dateien
über die emulierte Tastatur. Blender selbst lief außerhalb des Gasts.

| [Vorab festgelegte Prüfung](PLAN.md) | [Ergebnis](results/summary.json) |
| --- | ---: |
| Tastendrücke mit vollständigem Druck-, Loslass- und Hardwarebeleg | 10/10 |
| Verschiedene tonische Impulsfolgen | 5/5 |
| Sichtbare Bildwechsel mit phasischer Antwort | 8/8 |
| Antworten bei Warten und an festen Grenzen | 0/4 |
| Rückwege mit exakt umgekehrten Vorzeichen zur selben Zeit | 4/4 |

Je Bildwechsel änderten sich 52.957 bis 53.888 Pixel. Die
kalibrierte Differenzmessung erzeugte jeweils 84 bis 102 Impulse.
Die [Einzelschritte](results/steps.csv) enthalten Hardwarecode,
vorherige und folgende RGB-Prüfsumme, Kamerastufe und Pulszahl.
Die [Messdaten](results/observations.json.gz) enthalten auch die
Anzeigequittungen, die vollständigen Rezeptorimpulse und die
Prüfsummen der Programme und Eingaben. Die vollständigen Bilder
und Gastprotokolle verbleiben im privaten Labor.

Die [Startumgebung](capture.py) ergänzt die bestehende flüchtige
Startdatei des disk- und netzlosen Gasts um fünf schreibgeschützte
PNG-Dateien und einen [Betrachter](guest.py). Das Live-ISO bleibt
schreibgeschützt. Bei fehlendem Fokus zeichnet der Gast einen
schwarzen Bildschirm. Die optische Freigabe auf dem Host verlangt
den vollständigen RGB-Hash einer der fünf Ansichten. Es gibt keinen
nachträglichen Bildausschnitt. Der Gast blendet den Mauszeiger aus.
Für jede Tastenbewegung bestätigt das Fenster den Code 113 für Links
oder 114 für Rechts. Zwei Randanschläge führen zu keiner Änderung.
Zwei reine Wartefälle haben keinen Tastaturbericht.

Die [Rezeptormessung](../../affordance_lab/capture.py) verwendet erst
nach Ende der Sitzung die gespeicherten Bildschirmabzüge. Ein
separater Durchlauf aus den privaten Bilddaten reproduzierte alle
Impulse. Die Untersuchung belegt die Übertragung dieses vorgegebenen
Kamerapfads. Aktive Wahl einer neuen Perspektive, Tiefenschätzung und
eine Steuerung des Blender-Programms bleiben getrennte Fragen.

## Prüfung und Wiederholung

Ab `NERVA_Modell/research` prüfen vier Tests und die Auswertung die
öffentlich gespeicherten Daten. Diese Prüfung rekonstruiert den Verlauf
aus den Messungen. Für einen unabhängigen Pixelvergleich benötigt sie
zusätzlich die lokal aufbewahrten Dateien.

```bash
m=action_effect.active_blender.debian
python3 -B -m unittest "$m.test_display"
python3 -B -m "$m.verify" verify
```

Der folgende Aufruf prüft die gespeicherten PNG-Dateien gegen die
Abzüge, die ursprünglichen Quittungen und den nativen Rezeptorpfad.

```bash
root=../../Messungen/LR-0090-I-active-vision
python3 -B -m "$m.verify" verify --rendered "$root/rendered" --private "$root/debian"
```

Für eine neue begrenzte Sitzung im eingerichteten Debian-Labor die
[Blender-Aufnahmen](../PLAN.md) und die ursprünglichen nativen Sensoren
bereitstellen. In einer separaten Arbeitskopie ohne den bisherigen
Ergebnisordner dieser Teilstudie ein frisches Zielverzeichnis nutzen.

```bash
python3 -B -m "$m.capture" --rendered "$root/rendered" --private "$root/debian-repeat"
python3 -B -m "$m.verify" write --rendered "$root/rendered" --private "$root/debian-repeat"
```
