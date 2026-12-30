# Wenn das reguläre Sehmodell trotz Lernsignal kein Gewicht ändert

Beim ersten Bild des VGA-Gastes änderte die direkte Speicherung
**in keinem der 96 Vergleiche** ein Gewicht. Mit Restbeträgen
hatten nach 50 ms **91 Netze** mindestens ein verändertes Gewicht.
Die vollständigen Impulsfolgen der Kernzellen und der Motorik
stimmten in allen 96 Paaren überein, einschließlich Zellkennung
und Zeitpunkt. Auch die vorgeschlagenen Tasten blieben gleich.

[Versuchsplan](VISUAL_FRAME_PLAN.md) ·
[Erster Gastversuch](visual_guest.md) ·
[Regulärer Modellaufruf](../../Modell/README.md#ein-bild-ohne-gast-verarbeiten) ·
[Versuchsbild](results/visual-frame.ppm.xz) ·
[Messungen](results/visual-frame.jsonl.xz) ·
[Durchführung](visual_frame.py) · [Nachrechnung](audit_visual_frame.py) ·
[Tests](test_visual_frame.py)

![Geänderte Endgewichte bei vier Verschaltungen mit je 24 identischen Startwerten. Bei direkter Speicherung gibt es keine Änderung.](../sensory_organization/figures/visual-frame.svg)

## Was in den beiden Hauptvergleichen geschah

Wir hatten vor dem Versuch [mindestens zwölf von 24 Starts](VISUAL_FRAME_PLAN.md)
als Kriterium festgelegt. Bei diesen Starts müssen für jeden Kontakt
dieselben Beiträge angefordert werden. Die direkte Speicherung
muss sämtliche Änderungen durch Rundung verlieren, ohne dass
eine Gewichtsgrenze eingreift. Mit Restbeträgen muss am Ende
mindestens ein Gewicht vom Anfangswert abweichen.

Der reguläre räumliche Kern erfüllte das Kriterium bei **23 von 24**
Starts, die vier Hemisphären mit je vier Zellgruppen bei **22 von 24**.
Die beiden weiteren Verschaltungen dienten der Beschreibung.
Alle vier Schaltungen erhielten dieselben Startwerte von 31800 bis
31823. Die 96 Paare sind also keine 96 unabhängigen Wiederholungen.

| Verschaltung | Starts mit vollständigem Rundungsverlust nach dem Kriterium | Lernbeiträge je Verfahren | Einzelschritte mit Gewichtsänderung bei Akkumulation | Geänderte Endgewichte bei Akkumulation |
|---|---:|---:|---:|---:|
| Räumlicher Kern | 23 / 24 | 9.821.341 | 3.433 | 1.199 |
| Vier Teile, gemischt | 23 / 24 | 8.143.280 | 2.202 | 923 |
| Vier Teile mit je vier Schichten | 23 / 24 | 8.077.883 | 2.142 | 902 |
| Vier Teile mit je vier Zellgruppen | 22 / 24 | 8.112.118 | 2.155 | 902 |

Die letzten drei Spalten summieren über 24 Netze je Zeile.
Ein Kontakt kann sich mehrmals verändern. In der letzten Spalte
zählt er pro Netz einmal, falls am Ende eine Änderung übrig bleibt.
Die Anzahl der Beiträge und ihre getrennten positiven und
negativen Summen stimmten in jedem Paar je Kontakt überein.
Der größte Einzelbeitrag lag bei rund 1,57 × 10⁻⁸. Der größte
Fehler der [Kontaktbilanz](visual_guest.md#wo-die-kleinen-beiträge-bleiben)
blieb unter 7 × 10⁻²¹.

## Was die fünf übrigen Fälle zeigen

* **Start 31804 bei allen vier Verschaltungen.** Trotz 141
  Sensorimpulsen und 291 bis 340 Kontakten mit Lernspur zum
  Fensterende gab es während der erfassten Integrationen kein
  lokales Lernsignal. Damit fehlte auch jeder Änderungsauftrag.
* **Start 31814 mit Zellgruppen.** Hier lagen 307.111 Beiträge
  an 237 Kontakten vor. Die gespeicherten Restbeträge summierten
  sich im Betrag auf rund 1,82 × 10⁻⁷. Auch mit Restbeträgen
  änderte sich in diesem Fenster noch kein Gewicht. Mit demselben
  Startwert hatten im räumlichen Kern vier Endgewichte einen
  anderen Wert, bei gemischten Teilen neun und bei Schichten drei.

Diese beiden Fälle lassen sich am gewöhnlichen Zähler für
Gewichtsänderungen allein nicht unterscheiden. Dafür enthält
`--learning-audit` die Signal- und Beitragszählungen sowie den
Restbetrag je Kontakt.

Mit der [Kurzdiagnose](visual_spacing.md) des regulären Modells
haben wir den Abstand zum nächsten speicherbaren Gewicht geprüft.
Alle 34.154.622 Einzelbeiträge der neuen Starts lagen unter der
jeweiligen Rundungsschwelle.

## Wie die Einzelmessung zum Gast passt

Für den bekannten Start 42 wiederholt `nerva-vm probe` die erste
Messung im [VGA-Gast](visual_guest.md) mit beiden Speicherverfahren.
Wir prüften die 144 Sensorimpulse, die Anzahl der Impulse jeder
Kernzelle und jedes Motorkanals sowie die Tastenauswahl
`shift+meta_r` und das gesamte Lernprotokoll des Fensters. Die
408.656 Beiträge ergaben bei direkter Speicherung keine Änderung
und bei Akkumulation 108 Änderungen an 41 am Ende veränderten
Kontakten. Diese beiden Gegenproben gehen nicht in die Tabelle ein.
Der Gast erfasst pro Zelle nur Anzahlen. Die Zeitpunkte einzelner
Impulse vergleichen wir zwischen den beiden Offline-Läufen.

Alle Messungen verwenden die Helligkeit desselben 640 × 400
Pixel großen Bildes, den regulären Sensor mit 64 × 64 Kanälen
und das hippocampale Profil mit Neuromodulation. Die 256
Kernzellen behalten ihre 1.024 inneren Kontakte während des
Fensters. Es wird keine Taste ausgeführt. Für das erste Fenster
liegt auch im laufenden Modell noch keine Rückmeldung einer
Modellaktion vor. Der Versuch prüft weder eine korrekte
Zielbewegung noch längerfristiges Lernen. Für andere Bilder
kann bereits die [direkte Speicherung](visual_rules.md) Gewichte
ändern.

## Lokal nachprüfen

Aus `NERVA_Modell/research` genügt die Python-Standardbibliothek
für die Nachrechnung aus dem Archiv. Die Grafik benötigt Matplotlib.

```sh
python3 -B -S -m sensory_model.visual_frame
python3 -B -S -m unittest sensory_model.test_visual_frame
python3 -B -m sensory_organization.visual_frame_figure
```

Die Messung verwendet den [Modellstand b29da7e](https://github.com/SirGator/NERVA_Modell/tree/b29da7e32abfe6341b9b1f000480cc48507c34f9/Modell).
Für eine vollständige Wiederholung mit dem regulären Modell
genügen das lokale Git-Archiv des Frameworks und die verfügbaren
Rust-Abhängigkeiten. Der Befehl überprüft alle 194 Ausgaben
einschließlich der einzelnen Lernprotokolle gegen das Archiv.
Er greift auf keine VM zu und überschreibt keine Messungen.

```sh
python3 -B -S -m sensory_model.build --offline --test --vm
python3 -B -S -m sensory_model.visual_frame --simulate --jobs 4
```

Für eine eigene Aufzeichnung kann man mit `--archive` eine neue
Datei in einem vorhandenen Verzeichnis angeben. Das Programm
übernimmt sie erst nach der vollständigen Prüfung.
