# H127 · Die sichtbare Ausgabe änderte die nächste Taste

**Mit den vier Zeilen der Ausgabe von `w` wählte das Netz I,
ohne diese Zeilen J.** Der Befund hielt bei beiden geprüften
Cursor- und Promptzuständen. Er gilt für die eine beobachtete
Situation mit fünf Millionen Kernzellen im [Gastlauf H126](H126-results.md).

[Plan nach Sichtung](H127.md) · [Prüfprogramm](regulate_output.py) ·
[Lean](https://github.com/SirGator/NERVA_Math/blob/17298b74b9c648ef8bbf0249fc32ee773cda20ce/research/validation/CheckTerminalOutput.lean)

## Was Debian wirklich zeigte

Im ersten Versuch mit fünf Millionen Kernzellen fragte die
geöffnete Aufgabe.txt nach dem Ordnerinhalt. Das Netz drückte
Enter, W und Enter. Im ungeschnittenen Film ist ab 20,1 Sekunden
sichtbar, wie Debian die angemeldeten Benutzersitzungen anzeigt.
Diese Ausgabe beantwortet die Frage nicht. Das Netz sah das
Ergebnis und tippte I. Es folgte keine weitere Entscheidung.

## Was wir beim Nachrechnen geändert haben

Die ersten drei Fenster mit jeweils 32 Takten ließen sich
reproduzieren. Wir speicherten das gesamte Netz bei Takt 144.
Alle vier Rechnungen des letzten Fensters begannen mit diesem
Zustand und derselben Kopie der letzten eigenen Eingabetaste.
Der Gast war ausgeschaltet. Es gab keine neue Handlung und keine
Rückgabe eines Ergebnisses an das gespeicherte Netz.

A bezeichnet die vier Datenzeilen von y = 302 bis 377. B enthält
alle übrigen Bildpunkte. Dort änderten sich nur der Cursor und
der Promptbereich. A umfasste 7.526 veränderte Sensorpixel,
B weitere 1.261. Für jeden Bereich verwendeten wir wahlweise die
Pixel des Bildes vor oder nach Enter. Der vollständige spätere
Eingang reproduzierte alle neuronalen Messwerte und den
gespeicherten Endzustand exakt. Die beiden Mischbilder sind
künstliche Kontrollen.

| Ausgabe A | Übriges Bild B | Visuelle Impulse | Motorimpulse | Wahl |
|---|---|---:|---:|---|
| nachher | nachher | 1.147 | 77 | I |
| vorher | nachher | 1.135 | 73 | J |
| nachher | vorher | 1.145 | 78 | I |
| vorher | vorher | 1.133 | 74 | J |

Das frühere Bild in beiden Bereichen ist ebenfalls eine
Gegenprobe. Nach der bereits erfolgten Eingabe entspricht es
keinem neu beobachteten Zustand im Gast.

## Wodurch entschied sich die Wahl?

Im echten Verlauf hatten I und J jeweils vier Impulse, beide
erstmals in Takt eins dieses Fensters. Bei diesem Gleichstand
entschied der externe Decoder nach der Zahl eintreffender
Signale. I erhielt 774, J erhielt 736. Beim Weglassen der
Datenzeilen mit weiterhin sichtbarem neuem Prompt hatten beide
weiter vier Impulse. Der erste Impuls für I kam nun erst in Takt
fünf, der für J in Takt eins. Damit hatte J Vorrang, auch wenn
I insgesamt mehr Ankünfte erhielt.

Beim Wechsel der Datenzeilen änderten sich in beiden Kontexten
schon im ersten Takt die visuellen Impulszahlen, die Kernaktivität,
die Ankünfte am Motor und die Motorimpulse. Beim Wechsel nur des
übrigen Bildes änderten sich Kernaktivität, Motorankünfte und
Motorimpulse erstmals in Takt sieben. Die Taste blieb gleich.
Ohne die Datenzeilen wich die Summe der visuellen Impulse sogar
erst in Takt zwölf ab, obwohl die Zahl der visuellen Ankünfte
im Kern schon in Takt sieben verschieden war.

Lean zeigt, dass bei festem Zustand, deterministischer Auswertung
und vollständiger sensorischer Eingangsspur eine andere Wahl
einen veränderten Pixel in der ausgetauschten Teilfläche sowie
eine früheste Änderung der Eingangsspur erfordert. Gleiche
Summen können unterschiedliche Kanäle verdecken. Ein Gegenbeispiel
zeigt zudem, warum allein der Vergleich der beiden vollständigen
Bilder für die Zuordnung zu einer Teilfläche unzureichend ist.

Der Versuch zeigt eine visuelle Rückwirkung eines selbst
ausgelösten Ereignisses auf genau eine folgende Wahl. Die Zeilen
ändern unter anderem Helligkeit und räumliche Verteilung. Offen
bleiben die Rolle der Schrift, ein Verständnis des Inhalts und
jede gezielte Anwendung. Die Auswahl des Versuchs erfolgte nach
Beobachtung von `w`. Eine Fehlerkorrektur wurde nicht beobachtet.

## Wiederholung

X ist das vollständig geprüfte Archiv H126. Z ist ein neuer
privater Ordner außerhalb des Archivs. Der begrenzte Dienst
entspricht H126. Es läuft immer nur eine Modellinstanz, mit
maximal 239.599.616 Byte gemessener Prozessspitze.

```bash
umask 077
python3 -B -m intrinsic.regulate_output "$X" "$Z"
```
