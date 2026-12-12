# H107 · Warum mehr verschiedene Tasten möglich sind

[Plan](H107.md) · [H105-Eingangsverteilung](H105-bias.md) ·
[Quelltabellen](terminal_balance.py) · [Passive Motoren](../examples/hundred/panels.rs) ·
[Wiedergabe](terminal_panels.py) ·
[Lean](https://github.com/SirGator/NERVA_Math/blob/f5756c06fe7b7e76fb8279d203346c7ee9b3a277/research/validation/CheckTerminalBalance.lean)

**Auf denselben Kernimpulsen wählten die ursprünglichen Motoren
16 verschiedene Tasten, die vierte Variante 24.** Allein die gleiche
Abdeckung der Bildkanäle genügte nicht für eine gleichmäßigere Wahl.
Mit ihr sank die Entropie sogar von 3,34 auf 2,50 Bit. In der vierten
Gruppe gewann W 41-mal. Eine deutliche Bevorzugung einzelner Tasten
bleibt also möglich.

## Was tatsächlich verglichen wurde

Ein Nachlauf der ersten 192 freien Fenster von H105 mit einer Million
Kernzellen. Jede passive Gruppe erhielt dieselben Kernimpulse aus der
ursprünglichen Bildschirm- und Handlungsgeschichte. Der Zustand der
Motoren entwickelte sich in jeder Gruppe separat. Die drei veränderten
Anschlüsse steuerten weder die nächste Aufnahme noch die Handlungskopie.
Es gibt keine neue Tastatureingabe im Gast. Korrekte Befehle oder
Lernerfolg lassen sich mit diesem Aufbau nicht testen.

| Anschluss | Direkter Eingang σ | Ankünfte CV | Impulse CV | Verschiedene Tasten | Top 5 / gesendet | Pausen | Bit |
|---|---:|---:|---:|---:|---:|---:|---:|
| Original | 1,53699 | 5,01 % | 14,29 % | 16 | 137 / 190 | 2 | 3,341 |
| Zufall | 1,45396 | 4,75 % | 13,26 % | 18 | 160 / 191 | 1 | 3,031 |
| Ein Kontakt je Kanal | 0,61383 | 2,88 % | 8,58 % | 17 | 160 / 189 | 3 | 2,505 |
| Je Kanal und nahe Verstärkung 1 | 0,04713 | 1,33 % | 3,27 % | 24 | 118 / 187 | 5 | 3,813 |

σ beschreibt die Standardabweichung des geschätzten direkten visuellen
Beitrags auf die Quellzellen beim ersten Bild, vor der Refraktärzeit.
CV ist die Populationsstandardabweichung der **gemessenen Summen**
der 29 Anschlüsse über alle Fenster, geteilt durch ihren Mittelwert.
Die fünf häufigsten Tasten werden pro Gruppe neu ermittelt.
Die Shannon-Entropie zählt nur ausgegebene Tasten, ohne Pausen.

| Anschluss | P | W | D | L | S | Eingabe |
|---|---:|---:|---:|---:|---:|---:|
| Original | 0 | 0 | 0 | 6 | 13 | 10 |
| Zufall | 3 | 2 | 0 | 1 | 1 | 0 |
| Ein Kontakt je Kanal | 1 | 7 | 0 | 2 | 8 | 2 |
| Je Kanal und nahe Verstärkung 1 | 2 | 41 | 2 | 12 | 7 | 19 |

Die vierte Variante wählt vorhandene Quellzellen mit möglichst
ähnlicher Verstärkung. Sie verändert keine Gewichte und verwendet
keine Schrift- oder Aufgabeninformation. Für alle 7 424 Quellen
dieser Gruppe betrug die größte Abweichung von eins rund 0,03952.
Die Anordnung koppelt die 32 Kanäle zweier benachbarter Bildzeilen
jeweils an eine Region. Das beschränkt die Übertragbarkeit der Messung.
Die Varianten unterscheiden sich auch in den rekurrenten Nachbarschaften
der Quellzellen. Es wurde nur eine reale Handlungsgeschichte und eine
Zufallstafel untersucht.

## Was Lean beweist

Bei einem Anschluss pro Kanal und einem über die Motoren identischen
Verstärkungsprofil ist der erwartete **direkte** Beitrag gleich.
Bei höchstens ε Abweichung vom gemeinsamen Profil pro Kanal
unterscheiden sich zwei solcher Summen um höchstens
2ε mal die Summe der nichtnegativen Kanaleingänge. Dieser Faktor ist
erreichbar. Die Aussage folgt aus der Linearität der endlichen
Erwartung und benötigt keine unabhängigen Kanäle. Gleiche
Kontaktzahlen allein lassen bereits bei Einheitsverstärkung
Summen von 0 und 256 zu. Die Sätze machen keine Vorhersage über
die tatsächlichen rekurrenten Impulse oder die gewählte Taste.

## Reproduktion

Aus `NERVA_Modell/research` mit geprüftem H105-Archiv T neben H103
und neuem privatem Ausgabeverzeichnis D. Die Dateireihenfolge ist
Gruppe, Motor, Kontakt mit je vier Byte little-endian pro Quell-ID.
SHA-256 der 29 696 Einträge
`f6e973e47395fa95f61e941cc3dcb940e8d740a1ef9c7ea2cd043a35968415eb`.

```bash
umask 077
python3 -B -m intrinsic.terminal_balance "$T" "$D"
python3 -B -m intrinsic.terminal_panels "$T" "$D"
```

Die erste passive Gruppe reproduzierte in allen 6 144 Takten die
29 Ankunfts- und Impulszahlen sowie alle 192 Wahlen des Originals.
Die ununterbrochene Rechnung ergab denselben vollständigen Endzustand
wie der ursprüngliche Versuch mit Speicherung auf Platte und
Wiederanlauf. Die übrigen Messungen des Originals stimmten bis auf
Rechenzeiten überein. Vor einem Einsatz im lernenden Netz bleibt
zu prüfen, wie die alternativen Eingaben den weiteren Bildverlauf,
das Verhalten und den Wissenserhalt verändern.
