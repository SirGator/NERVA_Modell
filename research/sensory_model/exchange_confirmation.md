# Die Spur der früheren Regel lässt sich übertragen

Ein Netz lernt zuerst, was zwei Fragebilder bedeuten. Nach
192 Gegenübungen löst es keinen der 432 ursprünglichen Fälle
mehr. Trotzdem bringt es einem zweiten Netz beim Wiederlernen
einen Vorteil. Dazu genügen die 4.096 Verbindungen zur
Vorhersage. Beim Wechsel der Bewegungen wandert der Vorteil
dagegen mit den motorischen Verbindungen.

[Vorserie](exchange_pilot.md) · [Vorab festgelegter Plan](EXCHANGE_PLAN.md) ·
[Versuch](exchange_confirmation.py) · [Messdaten](results/visual-exchange-held.jsonl.xz) ·
[Auswertung mit Fallmasken](results/visual-exchange-held-estimates.json.gz) ·
[Nachrechnung](audit_exchange_confirmation.py)

![Einfluss der übertragenen Verbindung und beide Tauschrichtungen bei der Vorhersage](../sensory_organization/figures/exchange.svg)

## Was der Tausch verändert

Beide Netze beginnen mit denselben Gewichten und sehen dieselben
Bilder. Die ersten 96 Rückmeldungen unterscheiden sich. Danach
erhalten beide dieselben 192 Gegenübungen. Erst jetzt tauschen
wir einzelne Gruppen von Kontakten einseitig aus. Für die andere
Richtung trainieren wir die Empfänger erneut. Direkt nach dem
Eingriff bleiben sämtliche ursprünglichen Fälle ungelöst.
Es folgen für alle Netze dieselben Übungen der ersten Zuordnung.

Die Tabelle zeigt den vorab gewählten Zeitpunkt nach **96 erneuten
Übungen**. Jeder Fall verlangt 24 richtige Entscheidungen bei
vertauschten Positionen, Fragen, Bedeutungen und fehlenden Bildern.
Die innere Auswahl verlangt exakt die passenden Impulse auf den
128 Zellen des ausgewählten Bildes. Die letzte Spalte prüft die
Weiterleitung von drei ungeübten Zeichen mit je drei Ansichten.

| Wechsel | Erste Erfahrung | Übertragen | Bewegung / 432 | Innen / 432 | Ungeübt / 216 |
|---|---|---|---:|---:|---:|
| Regel | Gegenregel | keine | 126 | 126 | 72 |
| Regel | Gegenregel | Auswahl | 126 | 126 | 73 |
| Regel | Gegenregel | Vorhersage | 265 | 270 | 135 |
| Regel | Gegenregel | beide | 271 | 270 | 136 |
| Regel | erste Regel | keine | 271 | 270 | 136 |
| Regel | erste Regel | Auswahl | 265 | 270 | 135 |
| Regel | erste Regel | Vorhersage | 126 | 126 | 73 |
| Regel | erste Regel | beide | 126 | 126 | 72 |
| Bewegung | andere Bewegung | keine | 127 | 432 | 216 |
| Bewegung | andere Bewegung | Motorik | 239 | 432 | 216 |
| Bewegung | erste Bewegung | keine | 239 | 432 | 216 |
| Bewegung | erste Bewegung | Motorik | 127 | 432 | 216 |

Der [Vergleich der einzelnen Fälle](exchange_cases.py) zeigt,
wo sich Gleichstand und Identität unterscheiden. Nach Übernahme der
Vorhersage vom zuvor erfahrenen Netz kommen 139 richtige Fälle hinzu.
Keiner der 126 vorher richtigen Fälle geht verloren. Die **270**
innerlich exakten Fälle entsprechen genau denen des Spenders.
Davon gelingen 264 auch motorisch. Sechs scheitern in der Bewegung.
Ein weiterer Fall gelingt motorisch trotz unvollständiger innerer
Auswahl. Bei ungeübten Zeichen weicht in jeder Tauschrichtung genau
ein Fall vom jeweiligen Spender ab.

In umgekehrter Richtung gehen durch die Vorhersage allein 145
Erfolge verloren. Beim Bewegungstausch hängen in beiden Richtungen
genau dieselben 112 zusätzlichen Erfolge an den Motorverbindungen.
Die innere Auswahl bleibt bei sämtlichen 432 Fällen erhalten.

## Wie sicher ist der Unterschied auf diesen Starts?

Die Wirkung ist der Mittelwert aus dem Gewinn in der einen und dem
Verlust in der anderen Richtung. Jeder der 24 neuen Starts zählt
gleich viel. Die Fälle innerhalb eines Starts teilen sich Bilder
und Gewichte. Die Intervalle verwenden deshalb 99.999 Ziehungen
ganzer Starts. Zahlen in den mittleren Spalten sind Prozentpunkte.

| Vergleich | Wirkung | 99-%-Intervall | Starts über 5 Punkten | Einseitige Binomialsumme |
|---|---:|---:|---:|---:|
| Auswahl | +0,69 | 0,00 bis 2,78 | 1/24 | > 0,999 |
| Vorhersage | +32,87 | 24,31 bis 41,67 | 22/24 | 0,000018 |
| Beide | +33,56 | 24,77 bis 42,36 | 22/24 | 0,000018 |
| Motorik | +25,93 | 19,44 bis 32,18 | 24/24 | < 0,000001 |
| Vorhersage abzüglich Auswahl | +32,18 | 23,38 bis 41,20 | 22/24 | 0,000018 |

Vier der fünf Vergleiche erfüllen beide Kriterien des Plans.
Für die Auswahl allein ist ein Vorteil über fünf Punkte nicht
belegt. Die Untersuchung lässt einen kleineren Einfluss offen.
Auch ändert sich das Bild mit der Dauer des Wiederlernens.
Nach 72 Übungen gelingen dem Empfänger ohne erste Regelerfahrung
durch den Vorhersagetausch 18 statt null Fälle. Nach 144 sind
es in beiden Bedingungen 393. Die Übertragung beider Gruppen
zusammen erreicht dann 414.

Das Ergebnis lokalisiert einen Einfluss der Vorgeschichte auf
das Wiederlernen in dieser Schaltung. Die Frage, ob ein Netz die
Regel unmittelbar ohne weitere Übungen wieder nutzen kann, bleibt
davon getrennt. Auch ein [frisches Netz](reacquisition.md) ist eine
andere Vergleichsbedingung. Die Gegenregel musste es nie umlernen.
Die [Langzeitmessung](persistence.md) verfolgt die verbleibenden
Unterschiede über 4.608 gemeinsame Gegenübungen.

## Kontrollen und Reproduktion

Die vier Scheinbedingungen übertragen identische Gewichte und
lassen den gesamten Verlauf unverändert. Bei Übertragung aller
abweichenden Kontakte entsprechen die folgenden Impulse, weiteren
Gewichtsänderungen und Messungen exakt denen des jeweiligen Spenders.
Die [unabhängige Nachrechnung](audit_exchange.py) erfasst alle 768 Läufe
mit 576 Eingriffen und 935.424 tatsächlich ersetzten Einzelwerten.
Sie prüft 3.840 Messreihen, 198.831.565 Impulse und 159.252.480
synaptische Aktualisierungen.

~~~sh
cd research
export OPENBLAS_NUM_THREADS=1
p=sensory_model/results/visual-exchange-held
python3 -B -m sensory_model.exchange_confirmation "$p.jsonl.xz" --estimates "$p-estimates.json.gz"
python3 -B -m sensory_model.audit_exchange_confirmation "$p.jsonl.xz" "$p-estimates.json.gz"
python3 -B -m sensory_model.exchange_cases "$p-estimates.json.gz"
python3 -B -m sensory_organization.exchange_figure
~~~
