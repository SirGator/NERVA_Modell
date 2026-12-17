# Erreichbare Ansichten als externe Arbeitsreferenz

Die abgeschlossene physische Übergangsmatrix des Leseraums erlaubt eine analytische Referenz für den nächsten Explorationstest. Für jede Ansicht wird über 80 Entscheidungen die Wahrscheinlichkeit ihrer ersten Ankunft berechnet. Der Zustandsraum enthält die aktuelle Ansicht und die Quelle der letzten sichtbaren Änderung. Übergänge in die jeweils gesuchte Ansicht verlassen die Verteilung der noch ungesehenen Wege. Die Summe der Trefferwahrscheinlichkeiten über alle 21 Ansichten ergibt die erwartete Zahl der besuchten Ansichten einschließlich des Startbilds. Eine Rechnung mit derselben Übergangskette ermittelt sichtbare Änderungen und Rückkehrwege.

| Externe Auswahlregel | Erwartete Ansichten | Erwartete sichtbare Änderungen | Erwartete Rückkehrwege |
| --- | ---: | ---: | ---: |
| Gleichverteilte Wahl unter vier Tasten | 12,08 | 48,85 | 17,91 |
| Gleichverteilte Wahl unter physisch wirksamen Tasten | 14,80 | 80,00 | 29,57 |
| Wie zuvor, ohne Rückweg wenn eine andere wirksame Taste verfügbar ist | 18,55 | 80,00 | 0,00 |

Bei gleicher Zahl sichtbarer Änderungen liegen die beiden Regeln mit zugänglicher Wirkungsinformation rund **3,74 Ansichten** auseinander. Die Referenz verwendet die vollständige physische Übergangstafel. Sie liefert eine Größenordnung für genau diese Topologie und Annahmen. Sie legt weder eine universelle Kapazitätsgrenze fest noch beschreibt sie ein trainiertes NERVA-Modell. Die experimentellen Organismen erhalten ausschließlich aktuelle Rezeptorimpulse und bestätigte motorische Auswirkungen. [Externes Rechenmodell](topology_reference.py) · [Physisch gemessene Übergänge](../affordance_lab/README.md)

Eine zweite Rechnung verwendet dieselben wirksamen Optionen und alle 24 möglichen festen Prioritätsreihenfolgen der Tasten. Die Auswahl fällt in jeder Ansicht auf die erste verfügbare Taste dieser Reihenfolge. Mit Rückkehrhemmung reichen die 24 Verläufe von **4 bis 12** Ansichten, der Median ist **7**. Ohne Rückkehrhemmung erreichen die Reihenfolgen **2 bis 7**, Median **3**. Die beste feste Prioritätsfolge mit perfekter Erkennung wirksamer Rückwege erreicht also ungefähr den Erwartungswert von willkürlicher Tastenwahl. Für den langfristigen Versuch muss auch die Wahl unter mehreren anderen wirksamen Tasten gemessen werden.

```bash
python3 -B -m action_effect.affordance_direct_policy.topology_reference
```
