# Wann bilden G und H neue Kernkontakte?

In der [Stundenmessung](INTRINSIC_HOUR.md) wuchs in G und H kein einziger
Kernkontakt nach. Bei allen sechs gespeicherten Zuständen lag der
strukturelle Bedarf jeder der 256 Kernzellen beider Varianten bei null.
Beim Test am Stundenstand genügte es, allein diesen Bedarf auf einer
Kopie einmalig anzuheben. Bei der nächsten Entscheidung entstanden in
G und H jeweils **255 neue Verbindungen**.

## Zwei Voraussetzungen an derselben Zelle

Die [lokale Homöostase](https://github.com/SirGator/NERVA/blob/2b5264e/src/learning/homeostasis.rs)
aktualisiert den Bedarf jeder Zelle alle 100 ms mit eigener Phasenlage.
Für ein volles Intervall gilt vor einem möglichen Zubau

$$D' = \operatorname{clip}_{[0,3]}(D+0{,}002\,(50-I)\,0{,}1).$$

$I$ ist die pro Sekunde geschätzte Summe der Eingangsbeträge. Dazu zählt
auch Hemmung. Die [Eingangsspur](https://github.com/SirGator/NERVA/blob/2b5264e/src/core/dynamics.rs)
wird selbst während der Refraktärzeit aktualisiert. Die eigene Feuerrate
steuert separat die Erregbarkeit. Ein volles Intervall ohne Eingang erhöht
den Bedarf in reeller Rechnung um höchstens 0,01.

Alle 100 ms prüft [`Model::develop`](../../Modell/src/model.rs)
die Kernzellen. Erst bei $D'>0{,}5$ beginnt die Suche. Dafür muss
außerdem ein fremder, noch unverbundener Quellpartner im Radius 0,25
[ausreichend gut abschneiden](https://github.com/SirGator/NERVA/blob/2b5264e/src/development/candidate_search.rs).
Der Wert ergibt sich aus dem Produkt der Aktivitätsspuren plus zeitlicher
Korrelation minus 0,1 mal Abstand, Mindestwert 0,01. Pro Ziel entsteht
höchstens eine Verbindung. Sie verbraucht 0,5 Bedarf.

## Proben an sechs Zeitpunkten

Je Zeitpunkt wurden fünf Sekunden auf separaten Kopien beobachtet.
50 Entscheidungen für 256 Zellen ergeben 12.800 Gelegenheiten je Variante.
Gezählt sind Zellen je Termin, dieselbe Zelle kann also mehrfach vorkommen.
„Partner“ zählt Ziele mit mindestens einer geeigneten Quelle bei einer
unabhängigen Prüfung auch unterhalb der Bedarfsschwelle.

| Minuten | Referenz über Schwelle | Referenz mit Partner | Referenz neu | G mit Partner | H mit Partner |
|---:|---:|---:|---:|---:|---:|
| 10 | 0 | 12.305 | 0 | 12.798 | 12.793 |
| 20 | 1.233 | 6.082 | 18 | 12.785 | 12.791 |
| 30 | 5.549 | 2.206 | 30 | 12.760 | 12.781 |
| 40 | 10.423 | 502 | 21 | 12.702 | 12.739 |
| 50 | 10.443 | 441 | 7 | 12.700 | 12.738 |
| 60 | 8.182 | 677 | 14 | 12.704 | 12.781 |

G und H überschritten die Schwelle in keiner dieser Proben. Der höchste
Bedarf in H lag bei 0,00233, in G bei null. Am Stundenstand lagen die
Eingangsschätzungen im Mittel über Zellen und gemeinsame Fensterenden
bei 596,04 (G), 171,30 (H) und 43,71 (Referenz). Die Schätzungen an den
versetzten lokalen Wartungsterminen können abweichen.

In der ersten Entscheidung nach der Stunde hatten 159 Referenzzellen
Bedarf und 18 passende Partner, aber keine beides. G und H hatten
4.439 bzw. 4.445 geeignete gerichtete Paare. Durch Setzen des Bedarfs
auf 3 vor diesem einen Fenster entstanden 18, 255 und 255 Kontakte in
Referenz, G und H, bei Bedarf 0 jeweils keiner. Die exakten Impulsfolgen,
Eingangs- und Aktivitätswerte, freien Nachbarn, Kandidatenzahlen und
abgebauten Kontakte stimmten bis zur Entscheidung innerhalb jedes
Vergleichs überein. Das ist eine akute Diagnose, kein Vorschlag zur
dauerhaften Erhöhung.


## Zehn Sekunden ohne Bildinhalt, dann fünf Sekunden Rückkehr

In einem zusätzlichen Test ab Stunde 1 blieb der Bedarf unverändert
beim Start. Bei identischen aufgezeichneten Handlungsrückmeldungen
ersetzten 200 schwarze Bilder die ersten zehn Sekunden. Alle Kopien
sahen in den folgenden 100 Fenstern wieder die gleichen regulären
Bilder. Eine weitere Kopie durchlief den Schwarzbildtest bei gesperrtem
Abbau. Entwicklung, Lernregel und Homöostase liefen dabei weiter.

| Modell und Bedingung | Kernimpulse in 10 s | Abbau in 10 s | Zubau in 10 s | Kernimpulse in folgenden 5 s | Zubau im ersten Rückkehrfenster | Zubau in 5 s gesamt |
|---|---:|---:|---:|---:|---:|---:|
| Referenz, regulär | 10.508 | 46 | 36 | 5.114 | 1 | 15 |
| Referenz, schwarz | 66 | 31 | 0 | 4.780 | 7 | 51 |
| Referenz, schwarz ohne Abbau | 70 | 0 | 0 | 4.765 | 8 | 51 |
| G, regulär | 307.537 | 0 | 0 | 151.564 | 0 | 0 |
| G, schwarz | 109 | 1.641 | 0 | 58.555 | 243 | 256 |
| G, schwarz ohne Abbau | 109 | 0 | 0 | 159.980 | 256 | 256 |
| H, regulär | 142.257 | 0 | 0 | 68.654 | 0 | 0 |
| H, schwarz | 20 | 1.628 | 0 | 48.854 | 234 | 256 |
| H, schwarz ohne Abbau | 20 | 0 | 0 | 64.252 | 237 | 256 |

In G und H begann die Suche nach 5,15 s (Ende des Fensters 102, ab
null gezählt). Die Ziele mit Bedarf fanden während der Dunkelheit
keine geeigneten Quellen. Bei Rückkehr am Ende des Fensters 200
forderten alle 256 Zellen je einen Kontakt an. **Der Abbau war für
den erneuten Zubau hier entbehrlich.** Ohne Abbau blieben vor der
Rückkehr die erregenden Verbindungen erhalten. Die spätere Zahl der
Neuanschlüsse war gleich, die Aktivität und das Verhältnis beider
Polaritäten unterschieden sich deutlich.

### Warum so viel Abbau?

In G und H verschwanden während der Dunkelheit **alle erregenden
Kernkontakte**. Die hemmenden 390 blieben in beiden Fällen bestehen.
Die [Abbauregel](https://github.com/SirGator/NERVA/blob/2b5264e/src/development/pruning.rs)
berücksichtigt bei `ExcitatoryCausalUtility` nur Kontakte mit erregender
Quellzelle. Sie wertet den zeitlich abgeklungenen Nutzen aus. Ohne neue
Evidenz fällt ein positiver Wert nach $U(t)=U_0\exp(-t/(0{,}5\,\mathrm{s}))$. Nach 300 ms
unter der Schwelle 0,01 liegt der Grenzwert bei etwa 0,00549.

Bei jeder dieser 3.269 Löschungen lag der letzte gespeicherte Wert
noch bei mindestens 0,01. Der abgeklungene Wert lag beim Entfernen
höchstens bei 0,005488. Die protokollierte Dauer unter der Schwelle
betrug mindestens 300.059 µs in G und 300.045 µs in H. In der Referenz
überstanden dagegen 143 von 174 erregenden Kontakten die Dunkelheit.
Die Befunde über G und H sind daher keine allgemeine Regel für jedes
Sensory-Netz.

| Modell | E/I am Start | E/I nach Dunkelheit | E/I nach Rückkehr | E/I nach Rückkehr ohne Abbau |
|---|---:|---:|---:|---:|
| Referenz | 174 / 772 | 143 / 772 | 184 / 775 | 222 / 775 |
| G | 1.641 / 390 | 0 / 390 | 194 / 452 | 1.846 / 441 |
| H | 1.628 / 390 | 0 / 390 | 211 / 435 | 1.766 / 508 |

Der Test betrifft Dunkelheit in einer konkreten Modellgeschichte.
Die [Belichtungsregel](../../Modell/src/model/sensory/exposure.rs)
und die übrigen Zustände liefen weiter. Trotz gleicher RGB-Folgebilder
erzeugten die Sensoren nach Schwarzbild 115.613 Impulse und nach
regulären Bildern 124.935. Die beiden Schwarzbildvarianten mit und
ohne Abbau hatten dabei gleiche visuelle Impulszahlen. Neuanschlüsse
und hohe Aktivität belegen weder eine Wiederherstellung derselben
Verbindungen noch den Erhalt einer Fähigkeit. Für eine Prüfung von
Ruhe und Konsolidierung ist diese starke Störung keine neutrale Pause.

Eine nachfolgende Funktionsprüfung zeigt in G bereits vor dem Zubau
eine veränderte Repräsentation. Die akute Blockade der 1.641
erregenden Kernkontakte reproduziert auf der Schwarzbildkopie die
Helligkeitstreffer des natürlichen Abbaus exakt bei alter und neuer
Kalibrierung. [Funktionsprüfung](INTRINSIC_RECOVERY_READOUT.md)

## Wie sich die Messung wiederholen lässt

Die [Auswertung](intrinsic_growth.py) prüft die verketteten Manifeste,
Modelle und lokalen Lernspuren. Nach 10–50 Minuten folgen jeweils
100 tatsächlich aufgezeichnete Fenster des nächsten Abschnitts.
Nach 60 Minuten fehlt ein solcher Folgeabschnitt. Dort werden die
ersten 300 Fenster des gekoppelten letzten Stundenabschnitts erneut
vorgelegt. Die 5-s-Tabelle enthält dessen erste 100 Fenster. Die
kurzen Proben erlauben keine Aussage über jeden einzelnen der 36.000
Entwicklungstermine der zurückliegenden Stunde.

Der [Rust-Beobachter](../examples/intrinsic_growth.rs) verwendet die
vor dem Umbau erfassten freien Nachbarn und die native Kandidatensuche.
Er ergänzt den gerade gebildeten Kontakt bei der Nachzählung und prüft
bei jeder tatsächlichen Suche die Übereinstimmung mit dem Original.
Die [beiden Diagnosemethoden](../../Modell/src/model/development_audit.rs)
sind auf `intrinsic-research` begrenzt und liefern unabhängige Kopien.
Das separate Sperren des Abbaus vermeidet einen Neustart der lokalen
Homöostaseuhren beim Einfrieren und Auftauen.

Aus `research/` prüfen die ersten beiden Befehle die
[Kompaktdaten](intrinsic-growth.json.gz). Der letzte benötigt die
lokalen Archive und baut gegen NERVA `2b5264e` in einem eigenen Ziel.

```sh
python3 -B -m observatory.intrinsic_growth
python3 -B -m unittest observatory.test_intrinsic_growth
python3 -B -m observatory.intrinsic_growth --build --collect ../../.nerva-runs/free01 target/intrinsic-pilot ../../.nerva-runs/free01-paired/guarded/segment-0001
```

Optional erzeugt `--snapshots` in einem neuen Verzeichnis
`target/intrinsic-growth/probes` Diagnosezustände für die Funktionsprüfung.
Die Unterordner bezeichnen Modell, Bedingung und absoluten Fensterstand
75.053 bzw. 75.153. Gespeichert wird das Modell für die Auslese.
Die getrennten Lernspuren für eine Fortsetzung von G sind darin nicht
enthalten.
