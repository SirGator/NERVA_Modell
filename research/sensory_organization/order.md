# Zwei Bilder in umgekehrter Reihenfolge

**Die erste Zeitstaffelung erleichtert das Lernen bekannter Bildfolgen.
Ein einzelner später Teilreiz könnte dafür ausreichen.** Die Kontrolle
am tatsächlichen Eingang entdeckt eine Abkürzung in beiden Vorserien.

## Was wird von der Schaltung verlangt?

Die vier Zeichen stehen in der Reihenfolge `i → m → c → x → i`.
Die Aufgabe umfasst jeden der vier Übergänge und seine Umkehrung.
Für die Vorwärtsrichtung wird eine von zwei zufällig gewählten
motorischen Gruppen angeregt. Die andere erhält die Rückwärtsrichtung.
Im zweiten Netz desselben Starts werden die Gruppen vertauscht.
Die Übung umfasst drei Runden mit je acht Richtungen in drei
Bildansichten. Bei der Prüfung gibt es keine motorische Anregung.
Unentschieden und Stille zählen als Fehler.

Für ein Paar in einer Ansicht müssen **alle vier Antworten** stimmen,
also beide Richtungen unter beiden Zuordnungen. Die Tabellen nennen
den Anteil solcher vollständigen Paare. Ein vollständiger Kreis
erfordert zusätzlich alle vier Paare derselben Ansicht. Jeder der
sechs Starts liefert pro Bildgruppe zwölf Paare und drei Kreise.
Die neuen Ansichten `zoom2`, `joint`, `bold` zeigen dieselben Zeichen
und Übergänge. Selbst ein Erfolg auf diesen Bildern würde die
Übertragung einer Regel auf neue Zeichen offenlassen.

## Ein später Einzelreiz enthält bereits die Lösung

Jedes vollständige Bild hat 24 aktive Elektroden. Bei der ersten
Kodierung feuern gemeinsame Elektroden nur beim ersten Bild.
Beim zweiten bleiben 13 bis 19 Impulse übrig. Damit hängt das
zweite Muster von **beiden** Bildern ab. Die Prüfung mit dem
vollständigen zweiten Bild allein übersieht diesen Unterschied.

Die [Eingangsprüfung](order_task.py) zählt für jede beobachtete
Impulsmenge, wie oft sie mit welcher Richtung verbunden ist. Sie
summiert die jeweils größere Häufigkeit und teilt durch acht.
Das ist eine Obergrenze für eine Nachschlagetabelle mit Kenntnis der
Prüfantworten. Sie dient ausschließlich der Suche nach Abkürzungen.

| Reiz für sich genommen | Höchstmögliche Treffer je Ansicht |
|---|---:|
| Erstes Bild mit 24 Impulsen | 4/8 |
| Tatsächlicher zweiter Reiz nach Abzug der Überlappung | **8/8** |
| Vereinigung ohne Zeit | 4/8 |

Die Zahlen gelten in allen sechs Ansichten. Die späten Muster sind
innerhalb jeder Ansicht achtmal verschieden. Das beweist die
Möglichkeit einer Abkürzung. Welche Information das Netz verwendet
hat, bleibt offen.

## Was die beiden Vorserien ergeben haben

Bei direkter Übertragung ([432 Läufe](results/order-calibration.json.gz),
[Plan](order_calibration.py), Starts 29048 bis 29053) erreicht keine
der 18 Einstellungen für den Kreis auch nur ein vollständiges Paar
auf den neuen Bildern. Bei 2,4 ms Abstand bleiben die motorischen
Gruppen in allen sechs Einstellungen auf neuen Bildern stumm.
Die anderen 18 Bedingungen üben eine leichtere Einteilung, bei
der die Identität des ersten oder letzten Bildes genügt.

In der [zweiten Suche](convergence.py) ändern sich unter anderem
Lernstärken und Zeitkonstanten. Vergleiche innerhalb dieser Suche
halten diese Größen in den folgenden ersten sechs Zeilen fest.
Die Zuordnung der Verzögerungen und der motorischen Eingänge
variiert. Der Abstand der Bilder beträgt 1,2 ms.

| Bedingung | Paare auf Übungsbildern | Paare auf neuen Bildern |
|---|---:|---:|
| Alle Kontakte 350 µs, gleiche Quellen je Ausgangsgruppe | 12,5 % | 5,6 % |
| Alle Kontakte 950 µs, gleiche Quellen | 1,4 % | 1,4 % |
| 350 oder 1.550 µs je Zelle, gleiche Quellen | 2,8 % | 2,8 % |
| 350 und 1.550 µs je Zelle, gleiche Quellen | **62,5 %** | 6,9 % |
| 350 oder 1.550 µs je Zelle, unabhängige Quellen | 0 % | 0 % |
| 350 und 1.550 µs je Zelle, unabhängige Quellen | 47,2 % | 2,8 % |
| Gemischte Zeiten, stärkere lernende innere Kontakte | 58,3 % | 16,7 % |
| Gemischte Zeiten, innere Kontaktstärke null | 63,9 % | 11,1 % |
| Gemischte Zeiten, leichte Identitätsaufgabe | 100 % | 86,1 % |
| Übung mit gleichzeitigen Reizen | 0 % | 0 % |
| Gesamtes Lernen eingefroren | 0 % | 0 % |

Jede Elektrode erreicht bei beiden Zeitaufteilungen 15 schnelle
und 15 langsame Kontakte. Bei Aufteilung nach Zellen erhalten
240 Zellen nur schnelle Eingänge und 240 nur langsame. Die andere
Variante gibt jeder Zelle vier schnelle und vier langsame Kontakte.
So kann eine Zelle verzögerte Aktivität des ersten Bildes gleichzeitig
mit schneller Aktivität des zweiten erhalten. Gleiche Quellen
bedeuten getrennte lernfähige Kontakte der entsprechenden Zellen
aller vier motorischen Gruppen. Keine Gewichte werden zwischen
Gruppen ausgetauscht.

Die [360 Läufe](results/convergence.json.gz) der zweiten Suche
umfassen 30 Bedingungen und die Starts 29062 bis 29067. Keine
Bedingung der Kreisaufgabe erreicht einen vollständigen Kreis
auf einer neuen Ansicht. Die höchsten Werte sind nachträglich aus
mehreren Einstellungen ausgewählt. Die nächste Prüfung muss die
vollständigen 24 Impulse bei **beiden** Zeitpunkten zeigen, jede
einzelne Ansicht auf Abkürzungen prüfen und mit identischen
Elektroden bei vertauschter Folge vergleichen.

## Nachrechnen

Aus `NERVA_Modell/research` aufrufen. Die Archive enthalten die
Zeiten der 32 motorischen Zellen für jede Probe, Start, Einstellungen,
Quellstand und Prüfsummen. Eine neue Simulation benötigt den
[ersten](https://github.com/SirGator/NERVA_Modell/tree/26a9809a2fa554f8cd3fb3ab2407f7ff58a9df17/research/examples/sensory_organization)
bzw. [zweiten](https://github.com/SirGator/NERVA_Modell/tree/97a96fb521709ad77ea85d13f7f9aba172b3bfe2/research/examples/sensory_organization)
Stand des Rust-Versuchs, `--binary` und einen freien `--folder`.

~~~sh
python3 -B -m unittest sensory_organization.test_order
python3 -B -m sensory_organization.order_calibration sensory_organization/results/order-calibration.json.gz
python3 -B -m sensory_organization.convergence sensory_organization/results/convergence.json.gz
~~~
