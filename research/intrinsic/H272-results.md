# H272 · Die erste regionale Verbindung antwortet zu früh

[Plan](H272.md) · [Kontaktbildung](https://github.com/SirGator/NERVA_Modell/blob/ed93b6c27d99cdca2e2fa3a95ca72528ae0caaa6/research/intrinsic/retinal_bridge.py) · [Kopplung](bridge_build.py) · [Eingriffe](https://github.com/SirGator/NERVA_Modell/blob/ab1f6e89b8fa9e7619869191bb0680e7796f57f4/research/intrinsic/bridge_control.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/2e4735a323d38f9ff2d36b9c5ccf6f2246fd7377/research/validation/CheckRetinalBridge.lean)

**In acht von 16 Nachläufen veränderte die neue Verbindung
die erste physische Wahl schon vor der zweiten Frage.** Alle acht
Male erschien ein x, obwohl weiterhin der Auftrag zur Anzeige
des Verzeichnisses auf dem Bildschirm stand. Diese Fassung
wurde ausschließlich an gespeicherten Bildern geprüft.

## Was die Zellen gemeinsam bestätigten

Das Netz aus [EFR1b](../regionalization/EFR1-results.md) mit
1 024 Zellen, Startwert 71 und lokalem Umbau B erhielt wie zuvor
192 Lernbilder. Wir prüften alle Antworten und den Lernendstand
gegen das Archiv. Das Labor hatte 128 veränderliche Bildpunkte
je Band gewählt. Die rekurrente Schaltung blieb in der folgenden
Phase eingefroren. Bei der Verknüpfung ihrer dritten Antwortwelle
mit den optischen Treffern von H267 gab es 272 H268-Bilder mit
43 unterschiedlichen Eingaben und 128 vollständigen Treffern.

Im ersten Bildfeld entstanden 19 und 55 exklusive Kontakte zu
den beiden Varianten. Die drei übrigen Felder hatten keine.
Die Regel bestätigte gleichzeitig aktive Kontakte nach zwei
Beobachtungen und schloss mehrfach zugeordnete Zellen innerhalb
eines Felds aus. Die Tasten der älteren Vorlagen wurden bei dieser
Zuordnung nicht benutzt. Die Verbindung zum vorhandenen
Vorlagenleser und dessen Schwellen sind experimentell vorgegeben.
Die Gruppenauswahl wirkt nur im Ausfallversuch.

## Zwei Listen mit unterschiedlichen Folgen

Im Fenster 4 war nach der Ausgabe von `ls` bei Brayx und Ymint
die erste Gruppe zu 10/19, die zweite zu 53/55 aktiv. Nur
die zweite lag über der Grenze von drei Vierteln. Alle anderen
Bildfelder passten zusammen zu Vorlage 8. Deren Kontakt zu x
löste in der bisherigen Motorbahn eine Taste aus. Bei Branaxy
und Xmint waren es 7/19 und 39/55. Keine Gruppe reichte aus.

| Bedingung | Fenster bis einschließlich erster Abweichung | Geänderte Vorschlagsfolgen | Andere Motorimpulse | Frühere Tasten vor der Frage | Andere Ausgaben ab Fragebeginn |
|---|---:|---:|---:|---:|---:|
| H271 reproduziert | 272 | 0 | 0 | 0 | 0 |
| Verbindung intakt | 165 | 11 | 11 | 8 | 2 |
| Ausgänge der ausgewählten Gruppe getrennt | 247 | 5 | 5 | 0 | 4 |
| Gleich viele Zellen je Bildstelle getrennt | 247 | 6 | 6 | 0 | 4 |

Die letzten vier Spalten zählen Durchgänge im Vergleich zum
Ursprung. Unter beiden Eingriffen blieben die verfrühten
Eingaben aus. Ein allgemeiner Effekt der geringeren Aktivität
ist daher möglich. Die gewählte Gruppe hatte 63 Zellen mit 466
ausgehenden Kontakten. Die ebenfalls 63 Kontrollzellen hatten
558. [EFR3](../regionalization/EFR3-results.md) gleicht zusätzlich
die Ausgangsgrade ab.

Bei den umgestellten Fragen 13 und 14 traten nach der
Unterbrechung der ausgewählten Gruppe y und x an die Stelle
von c. Beide Buchstaben waren falsch. Eine veränderte Taste
allein sagt wenig über den Nutzen einer Gruppe.

Die Referenz reproduzierte alle 16 Endstände von [H271](H271-results.md)
bytegenau. Jeder Nachlauf verwendete die eigene Tastenrückmeldung
und endete bei der ersten abweichenden Ausgabe. Wir prüften die
Feldorte, das Feuern der 1 024 Zellen und den Weg bis zu den
Impulsen aller 29 Motoren. 32 native Tests bestanden. Das
private Protokoll `H272/control.json` hat die SHA-256
`b0d5577bf756c083ff25df534547e1d62a4d3a4f77e5221b67d9957b32b8e775`.

Lean beweist für die abstrahierte Regel unter anderem den
Erhalt vollständiger Treffer, die Beschränkung auf eine Lücke
und die Toleranz gegenüber verloren gegangener Aktivität bei
festem Nenner. Rekurrente Eingriffe können auch Aktivität
freisetzen. Die Schranke lässt sich daher nicht unmittelbar
auf die Zahl ausgeschalteter Synapsen übertragen.
[H273](H273.md) prüft eine strengere Konkurrenzregel im Gast.
