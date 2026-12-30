# Hilft häufigeres Abwechseln?

**Auf acht Starts änderte die Reihenfolge der Wiederholungen die
gemeinsame Trefferquote nur wenig.** Bei ausschließlich motorischem
Lernen lag sie in allen zwölf Varianten bei 22,40 %. Wenn auch die
inneren Kontakte weiterlernten, reichte sie von 17,19 bis 18,49 %.
Vor den Wiederholungen hatte sie 29,95 % betragen.

[Ausgangsbefund](interference.md) · [Ablauf](spacing.py) ·
[Antworten](results/spacing.json.gz) · [Messwerte](results/spacing-estimates.json.gz) ·
[Nachzählung](audit_spacing.py)

## Was sich zwischen den Versuchen ändert

Nach jeweils 36 Übungen von A und B folgen 36 Wiederholungen von
A und zwölf von B. Die Bilder, motorischen Zielimpulse und ihre
Reihenfolge innerhalb jeder Aufgabe bleiben gleich. Wir wechseln,
wie viele aufeinanderfolgende Beispiele einer Aufgabe das Netz
sieht und welche Aufgabe den ersten Teilblock stellt. Die
Bildansichten der Prüfungen sind bei keiner Übung zu sehen.

| Übungsfolge mit beiden lernfähigen Bereichen | A nach 120 Übungen | B nach 120 Übungen | Mittel |
|---|---:|---:|---:|
| 12-mal je drei A und ein B | 25,52 % | 10,42 % | 17,97 % |
| 12-mal je ein B und drei A | 25,52 % | 10,42 % | 17,97 % |
| Zweimal je 18 A und sechs B | 25,52 % | 10,94 % | 18,23 % |
| Zweimal je sechs B und 18 A | 24,48 % | 10,42 % | 17,45 % |
| 36 A gefolgt von zwölf B | 25,52 % | 11,46 % | 18,49 % |
| Zwölf B gefolgt von 36 A | 24,48 % | 9,90 % | 17,19 % |

Pro Zeile und Aufgabe sind es 192 Wechsel. Jeder verlangt für
dasselbe Bild die beiden richtigen gegensätzlichen Handlungen.
Bei ausschließlich motorischem Lernen gelingen am Ende jeweils
62/192 bei A und 24/192 bei B. Die vor der Wiederholung richtigen
A-Fälle bleiben dabei in nur 26 Fällen richtig. 36 kommen hinzu.
Auch bei B sind 18 erhaltene und sechs hinzugekommene Fälle
zu unterscheiden.

## Was bei gleicher Quote verschieden bleibt

Jede der elf weiteren Abfolgen wird mit der Folge aus drei A
und einem B verglichen. Bei ausschließlich motorischem Lernen
stimmen die Zeiten aller 32 motorischen Zellen über alle Fragen
bei 672 von 704 Vergleichen exakt überein. Bei zusätzlichem
innerem Lernen sind es 265 von 704. An der Zahl der Treffer allein
ist die Veränderung der Dynamik nur teilweise erkennbar.

Die Serie liefert einen negativen Hinweis zur gewählten Aufteilung
36 zu zwölf. Sie prüft weder eine gleiche Dosis beider Aufgaben
noch den Einfluss wachsender Abstände zwischen den Wiederholungen.
Bei den 1.536 Simulationen waren acht Starts, beide Aufgabenrollen,
vier Belegungen, zwei Lernbedingungen und zwölf Folgen vertreten.
Die Laufzeit betrug 455 s bei vier Arbeitern und 1.731 CPU-Sekunden.
Der unabhängige Prüfer hat 46.080 Entscheidungen über die fünf
Messzeitpunkte nachgezählt.

~~~sh
p=sensory_organization/results
python3 -B -m sensory_organization.spacing "$p/spacing.json.gz" \
  --estimates "$p/spacing-estimates.json.gz"
python3 -B -m sensory_organization.audit_spacing "$p/spacing.json.gz" \
  "$p/spacing-estimates.json.gz"
~~~

Der erste Befehl erzeugt mit neuen Pfaden und zusätzlich
`--binary target/release/examples/sensory_organization
--folder /tmp/nerva-spacing --jobs 4` die Rohdaten mit
[Version d56b682][engine] neu.

[engine]: https://github.com/SirGator/NERVA_Modell/tree/d56b682e9d5e7cac210f85582745336598b3de0e/research/examples/sensory_organization
