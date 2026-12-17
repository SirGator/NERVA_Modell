# Kontextlokalität nach Beseitigung der knappen Quoren

Die getrennte Freigabe beseitigte die knappen Quoren und ließ
NERVA in wiederkehrenden Bewegungsgruppen aus **6–9 von 25 Positionen**
verbleiben. Zwei Befunde erklären den Unterschied zur Gleichverteilung.
Gelernte Hemmung aus anderen Positionen verschiebt viele neue, wirksame
Ausgänge in das späte Zeitfenster. Außerdem garantiert ein wieder
freigegebener Ausgang keine andere Wahl, solange ein früherer bekannter
Anschluss gewinnt. [Prüfprotokoll](PLAN.md) · [Auswertung](results/summary.json)

Die Auswertung verwendet die 48 aufgezeichneten Freigabe-Sitzungen und
die zugehörigen vollständigen physisch gemessenen Übergangstabellen.
Sie rekonstruiert die 1.536 Merkmalskontakte je Anschluss aus dem
vorhandenen lokalen Lernverlauf. Die Kontaktzähler und Gewichtssummen aller 2.304 freien nativen
Quittungen stimmen exakt beziehungsweise innerhalb der numerischen
Toleranz überein. Die maximale Abweichung der rekonstruierten
Hemmungsmasse beträgt 2,38 × 10⁻⁷. Die beiden unterschiedlichen Erfassungsreihen einer
Szene liefern dieselben folgenden Werte. Die Nenner gelten jeweils pro
Tabelle über sechs Starts.

## Räumliche Reichweite und erreichbare Alternativen

| Beobachtung | Intakte Freigabe | Kontextkontakte getrennt | Eingefroren | Gleichverteilung |
| --- | ---: | ---: | ---: | ---: |
| Besuchte Positionen, Summe | 43 | 34 | 18 | 116 |
| Wirksame Bewegungen | 223 | 243 | 12 | 315 |
| Wiederholte Bewegungskanten | 146 | 206 | 0 | 94 |
| Zwei-Schritt-Rückwege | 73 | 104 | 0 | 74 |
| Neue gerichtete Wege gewählt | 59 | 30 | 6 | 199 |

Jeder intakte Start bewegte sich innerhalb genau einer stark
zusammenhängenden Komponente seiner beobachteten Wege. Die vollständige
physische Tabelle enthielt an **249/384** intakten Zuständen einen
wirksamen Weg, der zuvor weder geübt noch durchlaufen worden war. In
**201/249** dieser Zustände erreichte keiner der neuen Wege ein frühes
Quorum. **350/416** einzelne neue, wirksame Anschlussgelegenheiten
erreichten ihr erstes Quorum nach 20.000 statt nach 4.000 µs relativ zur
Vorbereitung. Die übrigen 66 erreichten ein frühes Quorum.

Eine gleichverteilte einzelne Tastenwahl an genau diesen 384 intakten
Zuständen hätte im Mittel **104 neue Wege** und **286,25 wirksame
Bewegungen** ergeben. Das ist eine bedingte Ein-Schritt-Berechnung.
Die vollständige Zufallskontrolle durchlief anschließend ihre eigenen
Zustände und erreichte tatsächlich 199 neue Wege.

## Geteilte Merkmale und gelernte Hemmung

Alle 25 Positionen aktivieren dieselben **125 von 160–172** signierten
Adressen pro Bild und **73 von 98–130** nativen Koinzidenzen pro Bild.
Die mediane paarweise Jaccard-Überlappung sinkt dabei von 0,807 auf
0,653. Der gemeinsame Anteil bleibt somit auch nach der
Koinzidenzbildung groß.

Bei sämtlichen **350** verspäteten neuen Ausgängen war dieser Motor an
der aktuellen Position zuvor nie mit einem wirksamen Ergebnis bestätigt
worden. Die überall aktiven Merkmale stellten in diesem Teilkollektiv
im Mittel **63,77 %** der aktiven Merkmale und lieferten **75,48 %**
der gesamten gemessenen Hemmung. In allen 350 Fällen kam mehr als die
Hälfte der Hemmung aus diesen überall aktiven Merkmalen. Die
mittlere rekonstruierte Hemmungsmasse von 0,209 blieb bei demselben
Anschluss und demselben Gewichtszustand am gegenüberliegenden
Bildschirmort bei 0,193 und im gleichgewichteten Mittel an den
übrigen 24 Positionen bei 0,196. Diese beiden räumlichen Kontrollen
berechnen ausschließlich die übertragene Masse. Die dortige native
Wahl wurde in dieser Auswertung nicht simuliert.

## Kausale Abgrenzung anhand der vorhandenen Proben

In **23/36** gepaarten intakten Zuständen wurden durch Abschalten der
Kontextkontakte insgesamt **32** neue, wirksame Anschlussgelegenheiten
wieder früh. Die Auswahl gewann dabei in drei Zuständen einen neuen
Weg und verlor ihn in fünf. Wirksame Wahlen sanken von **28 auf 24**.
Bei identischen Vorhersagen und identischem Vorzustand zeigt das
zugleich eine Freigabewirkung und die Grenze des einfachen
Abschaltens.

Im vollständig getrennten Vergleichsarm war in allen **377**
Zuständen mit einem neuen, wirksamen Weg wenigstens ein solcher Weg
früh verfügbar. Die Wahl nahm dennoch nur 30 neue Wege. Dieses
Vergleichspaar hat eine eigene Erfahrungsgeschichte. Die vorhandenen
gleichzuständigen Schnitte sind die engere kausale Prüfung.

Für einen optionalen lokalen Lernvergleich bietet sich an, den neuen
Hemmzuwachs bei häufig auftretenden präsynaptischen Merkmalen zu
begrenzen. Der entscheidende Vergleich misst die tatsächlich gesunkene
gemeinsame Hemmungsmasse und die frühere Verfügbarkeit bislang
unbenutzter wirksamer Wege bei erhaltenem Nutzen der kontextspezifischen
Hemmung. Mehr frühe Kandidaten allein genügen zur Prüfung von
Exploration nicht. Ob sie auch gewählt werden, bleibt eine getrennte
Eigenschaft der zeitlichen Konkurrenz.

## Wiederholung

Ab `NERVA_Modell/research` mit den archivierten Rezeptorimpulsen,
Gewichtsprotokollen und Quoren:

```bash
module=action_effect.active_blender.debian_viewport.plane.recency_locality
python3 -B -m unittest "$module.test_audit"
python3 -B -m "$module.audit" verify
```

[Einzelsitzungen](results/sessions.csv) · [Zustandsgepaarte Proben](results/paired.csv)
