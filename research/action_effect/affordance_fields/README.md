# Räumliche Rückmeldung bei wechselnden Handlungswirkungen

Das [vorab festgelegte Kriterium](PLAN.md) wurde verfehlt. Mit räumlicher und zuvor beobachteter Rückmeldung erreichten die acht Netzstarts insgesamt 57 Ansichten über alle Läufe. Die gleich große breit verschaltete Variante erreichte 71, die Zufallskontrolle 82. In beiden Vergleichen war die mediane Differenz −1,5 Ansichten. Kein räumlich lokaler Netzstart übertraf beide Kontrollen zugleich. Auch die Zahl der sichtbaren Wirkungen sank.

| Bedingung | Wirksame Entscheidungen | Erreichte Ansichten, je Start getrennt gezählt | Verschiedene Dokumente, je Start getrennt gezählt |
| --- | ---: | ---: | ---: |
| Räumlich lokal bei zuvor beobachteter Feldaktivität | 161/512 | 57 | 12 |
| Breit bei zuvor beobachteter Feldaktivität | 266/512 | 71 | 16 |
| Räumlich lokal ohne diese Voraussetzung | 134/512 | 56 | 11 |
| Gleichverteilte Auswahl aus vier Tasten | 285/512 | 82 | 19 |

Die drei nativen Varianten hatten dieselbe Zahl von Zellen und Kontakten. Die Tonus- und Effektpulse stammen aus den früher gemessenen realen Übergängen des Leseraums. Jeder Modellvorschlag legte den jeweils vom Außenexperiment wiedergegebenen Übergang fest. Breitere Ansichtsänderungen können mehrere Beobachtungsfelder gleichzeitig aktivieren. Der Versuch zeigt, dass die zuvor unter räumlicher Fremdstörung im Sättigungskorpus bestätigte Feldtrennung in diesen längeren Handlungsfolgen keinen Explorationsvorteil erzeugte. Die gespeicherten **32** Verläufe wurden exakt wiederholt. [Beobachtungen](results/observations.json.gz) · [Paarweise Auswertung](results/summary.json)

Aus `NERVA_Modell/research` mit einer separat gebauten Vier-Gruppen-Binary des Branches `research/adaptive-generic-motor` ausführen.

```bash
python3 -B -m action_effect.affordance_fields.study verify
python3 -B -m action_effect.affordance_fields.study replay --binary "$INDEXED_MOTOR_BINARY"
```
