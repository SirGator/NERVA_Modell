# Vollständige Erfahrung verringert einen Teil der falschen Hemmung

Das [vorab festgelegte Kriterium](PLAN.md) wurde verfehlt. Vollständige Exposition ergab **119/126** wirksame Probevorschläge, gegenüber **107/126** nach selbst erzeugter Exposition. Die Verbesserung betrug zwölf Vorschläge über alle Starts hinweg, trat aber nur in **3/6** Starts auf. Vier Starts waren für das Kriterium verlangt.

| Erfahrungsverlauf | Wirksame Vorschläge | Ansichten, in denen alle wirksamen Wege einen Hemmimpuls erhielten | Gebremste wirksame Kandidaten |
| --- | ---: | ---: | ---: |
| Lernend, vollständige Abdeckung | 119/126 | 13/126 | 165 |
| Lernend, selbst erzeugte Abdeckung | 107/126 | 54/126 | 194 |
| Eingefroren, vollständige Abdeckung | 71/126 | 0/126 | 0 |

Der vollständig exponierte Lernarm erhielt je Netzstart alle 84 gemessenen Paare aus Vorbild und tatsächlicher Taste. Der selbstgesteuerte Arm erlebte im selben Zeitbudget je nach Start 13 bis 35 verschiedene Paare. Eingänge, Architektur und lokale Regel waren gleich. Mit vollständiger Exposition traf die Bremse in weniger Ansichten sämtliche wirksamen Wege zugleich und erreichte weiterhin 165 wirksame Kandidaten insgesamt. Der Vergleich variiert gemeinsam die erreichbaren Erfahrungen und ihre Reihenfolge. Das Experiment prüfte den Abruf auf den bekannten 21 Ansichten. Alle 18 nativen Verläufe und ihre Probeentscheidungen wurden exakt wiederholt.

[Rohzählungen pro Start](results/summary.json) · [Impulsantworten und Quellenprüfsummen](results/observations.json.gz)

Aus `NERVA_Modell/research` mit einer separat auf dem Branch `research/adaptive-generic-motor` gebauten Binary ausführen.

```bash
python3 -B -m action_effect.affordance_coverage.study verify
python3 -B -m action_effect.affordance_coverage.study replay --binary "$INDEXED_MOTOR_BINARY"
```
