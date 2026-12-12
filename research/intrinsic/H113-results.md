# H113 · Kann man einzelne Eingaben nach der Refraktärzeit noch trennen?

[Plan](H113.md) · [Optik](H112-results.md) · [Rezeptor](../examples/receptor_counts.rs) ·
[Externe Auswertung](refractory.py) ·
[Lean](https://github.com/SirGator/NERVA_Math/blob/b019e60fef311f52ceeafceab4e7790212acb146/research/validation/CheckTerminalRefractory.lean)

**Der Beginn einer Bildänderung half dem externen Beobachter, eine
Schriftzelle oder zwei bekannte Aufgaben zu unterscheiden.** Bei 64
Teilungen und begrenzter Mischung waren es 98,41 % für das neue
Wortpaar, wenn es gerade erschien. War die Datei schon offen, waren
es 52,98 %. Der Beobachter kennt beide möglichen Bilder und deren
Raten vorab. Er ist ein Messinstrument außerhalb des Systems.
NERVA hat diese Zuordnungen weder gelernt noch erhalten.

## Gemessene Treffer nach dem Eingangsneuron

Pro Zeile und Modus 4 096 Beobachtungen zu 320 ms mit 2 048
verschiedenen Initialisierungen je Alternative. Der Startwert jeder
Beobachtung ist neu. Gleiche Versuchszellen verschiedener Modi sind
somit keine gepaarten Stichproben. Bei Gleichstand wird ein halber
Treffer gezählt. Prozentwerte, einheitliche Rundung auf zwei Stellen.

| Raster | Bildpaar | Helligkeit | Änderung | Mischung | Mischung bis 120 Hz |
|---|---|---:|---:|---:|---:|
| 16 | L / P | 50,37 | 100,00 | 99,95 | 99,78 |
| 16 | H106 erscheint | 51,71 | 100,00 | 99,85 | 99,58 |
| 16 | Wort erscheint | 51,05 | 94,65 | 91,77 | 50,32 |
| 16 | Wort bereits offen | 50,56 | 50,00 | 49,44 | 49,76 |
| 64 | L / P | 50,61 | 100,00 | 99,83 | 100,00 |
| 64 | H106 erscheint | 56,74 | 100,00 | 100,00 | 100,00 |
| 64 | Wort erscheint | 53,49 | 100,00 | 100,00 | 98,41 |
| 64 | Wort bereits offen | 52,49 | 50,00 | 51,61 | 52,98 |
| 128 | L / P | 52,17 | 94,95 | 87,67 | 60,40 |
| 128 | H106 erscheint | 60,69 | 100,00 | 100,00 | 100,00 |
| 128 | Wort erscheint | 56,35 | 100,00 | 100,00 | 100,00 |
| 128 | Wort bereits offen | 56,81 | 50,00 | 55,64 | 54,52 |

„H106“ bezeichnet dieselben beiden Aufgaben wie in allen sieben
Größen. „Wort“ steht für „contents“ gegen „location“ im identischen
Satz. Für „erscheint“ dient die leere Laborvorlage als optischer
Vorgänger. Für „bereits offen“ fehlt der Vorgänger. Bei L und P
ist er die leere Eingabezeile, der Cursor bewegt sich mit.
Der Tausch nur der Schriftzelle in L schafft für beide Buchstaben
dieselbe Umgebung. Alle Rezeptoren beginnen ohne vorherige Impulse.
Die Budgetvorgabe gilt über die zwölf Kalibrierbilder, die Begrenzung
kann die Ereigniszahl weiter reduzieren. Es sind 256, 4 096 bzw. 16 384
Helligkeitskanäle, On und Off benötigen das Doppelte und beide
Verfahren zusammen das Dreifache. Das sind keine neuen Netzgrößen.

## Warum weder mehr Kanäle noch eine einfache Begrenzung immer helfen

* Im 16er Raster und der Wortaufgabe nach Einblendung erreichten im
  reinen Änderungsmodus von durchschnittlich 4 355,5 Rohereignissen
  auf den unterschiedlichen Kanälen noch 1 288,1 den Ausgang des
  Rezeptors. Die Treffer desselben Auswertungsverfahrens sanken von
  99,98 % vor der Refraktärzeit auf 94,65 % danach.
* Im selben Raster senkte die feste Kappung die Zahl unterscheidbarer
  Kanäle der Mischung von zwölf auf sechs. Damit blieben nur die sechs
  Helligkeitsunterschiede übrig. Bei 64 Teilungen blieben von 58
  Kanälen 35 erhalten. Die Helligkeitskomponente allein hatte dort 29.
* Bei L gegen P im 128er Raster fiel der Wert der Mischung von
  87,67 % auf 60,40 % mit Begrenzung. Rastergrenzen, bewegter
  Cursor und Begrenzung verändern zusammen die Messung. Die Position
  der zwei Buchstaben wurde für diese Diagnose nicht variiert.
* Bei Kaltstart erzeugt der Änderungszweig in beiden Fällen keine
  Ereignisse. Dort sind 50 % die Folge eines Gleichstands
  aller Entscheidungen. Bei ungefähr 50 % ohne Gleichstände liegt der
  übliche binomiale Standardfehler bei rund 0,78 Prozentpunkten
  unter einer Annahme unabhängiger Versuche. Kleine Abweichungen
  sind kein Nachweis einer Verbesserung. Auch eine fehlerfreie
  Stichprobe beweist keine Fehlerfreiheit auf neuen Bildpaaren.

## Rechenweg und Kontrollen

Das [native Modell](https://github.com/SirGator/NERVA/tree/73c3e57c15924f7a71c0700c280e4bcb33578ba0)
erzeugt über den Poisson-Wandler die zeitlich sortierten Ereignisse.
Das Eingangsneuron aus H106 hat Schwelle eins und 1 ms Refraktärzeit.
Bei frischem Start erzeugt der Code 32 Intervalle zu 10 ms ab
Ratenübergabe bei 1 µs. Die in H112 skalierten Raten werden als
Float32 übergeben. Absolute Kanalnummern bleiben erhalten.
Der erste Start jeder Seite in allen 48 Kontrasten wurde zusätzlich
auf dem gesamten Sensor ausgeführt. Alle 96 Prüfungen stimmten
für Rohzählung und durchgelassene Impulse mit der schnellen
Berechnung auf den verschiedenen Kanälen exakt überein.

Für jeden unterschiedlichen Kanal zählt der Beobachter die Impulse
mit Vorzeichen der Ratendifferenz. Die Entscheidungsschwelle ist die
Mitte beider erwarteten vorzeichenbehafteten Summen. Für den Ausgang
wird die stationäre Näherung r / (1 + 0,001 r) eingesetzt. Der
Lean-Beweis zeigt die Verkleinerung der Ratendifferenz in dieser
Näherung und höchstens 320 Ereignisse bei 1 ms Mindestabstand im
Fenster. Er beweist weder einen exakten Erwartungswert beim Neustart
noch eine bestimmte Trefferquote.

Aus `NERVA_Modell/research` mit privatem Archiv I, Ergebnisordner D
und Pfad R zum gebauten Programm. 196 608 Beobachtungen, Startwerte
113 000 000 bis 113 196 607. Alle 48 Ergebnisse bleiben einschließlich
seitenspezifischer Treffer, Gleichstände und Zählstatistiken lokal.

```bash
umask 077
cargo test --locked --offline --release --example receptor_counts
cargo build --locked --offline --release --example receptor_counts
python3 -B -m intrinsic.refractory "$I" "$D/changes.json" "$R" "$D/stats.json"
```

Der nächste Test muss den Anfang der Lesephase unterscheiden. Eine
Datei selbst zu öffnen macht die Zeile einmal sichtbar. Für längeres
Lesen oder eine bereits offene Aufgabe wird auch weiterhin ein
Eingang für unveränderte Helligkeit benötigt. Die bisherige Evidenz
bezieht sich auf die Eingangsstufe, vor jeder motorischen Wahl.
