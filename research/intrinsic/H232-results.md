# H232 · Die Hemmung unterdrückte fünf unmittelbare Folgetasten

[Plan](H232.md) · [Beide Ausgänge](successor_control.py) · [Nur Ruhe](successor_rest.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/034f6071bced7bcc5fc248d56f3aae836f8d9b08/research/validation/CheckSuccessorIntervention.lean)

**In fünf Folgen hätte das Netz ohne den zusätzlichen Ruhestrom
gleich nach der Ausgabe weitergetippt.** Drei der Ausgaben
lösten den Auftrag und zwei zeigten den falschen Befehl.
Damit lässt sich eine wirksame Unterdrückung von Motoraktivität
belegen. Die Hemmung unterscheidet den Erfolg der Handlung
offenbar nicht zuverlässig.

## Methode

Zwei getrennte Nachläufe auf den Aufnahmen von
[H231](H231-results.md) beginnen jeweils am selben Kurszustand.
Im ersten Lauf bleiben sämtliche zeitlichen Kontakte erhalten,
beide Ausgänge sind abgetrennt. Der zweite entfernt ausschließlich
die zusätzliche zeitliche Hemmung. Die räumliche Vorhersage
bleibt in beiden Fällen aktiv. Die alternative Wahl gelangt
nie in den Gast. Wir beenden jede Gegenprobe mit der ersten
abweichenden Wahl, bevor deren eigene optische Wirkung oder
Tastenkopie erforderlich wäre. Alle Fenster sind ab null gezählt,
der erste freie Blick auf den Folgeauftrag ist Fenster 9.

Als Kontrolle diente der vollständige frühere Verlauf
[H227](H227-results.md). Bei abgetrennten Ausgängen stimmten
alle 136 Fenster, 92 gesendeten Tasten und 8 009 Motorimpulse
sowie die übrigen Netzwerte überein. Ausgenommen sind Laufzeiten
und das neue Messfeld. Auch in den 106 verglichenen Fenstern
von H231 stimmten die Eingänge und abgetrennten Antworten mit
H227 überein. Die alleinige Abtrennung der Ruhe erlaubte den
Vergleich von 120 Fenstern.

## Erste abweichende Wahl

Die linke Seite jedes Pfeils ist die im Gast ausgeführte Wahl.
Die letzte Spalte zählt die Motorimpulse im zweiten Vergleich
mit und ohne zeitliche Hemmung im angegebenen Fenster.

| Aufgabe | Beide Ausgänge abgetrennt | Nur Ruhe abgetrennt | Motorimpulse |
|---|---|---|---:|
| 18 | 10 · s → u | 12 · Pause → a | 0 / 298 |
| 19 | 10 · w → u | 13 · Pause → a | 0 / 116 |
| 20 | 16 · Pause → u | 16 · Pause → u | 0 / 78 |
| 21 | 10 · w → j | 13 · Pause → k | 0 / 121 |
| 22 | 10 · w → j | 13 · Pause → k | 0 / 119 |
| 23 | 16 · Pause → f | 16 · Pause → f | 0 / 84 |
| 24 | 10 · w → j | 13 · Pause → Leertaste | 0 / 126 |
| 25 | keine Abweichung | keine Abweichung | 21 / 21 im letzten Fenster |

Bei 18, 19, 21, 22 und 24 trat der erste zusätzliche erregende
Eingang in Fenster 10 auf. Die erste motorische Abweichung folgte
jeweils im zweiten Takt dieses Fensters. Die betroffene Zelle
feuerte mit Anbindung 5, 5, 6, 7 und 6 Mal, abgetrennt 0, 0,
1, 1 und 1 Mal. Die ersten drei Fortsetzungen passten zur
Aufgabe. Die letzten zwei vervollständigten den falschen Befehl.

Bei denselben fünf Folgen fiel im zweiten Vergleich die erste
Änderung des Hemmstroms mit der ersten abweichenden Wahl zusammen.
Bei 20 und 23 dagegen führte schon Fenster 15 mit Hemmung zu
einem einzigen Motorimpuls gegenüber 185 ohne Hemmung. In beiden
Fällen gewann Enter. Die unterschiedliche Wahl in Fenster 16
kann daher auch auf den früheren Unterschied zurückgehen.
[Lean](https://github.com/SirGator/NERVA_Math/blob/034f6071bced7bcc5fc248d56f3aae836f8d9b08/research/validation/CheckSuccessorIntervention.lean)
zeigt diese Grenze der Zuordnung an zwei Gegenbeispielen.
Dasselbe frühere Tastenprotokoll lässt verschiedene interne
Verläufe zu.

## Überlappung und Reichweite

In den 72 ursprünglichen Fenstern der ersten Aufgaben deckte
die Bildhemmung alle 36 zeitlichen Ruhevorhersagen ab. In
den 64 zweiten Fenstern kam jede der 25 Ruhevorhersagen neu
hinzu. Nur in den gemeinsamen Präfixen des ersten Vergleichs
waren 36 von 40 Ruhevorhersagen überdeckt und fünf von 25
erregenden Vorhersagen neu. Die Nenner hängen vom jeweiligen
Abbruchzeitpunkt ab. Die sieben veränderten Wahlen belegen
weder sieben richtige Handlungen noch eine bewusste Entscheidung
zu warten. Für die restlichen Pausen gibt es hier keine
einzelnen Gegenproben.

## Reproduktion

Mit derselben [NERVA-Version](https://github.com/SirGator/NERVA/tree/947480fc19313ca9f2a15362d835542d30ba1688)
wie H231 ab `research/`, in einer 8-GiB-Gruppe ohne Swap und
mit freiem Zielordner. Die neun Python-Tests und die 21
nativen Tests des zweiten Vergleichs bestanden.

```sh
python -B -m unittest intrinsic.test_successor_control intrinsic.test_successor_rest
python -B -m intrinsic.successor_control "$INTR" "$INTR/setup-H232/disconnected.json"
python -B -m intrinsic.successor_rest "$INTR/H231" "$INTR/setup-H232/rest.json"
```

SHA-256 für beide abgetrennten Ausgänge
`492b884bac5ea340a5f0900f7d5d283e09274e5eaf723ec66c738d87d2aa777a`.
SHA-256 für die abgetrennte Ruhe
`d7861985b40f144e7dc642c88ec8b1c679884c2759b6dcce9ca6046652ebc4cb`.
