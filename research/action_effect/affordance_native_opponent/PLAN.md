# Vorabplan für vorlaufende opponente Motorhemmung

Der vorlaufende Test ergänzt den [signierten Vorwärtsabruf](../affordance_prediction/README.md) um getrennte Empfänger pro Handlungskandidat. Dieselben Empfänger bekommen den aktuellen tonischen Reiz und ihre native Vorbereitung. Gelernt wird ausschließlich nach dem bestätigten eigenen Motorimpuls. Ein separates Impulsrelais liest die vorige, bestätigte Sinneswirkung über die physische Gegenadresse aus. Die möglichen Anschlüsse haben dieselbe lokale Schaltung.

| Vorgang | Relative Zeit in µs |
| --- | ---: |
| Tonischer Eingang und Signale der vorigen Wirkung | 1–3.000 |
| Adressweises Abtasten der vorigen Wirkung nach Kopie | 3.500 |
| Verzögerter tonischer Eingang an Koinzidenzzellen | 12.001–15.000 |
| Native Vorbereitung je Anschluss | 15.001–15.241 |
| Erster Motorimpuls bei hinreichender Aktivität | 19.001–19.241 |
| Erneute native Anregung des Motoranschlusses | 35.001–35.241 |
| Ende der Motorwahl | 43.000 |
| Bestätigte Aktionskopie | 46.000 |
| Aktuelle sensorische Rückmeldung | 49.001–52.000 |
| Lokaler Erwerbsabschluss | 56.000 |
| Episodenende | 64.000 |

Die tonischen Leitungsverzögerungen erlauben kurze Koinzidenzspuren statt einer langen tonischen Vormerkung. Eine vorherige Restspannung kann daher in der folgenden Episode weder Vorbereitung noch beobachteten Handlungseffekt ersetzen. Ein zweites schwelles Relais lässt Vorhersagespikes nur zusammen mit der aktuellen Vorbereitung in die opponente Schaltung. Die Lernschaltung prüft die tatsächliche empfangene Kopie, sensorische Ankunft und Koinzidenz im gleichen frame-lokalen Zeitbereich. Zur Wahl zählt der erste herausgegebene Motorimpuls mit mindestens 50 µs Abstand zum zweiten. Die native Vorrangzeit der Vorbereitung erhält einen pro Graphstart ausgeglichen permutierten Versatz in Schritten zu 80 µs. Die spätere Anregung erlaubt eine langsamere Reaktion nach Abklingen der Hemmung.

Der Vergleichsknoten pro Kandidat empfängt für jeden übereinstimmenden Gegenkanal einen erregenden Strom mit Gewicht 0,16. Für jedes aktive Vorhersage- und Spurenmerkmal erhält er vor der Koinzidenz einen hemmenden Strom mit 0,064. Seine Schwelle ist 1 und seine Integrationszeitkonstante 8.000 µs. Die Ausgänge sind synaptische Hemmung einzelner Motorzellen. Der Host liest ausschließlich die entstandenen Motorzeitpunkte.

## Technischer Test

Im ursprünglichen Leseraum ist die mittlere Ordneransicht `2` über `1→2` und `3→2` erreichbar. Der graphgrößengleiche Zweianschluss-Test erhält acht archivierte Erfahrungen pro Aktion Hoch/Runter und pro Ausgangslage `2` oder `3`. Die bekannten Effekte an diesen Orten stammen vollständig aus der veröffentlichten RGB-Differenzspur. Drei Netzstarts 95211–95213 verwenden die gleichen balancierten Reize. Ein weiterer Arm friert die Gewichte ein. In beiden Richtungen wird derselbe Abschlusszustand im lesenden Fork geprüft. Der jeweils andere vorherige authentische Motorimpuls und dessen phasisches Raster werden über die unveränderten sensorischen Leitungen eingespielt. Wegfall der Spur und Relaisschnitt sind Kontrollen. Eine Kopie ohne spätere Wirkung liefert keine positive Evidenz. Es gibt keine Rückmeldung während der Motorprobe.

Erfolg verlangt in mindestens zwei von drei neuen Starts beide Richtungen. Der auf die vorige Wirkung gerichtete Rückweg muss früheren Motorzugang verlieren und der sichtbare gleichnamige Fortsetzungsschritt muss gewinnen. Die beiden erwarteten signierten Vorhersagemengen sollen schon vor dem Motorimpuls den tatsächlichen Effektträgern entsprechen. Die Zielausgabe muss sich nur beim passenden Gegensignal verzögern. Für Kontrollbedingungen messen wir fehlende unverdiente Bremsung und gleiche unveränderte Vorhersagespikes beim Relaisschnitt. Der eingefrorene Arm darf keinen vollständigen Richtungswechsel zeigen. Dieselben Motorzellen müssen bei der späteren Anregung weiter feuern können. Die unabhängige physische Twin-Prüfung, andauernde Exploration und Vergleich gegenüber Zufall behandeln eigene Versuche.
