# Ausbleibende Bestätigung und örtliche Vorhersage

In einer diagnostischen Wiederholung ließ eine einzige Änderung der lokalen Lernregel die bei kurzer Linksfahrt fehlende Antwort wieder entstehen. Wenn ausbleibende Bestätigung keine Abschwächung auslöste, unterschied das Gewebe die Schrittweite in **16/16** bereits geprüften Paaren. Die bisherige Regel erreichte **8/16**. Der Anteil mehrfach genutzter Träger stieg zugleich von **35,3 %** auf **43,8 %**, bei einer vorab gesetzten Grenze von **10 %**. [Vollständig wiederholte Einzelergebnisse](step_transfer/results/confirm_only.json)

Beide Varianten nutzten dieselben **166.892 Zellen, 513.732 Kontakte und 40 Feldorte**, dieselben physischen Erwerbsfolgen, identische positive Schritte und die Schwelle **0,050**. Die optionale Regel setzte den Abschwächungsschritt von **0,022** auf null. Die native Beobachtung bestätigte in beiden Armen gleich viele tatsächlich antwortende Feldorte. Der Graph nutzte die Sensorimpulse, den örtlichen Bewegungsträger und die Motorkopie. Der Beobachter wertete die physische Flächenzuordnung erst nach der Simulation aus.

| Lokale Regel | Richtige Schrittweitenvergleiche vor Bild C | Linke Fläche bei kurzer Linksfahrt aktiv | Mehrfach genutzte Träger |
| --- | ---: | ---: | ---: |
| Abschwächung bei fehlender Bestätigung | 8/16 | 0/8 | 2.084/5.902 |
| Ausschließlich bestätigter Zuwachs | 16/16 | 8/8 | 2.901/6.630 |

Die zuvor fehlende Fläche erhielt **15 bis 38** frühe Spikes pro kurzer Linksfahrt. Die Wiederholung bestätigt ausschließlich die Wirkung dieser Regeländerung auf die bekannte Diagnosefamilie. Die positive Regel bewertet sowohl einen schwach beobachteten Übergang als auch ein zuverlässig beobachtetes Gegenereignis ohne Abschwächung. Sie erhielt mehr konkurrierende Routen und erfüllt das Selektivitätskriterium weiterhin nicht. Daraus folgt die nächste prüfbare Frage, ob ein konkurrierendes tatsächliches Feldsignal die unpassende Verbindung abschwächen kann, während ein fehlendes oder mehrdeutiges Signal den gespeicherten Zustand bewahrt. [Rekonstruktion der fehlenden örtlichen Bestätigung](step_transfer/SITE_AUDIT.md)

Eine unabhängige native Wiederholung mit eingefrorenem Kontrollarm war vor Bild C stumm. Pro Arm stimmten alle **32** frühen Antworten bei ausgelassenem Bild C exakt überein. [Vorabplan für eindeutige Gegenbeobachtung](STEP_EVIDENCE_PLAN.md) · [Nativer Vergleich und Reproduktion](https://github.com/SirGator/NERVA_Modell/blob/491a15d1da7f424b1009fcd3ca392ed405a8724e/research/action_effect/active_blender/local_motion/parallax_forecast/CONFIRM_ONLY.md)

Mit Abschwächung bei tatsächlich beobachtetem eindeutigen Widerspruch hielt ein budgetgleicher Folgearm die **16/16** Schrittweitenordnungen und reduzierte die Mehrfachweiterleitung auf **34,6 %**. [Getrennte Regeln für bestätigte, widerlegte und fehlende Beobachtungen](STEP_EVIDENCE.md)
