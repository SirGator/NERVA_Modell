# EFR3 · Was trägt die Rekurrenz zur Ergänzung einer Frage bei?

[Plan](EFR3.md) · [Quellstand](https://github.com/SirGator/NERVA_Modell/blob/1ebcc98d18e8444b52c0e8b3eb8dfbb82a75db85/research/intrinsic/retinal_completion.py) · [Tests](../intrinsic/test_retinal_completion.py) · [Konkurrenzregel](../intrinsic/bridge_check.py)

**Beim Wechsel von „letter“ zu „symbol“ genügte der direkte
Eingang von 256 Bildstellen für alle vier passenden Vorschläge.**
Bei veränderter Wortfolge lieferte kein unversehrtes Netz einen
passenden Vorschlag, ohne schon vor der Frage eine Taste vorzuschlagen.
Wir messen hier die optische Auslese. Es gab weder einen angeschlossenen
Motor noch neue Eingaben in Debian.

## Gleiche Bilder für alle Schaltungen

Die 36 [EFR1b](EFR1-results.md)-Netze umfassen je Arm drei Größen
mit 1 024, 4 096 und 16 384 Zellen sowie drei Startwerte 71, 83
und 97. A behielt seine anfänglichen Quellen. B konnte sie nach
Mitaktivität austauschen. C ergänzte Konkurrenz und ein örtliches
Feld. D veränderte außerdem die Schwelle, schützte bestätigte
Verbindungen stärker und prüfte gelegentlich entfernte Quellen.

Wir reproduzierten für jedes Netz die 192 Lernbilder samt
Impulsantworten und Endstand. Anschließend wurden an allen
272 Eingaben von H268 die [Kontakte](../intrinsic/retinal_bridge.py)
zu den vier optischen Feldern gebildet. Je Feld zählen nur
Kontakte mit mindestens zwei Bestätigungen für genau eine Alternative.
Eine zweite Rechnung über die ganzzahligen Summen der Koinzidenzen
bestätigte alle 36 Kontaktbelegungen und die direkte Kontrolle.
B mit 1 024 Zellen und Startwert 71 stimmte auch mit der
gespeicherten Belegung von [H273](../intrinsic/H273.md) überein.

Die 272 Bilder aus [H271](../intrinsic/H271-results.md) umfassen
16 Folgen mit je 17 Fenstern. 73 Sensorbilder waren verschieden.
Alle Netze erhielten dieselben aufgezeichneten Folgen, auch nach
einem abweichenden Vorschlag. Die Kontakte blieben unverändert.
Vollständige optische Treffer blieben erhalten. Ein vollständig
fehlendes Feld konnte eine Vorlage vervollständigen, wenn mindestens
drei Viertel der Kontakte einer Alternative und höchstens ein
Viertel jeder anderen Alternative aktiv waren.

## Erstes Fragebild in Fenster 9

Jeder Block enthält zweimal dieselben zwei Listen. Je Liste
wechselte die Frage zwischen dem ersten Buchstaben des letzten
Namens und dem letzten Buchstaben des ersten Namens. Die Tabelle
zählt allein richtige Vorschläge. Die Zahl in Klammern gibt an,
wie viele davon ohne vorzeitigen Tastenvorschlag zustande kamen.
Die beiden oberen Zeilen beziehen sich auf je vier Bilder pro
Wortlaut. Die übrigen Zeilen fassen je neun Netzstände zusammen.

| Auslese | Je Spalte | Give | Show | symbol | Umgestellt |
|---|---:|---:|---:|---:|---:|
| Vorlagen ohne Ergänzung | 4 | 4 (4) | 4 (4) | 0 (0) | 0 (0) |
| Direkte Sensoren | 4 | 4 (4) | 4 (4) | 4 (4) | 0 (0) |
| A | 36 | 36 (28) | 36 (28) | 4 (0) | 3 (0) |
| B | 36 | 36 (36) | 36 (36) | 34 (34) | 0 (0) |
| C | 36 | 36 (36) | 36 (36) | 36 (36) | 0 (0) |
| D | 36 | 36 (36) | 36 (36) | 36 (36) | 0 (0) |
| A bis D | 144 | 144 (136) | 144 (136) | 110 (106) | 3 (0) |

„Give“ und „Show“ unterschieden sich an keiner der ausgewählten
Bildstellen, wie bereits in [EFR2](EFR2-results.md) festgestellt.
Die wörtliche Bildprüfung lieferte bei beiden Fassungen alle
Vorlagen. Bei „symbol“ blieben 34 Vorschläge aus. Beide Lücken
in B betrafen Durchgang 9 bei 1 024 Zellen mit Startwert 83
bzw. 97. B erreichte je Größe 10, 12 und 12 Treffer von je 12.
Bei umgestellter Frage blieben 140 Vorschläge aus. In A mit
16 384 Zellen und Startwert 83 erschien in Durchgang 12 ein x
anstelle von y. Es gab im ersten Fragefenster weder konkurrierende
Vorschläge noch Ruheantworten.

Die direkte Kontrolle ersetzt nur den rekurrenten Eingang zur
Ergänzung. Die übrige optische Prüfung, die Zuordnung der Vorlagen
zu x, y oder Ruhe und die Auswahl der 256 Stellen bleiben bestehen.
Für die beiden Alternativen im Fragefeld gab es 61 und 67 direkte
Kontakte. Bei „symbol“ waren jeweils 46 und 4 oder 4 und 58 aktiv.
Die erste Alternative überschritt die Grenze von drei Vierteln
mit 46 von 61 gerade noch. Nach der Umstellung waren es 25 und 21
oder 20 und 22. Keine Alternative erreichte die Schwelle.

## Vor der Frage

Die Fenster 0 bis 8 enthalten die gesperrte Vorschau und den Auftrag,
den Ordnerinhalt zu zeigen. In 352 der 5 184 frühen Fenster der
unversehrten Netze setzte sich
eine Feldalternative durch. Das betraf 48 von 576 Folgen.
In 160 Fenstern entstand daraus eine vollständige Vorlage mit
Tastenvorschlag. Alle entfielen auf A mit 16 384 Zellen und den
Startwerten 71 und 83. In allen 32 betroffenen Folgen begann der
Vorschlag in Fenster 4 und wiederholte sich bis einschließlich
Fenster 8. Das Listenbild war jeweils fünfmal dasselbe. Pro Block
erschien vor der Frage x, x, y, y in den vier Folgen, während
später y, x, y, x gefragt war. Somit entfielen 80 Fenster auf x
und 80 auf y. Direkt an den Sensoren entstand vor der Frage in
keinem der 144 Fenster eine Feldentscheidung.

## Was die Unterbrechungen änderten

Wir unterbrachen ausschließlich die ausgehenden synaptischen Beiträge
der in EFR1b gewählten Gruppe. Der erste Vergleich erhielt pro
Bildstelle gleich viele Zellen bei möglichst geringer Überschneidung.
Die vier [EFR2-Kontrollen](EFR2-results.md) stimmten zusätzlich
für jede Kombination aus Eingang und Ausgangsgrad überein.
Damit fehlten jeweils exakt gleich viele synaptische Beiträge.
Die Kontaktbelegung zur Ergänzung wurde bei keinem Ausfall neu gelernt.

| Bedingung | Frühe Fenster mit Feldentscheidung | Davon mit Taste | symbol richtig | Umgestellt richtig / falsch | Davon richtig ohne frühe Taste |
|---|---:|---:|---:|---:|---:|
| Unversehrt | 352 | 160 | 110/144 | 3 / 1 | 0 |
| Gewählte Gruppe | 336 | 80 | 84/144 | 6 / 2 | 5 |
| Gleicher Eingang | 208 | 80 | 92/144 | 4 / 1 | 3 |
| Eingang und Ausgangsgrad, vier Kontrollen zusammen | 960 | 320 | 340/576 | 17 / 1 | 15 |

Die letzte Zeile hat den vierfachen Nenner. Für „symbol“ blieben
nach Gruppenausfall in A, B, C und D jeweils 4, 30, 32 und 18
von 36 Treffern. Bei gleichem Eingang waren es 4, 34, 36 und 18.
Jede der vier zusätzlichen Gradkontrollen ergab 4, 31, 32 und 18.
Im direkten Vergleich mit dem Gruppenausfall betraf der Unterschied
immer dieselbe Beobachtung in B bei 1 024 Zellen, Startwert 71,
Durchgang 9. Bei dieser Netzkonfiguration ergaben sich für „symbol“
vier Treffer ohne Ausfall, zwei beim Gruppenausfall, vier bei
gleichem Eingang und je drei bei zusätzlichem Gradabgleich.
Die vier Wiederholungen betreffen dieselben Bilder. Ein allgemeiner
Vorteil dieser Gruppe gegenüber gleich vielen unterbrochenen
Kontakten lässt sich daraus nicht ableiten.

In Fenster 10 bis 16 lieferten die unversehrten Netze zusammen
125 Tastenvorschläge, 2 016 ausdrückliche Ruheantworten und
1 891 Fenster ohne Vorschlag. Direkt an den Sensoren waren es
4, 56 und 52. Die Folgebilder enthalten die tatsächlichen
Wirkungen der früheren H271-Entscheidungen. Diese Zahlen beschreiben
daher keine selbst ausgeführte Folge. Die motorische Gegenrechnung
ist getrennt in [H274](../intrinsic/H274.md) vorgesehen.

## Reichweite und Wiederholung

Die Konkurrenzregel entstand nach Sichtung von H271. Die vier
Fragenpaare und die zwei Listen reichen weder als unabhängige
Sprachprüfung noch als Nachweis eines Übergangs mit der Netzgröße.
Die direkte Kontrolle zeigt, dass für die vier optischen Treffer
bei „symbol“ die feste Auswahl der Bildstellen zusammen mit den
gelernten Kontakten und der Konkurrenzregel ausreicht.

Aus dem Verzeichnis `research` mit dem ursprünglichen EFR1b-Programm,
den beiden Entwicklungsarchiven, den Intrinsic-Aufnahmen und einem
neuen privaten Ausgabepfad ausführen. Die Messung lief mit drei
Arbeitsprozessen, 8 GiB Grenze, ohne Swap und bei niedriger Priorität.
Sechs Tests bestanden. Der Dienst meldete 44,5 Sekunden Laufzeit
und 1 GiB Spitzennutzung.

```sh
python -B -m unittest intrinsic.test_retinal_completion
python -B -m intrinsic.retinal_completion "$INTR" "$EFR1B" "$EFR2" "$PROGRAM" "$EFR3"
```

Die privaten Daten enthalten die Bildfolge, die Ortsbefunde,
alle Kontakte, Eingangs- und Antwortvektoren, gepackte Ausfallmasken
und jeden Vorschlag. SHA-256 der lokalen `summary.json` für diesen Lauf
ist `8c7bd06a195892f1f3da1251c323891cab3a58b140f4e304323fb4ac63b6caa5`.
Die Reihenfolge der abgeschlossenen Läufe in `runs.jsonl` kann bei
paralleler Wiederholung abweichen. Zum Abgleich dienen Größe,
Startwert und Arm.
