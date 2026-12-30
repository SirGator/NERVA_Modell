# Bewegung nur nach einer geübten Zuordnung

NERVA soll ein angefordertes Zeichen auch dann intern
weiterleiten, wenn noch keine Bewegung dafür geübt wurde. In
diesem Versuch wünschen wir dann vollständige Ruhe der
Motorzellen. Ein Gleichstand mehrerer aktiver Gruppen gilt als
Fehler.

Mit der zusätzlichen Begrenzung beim Abruf bleiben in der
Vorserie **896 von 1.008** bisher ungeübten Anforderungen
still. Bei geübten Zeichen stimmen alle **1.344** Bewegungen.
Die 112 Fehlreaktionen betreffen in allen vier Netzen dieselbe
Eingabe, das y in der Ansicht joint.

[Lokales Modell](README.md) · [Versuchsaufbau](selectivity.py) ·
[Messungen](results/visual-code.json.gz) · [Auswertung](results/visual-code-estimates.json.gz) ·
[Prüfplan für neue Starts und Zeichenrollen](SELECTIVITY_PLAN.md)

## Konkurrenz um die Ausgänge einer Zelle

Auf vier neuen Starts von 30810 bis 30813 übt das
[weiterlernfähige Netz](continuous.md) die Bewegung zu i, m, c und
x. Es sieht jeweils ein Fragebild und ein einzelnes Zeichen. Nach
96 Übungen folgt die Prüfung mit neuen Ansichten und sämtlichen
geordneten Paaren aus den sieben Zeichen und einer leeren Position.
Die ungeübten Zeichen sind h, r und y. Die Prüfung beginnt an den
Elektroden des ruhigen Sensors.

Die bisherige Begrenzung kontrolliert, wie viel lernendes Gewicht
an einer Motorzelle ankommt. Der neue Eingriff schränkt zusätzlich
ein, wie viel Gewicht **von einer visuellen Zelle ausgeht**.
Jede der 128 Zellen verteilt dieses Gewicht auf 32 Motorzellen.
Bei Überschreitung der Grenze verkleinert die
[lokale Regel][budget] alle gelernten Anteile derselben Quelle
proportional. Eine häufig beteiligte Zelle kann so ihren Einfluss
auf mehrere Bewegungen verteilen. Der Eingriff kennt weder die
Buchstaben noch die geübten Antworten.

Die Grenze von 0,05 und die Schwellen von 0,042 bis 0,09 wurden
anhand von Rechnungen zu den bekannten Bildern gewählt. Die
Einstellung wird zuerst auf einer Kopie angewandt. Gespeicherte
Gewichte behalten ihren Wert. Alle Varianten haben 675 Zellen
und 20.192 Kontakte. Der Bildbestand ist klein und wiederholt
sich unter verschiedenen Fragebedingungen.

| Einstellung | Richtige Bewegung / 1.344 | Ungeübt still / 1.008 | Vollständige bekannte Paare / 72 |
|---|---:|---:|---:|
| Bisheriges Modell | 1.344 | 0 | 72 |
| Schwellen 0,165 bis 0,34 | 1.344 | 0 | 72 |
| Schwellen 0,225 bis 0,37 | 1.232 | 784 | 60 |
| Nur Schwellen 0,042 bis 0,09 | 0 | 0 | 0 |
| Grenze 0,05 bei bisherigen Schwellen | 0 | 1.008 | 0 |
| Grenze 0,05 bei 0,042 bis 0,09 | **1.344** | **896** | **72** |
| Grenze 0,045 bei 0,042 bis 0,09 | 1.232 | 896 | 60 |
| Grenze 0,06 bei 0,042 bis 0,09 | 1.344 | 140 | 72 |
| Grenze 0,05 bei 0,042 bis 0,09 nach jeder Übung | 1.316 | 826 | 66 |
| Grenze 0,08 bei 0,063 bis 0,115 nach jeder Übung | 1.344 | 854 | 72 |

Mit den kleineren Schwellen allein entsteht bei jedem geübten
Zeichen ein Gleichstand. Die Begrenzung allein unterdrückt alle
Bewegungen. Mit der Kombination bleiben auch sämtliche 336
Anforderungen bei leerem Ziel still. Die innere Übertragung ist
in jeder der zwölf Varianten vollständig richtig. Die 72 Paare
verlangen wie [bisher](retention.md) je 24 richtige Bewegungen und
Ruheentscheidungen. Die zusätzlichen Anforderungen enthalten auch
Paare aus einem geübten und einem ungeübten Zeichen.

Nach sechs gleichen Blöcken oder nach einem Wechsel mit vier
Gegenblöcken und vier Rückkehrblöcken ergibt der Eingriff auf
der Kopie dieselben 1.344 richtigen Bewegungen und 896 ruhigen
Reaktionen auf ungeübte Zeichen. Wieder betrifft der Fehler y
in joint. Eine Verallgemeinerung über andere Zeichengruppen
bedarf einer eigenen Prüfung.

## Nachrechnung

Die [zweite Auswertung](audit_selectivity.py) erkennt die
Frage und die Ansicht aus den protokollierten Eingangsimpulsen.
Sie prüft in 96 Simulationen 46.176 Episoden, 10.176.093
protokollierte Impulse, 6.635.520 plastische Änderungen durch
zeitliche Paarung, 13.824 Übungsgrenzen und 48 Eingriffe auf
Kopien. In `research` mit NumPy genügen folgende Befehle.

~~~sh
export OPENBLAS_NUM_THREADS=1
p=sensory_model/results/visual-code
python3 -B -m sensory_model.selectivity "$p.json.gz" --estimates "$p-estimates.json.gz"
python3 -B -m sensory_model.audit_selectivity "$p.json.gz" "$p-estimates.json.gz"
~~~

Mit dem [verwendeten Rust-Stand][native] lässt sich die Messung wiederholen.

~~~sh
d=$(mktemp -d)
python3 -B -m sensory_model.selectivity "$d/data.json.gz" --estimates "$d/totals.json.gz" \
    --binary target/release/examples/sensory_organization --folder "$d/cases" --jobs 3
~~~

[budget]: https://github.com/SirGator/NERVA/blob/7ebd5c2f057e6d7df9a0ef130cb4947011e74bf3/src/framework/budget.rs
[native]: https://github.com/SirGator/NERVA_Modell/tree/869997f9eeafddf4bad818996c2de1d24d7a542f/research/examples/sensory_organization
