# H276 · Zwölf richtige Doppelaufgaben im Debian-Gast

[Plan](H276.md) · [Gastlauf](https://github.com/SirGator/NERVA_Modell/blob/e9da2dfb459525bc47df70c5046554cf29c29ed7/research/intrinsic/tolerance_study.py) · [Prüfung](https://github.com/SirGator/NERVA_Modell/blob/7978ee0f51f726573d2f9d35a07b9003ef8d0433/research/intrinsic/tolerance_audit.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/1f49b70fc26e27d7bc5223f4ab08809638e8aa4f/research/validation/CheckSensoryTolerance.lean)

**Bei „symbol“ gelangen erstmals alle vier Eingaben. Bei den
umgestellten Fragen scheiterten wieder alle vier.** Die neue
[Grenze für Vorhersagen](H275-results.md) entstand nach
Kenntnis der früheren Fehler. Hier prüfen wir ihre Wirkung auf
denselben Aufgaben. Die Übertragung auf andere Ordnerlisten
untersucht [H277](H277-results.md).

| Frageform | H271 | H273 | H276 |
|---|---:|---:|---:|
| Give … letter … | 4/4 | 4/4 | 4/4 |
| Show … letter … | 4/4 | 4/4 | 4/4 |
| Give … symbol … | 0/4 | 1/4 | 4/4 |
| Umgestellt | 0/4 | 0/4 | 0/4 |
| Gesamt | 8/16 | 9/16 | 12/16 |

## Welche Handlung vom Netz stammt

Das Labor bereitete in einem isolierten Debian-13-Gast pro Versuch
zwei Ordner in Thunar vor. Editor und Terminal waren geöffnet.
Nach der ersten Aufgabe wechselte das Labor den sichtbaren Text
in Aufgabe.txt. Das Netz erhielt gedämpfte Bildschirmbilder und
Rückmeldungen eigener Tasten. Es wählte in allen 16 Versuchen
einzeln l, s und Enter und erzeugte die sichtbare Liste. In den
zwölf erfolgreichen Fällen folgten nach der zweiten Frage genau
der verlangte Buchstabe und sieben Pausen. Die Eingabezeile
blieb ungesendet. Die Kontrollprogramme sendeten keine Tasten.

Die Million Kernzellen, die ergänzenden 1 024 Zellen aus B und
die erlernten Kontakte begannen jeweils im gleichen Zustand.
Der optische Vergleich, die Konkurrenz der Varianten und die
Auslese der 29 Motoren sind konstruierte Bestandteile. Die
Kontakte und Grenzen blieben in der Prüfung unverändert.

## Wie sich die Wahl verändert hat

An allen 251 vergleichbaren Stellen bis zur ersten abweichenden
Ausgabe stimmten die Sensorbilder mit H273 und die Tasten mit
dem vorherigen Nachlauf überein. Nur vier Rohimpulse wurden
zurückgehalten. Sie betrafen alle p in Fenster 9. Die regionale
Ergänzung der fehlenden Bildübereinstimmung blieb dieselbe wie
in [H273](H273-results.md). Die Tabelle nennt die Zahl der
Motorimpulse in 32 Takten.

| Durchgang ab null | Aktive Kontakte von 19 / 55 | Motor p zuvor → jetzt | Motor des Vorschlags jetzt | Tatsächliche Wahl zuvor → jetzt |
|---|---:|---:|---|---|
| 8 | 19 / 7 | 18 → 14 | y mit 18 | p → y |
| 9 | 2 / 55 | 18 → 14 | x mit 19 | x → x |
| 10 | 1 / 55 | 18 → 14 | y mit 17 | p → y |
| 11 | 19 / 2 | 18 → 14 | x mit 18 | p → x |

Die umgestellten Fragen lieferten in Fenster 9 weder einen
Vorschlag der optischen Ergänzung noch einen Rohimpuls der
älteren Vorhersage. Die Eingabefolgen begannen alle mit c.
Zweimal erschienen c, e, e, u, Leerzeichen und zwei Enter,
zweimal c, u, e, u, Leerzeichen, v, c und r. Dort könnte die
neue Grenze durch Zurückhalten eines Vorschlags in diesem
Fenster nichts ändern. Bei älteren Aufgaben gingen zwei richtige
Befehlsanfänge verloren, siehe [H279](H279-results.md).

## Kontrolle und Aufnahme

Die isolierte Kontrollrechnung vom gleichen Motorzustand aus
reproduzierte alle 272 Fenster des neuen Gasts. Unter der Grenze
für vertraute Muster und ohne Grenze waren die Motorimpulse
untereinander identisch. Beide ergaben bei den ersten Antworten
neun Treffer. Die drei Abweichungen betrafen genau die oben
erwarteten Versuche. Nach einer abweichenden Ausgabe wurde keine
weitere Handlung aus dem aufgezeichneten Folgefilm abgeleitet.

Die unabhängige Prüfung stellte die 16 Endzustände bytegenau
wieder her. Der durchgehende Kamerafilm enthält 4 896 Bilder in
489,6 Sekunden, darunter 341 Wiederholungen. Bei 1 621 geprüften
Bildern betrug die maximale Abweichung im Aufgabentext neun
Helligkeitsstufen bei einer Grenze von 24. Der Beobachter
verarbeitete die separat gespeicherten Sensorbilder.

SHA-256 der lokalen Prüfung
`fda57543964f42a825b074ad544de58a82843c52b0057d01272f9d6f61fc3613`.
SHA-256 des Motorvergleichs
`e08b4468c6391310592774c3c179a93acb9ca36efdedbb5b31b16c4fbd1d7179`.
Die [Anleitung zur Wiederholung](H277-results.md#nachrechnung)
gilt für beide Aufnahmen.
