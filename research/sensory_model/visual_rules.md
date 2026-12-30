# Wie das visuelle Modell nach dem letzten Bild weiterlernt

**Auch in einer Pause ohne Impulse können sich Gewichte ändern.**
Wir ließen das reguläre Sehmodell nach dem letzten Bild 100 ms
weiterlaufen und teilten seinen Zustand dann in zwei Kopien.
Auf einer löschten wir nur die kurzfristigen Lernspuren an den
Kontakten. Auf der anderen blieben sie erhalten. Mit Dreifaktorregel
und Neuromodulation änderten sich in den nächsten 500 ms auf der
zweiten Kopie in jedem der 24 Starts Gewichte. Auf der ersten
änderte sich kein einziges.

Die spätere Bildantwort blieb fast immer gleich. Unter **2.304**
gepaarten Bildprüfungen in beiden Profilen gab es drei andere
Kernimpulsfolgen, keine andere Motorimpulsfolge und keine andere
Tastenauswahl. Eine Messung allein an der Tastatur hätte das
Weiterlernen in der Pause vollständig übersehen.

Der [Versuch mit Hemisphären](visual_hemispheres.md) prüft
getrennt, wie eine zweite Bildfolge den Erhalt der ersten
beeinflusst.

Im [VGA-Gast](visual_guest.md) kann bei anderer Sensorik sogar ein
aktives Lernsignal an markierten Kontakten vorliegen, während die
Gewichte wegen der Rundung unverändert bleiben.

[Versuchsplan](VISUAL_RULES_PLAN.md) · [Modell](../../Modell/README.md) ·
[Ablauf](../examples/visual_placement/rules.rs) ·
[Messdaten](results/visual-rules.jsonl.xz) · [Werte je Start](results/visual-rules-estimates.json.gz) ·
[Nachrechnung](audit_visual_rules.py)

![Gewichte, die zwischen 100 und 600 ms Pause ihren Wert ändern, je Profil und Start](../sensory_organization/figures/visual-rules.svg)

## Was die Regelwahl bewirkt

In 96 von 96 Vergleichen entsprach der gesamte gemessene Verlauf
mit automatischer Auswahl dem Verlauf mit der erwarteten,
ausdrücklich gewählten Regel. Die Zahl der automatischen Vergleiche
ergibt sich aus 24 Starts, zwei Profilen und zwei Einstellungen
der Neuromodulation. Die expliziten Wiederholungen prüfen die
Regelwahl. Wir zählen jeden Start in der folgenden Tabelle nur einmal.

| Profil und Neuromodulation | Automatische Regel | Kontakte mit Lernspur nach 100 ms | Andere Gewichte als zu Beginn | Weitere Änderungen zwischen 100 und 600 ms |
|---|---|---:|---:|---:|
| Kortikal, aus | Paar | 0 | 18.482 | 0 |
| Kortikal, an | Dreifaktor | 18.530 | 7.715 | 5.944 |
| Hippocampal, aus | Dreifaktor | 17.154 | 0 | 0 |
| Hippocampal, an | Dreifaktor | 17.187 | 5.838 | 3.432 |

Jede Zahl zählt Kontakte über 24 Starts mit je 4.936 Kontakten.
Die letzte Spalte vergleicht den jeweiligen Endwert mit dem
Wert bei 100 ms. Derselbe Kontakt kann in beiden Zeitabschnitten
vorkommen. Die ersten beiden schwarzen Bildfenster gehören bereits
zum Stand bei 100 ms. In diesen Fenstern können noch Impulse auftreten.

Die Paarregel ändert die Gewichte bei zeitlich benachbarten
Impulsen unmittelbar. Bei ihr blieben im zusätzlichen Intervall
beide Kopien in allen vier Bedingungen unverändert. Ohne
Neuromodulation änderte die Paarregel über die gesamte Übung
und die ersten 100 ms im hippocampalen Profil 17.148 Gewichte.
Die Dreifaktorregel hinterließ dort 17.154 markierte Kontakte
bei unveränderten Gewichten. Im kortikalen Profil waren bei
expliziter Dreifaktorregel ohne Neuromodulation 18.482 Kontakte
markiert und ebenfalls alle Gewichte unverändert.

## Was während der zusätzlichen halben Sekunde passiert

| Dreifaktorregel mit Neuromodulation | Kortikal | Hippocampal |
|---|---:|---:|
| Mindestens 50 geänderte Endgewichte | 23 von 24 | 21 von 24 |
| Spannweite über die Starts | 7 bis 383 | 3 bis 241 |
| Geänderte Seheingänge | 4.393 | 2.530 |
| Geänderte Kontakte im Kern | 1.551 | 902 |
| Geänderte Motorkontakte | 0 | 0 |
| Einzelne Gewichtsänderungen | 249.959 | 121.924 |

Wir hatten mindestens 20 Starts mit jeweils mindestens 50
geänderten Endgewichten gefordert. Bei allen 48 Profil-Start-Paaren
war das zusätzliche Intervall frei von Sensor-, Kern- und
Motorimpulsen. Die lokalen Lernsignale beider Kopien stimmten am
Ende überein. Alle geänderten Kontakte hatten vorher eine Spur.
Nach dem Löschen der Spuren blieb das Gewicht an jedem Kontakt
gleich. Damit sind die [vorab festgelegten Kriterien](VISUAL_RULES_PLAN.md)
erfüllt.

Bei jeder folgenden Prüfung sah eine eigene eingefrorene Kopie
eines der 48 Bilder. Die drei Abweichungen betreffen das kortikale
Profil. Bei Start 31657 änderten sich die Impulszeiten beim i in
`zoom` und die Impulsfolge beim x in `font`. Beim x sank auch die
Zahl der Kernimpulse von 110 mit erhaltenen Spuren auf 109 nach
dem Löschen. Bei Start 31668 verschob sich beim m in `base` ein
Impuls. Alle drei Bilder kamen bereits in der Übung vor.
Keiner der Vergleiche enthält eine Solltaste oder eine externe
Bewertung. Ob die späteren Gewichtsänderungen für eine andere
Aufgabe nützlich sind, bleibt offen.

## Einen Start prüfen

Die ersten beiden Aufrufe im Verzeichnis `research` prüfen das
hippocampale Profil bei aktiver Neuromodulation. Im dritten Aufruf
fehlt das lokale Signal. Der Versuch schaltet die Neuromodulation
nur auf ausdrückliche Anforderung ein. Die
[Live-Anwendung](../../Modell/README.md#welche-lernregel-ist-aktiv)
aktiviert sie im hippocampalen Profil standardmäßig.

```sh
python3 -B -S -m sensory_model.build --offline --test --visual-placement
python3 -B -S -m sensory_model rules --seed 31650 --architecture hippocampal --neuromodulation
python3 -B -S -m sensory_model rules --seed 31650 --architecture hippocampal
python3 -B -S -m sensory_model rules --seed 31650 --architecture hippocampal --rule pair
```

Der zweite Aufruf zeigt in `counts.rest` 194 Kontakte mit
geändertem Gewicht und in `counts.rest_updates` 5.926 einzelne
Änderungen. `pause` zeigt die zehn Fenster beider Kopien.
Der dritte Aufruf liefert 703 Lernspuren und null geänderte
Gewichte. Der letzte wählt beim gleichen Profil die Paarregel.

## Nachrechnung

Die beiden Auswertungen prüfen 288 Modelle der Starts 31650 bis
31673. Dazu gehören 20.160 Übungs- und Pausenfenster, 28.224
Bildprüfungen einschließlich der schwarzen Kontrollen sowie
7.107.840 Gewichtswerte. Alle schwarzen Prüfbilder blieben still.
Für eine erneute Simulation aller 288 Modelle kann man die zweite
Zeile mit Python um `--binary target/release/examples/visual_placement`
ergänzen. Bei der Wiederholung stimmten alle 288 Simulationen mit
dem Archiv überein.

```sh
export OPENBLAS_NUM_THREADS=1
p=sensory_model/results/visual-rules
python3 -B -m sensory_model.visual_rules "$p.jsonl.xz" --estimates "$p-estimates.json.gz"
python3 -B -m sensory_model.audit_visual_rules "$p.jsonl.xz" "$p-estimates.json.gz"
python3 -B -m sensory_organization.visual_rules_figure
```
