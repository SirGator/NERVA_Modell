# H143 · Die letzten Kernimpulse fielen in die ersten 20 ms ohne Sehimpulse

In allen 54 Nachläufen verstummten beide Sehwege ab dem zweiten
schwarzen Bild. Die acht regionalen Impulszahlen unterschieden die
26 Buchstabenvorlagen bei jedem Auftrag noch in den ersten beiden
10-ms-Takten dieses Fensters. In den folgenden **620 ms** feuerte
keine der eine Million Kernzellen. Der letzte Takt 24.816 ergab in
allen 54 gespeicherten Impulsvektoren ausschließlich Nullen.

[Vorabplan](H143.md) · [Gastversuch H141](H141.md) ·
[Nachlauf](trace_dark.py)

## Welche Spuren unterschieden sich?

Die Tabelle zählt für jeden Auftrag getrennt die verschiedenen
Folgen unter seinen 26 Buchstaben. Beide Aufträge ergaben dieselben
Anzahlen. Pro 320-ms-Fenster vergleichen wir die exakten Zahlen
von 32 Takten je Region oder Motor. Die leeren Kontrollen stehen
außerhalb dieser Zählung.

| Schwarzes Bild | Rezeptorfolgen | Regionale Folgen (32 × 8) | Kernankünfte am Motor (32 × 29) | Motorimpulsfolgen | Interne Wahl |
|---|---:|---:|---:|---:|---|
| 1 | 26 | 26 | 26 | 1 | Immer P |
| 2 | 1 | 26 | 24 | 1 | Stille |
| 3 | 1 | 1 | 1 | 1 | Stille |

Beim zweiten schwarzen Bild kamen nur im ersten Takt Kernimpulse
an den Motoren an. C, I und L hatten dieselben Ankunftszahlen.
In beiden Aufträgen traten die übrigen 23 Folgen jeweils nur
einmal auf. Kein Motor feuerte. Die regionale Aktivität des Kerns
blieb noch einen Takt länger messbar. Die 26 regionalen Folgen
sind Unterschiede zwischen einzelnen Versuchen. Eine erfolgreiche
Wahl des früheren Buchstabens lässt sich daraus nicht ableiten.

## Der Übergang zu Schwarz

Das erste schwarze Bild löste selbst ein starkes Signal aus.
Obwohl das Bild innerhalb eines Auftrags nach der Löschung der
Vorlage wieder gleich war, unterschieden sich die Rezeptorfolgen
noch beim Wechsel zu Schwarz. Alle gemessenen Sehimpulse des
ersten Dunkelfensters kamen aus dem OFF-Kanal für abnehmende
Helligkeit. Im lokalen Zweig waren 386 Muster aktiv. Keine
Assoziationszelle feuerte. Alle 29 Motoren feuerten in jedem
der 32 Takte. Bei gleicher Impulszahl und gleichem erstem
Impuls gab die Zahl der Kernankünfte den Ausschlag für P.

| Auftrag | OFF-Impulse bei Bild 1 | Kernimpulse bei Bild 2 | Leere Kontrolle bei Bild 1 und 2 |
|---|---:|---:|---|
| Repeat | 93.826–93.834 | 107.171–107.606 | 93.835 OFF, 107.703 Kern |
| Do not type | 93.868–93.876 | 106.828–107.270 | 93.877 OFF, 107.359 Kern |

In den ersten beiden Dunkelfenstern wichen die regionalen Folgen
und die Ankunftsfolgen jeder leeren Kontrolle von allen 26 Vorlagen
ihres Auftrags ab. Im dritten Fenster waren diese Folgen überall
gleich null. In den letzten beiden Fenstern gab es weder
Rezeptorimpulse und deren Weiterleitung noch aktive lokale Muster
oder lokale Zellimpulse. Die frühere Aktivität im OFF-Kanal kann
die spätere Kernaktivität beeinflusst haben. Stille allein zeigt
keine Gleichheit der übrigen neuronalen Zustände.

## Ablauf und Prüfung

Die Verdunkelung war eine externe Intervention im Offline-Nachlauf.
Jeder Versuch startete bei Takt 24.624 aus dem ursprünglichen
Speicherstand mit dem unveränderten H139-Programm. Die ersten
drei Fenster wurden aus H141 einschließlich Handlungskopien und
interner Wahl reproduziert. Alle 162 Ausgaben stimmten bis auf
die Laufzeitmessungen mit dem Archiv überein.

Nach der Löschung wählte das Netz bei H in beiden Aufträgen
intern die Rücktaste. Im Nachlauf blieb schon diese Ausgabe
gesperrt. Kein Anschlag gelangte an einen Gast. Derselbe Prozess
erhielt dreimal 1.280 × 800 schwarze RGB-Pixel über den üblichen
Sensoreingang und jeweils eine leere Handlungskopie. Die drei
Fenster liefen ohne Rücksetzung oder Änderung von Gewichten.

Für jeden Fall wurden die letzten Impulse der Kernzellen aus dem
Endzustand gelesen und je Region gegen das letzte Messprotokoll
geprüft. Der Nachlauf verwendete ausschließlich abgeschlossene
Versuche. Zum Schluss wurden die Versuchsfolge, alle Protokolle,
der Film und die 54 ursprünglichen Endzustände gegen das
abgeschlossene H141-Manifest abgeglichen.

Zur Wiederholung aus `NERVA_Modell/research` mit H141 als `$DATA`
und einem privaten Ordner als `$OUT`.

```bash
systemd-run --user --wait --collect --pipe -p WorkingDirectory="$PWD" \
  -p MemoryMax=4G -p MemorySwapMax=0 -p CPUQuota=400% -p Nice=15 \
  --setenv=OPENBLAS_NUM_THREADS=1 taskset -c 0-3 \
  python3 -B -m intrinsic.trace_dark "$DATA" "$OUT"
```
