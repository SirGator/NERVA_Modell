# Enthält die Erholung ein zeitliches Signal?

**Die synaptische Gewichtssumme ist bei beiden Starts in der richtigen
zeitlichen Zuordnung höher als in allen 999 Verschiebungen.** Trotzdem
endet jeder frühere Nullkontakt auch bei jeder Verschiebung mit positivem
Gewicht. Die bloße Rückkehr eines positiven Gewichts lässt sich in diesen
Daten also ohne die ursprüngliche Zuordnung erklären.

## Vergleich mit festgehaltenen lokalen Verläufen

Die [Ausgangsfrage](INTRINSIC_PLAN.md#zusatzversuch-zur-zeitlichen-zuordnung-bei-ecount)
entstand aus den [späten Versuchen mit Ecount](INTRINSIC_REVIVAL.md).
Beide Abzweigungen wurden aus dem jeweiligen Original erneut mit
1.000 aufgezeichneten 50-ms-Fenstern durchlaufen. Der Endvergleich mit
Modell und Lernspuren war in beiden Fällen exakt. Pro anfangs stummem
Sehkontakt wurden die Zahl der Ankünfte und die Spannung der Zielzelle
aufgezeichnet. Das Fortschreiben der Spannung auf einer Zellkopie
verändert die Ereignisverarbeitung nicht.

Für jede Verschiebung $k$ durchläuft der native Filter dieselben
Ankunftszahlen und dieselbe Folge der bereits zentrierten
Spannungsabweichungen, beginnend bei $k$ und am Ende wieder bei null.
Die Eingangsabweichung $a_t$ entsteht wie zuvor aus der gesättigten
Ankunftszahl und dem alten lokalen Mittel. Die Zielabweichung $b_t$
enthält das ursprüngliche Spannungsmittel. Beim Verschieben wird das
Mittel nicht neu gelernt. Die Berechnung ab Gewicht und Evidenz null
hat keine Rückwirkung auf die weiteren Eingangswerte.

$$
e^{(k)}_{t+1}=(1-\alpha)e^{(k)}_t + \alpha a_t b_{(t+k)\bmod 1000}.
$$

Die [Lean-Rechnung](https://github.com/SirGator/NERVA_Math/blob/e4338dd55adae1407cd8889417fdbd009789bcb6/research/validation/CenteredShift.md)
zeigt, dass die mittlere Evidenz über alle Verschiebungen einschließlich
null in jedem Takt der Evidenz bei konstantem Zielwert $\bar b$ entspricht.
Das lokale Mittel garantiert kein $\bar b=0$. Der größte absolute
Unterschied der numerischen Rechnung betrug über beide Verläufe
$3{,}54\cdot10^{-10}$. Bei $k=0$ stimmten sämtliche 293 bzw. 243
Endbeträge exakt mit der ursprünglichen Rechnung überein.

## Wie viel hängt von der Zuordnung ab?

Die drei rechten Spalten beziehen sich auf die 999 Verschiebungen ohne
den unverschobenen Versuch. Alle Angaben gelten ausschließlich für die
bei der Abzweigung exakt null gewichteten Sehkontakte.
[Alle Messwerte](intrinsic-alignment.json.gz).

| Start | Maß | Original | Minimum | Median | Maximum |
|---:|---|---:|---:|---:|---:|
| 38.853 | Gewichtssumme | 8,208 | 7,358 | 7,590 | 7,853 |
| | vorzeichenabhängiger Anteil | 0,475 | −0,232 | −0,007 | 0,208 |
| | Anteil der Gewichtsgrenzen | 7,733 | 7,496 | 7,594 | 7,728 |
| | Zahl ≥ 0,01 | 270 | 258 | 265 | 273 |
| 50.853 | Gewichtssumme | 10,340 | 8,798 | 9,158 | 9,476 |
| | vorzeichenabhängiger Anteil | 1,109 | −0,309 | −0,00003 | 0,298 |
| | Anteil der Gewichtsgrenzen | 9,231 | 9,059 | 9,158 | 9,263 |
| | Zahl ≥ 0,01 | 224 | 220 | 224 | 228 |

In den Originalverläufen entfallen 94,2 % und 89,3 % der Änderung auf
den Term mit dem Betrag der Evidenz. In 194 von 293 bzw. 195 von 243
Fällen liegt das einzelne Gewicht höher als sein Mittel über die
Verschiebungen. Ein Zeitbezug kann auch durch den eigenen Beitrag zum
Zielpotenzial oder gemeinsame Bildreize entstehen. Die hier verschobenen
Folgen sind voneinander abhängig. Weder der Rang noch der Abstand
zum Median liefern einen Kausalnachweis oder einen Signifikanztest.

## Funktionelle Gegenprobe an denselben Kontakten

In einem nachträglichen [Gewichtstausch](intrinsic-alignment-probe.json.gz)
erhielten eingefrorene Ecount-Kopien nach jeweils gleichem Hintergrund
drei Ersatzprofile für die untersuchte Gruppe.

* **Verschoben** nimmt je ID das Mittel aller 999 verschobenen Beträge.
  Die Summe ist 7,590 bzw. 9,159.
* **Angeglichen** multipliziert dieses Profil mit einem gemeinsamen
  Faktor, um die Summe der Originalgewichte zu erreichen.
* **Einheitlich** verteilt die Originalsumme gleichmäßig auf die Gruppe.

Die beiden letzten Summen stimmen bis auf höchstens $10^{-6}$ relative
Abweichung. Pro Bild stimmen die Rezeptorantworten und äußeren
Eingangsimpulse überein. Das unveränderte Profil reproduziert mit und
ohne erneute Zuweisung dieselben Antworten. Geändert zählt die Fälle
mit anderem räumlichem Kernmuster im ersten 50-ms-Fenster. Der Ausleser
behält seine Kalibrierung oder nutzt die gleiche Intervention auch bei
den 24 Kalibrierbildern.

| Start | Profil | Geändert /48 | Kernimpulse | Fest /48 | Neu /48 |
|---:|---|---:|---:|---:|---:|
| 38.853 | Original | 0 | 2.556 | 29 | 29 |
| | Verschoben | 7 | 2.553 | 28 | 28 |
| | Angeglichen | 8 | 2.556 | 28 | 28 |
| | Einheitlich | 21 | 2.521 | 28 | 28 |
| 50.853 | Original | 0 | 2.224 | 30 | 30 |
| | Verschoben | 4 | 2.223 | 30 | 29 |
| | Angeglichen | 4 | 2.220 | 29 | 30 |
| | Einheitlich | 14 | 2.205 | 29 | 31 |

Bei gleicher Gesamtzahl von 2.556 Kernimpulsen ändern sich acht der
48 Antworten. Für die Helligkeitsauslese unterscheiden sich die
Punktwerte vom Original um höchstens einen Treffer. Diese Gegenprobe
prüft den **akuten** Einfluss der Verteilung in einer Kontaktgruppe.
Sie misst weder die Entwicklung eines Netzes bei versetzten Reizen
noch dessen Verhalten im Gast.

## Reproduktion

Aus `research/` ohne Gast und private Bilddaten.

```sh
python3 -B -m observatory.intrinsic_alignment
python3 -B -m observatory.intrinsic_revival_probe --timing
python3 -B -m unittest observatory.test_intrinsic_alignment
```

Mit den [archivierten Ecount-Kopien](INTRINSIC_REVIVAL.md#nachrechnung)
und einem lokalen NERVA-Arbeitsbaum `framework` bei `2b5264e`. Die
getestete Revision `710f5d1` enthält dieselben Bibliotheksquellen und
dasselbe Cargo-Manifest.

```sh
export NERVA_OBSERVER_FRAMEWORK=2b5264e670ad6496bb074e954208c9d256ff0e41
for action in build test
do
  cargo --config 'paths=["../../.nerva-runs/intrinsic-framework"]' "$action" \
    --features intrinsic-research --offline --locked --release \
    --example intrinsic_alignment --target-dir target/intrinsic-alignment
done
root=../../.nerva-runs/free01
dest=target/revival-reproduction
python3 -B -m observatory.intrinsic_alignment --collect "$root" "$dest"
python3 -B -m observatory.intrinsic_revival_probe --build --timing --collect "$root" "$dest"
```
