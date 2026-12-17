# LR-0090-I · Unterbrechung der motorischen Hemmung

In 768 zuvor aufgenommenen Entscheidungssituationen verglich ein nativer Probe-Fork den intakten Zustand mit einer Kopie, in der ausschließlich die Ausgänge der motorischen Bremszellen unterbrochen waren. Die Unterbrechung entfernte auch darüber bereits geplante Übertragungen. Der unveränderte Elternprozess setzte seine eigene Erfahrung fort. Vor jedem Empfang wurden sein Vorschlag und unmittelbar danach sein Rückmeldungstrace gegen das ursprüngliche Archiv geprüft.

| Kennzahl | Lernende Zustände | Eingefrorene Kontrolle |
| --- | ---: | ---: |
| Gepaarte Entscheidungen | 768 | 192 |
| Andere Wahl nach dem Eingriff | 324 | 0 |
| Wechsel zu einer wirksamen Taste | 100 | 0 |
| Wechsel zu Warten oder einer wirkungslosen Taste | 103 | 0 |

Der Eingriff hatte in sechs von zwölf lernenden Netzstarts einen positiven Saldo. In den 194 Situationen mit Bremsaktivität an sämtlichen wirksamen Wegen gab es 89 Rettungen und fünf Verluste. Damit erklärt diese konkrete hemmende Verbindung einen Teil der unmittelbar falschen Entscheidungen. Über alle Situationen hinweg verfehlte die Unterbrechung das vorab festgelegte Kriterium. Sie beseitigte zugleich wirksame Regulation. Ob sich nach fortgesetztem Lernen mit verändertem Gewebe andere Zustandswege ergeben würden, bleibt offen.

Die [Versuchsfestlegung](PLAN.md) und die [Rohbeobachtungen mit Entscheidungssignaturen](results/observations.json.gz) geben die Intervention je Gelegenheit an. [Zusammenfassung und Netzstarts](results/summary.json)

## Reproduktion

Den Host aus dem [versionierten Mechanismusversuch](https://github.com/SirGator/NERVA_Modell/blob/00eec6400235d52a4acf1d14261aacce9bcb6518/research/action_effect/debian_goal_choice/adaptive_motor/EFFECT_PROTECTION.md) im getrennten Checkout bauen. Die Befehle im `research`-Verzeichnis des Checkouts mit diesem Bericht ausführen und den Pfad zum gebauten Host angeben.

```bash
python3 -B -m action_effect.affordance_disinhibition.study verify
python3 -B -m action_effect.affordance_disinhibition.study replay --binary /pfad/zum/nerva-contextual-motor
```
