# Negativbefunde und technische Abweichungen

| Versuch | Feststellung | Konsequenz |
|---|---|---|
| Vor E03 | 24 der ersten 504 Kontrastläufe abgebrochen, da der Kalibriergraph mit 512 Zellen zu wenig Platz für 256 oder 512 Ziele plus 32 Kopiezellen in seiner ersten Hälfte hatte. | [Abbruchmanifest](../manifests/aborted.json.gz), Erstserie lokal unter `attempt`. Kalibriergröße max(512, 4 × Zielzahl), gleiche Dosisregel. Alle 504 Fälle wiederholt. |
| E01 | P und aktive Adressen hängen im skalierten Teil deterministisch zusammen. | Kein isolierter Effekt des Detailgehalts aus dem Koeffizienten von p. |
| E02–E03 | Mehr Zellen bei gleicher Zahl der Eingangsziele begünstigten Stille. Eine proportionale Projektion begünstigte Sättigung. | Keine universelle Skalierungsregel. |
| E04–E05 | Zeitgewinn auch im eingefrorenen Arm. Abgleich der Aktivität teils nur in der Kalibrierung erfolgreich. | Kein nachgewiesener Lernvorteil. |
| E06, E12 | Der Zwischenwert 768 verfehlt die Grenze im ersten Test. Gemeinsame Kapazitätsregion im Raster leer. | Modell für dieses Prognosekriterium verworfen. Mindestgröße nicht gefunden. Keine extrapolierte Untergrenze. |
| E07–E08 | Massenverlagerung ohne stabilen Vorteil. Nur 20/48 Paare mit zwei verschiedenen aktiven Partnern, 0/48 strikte Kontextwechsel. | Keine thalamische Rolle nachgewiesen. |
| E09 | Frühe Kopieprobe erlaubt höchstens eine Kante. Alle nach A erkannten A-Fälle waren vorher richtig. | Retention neuer Fälle undefiniert. Keine Aussage über katastrophales Vergessen. |
| E10 | Hohe Sättigung trotz zusätzlicher Treffer bei breiter Projektion. | Kein Nachweis gelernter Schriftinvarianz. |
| E11 | Aktivitätsbasierte Platzierung ohne gesicherten Vorteil. Alle Ressourcenplätze wurden ausgeschöpft. | Bedarfsgerechte Entwicklung und langfristige Stabilität offen. |

Keine weiteren technischen Abbrüche in den ausgewerteten Serien.
Stille, Sättigung und Gleichstände blieben in den Nennern. Das
[Protokoll für die Nachprobe](../prereg/next.md) ist eine neue Hypothese.
