# LR-0090-I · Wirksame Einzelschritte bei veränderter Darstellung

**Beide Lernregeln bestehen die Prüfung im Original und nach einem
gemeinsamen Farb- und Schriftwechsel. Beide scheitern bei verschobenem
Inhalt und verfehlen damit das Gesamtziel.** Die lokale Reserve wählt
auf den 21 ursprünglichen Ansichten je Netzstart 19 bis 21 wirksame
Tasten. Nach der Verschiebung sind es noch 5 bis 13.

## Was geprüft wurde

Der [Versuchsplan](PLAN.md) trennt Erwerb und Prüfung. Sechs neue
Netzstarts × vier native Varianten erhalten je 168 Erfahrungen in
zwei permutierten Blöcken aller 84 physisch gemessenen Übergänge im
[ursprünglichen Debian-Leseraum](../affordance_lab/README.md).
Die Reihenfolge der bestätigten Tastendrücke ist innerhalb jedes
Starts identisch und unabhängig von den eigenen Vorschlägen.
Das Gewebe erhält während des Erwerbs tonische Impulse, die tatsächlich
bestätigte Motorkopie je nach Arm und die phasischen Differenzimpulse.
Alle Sitzungen registrieren die 98 sichtbaren Änderungen, siehe
[Erwerbsdaten](results/exposures.csv).

Vor und nach dem Erwerb werden alle 63 Reize jeweils auf verworfenen
Kopien desselben Zustands vorgelegt. Pro Kopie gibt es genau eine
tonische Eingabe ohne Rückmeldung. Die Kopie kann eine aus dem
Erwerb vorgemerkte lokale Spur verarbeiten. Keine Prüfung verändert
den fortgesetzten Zustand. Für die Wertung zählt, ob die vorgeschlagene
Taste in der physischen Tabelle der jeweiligen Ansicht das Bild
verändert. Warten bleibt im Nenner. Jede der beiden
[neuen Darstellungen](../affordance_transfer/README.md) hat genau
dieselben 84 logischen Übergänge wie das Original. Prüfsummen,
Zustandsnummern und Bewertungen bleiben im externen Vergleich.

## Vorab festgelegte Prüfung

Die 126 Antworten je Zeile stammen aus **sechs gepaarten Starts**
auf denselben 21 Zuständen. Ein Sieg verlangt im selben Start einen
strikten Vorteil gegenüber allen drei Kontrollen. Erforderlich sind
mindestens fünf Siege sowie jeweils ein Median von mindestens zwei
zusätzlichen wirksamen Entscheidungen pro 21 gegenüber jeder Kontrolle
und gegenüber der eigenen Vorabprobe.

| Regel und Darstellung | Wirksam / 126 | Warten | Siege / 6 | Median eigener Gewinn | Median vs. eingefroren bzw. Kopie aus | Median vs. Zufall |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Reserve · Original | 120 | 2 | 6 | +9 | +9,5 | +6 |
| Reserve · Farbe und Schrift | 114 | 2 | 6 | +7,5 | +8,5 | +5,5 |
| Reserve · Versatz | 54 | 9 | 1 | −1 | +1 | −4 |
| Standard · Original | 121 | 0 | 6 | +9 | +10 | +7 |
| Standard · Farbe und Schrift | 112 | 0 | 5 | +7 | +8 | +6 |
| Standard · Versatz | 71 | 0 | 1 | 0 | +2 | −3,5 |

Alle nativen Arme starten mit 62 wirksamen Antworten und 21 Wartefällen
je Darstellung. Eingefroren und ohne bestätigte Aktionskopie enden sie
jeweils bei 58 und 21. Die extern gleichverteilt gezogenen Tasten
erreichen 71 wirksame Antworten ohne Warten. Die primäre Regel ist
die [lokale Reserve](../affordance_protection/README.md). Der separate
Standardvergleich ersetzt sie bei schlechteren Ergebnissen nicht.
[Einzelfälle](results/trials.csv.gz) · [Netzstarts](results/seeds.csv) ·
[Gepaarte Differenzen](results/deltas.csv) · [Entscheidung](results/gates.json)

## Nachträgliche Prüfung des Escape-Anteils

Die stärkste feste Wahl ist [Escape mit 18 von 21](results/fixed.csv)
sichtbaren Änderungen. Hoch und Runter bewirken jeweils elf,
Eingabe neun. Über sechs Starts würde durchgängiges Escape somit
108 Treffer liefern. Die folgende [Aufteilung](results/strata.csv)
vergleicht Zustände mit und ohne sichtbare Escape-Wirkung. Als
weitere Referenz zeigt die letzte Spalte den [Erwartungswert](results/marginals.csv)
bei zufälliger Verteilung der beobachteten Tasten und Wartefälle über
die 21 Ansichten pro Start. Jede gewählte Taste trägt hierfür den
Anteil der Ansichten bei, in denen sie etwas bewirkt. Warten trägt
null bei. Diese Diagnosen ändern kein Erfolgskriterium.

| Regel und Darstellung | Escape gewählt / 126 | Wirksam, wo Escape wirkt / 108 | Wirksam, wo Escape ausfällt / 18 | Erwartet bei gleicher Tastenhäufigkeit / 126 |
| --- | ---: | ---: | ---: | ---: |
| Reserve · Original | 88 | 108 | 12 | 94,00 |
| Reserve · Farbe und Schrift | 84 | 101 | 13 | 92,57 |
| Reserve · Versatz | 2 | 42 | 12 | 59,38 |
| Standard · Original | 104 | 108 | 13 | 100,19 |
| Standard · Farbe und Schrift | 95 | 101 | 11 | 97,38 |
| Standard · Versatz | 21 | 60 | 11 | 70,71 |

Im Original und beim Farb- und Schriftwechsel liegen beide Regeln
auch über der besten festen Taste. Beim Versatz verliert die Reserve
genau in der Teilmenge mit wirksamem Escape 66 Treffer. Über alle
Ansichten stimmt ihre Entscheidung nur noch in 25 von 126 Paaren mit
dem Original überein. Nach Farb- und Schriftwechsel bleiben 103 von
126 Entscheidungen gleich. [Paarvergleich](results/paired.csv)

## Was den Positionsverlust erklären könnte

Bei der Reserve haben im Original 137 von 294 physisch wirksamen
Tastenwegen ein Bremsereignis, beim Farb- und Schriftwechsel 182,
beim Versatz 280. In 12, 27 bzw. 112 der 126 Proben betrifft das alle
wirksamen Wege. Auch dann kann eine Taste das motorische Quorum
erreichen. Bei Versatz bleiben 63 wirkungslose Tasten und neun
Wartefälle. [Aktivität und Tastenhäufigkeiten](results/summary.csv)

Die [Merkmalsanalyse](feature_diagnostic.py) findet über die 21
zugeordneten Zustände einen medianen Jaccard-Überlapp der aktiven
direkten Eingänge von 0,955 bzw. 0,688 gegenüber dem Original.
Bei zeitlichen Koinzidenzen fällt er bereits auf 0,071 bzw. 0,045.
Der anschließende [Kausaleingriff](../affordance_feature_intervention/README.md)
unterbrach beide Wege zur motorischen Bremse getrennt. Bei verschobenem
Inhalt stieg die Reserve auf 96/126 wirksame Entscheidungen, wenn die
Kontakte der Laufzeitkombinationen im Probe-Fork unterbrochen waren.
Im Original blieb der Abruf bei 119/126.

Hier wird die Wahl eines sichtbar wirksamen Einzelschritts nach
vollständiger kontrollierter Erfahrung geprüft. Die Ergebnisse erlauben
keinen Schluss auf das selbstständige Entdecken oder Verstehen von
Dateiinhalten und Handlungsfolgen. Jede neue Darstellung stammt aus
einem eigenen Gast derselben Anwendung. Beim Versatz bewegt sich der
Inhalt um 32 Pixel nach rechts und 20 nach unten relativ zum festen
Fokusrahmen und Systemzeiger. Die Einflüsse von Farbe und Schrift
sind in der anderen Variante miteinander verbunden.

## Reproduktion

Die [Messdaten](results/observations.json.gz) enthalten die Proben,
die Zuordnung der motorischen Gruppen und die Prüfsummen der
Erwerbsvorschläge, Rückmeldungen und Quelldateien. Fünf Tests und
die erneute Tabellenberechnung prüfen das öffentliche Archiv ab
`NERVA_Modell/research`.

```bash
exp=action_effect/affordance_visual_reuse
bash "$exp/verify.sh"
python3 -B -m action_effect.affordance_visual_reuse.feature_diagnostic
```

Der zweite vollständige Durchlauf mit dem
[identischen Host](https://github.com/SirGator/NERVA_Modell/blob/00eec6400235d52a4acf1d14261aacce9bcb6518/research/action_effect/debian_goal_choice/adaptive_motor/EFFECT_PROTECTION.md)
reproduzierte alle 24 Sitzungen mit 4.032 Erwerbsschritten und
3.024 nativen Einzelproben. Daneben enthält die Auswertung 756
Einträge für die wiederverwendeten Zufallsentscheidungen. Die
Laufzeiten lagen mit acht parallelen Prozessen bei 120,3 und
119,9 Sekunden. Mit dem im Plan festgelegten Binärprogramm
wiederholt dieser Aufruf den vollständigen nativen Vergleich.

```bash
bash "$exp/verify.sh" "$EFFECT_PROTECTION_BINARY"
```

In einer separaten Arbeitskopie ohne den bisherigen Ergebnisordner
dieser Teilstudie lassen sich Messdaten und Tabellen neu erzeugen.

```bash
mod=action_effect.affordance_visual_reuse
python3 -B -m "$mod.study" record --binary "$EFFECT_PROTECTION_BINARY"
python3 -B -m "$mod.analysis" write
bash "$exp/verify.sh"
```
