# Geteilte lokale Vorhersagekontakte

Nach je drei synthetischen Darbietungen prognostizierte der intakte Arm bei
identischen Bildern `A` und `B` zehn langsame Feldspikes für den ersten Motorport
und zehn schnelle für den zweiten verwendeten Port. In beiden Fällen blieben
alle zehn Ankunftsphasen erhalten. Kein Träger wurde innerhalb eines Felds
mehreren Folgeversätzen zugeordnet. Mit paarweise vertauschten lokalen
Beobachtungskontakten blieben beide Ausgaben stumm. [Vorabplan](COHORT_PLAN.md)

| Synthetische Probe | Frühe langsame Spikes | Frühe schnelle Spikes | Mehrfach geroutete Träger |
| --- | ---: | ---: | ---: |
| Intakt, kurzer Schritt | 10 | 0 | 0 |
| Intakt, langer Schritt | 0 | 10 | 0 |
| Ortsbezogene Kontrolle, kurzer oder langer Schritt | 0 | 0 | 0 |

Die langen Frühantworten blieben bei fehlendem `C` bytegleich. Die drei
einzelnen Unterbrechungen beseitigten die Frühantwort bei gleicher
Motorkopie und unveränderten tatsächlichen späten Feldspikes. Ohne Lernen
oder ohne während des Erwerbs zugestellte Beobachtung wurden keine frühen
Spikes gelernt. Alle Kohortenarme verwenden 166.892 Zellen, 513.732 Kontakte
und 40 Feldorte. Der Vergleich mit dem ursprünglichen Address-Modus ergab
für synthetische Jobs in allen drei Erwerbsbedingungen bytegleiche Antworten
wie im bisherigen Programm.

## Aufruf und Interpretation

Die bisherige [JSON-Schnittstelle](README.md) akzeptiert zusätzlich
`architecture: "cohort"` oder `architecture: "cohort_permuted"` mit bis zu
vier Motorports von 0 bis 3. Ohne `architecture` bleibt die bisherige
Zwei-Port-Schaltung aktiv. `control`, `cut` und der Bildzeitplan behalten ihre
Bedeutung. Im Kohortenmodus werden die lokalen Vorhersageereignisse über
überlappende Felder vereinigt. Die tatsächlichen Feldspikes und
Transportphasen bleiben separat sichtbar.

`architecture: "cohort_confirm_only"` setzt den Depressionsbetrag der
lokalen Ankunftsbestätigung auf null. Die optionale Variante wurde
explorativ an den bereits ausgewerteten Blender-Aufnahmen geprüft.
[Protokoll und Messdaten](CONFIRM_ONLY.md)

Jede Kohortenspur ergänzt `cohort_audit`. `anchored_features` zählt bestätigte
frühere Korrespondenzen, `active_routes` die zustande gekommenen
Versatzvorhersagen auf Feldebene und `active_teacher_fields` die tatsächlichen
örtlichen Bestätigungen. `routed_events` zählt alle Träger-Feld-Übertragungen.
`distinct_field_phases` zählt die unterschiedlichen Empfangsphasen je Feld
und Versatzklasse. `multi_route_carriers` zählt Fälle, in denen derselbe
lokale Träger im selben Feld mehrere Zielversätze ausgelöst hat.

Der Empfänger lernt eine gemeinsame Zuordnung pro Feld und früherem
Versatz. Zwei unabhängig bewegte Objekte in einem Feld können die lokalen
Beobachtungen deshalb mischen. Die synthetische Prüfung erzwingt eindeutige
Versatzwechsel und prüft die technische Übertragung. Die Robustheit auf
frischen physischen Bildern wird separat ausgewertet.
