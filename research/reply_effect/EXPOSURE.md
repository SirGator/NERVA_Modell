# Wie lange wirkt das erste Bild nach?

Der [Größenvergleich TYPE](../observatory/TYPE.md) verwendet die Aufträge
a9 und d9 bei 10 und 28 Punkt mit festem Cursor. Der ergänzende
[Nachlauf](exposure.py) untersucht einen zeitlich begrenzten Wechsel
zwischen den echten Bildern der beiden Aufträge.

## Verfahren

1. Jeder Zustand wird pro Schriftgröße separat betrachtet. F hat frei
   geübt, K im Dialog und Z mit eingefrorener Plastizität. Das
   [Prüfprogramm des Observatoriums](../observatory/glyph_contrast.py)
   vergleicht die vollständigen Bilder bis einschließlich der ersten
   unterschiedlichen Tastenwahl. Bei gleicher Folge prüft es alle 24
   Bilder. Nur wenn ausschließlich die Zielzelle abweicht, lässt sich
   ein Unterschied ihrem Bild zuordnen.
2. Beide Originale werden vom gemeinsamen Zustand samt letzter
   Tastenkopie nachgespielt. Tasten, Motorimpulse einschließlich erster
   Ankunft, Modellzeit, regionale Zählungen und die Prüfsumme des
   Endzustands müssen übereinstimmen.
3. Ausgehend von a9 sieht das Modell für die ersten 1, 2, 4 oder 8
   Fenster die Originalbilder von d9, danach wieder die von a9.
   Umgekehrt wird genauso verfahren. In der ausgetauschten Phase müssen
   die Entscheidungen, Impulszahlen und ersten Ankunftszeiten mit denen
   der jeweils anderen Aufnahme übereinstimmen. Nur Eingaben aus der
   gemeinsamen Aktionsgeschichte sind zulässig.
4. Die erste abweichende Wahl einschließlich Stille beendet den Zweig.
   Der Vergleich endet spätestens in dem Fenster, in dem die beiden
   Originale erstmals verschieden wählen. Bei durchgängig gleicher
   Ausgabe ist die Grenze Fenster 24. Eine Expositionsdauer oberhalb
   dieser Grenze wird ausgelassen.

Der primäre Vergleich betrifft das erste Bild allein. Die längeren
Varianten zeigen, wie empfindlich die Entscheidung auf den Zeitpunkt
des Bildwechsels reagiert. Die vier Varianten teilen sich die
Vorgeschichte und sind keine unabhängigen Versuche.

## Ergebnisse vom 12. Dezember 2026

**Ein einziges anderes Anfangsbild änderte in drei von zwölf Nachläufen
eine spätere Entscheidung.** Jedes Mal wechselte die Ausgabe zwischen
einer Taste und Stille. Über alle vier Dauern gab es acht solche
Änderungen in F und K sowie vier direkte Wechsel zwischen A und D in Z.
Die direkten Buchstabenwechsel traten somit auch ohne weitere
Plastizität auf.

Alle 288 unveränderten Entscheidungen und die zwölf Endzustände wurden
exakt reproduziert. Bis zur ersten unterschiedlichen Ausgabe oder bis
Fenster 24 unterschieden sich jeweils nur 55 Pixel bei 10 Punkt und
246 Pixel bei 28 Punkt, alle im Zielzeichen. Innerhalb einer Größe und
Aufgabe waren die Ausgangsbilder in F, K und Z identisch.

In der Tabelle bezeichnet die erste Aufgabe die Originalfolge.
Die Austauschbilder stammen jeweils von der anderen Aufgabe.
Jeder Eintrag nennt das erste abweichende Fenster ab eins und die
Änderung gegenüber dem Original. Ein Strich bedeutet gleiche Wahl bis
zur angegebenen Grenze.

| Punkt | Zustand | Original | Grenze | 1 Bild | 2 Bilder | 4 Bilder | 8 Bilder |
|---:|---|---|---:|---|---|---|---|
| 10 | F | a9 | 24 | – | – | – | – |
| 10 | F | d9 | 24 | 11 still → A | – | – | – |
| 10 | K | a9 | 24 | – | – | – | – |
| 10 | K | d9 | 24 | 17 still → D | – | 21 D → still | – |
| 10 | Z | a9 | 24 | – | – | – | – |
| 10 | Z | d9 | 24 | – | – | – | 20 D → A |
| 28 | F | a9 | 24 | – | – | – | – |
| 28 | F | d9 | 24 | – | 11 A → still | 11 A → still | – |
| 28 | K | a9 | 24 | 13 D → still | – | – | 13 D → still |
| 28 | K | d9 | 24 | – | 17 still → D | – | – |
| 28 | Z | a9 | 19 | – | – | 19 D → A | – |
| 28 | Z | d9 | 19 | – | 19 A → D | – | 19 A → D |

Nur in Z bei 28 Punkt wählten die Originale unterschiedlich. Dort
erreichten drei der acht Austauschfolgen die Wahl der Gegenaufnahme
in Fenster 19. In allen übrigen Paaren wählten die Originale für a9
und d9 zu jedem Zeitpunkt gleich. Die neun dort beobachteten Änderungen
entstehen erst durch den Wechsel zwischen den Bildfolgen.

Eine längere Darbietung des anderen Anfangsbilds erzeugt nicht
zwangsläufig einen stärkeren Effekt. In F bei 10 Punkt genügte ein
einziges a9-Bild, während zwei, vier und acht Bilder die Wahl unverändert
ließen. In allen 48 Nachläufen änderte sich mindestens eine erste
Impulsankunft, in zwölf die Impulszahl und in zwölf die Wahl. Das
belegt eine Abhängigkeit von der Bildfolge. Ob das Modell einen Auftrag
korrekt ausführt, wird separat am vollständigen sichtbaren Ergebnis
gemessen.

## Nachrechnen

Aus `NERVA_Modell/research` verweist `D` auf das lokale Archiv
`Messungen/Beobachtung/20261212`. Die Befehle benötigen die abgeschlossenen
Aufnahmen und den zugehörigen Beobachter.

```bash
set -e
python3 -B -m unittest reply_effect.test_exposure reply_effect.test_glyph
export NERVA_OBSERVER_BINARY="$D/symbols/observe-rate"
umask 077
out=$(mktemp -d "$D/Erstbild-XXXXXXXX")
for size in 10 28; do
  for arm in F K Z; do
    python3 -B -m reply_effect.exposure "$D"/glyphsize"$size$arm"{a9,d9}71 \
      --report "$D/Dialog/silence1/report.json" --jobs 3 > "$out/$size$arm.json"
  done
done
python3 -B - "$out" <<'PY'
import json, sys
from pathlib import Path
from reply_effect.exposure import summarize
reports = [json.loads(p.read_text()) for p in Path(sys.argv[1]).glob("*[FKZ].json")]
print(json.dumps(summarize(reports), indent=2))
PY
```

In `changes` steht das erste andere Ausgabefenster ab eins, jeweils
zuerst für a9 als Original, dann für d9. `null` bedeutet hier, dass
keine Änderung beobachtet wurde. `matches` kennzeichnet die Übereinstimmung
mit der anderen Wahlfolge. Bei zwei durchgängig gleichen Originalfolgen
ist dieser Vergleich nicht definiert und das Feld enthält zweimal `null`.
