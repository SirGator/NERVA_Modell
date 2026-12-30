# Waren die einzelnen Lernbeiträge überhaupt groß genug?

Ein Gewichtsprotokoll kann einen Verlust im Feld `rounding`
ausweisen, obwohl auch eine Dämpfung an der Gewichtsgrenze
mitwirkt. Deshalb haben wir im regulären Modell zusätzlich
den Abstand zum nächsten speicherbaren Gewicht geprüft. Das ist
eine nachträgliche Prüfung des [Gastversuchs](visual_guest.md)
und der [24 weiteren Starts](visual_frame.md).

Für diese Versuche reicht die begrenzte Genauigkeit der
Gewichte als Erklärung aus. **Jeder einzelne Beitrag war schon
für eine ungedämpfte Addition zu klein.** Beim Gastversuch
erreichte der größte relative Beitrag rund 90,05 Prozent der
jeweiligen Rundungsschwelle. Von den neuen Starts kam Start
31808 in allen vier Verschaltungen der Schwelle am nächsten.

[Anwendung](../../Modell/README.md#wieso-bleibt-der-zähler-auf-null) ·
[Berechnung](../../Modell/src/learning.rs) ·
[Kurzprotokolle](results/visual-spacing.json.xz) ·
[Nachrechnung](visual_spacing.py) · [Tests](test_visual_spacing.py)

| Messung mit direkter Speicherung | Geprüfte Einzelbeiträge | Davon strikt unter der Schwelle | Höchster Anteil an der Schwelle |
|---|---:|---:|---:|
| Gast, Start 42, alle 40 Fenster | 55.330.410 | 55.330.410 | 90,05 % |
| Räumlicher Kern, erstes Fenster | 9.821.341 | 9.821.341 | 74,47 % |
| Vier gemischte Teile, erstes Fenster | 8.143.280 | 8.143.280 | 52,46 % |
| Vier Teile mit Schichten, erstes Fenster | 8.077.883 | 8.077.883 | 52,46 % |
| Vier Teile mit Zellgruppen, erstes Fenster | 8.112.118 | 8.112.118 | 52,52 % |

Die unteren vier Zeilen zählen nur Starts 31800 bis 31823.
Die beiden Gegenproben mit Start 42 kommen darin nicht vor.
Die Vergleiche beziehen sich auf das hippocampale Profil mit
Neuromodulation und ein bestimmtes VGA-Bild. Beim [Versuch mit
anderen Reizen und anderer Kodierung](visual_rules.md) änderte
die direkte Speicherung viele Gewichte.

## Was die Schwelle bedeutet

Für eine Addition mit Rundung auf den nächsten darstellbaren
Wert bleibt ein kleiner Beitrag wirkungslos, solange er näher
am alten Wert endet als am Nachbarn. Um das unabhängig vom
Vorzeichen zu prüfen, bestimmen wir die beiden nächsten
`f32`-Nachbarn des Gewichts und halbieren den kleineren Abstand.
Gerade an Zweierpotenzen unterscheiden sich die Abstände.

Der größte absolute Beitrag eines Kontakts muss sowohl vor als
auch nach der Umwandlung in `f32` strikt unter dieser Hälfte
liegen. Ein Gleichstand zählt als unentschieden. Für Gewichte,
die schon innerhalb des Fensters gewechselt haben oder am Ende
fehlen, überprüfen wir diese Schranke nicht. Die [Kurzdiagnose](../../Modell/src/learning.rs)
meldet die Zahl der geprüften Beiträge getrennt von der
Gesamtzahl. Bei Akkumulation wird der Rest vorheriger Beiträge
ebenfalls wirksam. Die Schranke für einzelne Schritte lässt
sich auf diese Summe nicht übertragen.

## Kurzfassung gegen vollständiges Protokoll

Wir wiederholten die 194 Einzelmessungen mit `--learning-summary`.
Jeder Modellaufbau, alle Impulszeiten, Tasten und Änderungen
entsprachen den ursprünglichen Messungen mit Einzelprotokoll.
Von 96 neuen Fenstern mit direkter Speicherung entfielen 92
auf `rounded_only` und vier auf `no_signal`. Mit Restbeträgen
lautete die Aufteilung 91 mit Gewichtsschritten, vier ohne
Signal und eines mit verändertem Restbetrag allein. Der
[vorab festgelegte Paarvergleich](VISUAL_FRAME_PLAN.md) verlangt
zusätzlich einen geänderten Endwert bei Akkumulation. Er zählt
deshalb 91 Paare mit vollständigem Rundungsverlust.

Wir wiederholten auch alle fünf QEMU-Sitzungen. In vier davon
liefen Kurzfassung und ausführliches Protokoll gemeinsam, die
unbeobachtete Kontrolle blieb unverändert. Alle früher erfassten
Messungen sind identisch. Bei abgeschalteter Neuromodulation
ergaben alle 40 Fenster `no_signal`, mit direkter Speicherung
und aktivem Signal alle 40 `rounded_only`. Mit Restbeträgen
und mit Paarregel wurden in jedem Fenster Änderungen gemessen.

## Wiederholen

Aus `NERVA_Modell/research` prüft der erste Aufruf die Zähler
und die Zuordnung aller Fenster gegen die ursprünglichen
Kontaktprotokolle. Das Archiv enthält die Ergebnisse der
Abstandsmessung. Für eine neue Berechnung aus den tatsächlichen
Gewichten braucht man die jeweilige Simulation. Der letzte
Aufruf startet fünf eigene VGA-Testgäste und erfordert QEMU
sowie ein neues Ausgabeverzeichnis.

```sh
python3 -B -S -m sensory_model.visual_spacing
python3 -B -S -m sensory_model.build --offline --test --vm
python3 -B -S -m sensory_model.visual_spacing --simulate --jobs 4
python3 -B -S -m sensory_model.visual_spacing --guest target/guest-spacing --jobs 4
```

Der [verwendete Modellstand](https://github.com/SirGator/NERVA_Modell/tree/33e9d32418e681c434de920c0163b2a0345608a3/Modell)
enthält beide Beobachtungsarten. Ein abweichendes Ergebnis
überschreibt das Archiv nicht.
