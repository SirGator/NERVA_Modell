# NSCRD · Abhängigkeitskarte vor der Implementierung

Am 15.12.2026 waren alle drei Arbeitsbäume sauber. Die letzte vergebene
Untersuchung ist LR-0073. Die folgende Serie trägt die Kennung LR-0074.
Lean und Lake verwenden 4.36.0, Mathlib v4.36.0 bei fc4f59e5.

| Ausgangspunkt | Abhängige Untersuchung | Konsequenz für die Messung |
|---|---|---|
| NERVA 1cf92f0ee359ee110f20da0e803d7cb0a78876e2, development/retina und relay | E00–E05, E08 | Adresspegel, Strom, Entladung und Auslese einzeln messen. Der Zustandsstand umfasst auch die schnellen und langsamen Rezeptorgewichte. |
| NERVA_Modell 081ebed54f886ba86e66bdedadd03f4991a18c1b, sensory_field/verify.sh, examples/sensory_field.rs | E00 | Originale 64-ms-Fenster und 36 Prüfungen je Startwert unangetastet wiederholen. Die neue Serie verwendet einen eigenen Versuchsplan. |
| generalization/debian.py, observatory und QEMU | E10 | Ganze RGB-Bildpaare, getrennte Aufnahmen, Eingaben über physische Geräte. Kein Zugriff des neuronalen Systems auf Tastenbezeichnungen. |
| Simulation, PairStdp, Laufzeit-Checkpoint und verzögerte Ereignisse | E02–E11 | Grad, Raum und Leitung explizit konstruieren. Feste CPU-Referenz. Zusätzlichen Backendzustand und externe Afferenten beim Fortsetzen erhalten. |
| NERVA_Math b4cc66368d296ccb1cc9905da5be8fb6c665a78f, Scaling.Capacity und Connectivity | L01–L07 | G8-Endlichkeitsgrenze, LocalStep, cone und cone_agreement bestehen bereits. Gemeinsamen Import ergänzen, alte Namen erhalten. |
| Scaling.DevelopmentTime und Expressivity | L08–L13 | Vorhandene Kontraktions- und Interaktionsresultate gelten nur für die dortigen Übergänge. |
| Perception.InformationPreservation, ReceptiveFieldDevelopment, TemporalSelectivity | L02, L04, L06 | Offset-, Verzweigungs- und Zeithorizontsätze wiederverwenden. Ein neuer Code definiert eine neue Grenze. |
| Perception.ContinualGeneralization, MemoryConsolidationDynamics, InhibitoryDynamics, Tissue.ReturnPath und GrowthBudget | L07–L12 | Schnittmenge, Registerabstand, lokaler Gain und Budget gelten unter verschiedenen Annahmen. Erreichbarkeit getrennt von beobachteter Wirkung prüfen. |
| SPEC, Wissenskarte und check.sh | alle L-Reihen | Vorheriger vollständiger Lake-Build und Test erfolgreich. Katalog, Gegenbeispiele und numerischen Abgleich mit der neuen Serie verbinden. |

Reihenfolge der Entscheidung ist E00, Pilot und Aktivitätskontrolle,
anschließend vorhersagende Fits und Gegenproben. Regionale Eingriffe
folgen der Diagnose. Die Messung bekommt Identitäten und Auswertungsziele.
Der native Lernpfad bekommt lokale Impulse, Zeit, verfügbare Ressourcen
und neuronale Zustände. Die alte Verdichtung bleibt Vergleichsbedingung.
