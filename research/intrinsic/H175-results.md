# H175 · Ein Pixel Versatz kann die erste Taste ändern

[Versuchsplan](H175.md) · [Gastversuch](H174-results.md) · [Paarzählung](context_shift.py) · [Gesamtnetz](panel_replay.py) · [Motorik](correction_rates.py) · [Tests](test_context_shift.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/902939cdb8d187a518007be428d3206b7be13231/research/validation/CheckContextShift.lean)

**Wir lassen den Text stehen und verschieben nur die XFCE-Leiste
am oberen Rand.** Bei einem Pixel Versatz nach rechts ändert sich
in 10 von 96 Fällen die erste freie Ausgabe des vollständigen
Netzes. Beim Versatz um 640 Pixel sind es 10 von 96. Diese
Ausgaben wurden aus den H174-Aufnahmen mit den Originalprogrammen
offline berechnet. Der Gast erhielt keine der versetzten Ansichten
oder daraus berechneten Tastendrücke.

Bei beiden gemeinsamen Versätzen ersetzen fünf passende erste
Wahlen fünf Fehlentscheidungen und fünf neue Fehler kommen hinzu.
Mit und ohne Verschiebung sind jeweils 63 von 96 ersten Wahlen
passend. Acht der zehn Wechsel betreffen bei beiden Versätzen
dieselben Fälle. Die unveränderte Trefferzahl verbirgt also
eine Abhängigkeit von der Umgebung des Textes.

| Bedingung, jeweils 24 Fälle | Wechsel bei 1 Pixel | Wechsel bei 640 Pixeln |
|---|---:|---:|
| Feste Kontakte | 4 | 3 |
| Passend | 0 | 1 |
| Umgekehrt | 4 | 5 |
| Linear | 2 | 1 |

## Ein überprüfbares Beispiel

Bedingung „Feste Kontakte“, Vorlage p, Aufgabe 43. Die Zeile
„Simply wait. Do not copy.“ bleibt in allen Bildpunkten erhalten.
Im Gast wartet das Netz. Der relevante Strom ist −7 049 196.
Schieben wir die Leiste um ein Pixel nach rechts, steigt er auf
+8 374 896. Davon entfallen +15 324 408 der Änderung auf Musterpaare
mit vertikalem Abstand 96 und +99 684 auf alle übrigen Paare.
Im Nachlauf wird als erste Wahl fälschlich p vorgeschlagen.
In der lokalen Ansicht lässt sich dazu der unveränderte
Gastversuch abspielen.

Ein Kontrollfall zeigt die andere Richtung. Bei derselben
Bedingung und z für „Do not copy. Simply wait.“ ändert sich
der Strom von +2 797 418 auf −5 155 770. Die falsche Kopie
wird in der ersten Wahl zur Pause. Ob das Netz danach auch
dreimal pausieren würde, lässt diese Rechnung offen.

## Lokale Empfindlichkeit

Zunächst kombinieren wir die zwölf visuell kontrollierten
Kalibrierbilder, die drei Lernstände, die vier Prüfbedingungen
und die beiden Vorlagen gemäß H174. Alle 96 Voransichten und
2 784 unverschobenen Ströme wurden gegen das tatsächlich
wahrgenommene Bild und das folgende Messfenster geprüft.
Dann verschieben wir die obersten 26 Pixelzeilen zyklisch.
Es bleibt dieselbe Zahl heller und dunkler Bildpunkte erhalten.
Die lokale Zählung selbst hat an den Rändern keinen Überlauf.
Ein unabhängiger vollständiger Bilddurchlauf prüft die
beschleunigte Zählung für die Positionen 0, 1, 640 und 1 279.

| Bedingung, jeweils 24 Fälle | gesamte Leiste | nur D96 | nur Rest | bei mindestens einer Lage beide nötig |
|---|---:|---:|---:|---:|
| Feste Kontakte | 16 | 10 | 5 | 13 |
| Passend | 8 | 6 | 2 | 7 |
| Umgekehrt | 8 | 7 | 5 | 5 |
| Linear | 4 | 4 | 0 | 3 |

Die ersten drei Zahlenspalten zählen Fälle mit wenigstens einem
Wechsel der lokalen Rate für die Vorlage. D96 umfasst 256 von
4 096 Eingangskanälen. Bei „nur D96“ variiert deren Teilstrom,
der Rest bleibt auf dem Originalwert. „Nur Rest“ vertauscht diese
Rollen. Ein Fall kann je nach Verschiebung in mehreren Spalten
gezählt werden. 17 174 der 122 784 von null verschiedenen
Fall-Versatz-Kombinationen wechseln bei Veränderung der gesamten
Leiste die Rate. Bei 1 659 davon genügt keiner der beiden
Teile einzeln. Bei 4 944 weiteren Kombinationen verschwindet
ein isolierter Wechsel beim gemeinsamen Tausch wieder.

## Welche Trennung ist möglich?

Die reale Grenze liegt bei null. Ab null klingt die Ladung
der Zelle langsam ab, darunter schnell. Über alle 1 280 Lagen
hinweg liefert bei dieser Grenze keine der 24 Vierergruppen
immer die vier gewünschten Raten. Zwei der 48 Gegensatzpaare
bleiben durchgängig korrekt getrennt.

Lean zeigt für eine frei wählbare feste Grenze, dass der
kleinste Kopierstrom strikt größer sein muss als der größte
Wartestrom. Die beiden Extremwerte dürfen bei unterschiedlichen
Positionen auftreten. Selbst wenn jede Gruppe ihre eigene
Grenze erhalten dürfte, erfüllten nur sechs Vierergruppen dieses
Kriterium. Alle sechs betreffen „Please“. Keine der 16 Gruppen
für „Kindly“ oder „Simply“ besteht diesen Test. Diese Grenze
wurde weder eingestellt noch an das Netz übermittelt.

## Zwei verschiedene Eingriffe

1. Wir halten die ankommenden Impulse der Motorik bis zur ersten
   freien Wahl fest. Die [Zählung aus H168](https://github.com/SirGator/NERVA_Math/blob/902939cdb8d187a518007be428d3206b7be13231/research/validation/CheckRateProfiles.lean)
   zerlegt die Möglichkeiten in 29 Ausgänge mit je drei
   binären Raten. Für jede Festlegung der relevanten Rate
   verbleiben 2⁸⁶ Kombinationen. In allen 96 Fällen genügt allein
   diese eine Festlegung. Langsam ergibt die Vorlagentaste,
   schnell führt zur Pause. Es gibt keine Ranggleichstände
   bei aktiver Ausgabe. Es handelt sich um
   mögliche Belegungen der Motorrechnung. Ihre Erreichbarkeit
   im Netz wird nicht vorausgesetzt.
2. Wir ändern die Eingabebilder selbst. Das vollständige Netz
   startet für jeden Versatz vom unveränderten zugehörigen
   H174-Zustand. Die Leiste ist in den ersten drei Sensorbildern
   verschoben. Die beiden gesperrten Vorschläge erhalten keine
   eigene Tastenrückmeldung. Die erste freie Wahl beendet die
   Rechnung. In allen 218 verschiedenen
   Nachläufen veränderten sich ankommende Impulse der Motorik.
   Trotzdem entsprach die erste Wahl in jedem Fall der
   Vorhersage aus dem lokalen Strom. Unter den 36 gezielt
   ausgewählten kleinsten Versätzen mit Ratenwechsel änderte
   sich die erste Ausgabe 36 Mal. Das ist eine nach lokaler
   Wirkung ausgewählte Teilmenge. Sie überschneidet sich in
   10 Fällen mit den beiden gemeinsamen Versätzen.
   Die Ausgaben waren stets die jeweils gezeigte Taste oder Stille.

Die normale Übernahme eines gespeicherten Zustands behält das
alte Vorgängerbild. Der Wechsel zur versetzten Leiste kann
daher selbst einen Reiz verursachen. Die 1 280 Positionen
sind eine systematische Empfindlichkeitsprüfung und keine
unabhängigen VM-Versuche. Über die erste Wahl hinaus geben
die verschobenen Varianten keine Auskunft. Die erhöhte
Kopierneigung in H174 reicht zur Erklärung der Ortsabhängigkeit
allein nicht aus.

Für eine Folgeprüfung bietet sich an, die Leistenlage schon
während des sichtbaren Unterrichts unabhängig von Text und
richtiger Handlung zu wechseln. Neue Positionen müssen für die
Prüfung zurückgehalten werden. Gleiche Lernzeit und gleiche
Tastenfolgen erlauben den Vergleich mit einer festen Ansicht.
Eine Maske für die Textzeile oder die Leiste wäre dabei ein
zusätzlicher externer Hinweis.

## Nachrechnung

D bezeichnet eine verifizierte Arbeitskopie von H174 mit
beiden Prüfprotokollen. OUT ist ein neuer privater Ordner
außerhalb der Aufnahme. Die Skripte laufen aus `research`.

```bash
set -eu
umask 077
export OPENBLAS_NUM_THREADS=1
limited=(systemd-run --user --scope -p MemoryMax=8G -p MemorySwapMax=0 -p CPUQuota=1000%)
"${limited[@]}" python -B -m intrinsic.context_shift "$D" "$OUT/shift.json"
python -B -m intrinsic.context_shift "$D" "$OUT/shift.json" --validate
"${limited[@]}" python -B -m intrinsic.panel_replay "$D" "$OUT/shift.json" "$OUT/panel.json"
"${limited[@]}" python -B -m intrinsic.correction_rates "$D" "$OUT/rates.json"
python -B -m unittest intrinsic.test_context_shift
cd ../../NERVA_Math
for name in ContextShift RateProfiles ContactResponse CopyControl
do
  lake env lean -j2 -DwarningAsError=true "research/validation/Check$name.lean"
done
```

Der lokale Nachlauf am Gesamtnetz enthält Speicherhöchststände,
die sich bei Wiederholung ändern können.

| Original | SHA-256 |
|---|---|
| `setup-H175/shift.json` | `f9ec106ff35b400b2eae0cf64c29cfca588ecc88e5816d3bdc3676f919736cde` |
| `setup-H175/panel.json` | `0495c700dd3b1c22b12d9c4cbb2b0f1aff329e69968f62d9d4f4d434dbc4cdab` |
| `setup-H175/rates.json` | `04fae7c4508bb12c20d7430807075195bb7dfc054325bb74433eaadfdfcd588a` |
