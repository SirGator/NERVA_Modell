# H139 · Warum die Motoren nach dem ersten Anschlag still blieben

Für **alle 324 freien Fenster** in [H139](H139.md) reichen die
[Lean-Schranken](https://github.com/SirGator/NERVA_Math/blob/2b74572289bc3c0a4a60311227ce6cc8aa5c9e96/research/validation/CheckMotorDrive.lean)
zusammen mit den aufgezeichneten Ankünften aus, um die Wahl zu bestimmen.
Ohne Zusatzimpulse blieben alle Motoren still. Mit Zusatzimpulsen feuerte
jeweils nur der zugehörige Motor. Das erklärt den Abschluss der Eingabe
durch den schwachen Kernantrieb. Eine erlernte Regel zum Aufhören lässt
sich daraus nicht ableiten.

| Phase einschließlich leerer Kontrollen | Fenster | Höchste Zahl der Kernankünfte je Motor und Takt | Alle Motoren still | Ein Zusatzweg aktiv |
|---|---:|---:|---:|---:|
| Gesperrte Vorschau | 81 | 42 | 0 | 0 |
| Erste freie Entscheidung | 81 | 29 | 63 | 18 |
| Drei spätere Entscheidungen | 243 | 31 | 243 | 0 |

## Wann genügt die Schranke?

Alle 29 Motoren begannen mit einer Spannung zwischen 0 und 1, unterhalb
der Schwelle 1. Ihre festen Ströme lagen zwischen −14 und 10. Bei 10 ms
pro Takt und 20 ms Zeitkonstante garantieren höchstens 33 Kernankünfte
ohne Zusatzimpuls die Stille einer Zelle. Das traf auf alle 9.378
Kombinationen aus freiem Fenster und Motor ohne Zusatzimpulse zu.

In 18 Fenstern kam an genau einer Motorzelle in den Takten 1 bis 8
jeweils 0,65 hinzu, gezählt ab Takt 0. Für K garantiert der Satz
`teilbloecke` mindestens zwei Impulse, für die anderen beteiligten
Zellen mit Strom ab −2 mindestens vier. Gemessen wurden in jedem Fall
vier. B, H, K, N, P, Q, W, X und Z erschienen jeweils bei beiden
Aufträgen als erste Wahl. Die Bedingung mit unterbrochenem Zusatzweg
ergab ausschließlich stille freie Fenster.

Für den einzelnen Strom I ist die schärfere Grenze der ganzzahlige
Anteil von `(1 − exp(−1/2)) · (1 − I/50) · 320/3`. Sie reicht von
33 bis 53. In den Vorschauen sichert sie die Stille von 837 der 2.349
einzelnen Motoren über das jeweilige Fenster. Keine Vorschau ist damit
vollständig abgedeckt. Die interne Wahl war immer A und blieb gesperrt.

## Unabhängige Rechnung

[drive_bounds.py](drive_bounds.py) startet je Versuch am gespeicherten
Motorzustand bei Takt 24.624. Es übernimmt die Anfangswerte als exakte
Binärzahlen und rechnet fortlaufend mit den idealen Gewichten 3/320 und
13/20. Die Taylor-Summen bis Grad 25 und 26 schließen exp(−1/2) ein.
Die Rechnung rundet die Intervallgrenzen nach außen und setzt die
Spannung nach jedem Impuls auf null zurück.

Alle 375.840 Schwellenentscheidungen waren eindeutig und stimmten mit
der nativen Aufzeichnung überein, ebenso alle 405 internen Wahlen.
Der Abstand zur Schwelle betrug überall mehr als 0,00350 und in freien
Fenstern mehr als 0,04048. Das ist eine Kontrolle der beobachteten
Verläufe. Ein allgemeiner Fehlernachweis für die f32-Implementierung
würde weitere Annahmen erfordern.

Zur Wiederholung aus `NERVA_Modell/research` mit dem abgeschlossenen
Archiv in `$DATA` und einem privaten Ergebnisordner in `$OUT`.

```bash
systemd-run --user --wait --collect --pipe -p WorkingDirectory="$PWD" \
  -p MemoryMax=3G -p MemorySwapMax=0 -p CPUQuota=200% -p Nice=15 \
  --setenv=OPENBLAS_NUM_THREADS=1 taskset -c 0-1 \
  python3 -B -m intrinsic.drive_bounds "$DATA" "$OUT"
```
