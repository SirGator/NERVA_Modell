# Welche Kontakte tragen eine frühere Zuordnung?

Die offene Vorserie mit den vier Starts 31000 bis 31003
trennt bei der Positionsregel zwei Wege zur Auswahl. Die
Übertragung der Vorhersage allein genügt im Mittel, um nach
96 Übungen wieder auf die 48 Erfolge des Spenders zu kommen.
Die bisherige Motorik bleibt dabei im Empfänger. Beim Tausch
der Bewegungen geht der messbare Vorteil mit den Verbindungen
zur Motorik über.

[Versuch](exchange.py) · [Archiv](results/visual-exchange.jsonl.xz) ·
[Auswertung](results/visual-exchange-estimates.json.gz) · [Nachrechnung](audit_exchange.py)

## Derselbe Anfang, zwei verschiedene Lernerfahrungen

Ein Netz lernt zuerst 96 Übungen der ursprünglichen Zuordnung.
Das andere übt von Anfang an die entgegengesetzte Zuordnung.
Beide sehen dieselben Bilder. Darauf folgen 192 identische
Gegenübungen. Direkt danach überträgt der [Versuchsaufbau][native]
einmalig die angegebenen Kontakte auf ein getrenntes Empfängernetz.
Für beide Richtungen wird neu trainiert. Beide Netze scheitern
unmittelbar nach dem Eingriff an allen früheren Fällen.

Die Tabelle zeigt den Stand nach weiteren 96 Übungen der ersten
Zuordnung. Pro Start und Zeichenpaar in einer neuen Ansicht sind
24 richtige Entscheidungen erforderlich. Über die vier Starts
gibt es 72 Fälle. In der letzten Spalte zählt die vollständige
Weiterleitung ungeübter Zeichen. Keine dieser Messungen führt zu
Gewichtsänderungen.

| Wechsel | Erste Erfahrung des Empfängers | Ersetzte Kontakte | Fälle / 72 | Intern exakt / 72 | Transfer / 36 |
|---|---|---|---:|---:|---:|
| Regel | Erste Zuordnung | keine | 48 | 48 | 24 |
| Regel | Gegenregel | keine | 18 | 18 | 9 |
| Regel | Gegenregel | Auswahl | 21 | 18 | 9 |
| Regel | Gegenregel | Vorhersage | 48 | 48 | 24 |
| Regel | Gegenregel | Auswahl und Vorhersage | 48 | 48 | 24 |
| Regel | Erste Zuordnung | Auswahl | 48 | 48 | 24 |
| Regel | Erste Zuordnung | Vorhersage | 21 | 18 | 9 |
| Regel | Erste Zuordnung | Auswahl und Vorhersage | 18 | 18 | 9 |
| Motorik | Erste Zuordnung | keine | 38 | 72 | 36 |
| Motorik | Andere Bewegung | keine | 18 | 72 | 36 |
| Motorik | Andere Bewegung | Bewegung | 38 | 72 | 36 |
| Motorik | Erste Zuordnung | Bewegung | 18 | 72 | 36 |

Die Übertragung der Auswahl allein bringt in dieser Vorserie
drei zusätzliche Verhaltensfälle, ohne die Zahl intern vollständig
richtiger Fälle zu erhöhen. Nach weiteren 48 Übungen erreichen
alle Regelvarianten 60 Fälle. Die Messzeit ist also entscheidend.
Die Übereinstimmung der Anzahlen verrät für sich genommen noch
nicht, ob dieselben Einzelfälle gelangen.

## Technische Kontrollen

Bei allen vier Scheinbedingungen wurden nur identische Kontakte
gewählt. Die vollständigen Verläufe bleiben bitgleich. Werden
alle abweichenden Kontakte übertragen, stimmen die gesamten
nachfolgenden Impulse, Gewichtsgrenzen und gespeicherten
Gewichte mit denen des Spenders überein. Alle 128 Simulationen
mit 96 Eingriffen umfassen 33.007.659 Impulse, 26.542.080
synaptische Aktualisierungen und 155.904 tatsächlich
ausgetauschte Kontakte.

Das [Archivformat](cohort.py) speichert eine vollständige
Versuchsbedingung pro Zeile als XZ-komprimiertes JSON. Es
enthält dieselben unveränderten Versuchsdaten wie die
einzelnen Messdateien. Die Nachrechnung lädt je einen Start.

~~~sh
export OPENBLAS_NUM_THREADS=1
p=sensory_model/results/visual-exchange
python3 -B -m sensory_model.exchange "$p.jsonl.xz" --estimates "$p-estimates.json.gz"
python3 -B -m sensory_model.audit_exchange "$p.jsonl.xz" "$p-estimates.json.gz"
~~~

Der [Plan für 24 neue Starts](EXCHANGE_PLAN.md) legt die
Messzeit und die Vergleiche getrennt von dieser Vorserie fest.
Die [Ergebnisse](exchange_confirmation.md) unterscheiden auch,
welche einzelnen Fälle in beiden Netzen gelingen.

[native]: https://github.com/SirGator/NERVA_Modell/blob/68be8eef1e39746d2592a1e35903780cae16f4bf/research/examples/sensory_organization/timed_visual/exchange.rs
