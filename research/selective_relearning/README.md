# LR-0090-G · Lokale Depression beim Umlernen

Die gewichtsabhängige Verstärkung antikausaler LTD
verbesserte in diesem Vergleich das selektive Umlernen
gegenüber unveränderter Pair-STDP nicht. Beide Varianten
erreichten das strengste Kriterium in **2/24** Paaren.
Die zuvor nachgewiesenen unabhängigen Anker blieben
im gewichteten Arm in **21/21** Paaren erhalten.

[Vorabplan](PLAN.md) · [Native Regel](../examples/selective_relearning.rs) ·
[Auswertung](results/summary.csv) · [Gepaarte Effekte](results/effects.csv)

## Vergleich

Sechs neue Netzstarts und vier neue Reizbelegungen
ergaben 24 Paare. Alle Arme hatten 256 Zellen und
16.384 eingeschaltete gerichtete Kontakte. Die
ursprüngliche Netzinitialisierung, die Impulsfolge
bis 2,56 s und der vollständige Gewichtszustand
am Ende dieses Erwerbs waren über alle Arme eines
Paares gleich. Je Arm lernten **16/24** Paare die
ursprüngliche Hauptzuordnung und **21/24** beide
unabhängigen Anker. Die 24 Basisverläufe stimmten
in allen Spikes und Gewichten mit der ursprünglichen
D/F-Binärdatei überein.

Die zusätzliche Regel wirkt nur nach einer lokalen
Depression bei Ankunft eines Pulses. Im gewichteten
Arm reicht der Faktor von eins beim ursprünglichen
Synapsenbetrag bis drei beim maximal zulässigen
Betrag. Die gleichmäßige Kontrolle verdoppelt diese
Depression unabhängig vom Synapsenbetrag. LTP bleibt
gleich. Die Regel verwendet weder Reiz- noch
Zielkennungen. Ihre Aktivierung an der festgelegten
Versuchsgrenze ist eine einmalige experimentelle
Intervention. Die Proben greifen ausschließlich auf
diagnostische, eingefrorene Kopien zu.

## Entwicklung der neuen Zuordnung

| Erfahrungen je Kontext | Basiswechsel | Gewichteter Wechsel | Gleichmäßiger Wechsel |
| ---: | ---: | ---: | ---: |
| 12 | 0/24 | 0/24 | 0/24 |
| 24 | 11/24 | 7/24 | 8/24 |
| 48 | 15/24 | 11/24 | 7/24 |
| 96 | 15/24 | 12/24 | 10/24 |
| 192 | 15/24 | 12/24 | 10/24 |
| Nach 1,024 s Ruhe | 15/24 | 12/24 | 10/24 |

Die Tabelle misst beidseitig korrekte neue Antworten
über alle Paare. Die eingefrorene Kontrolle behielt
bei veränderten Reizen **16/24** ursprüngliche
Zuordnungen. Die gewichtete Fortsetzung ohne
Zuordnungswechsel behielt am Ende **24/24**
ursprüngliche Zuordnungen. Beide Kontrollen zeigten
in **0/24** Fällen die vertauschte Zuordnung.

## Nachgewiesenes Umlernen und Konjunktion

| Arm | Beidseitig neu, alle | Beidseitig neu nach beidseitig belegtem Altabruf | Neue Zuordnung mit Enthaltung bei isolierten Komponenten | Belegter Altabruf und neue Konjunktion |
| --- | ---: | ---: | ---: | ---: |
| Basiswechsel | 15/24 | 11/16 | 3/24 | 2/24 |
| Gewichteter Wechsel | 12/24 | 8/16 | 2/24 | 2/24 |
| Gleichmäßiger Wechsel | 10/24 | 6/16 | 1/24 | 1/24 |
| Gewichtete Fortsetzung | 0/24 | 0/16 | 0/24 | 0/24 |
| Eingefroren nach Erwerb | 0/24 | 0/16 | 0/24 | 0/24 |

Nach 192 Erfahrungen ergab das strengste Kriterium
im gewichteten Arm gegenüber Basis **0 Prozentpunkte**
mit gepaartem 95-%-Intervall von −16,7 bis +16,7.
Die Vorgaben von mindestens 6/24 und einem zuverlässigen
Zugewinn von 15 Prozentpunkten wurden verfehlt.
Beide Anker blieben in allen Armen in **21/21**
Paaren mit belegtem Ausgangsabruf erhalten. Die
Antwortzuordnungen und der Erhalt der Anker blieben
nach Ruhe gleich.

## Wo die Abwertung ausblieb

Der gewichtete Arm erzeugte nach 192 Erfahrungen im
Mittel 3.354 zusätzliche lokale Depressionsereignisse.
Im gerichteten Teilgraphen von Kontextzellen zu
ihren früheren Ausgangsgruppen stieg der beobachtete
mittlere Synapsenbetrag trotzdem von 0,3474 auf
0,7079. Die Basis erreichte 0,7086. Die Kontakte zu
den jeweils neuen Ausgangsgruppen lagen bei beiden
Armen im Mittel nahe der oberen Gewichtsgrenze
von 0,82. Diese Auswertung verwendet die Reizgruppen
nach dem Lauf. Sie greift nicht in das Lernen ein.

Die beiden Ausgangsgruppen erreichten im gewichteten
Arm und in der Basis in **48/48** gemeinsamen Proben
je mindestens vier aktive Zellen. Die gewichtete
Regel verringerte die mittlere Rekrutierung des alten
Ausgangs von 10,48 auf 8,77 Zellen. Zugleich sank sie
im neuen Ausgang von 14,06 auf 11,35. Die
zusätzliche antikausale LTD genügte damit in diesem
Aufbau nicht für die gezielte Abschwächung der
alten Zuordnung bei stabiler neuer Auswahl.

Alle Arme besaßen dieselbe anatomische Kontaktzahl.
Die Zahl tatsächlich positiver Endgewichte variierte.
Der gewichtete Wechsel hatte im Median 15.914
positive Kontakte gegenüber 15.925 in der Basis.
Die Messung betrifft das definierte Kontextpaar
und disjunkte Gedächtnisanker. In überlappenden
Gedächtnisaufgaben und einer frei erkundeten
Umgebung bleibt die Wirkung offen.

## Wiederholung

```bash
cd NERVA_Modell/research
bash selective_relearning/verify.sh
export OPENBLAS_NUM_THREADS=1
root=$(mktemp -d ../../Messungen/selective-relearning-XXXXXXXX)
python3 -B -m selective_relearning.study --collect --output "$root/run"
python3 -B -m selective_relearning.study --replay "$root/run/observations.json.gz"
```

Die 120 nativen Zweitläufe prüften erneut die vollständigen
Ergebnis-Hashes und beobachteten Kennwerte.
Das [Archiv](results/observations.json.gz) speichert die
Hashes, Probeauswertungen, direkte Gewichtsmessungen
und Rechenkosten. Nur Laufzeit und Speicherverbrauch
werden beim exakten Vergleich ausgelassen.
