# Die ersten 74 Forschungsfragen

Der [ursprüngliche Katalog](HYPOTHESEN.md) hält die Annahmen, möglichen
Versuche und Grenzen zum Zeitpunkt der Sammlung fest. Die Statuszeilen
darin sind historisch. Spätere Experimente können einzelne Teilfragen
beantworten oder neue Einschränkungen zeigen. Bei Verweisen bitte
„Katalog“ zusammen mit der Nummer nennen, denn einige Versuchsreihen
verwenden eigene Nummern.

| Bereich | Fragen |
|---|---|
| [Neuronale Architektur](HYPOTHESEN.md#neuronale-architektur) | H01–H07 |
| [Motivation und Bedürfnisse](HYPOTHESEN.md#motivation-und-bedürfnisse) | H08–H17 |
| [Soziales und Emotionen](HYPOTHESEN.md#soziales-und-emotionen) | H18–H22 |
| [Neuheit und Exploration](HYPOTHESEN.md#neuheit-und-exploration) | H23–H30 |
| [Zielsetzung](HYPOTHESEN.md#zielsetzung) | H31–H41 |
| [Motorikproblem](HYPOTHESEN.md#motorikproblem) | H42–H50 |
| [Kausalität und Umwelt](HYPOTHESEN.md#kausalität-und-umwelt) | H51–H56 |
| [Logik und Sicherheit](HYPOTHESEN.md#logik-und-sicherheit) | H57–H62 |
| [Externe KI-Interaktion](HYPOTHESEN.md#externe-ki-interaktion) | H63–H68 |
| [NERVA Token](HYPOTHESEN.md#nerva-token) | H69–H74 |

## Wie die Versuche an den Katalog anknüpfen

* Für H01 und H05 lässt sich der Beitrag lokal gelernter erregender
  und hemmender Pfade in der [Bildbenennung mit vier Symbolen](../token_ports/README.md)
  untersuchen. Bildbenennung und gezielte Eingriffe geben Auskunft
  über diese Schaltung. Die Übertragung auf allgemeine Fähigkeiten bleibt offen.
* Zu H42–H50 liegen Versuche zur [Motorik](../action_loop/README.md)
  und zur [Signalweiterleitung](../LR-0084.md) vor. Eine ausbleibende
  Handlung allein trennt die dort genannten Ursachen noch nicht.
* Zu H69 und H70 trennen [Eingriffe vor einer Antwort](https://github.com/SirGator/Nerva-Token/blob/main/docs/benchmarks/dialog-contrast.md)
  die Wirkung von Zellzustand und Synapsenspuren. Die [Störtextversuche](https://github.com/SirGator/Nerva-Token/blob/main/docs/benchmarks/dialog-history.md)
  zeigen, dass beide auch die nächste Aufgabe beeinträchtigen können.
  Der [Lesetest an deutschen Absätzen](https://github.com/SirGator/Nerva-Token/blob/main/docs/benchmarks/german-reading.md)
  dokumentiert die Grenzen der ersten beiden direkten Dialoggraphen.

Die [gemeinsame Forschungsübersicht](https://github.com/SirGator/NERVA/blob/main/docs/research/shared-foundation.md)
ordnet die Übertragung zwischen Framework, Sensory und Token sowie den
späteren gemeinsamen Plan H103–H115 ein.
