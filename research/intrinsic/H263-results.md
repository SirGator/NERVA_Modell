# H263 · Wann die Bildaufteilung eine Antwort ändert

[Plan](https://github.com/SirGator/NERVA_Modell/blob/3d075afc76ad9c394074d613d632e16694ed5723/research/intrinsic/H263.md) · [Nachlauf](https://github.com/SirGator/NERVA_Modell/blob/81f718c2e74cbe40fc8433c2d06eaede46dcc528/research/intrinsic/context_control.py) · [Tests](test_context_control.py) · [Beobachter](H260-results.md)

**Bei den 16 neuen Aufgaben stieg die Zahl richtiger erster
Tasten von null auf 14, als Namensende und Eingabezeile getrennt
verschiebbar wurden. Die zusätzlichen Nachbarpixel verhinderten
anschließend eine zweite Taste.** Beim Vertauschen der
beiden möglichen Endbuchstaben
änderte sich ihre gemessene Lage. Die Wahl blieb gleich.

## Welche Eingriffe wir vergleichen

Alle drei Programme starten beim gleichen [Lernstand](H248-results.md)
mit einer Million Kernzellen, Takt 33 840. Sie unterscheiden sich
im extern konstruierten Abruf bereits gelernter Bildmuster. Der
Suchbereich beträgt jeweils 64 Pixel nach links und rechts.
Die Aufnahmen dienen als Sensorquelle. Es gibt keinen neuen Gastlauf
und keine Gewichtsänderungen.

* H254/joined verwendet **drei Gruppen**. Der erste Ordner und
  die Eingabezeile müssen zum selben Versatz passen.
* H260/bare verwendet **vier Gruppen** und erlaubt zwei unabhängige
  Versätze für diese Stellen.
* H260/joined prüft dieselben vier Gruppen **mit Rand**. Hinzu
  kommen je zwei Bildpunkte links und rechts jeder Stelle.

Ein Durchgang beginnt mit einer gesperrten Vorschau. Auf die erste
Aufgabe hin soll das Netz mit eigenen Tasten die Verzeichnisliste
anzeigen. Die zweite Frage erscheint in Fenster 9, gezählt ab null.
A verlangt das erste Zeichen des letzten Ordnernamens, B das
letzte Zeichen des ersten.
Fenster 10 kann die erste eingegebene Antwort enthalten.

Jedes Programm erhielt nur die ursprünglichen Sensorbilder und
Kopien der eigenen übertragenen Tasten. Bei der ersten Abweichung
von der Gastwahl, auch zwischen Taste und Pause, endete diese
Gegenrechnung einschließlich der abweichenden Wahl. Die nächste
Aufnahme hätte bereits eine fremde Vorgeschichte. Zwei Kontrollen
lassen sich deshalb nur bis zum kürzeren ihrer Verläufe vergleichen.

## Was sich exakt nachspielen ließ

Das jeweils aufgezeichnete Programm reproduzierte alle 952
Fenster mit allen Netzmessungen außer Rechenzeiten und alle 56
Endzustände bytegenau. Hinzu kamen 1 357 Fenster in den beiden
Kontrollen. Wir prüften für jede Variante die Vorschläge
gegen die gespeicherten Kontakte, das gemeinsame Relais, die
Hemmung, die Impulse der 29 Motorzellen in je 32 Takten und
die daraus folgende Decoderwahl. Vor der ersten abweichenden
Übertragung mussten die gemeinsamen Netzmessungen übereinstimmen.
Im entscheidenden Fenster galt das weiterhin für die Ankünfte
aus dem Kern. In den 614 Fenstern, die alle drei Programme
erreichten, entsprachen die gemeinsamen Lagen bei drei Gruppen
genau der Schnittmenge der beiden getrennten Lagenmengen.
Der Rand schloss Lagen aus und fügte keine hinzu.

Die Tabelle zählt die gemeinsam erreichten Fenster. In Klammern
steht die Zahl der Durchgänge mit einer abweichenden Taste oder
Pause innerhalb dieses Vergleichs. Drei und vier bezeichnen
die Zahl der Gruppen ohne Rand. Die Variante mit Rand besitzt
ebenfalls vier Gruppen.

| Quelle | Gastprogramm | Drei gegen vier | Vier gegen Rand | Drei gegen Rand |
|---|---|---:|---:|---:|
| H255 | Drei | 200 (12) | 200 (12) | 272 (0) |
| H257 | Drei | 163 (6) | 127 (7) | 127 (12) |
| H261 | Mit Rand | 127 (6) | 132 (12) | 127 (12) |
| H262 | Mit Rand | 160 (16) | 176 (16) | 160 (16) |

Bei den zwölf Aufgaben aus H257 und ihrer Wiederholung H261
stimmten die Sensorbilder bis einschließlich der jeweils ersten
abweichenden Wahl überein. Das waren 127 Fenster.
Für jedes der drei Programme waren über beide Aufnahmen auch
die dazugehörigen Vorschläge, Motorimpulszeiten und Tasten gleich.
Es handelt sich um zwölf wiederholte Aufgaben. Bei fünf davon
endeten auf H257 beide Gegenrechnungen schon in Fenster 9.
Auf H261 konnten wir den Einfluss des Randes auch in diesen
fünf Folgebildern messen.

## Erste Antwort und zweite Taste

Alle Programme erreichten die zweite Frage auf derselben
Vorgeschichte des jeweiligen Durchgangs. Für jede Aufteilung
steht vor dem Schrägstrich, wie oft das Sollzeichen der einzige
Vorschlag war. Dahinter steht die Zahl richtiger erster Tasten.
Die beiden Programme mit vier Gruppen lieferten in Fenster 9
stets dieselben Vorschläge, Impulszeiten und Tasten.
Die letzte Spalte vergleicht nur diese beiden Programme in
Fenster 10 und nur nach gemeinsam richtiger erster Taste.
Sie zählt zusätzliche Tasten ohne und mit Rand.

| Quelle | Aufgaben | Drei Gruppen | Vier Gruppen | Gemeinsame Folgebilder | Zusatztasten ohne / mit Rand |
|---|---:|---:|---:|---:|---:|
| H255 | 16 | 12 / 12 | 12 / 12 | 12 | 12 / 0 |
| H257 | 12 | 6 / 6 | 10 / 11 | 6 | 6 / 0 |
| H261 | 12 | 6 / 6 | 10 / 11 | 11 | 11 / 0 |
| H262 kurz | 4 | 0 / 0 | 4 / 4 | 4 | 4 / 0 |
| H262 lang | 4 | 0 / 0 | 4 / 4 | 4 | 4 / 0 |
| H262 Tausch | 8 | 0 / 0 | 4 / 6 | 6 | 6 / 0 |

In [H255](H255-results.md) verschob sich der Fragetext um
0, 22, 44 oder 66 Pixel. Die Variante mit Rand reproduzierte
alle 272 Entscheidungen und 16 Endzustände des Programms mit
drei Gruppen. Das umfasst auch die vier Fehlversuche außerhalb
des Suchbereichs. Bei den zwölf zuvor gelösten Aufgaben rief
die bloße Trennung in vier Gruppen nach der richtigen Antwort
eine weitere Taste neben der Ruhevorlage auf. Trotz aktiver
Hemmung gab es jeweils genau einen Motorimpuls, elfmal in Takt
8 und in Durchgang 11 in Takt 7. Mit Rand blieb die Ruhevorlage
allein, ohne Motorimpuls.

In [H257](H257-results.md) und [H261](H261-results.md) waren die ersten
Ordner sechs Zeichen lang. Steht ein a an fünfter Stelle, kann
erst die Trennung der Gruppen die Buchstabenvorlage zehn Pixel
weiter rechts finden, während die Eingabezeile an ihrem Ort bleibt.
Damit wurden die vier ersten Antworten zu Brinax und Brinay
richtig. Die fünfte Verbesserung betraf B zu Brinyx. Hier kamen
x und y gemeinsam an. Die Motorzelle für x feuerte 19-mal,
jene für y 18-mal. Bei B zu Brinxy war die Verteilung gleich.
Dort war x falsch.

In H261 führte die zusätzliche Prüfung der Nachbarstellen
in allen zwölf Fällen in Fenster 10 zur Pause. Ohne Rand
erschien neben dem Ruhevorschlag erneut der Buchstabe, bei
beiden B-Konflikten sogar das Paar x und y. In Takt 8 feuerte
jeweils die eine zugehörige Motorzelle oder beide. Mit Rand
blieb allein der Ruhevorschlag bestehen, ohne Motorimpuls.
Auch die zuvor falsche Taste x blieb dabei unverändert stehen.

Eine Motorwirkung ist von einem Relaisimpuls zu unterscheiden.
In den H257-Durchgängen 0, 1, 3, 4, 5 und 6 lieferten drei und
vier Gruppen ohne Rand dieselben beiden Anschläge. Von Fenster
11 bis 16 übertrugen nur die vier Gruppen weiterhin das
zusätzliche Buchstabensignal. Bei aktiver Hemmung blieben die
Motorzellen in sämtlichen 36 Fenstern beider Varianten still.
Alle sechs Endzustände unterschieden sich trotz gleicher Tasten.

## Der Tausch von x und y

In [H262](H262-results.md) passte die Namensgruppe mit Rand bei Brnx
und Brny zehn Pixel weiter links, bei Brinaax und Brinaay
20 Pixel weiter rechts. Mit drei Gruppen fand sich in keiner der
16 Fragen eine passende Vorlage. In der Motorik gewann bei
A immer h, bei B immer c. Die ersten abweichenden Impulse
der Programme mit vier Gruppen traten jeweils in Takt 1 auf.
Mit beiden Varianten war die erste Taste 14-mal richtig.
Ohne Rand wiederholte sich die erste Taste in allen 16 Fällen.
In Fenster 10 feuerte in Takt 8 eine Motorzelle, bei den vier
B-Konflikten feuerten zwei. Mit Rand blieb jeweils allein der
Ruhevorschlag aktiv, die Motorzellen schwiegen.

Bei Brinaxy und Brinayx wechselten je zwei Vorlagen ihre Orte
bei +10 und +20 Pixeln. Für dieselbe Frage und denselben
letzten Ordner blieben die erkannten Vorlagen bei beiden
Programmen mit vier Gruppen dieselben. Auch die tatsächlichen
Ausgänge änderten sich beim Tausch in keinem der vier Paare.
Die Tabelle nennt die Kennungen der Vorlagen und die erste
Antwort, jeweils zuerst für Brinaxy und dann für Brinayx.

| Durchgänge | Letzter Ordner | Frage | Vorlagen mit Rand | Soll in Reihenfolge xy / yx | Wahl mit Rand |
|---|---|:---:|---|:---:|:---:|
| 8 und 11 | Ymint | A | 10, 12 | y / y | y / y |
| 9 und 10 | Ymint | B | 8, 14 | y / x | x / x |
| 12 und 15 | Xmint | B | 2, 4 | y / x | x / x |
| 13 und 14 | Xmint | A | 0, 6 | x / x | x / x |

Bei A erreichten zwei Vorlagen dieselbe Taste. Bei B erschienen
jeweils x und y gemeinsam. Im Gast waren in jedem der vier Paare
die Kernankünfte an allen Motorzellen, Relais, Hemmung und
Motorimpulse in sämtlichen 32 Takten des Fragefensters gleich.
Bei B erreichten x und y in allen vier Fällen wieder 19 und
18 Impulse. Beide begannen in Takt 1. Die Ankunftssummen
betrugen 989 und 976. Schon die Impulszahl entschied für x.

## Grenzen und Wiederholung

Die Breite des Randes wurde nach der [Bildprüfung H259](H259-results.md)
auf bekannten Aufnahmen gewählt. Die beiden älteren Aufnahmen
und die Wiederholung der sechsstelligen Namen sind daher
Funktionsprüfungen. In H262 wurden andere Längen geprüft.
Der Tausch belegt an diesen vier Paaren, dass das Auslesen
aller bestätigten Vorschläge die Reihenfolge verlieren kann.
Andere Wege im Netz könnten unterschiedliche Informationen
enthalten. Eine richtige Einzeltaste allein belegt weder
Wortverständnis noch den Abschluss einer Doppelaufgabe.

[Lean zu den Nachbarstellen](https://github.com/SirGator/NERVA_Math/blob/1c47e19190d1956ce4cdbaeb041e1d4d3e8fbdd8/research/validation/CheckContactContext.lean)
begründet die Einschränkung zulässiger Lagen.
[Lean zur Vereinigung der Vorschläge](https://github.com/SirGator/NERVA_Math/blob/b21902926debe1b51ac6307e33ad014c65b4539a/research/validation/CheckNeighbourRoles.lean)
beschreibt den Verlust der Fundorte.
[Lean zur gemeinsamen Vorgeschichte](https://github.com/SirGator/NERVA_Math/blob/441d69f88939380784eeeb7f53f67e37ff556604/research/validation/CheckGatedTransfer.lean)
behandelt die deterministische Weitergabe. Die konkreten Wirkungen
auf Impulse und Tasten stammen aus den Nachläufen.

Ab research mit den privaten Archiven H248, H254, H255, H257,
H260, H261 und H262 sowie einem freien Ziel H263. Sieben
Tests bestanden. Die Nachläufe liefen in getrennten Aufrufen
mit je höchstens 8 GiB ohne Swap.

```sh
export OPENBLAS_NUM_THREADS=1
python -B -m unittest intrinsic.test_context_control
python -B -m intrinsic.context_control "$INTR" H257 H255 H261 H262
```

| Privater Nachweis | SHA-256 |
|---|---|
| H263/H255.json | `a04b7be0dfc57f2b6c36d436c6d6dfa76f34beb8fc1ca621ca6fb8f8fb32fc08` |
| H263/H257.json | `df14f6e9c0e8a1822907fd7863b15e36eb0003685543cc75f4992a65c7678670` |
| H263/H261.json | `85f1e6191653602f39f3ac6697f9e75609bf136cfe3f19107601d53822273f3a` |
| H263/H262.json | `dd30520f04e77975e44bd24a54b0f2b022eaad7efa30b31851eb5cb163958321` |
