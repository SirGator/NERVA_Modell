# H255 · Vier neue Aufgaben bei 44 Pixeln Versatz gelöst

[Plan](H255.md) · [Gastlauf](https://github.com/SirGator/NERVA_Modell/blob/636afe38268dadd825020153ec61e05c0f4f3c41/research/intrinsic/shift_study.py) · [Bildprüfung](https://github.com/SirGator/NERVA_Modell/blob/19b827867f1665cd83b2f215da7b9c9d7923b998/research/intrinsic/shift_audit.py) · [Beobachter](H254-results.md)

**Bei zwei Leerzeichen vor „Give“ blieben alle vier Antworten
korrekt am Prompt stehen.** Diese Lage war im Unterricht und in
der bisherigen Ortsprüfung unbekannt. Bei drei Leerzeichen
gelang keine der vier Antworten. Der Wechsel liegt zwischen
zwei konkret geprüften Positionen bei einem technisch vorgegebenen
Suchradius. Er ist kein Hinweis auf eine Intelligenzschwelle.

## Sichtbare Handlungen

Das Labor richtete in Debian die beiden Ordner über Thunar ein.
Die Aufgabe.txt und das Terminal waren bereits geöffnet. Alle
16 Versuche begannen am identischen Lernstand von H248. In allen
Fällen tippte das Netz zunächst l, s und Enter und zeigte damit
die geforderte Ordnerliste an. Dann wechselte das Labor die
Aufgabe im Editor. Die vier Kombinationen aus zwei Listen und
zwei Fragen erschienen bei jedem Abstand genau einmal.

| Leerzeichen | Gemessener Versatz | Erkanntes Vorbild im ersten Fragebild | Vollständige Folgen | Motorimpulse im ersten Fragefenster |
|---:|---:|---:|---:|---:|
| 0 | 0 Pixel | 4/4 | 4/4 | 395–398 |
| 1 | 22 Pixel | 4/4 | 4/4 | 431 |
| 2 | 44 Pixel | 4/4 | 4/4 | 429–431 |
| 3 | 66 Pixel | 0/4 | 0/4 | 425–428 |

Für Brinx und Ymint war die Antwort auf den Anfang des letzten
Namens y und auf das Ende des ersten Namens x. Für Briny und
Xmint umgekehrt. Bei 0, 22 und 44 Pixeln erscheinen jeweils
genau diese Zeichen, ohne Enter. Die Eingabezeile, die
unveränderte Liste und die tatsächlich gesendete Einzeltaste
wurden unabhängig geprüft. Bei 66 Pixeln tippte das Netz bei
beiden Listen für den Anfang des letzten Namens `cueu vqr`.
Für das Ende des ersten Namens sendete es beide Male c, u,
Enter, Enter. Diese Folgen stammen aus dem isolierten Gast.

## Auslese und Motorik

Auf den zwölf erfolgreichen Fragebildern fand sich genau eine
passende Vorlage. Ihre erste Gruppe verschob sich entsprechend
der Frage. Die beiden anderen Gruppen blieben am gleichen Ort.
In allen 84 anschließenden Fenstern erkannte der Weg die
Ruhevorlage, die Motorik war gehemmt, es gab keinen Motorimpuls
und keine Taste. Alle bis zur Frage aufgenommenen Bilder,
Tasten und Netzmessungen waren innerhalb jedes Vergleichs
identisch, abgesehen von Rechenzeiten.

In [H252](H252-results.md) scheiterten die vier eingerückten
Fälle bei 22 Pixeln. Die Wiederholung mit dem veränderten
Abruf zeigte an derselben Stelle dieselben Sensorbilder bis
einschließlich der ersten Frage. [H256](H256.md) prüft den
Programmwechsel in beiden Richtungen. Der [Lean-Beweis](https://github.com/SirGator/NERVA_Math/blob/fb596cdfb5303f27ac114f473079fe54a90aea94/research/validation/CheckDisplacementBound.lean)
erklärt die hinreichende Reichweite für passende Kopien.
Ein größerer Abstand schließt eine nähere Kopie rechnerisch
nicht aus. Beim beobachteten Versatz 66 lag für keine der vier
Fragen eine solche passende Gesamtvorlage im Bereich bis 64 vor.

Die Auslese kennt die beiden Satzmuster, die Zeichen x und y
und die Positionen der Namen aus früheren Untersuchungen.
Geprüft wurde die Verlagerung der Frage relativ zum Terminal.
Die Übertragung auf andere Formulierungen oder die Bedeutung
der Wörter ist offen. [H257](H257-results.md) zeigt eine
Grenze bei längeren Namen am selben festen Zeilenanfang.

## Nachvollziehbarkeit

Alle 272 verlustfreien Sensorbilder zeigten die richtige
kalibrierte Aufgabe. Der Nachlauf reproduzierte alle 272
Netzantworten und 16 Endzustände. Die Aufnahme umfasst
4 318 Bilder in 431,8 Sekunden, davon 128 Wiederholungen.
Bei 30 Pixelmessungen in drei Kamerabildern war der
Helligkeitsfehler größer als 24, maximal 32. Der Vergleich
mit allen 51 kalibrierten Textzeilen bestätigte in allen
1 278 geprüften Kamerabildern die richtige Zeile mit einer
Mindestreserve von 109. Die 84 eigenen Tasten sind getrennt
von allen Laborhandlungen erfasst.

Ab research mit privaten Vorgängern, leerem Ziel und separatem Gast.

```sh
export OPENBLAS_NUM_THREADS=1
mkdir "$INTR/H255"
python -B -m intrinsic.shift_study "$INTR/H255" --guest "$GUEST"
python -B -m intrinsic.shift_audit "$INTR/H255"
```

| Privater Nachweis | SHA-256 |
|---|---|
| Versuch | `439245c677a6b95cbc238a090b9c3871c1bf378e2d130165496c03c9e7970d5e` |
| Gastfilm | `a7d2981ac5a14ff54a90fe835e91fca58cd00f9245efc5182fc86b04a9102be2` |
| Messverlauf | `a3cf39149ab8804eff9c9936db87497f9e3ad81c7e9b4791e5f63eff2b024bbf` |
| Nachprüfung | `4d5bcc72ca36c6cadf1dab30c30a45500092845f95452c0de9736833ed301479` |
