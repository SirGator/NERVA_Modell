# Reicht die Häufigkeit der Erkundung oder fehlt eine Anregungsmöglichkeit?

Bei [ungerichteter Anregung](refinement-explore.md) waren im
dünnsten Versuch alle 62 gewählten Quellen richtig. 18 Ausgänge
blieben still. Die Steigung der regularisierten Regression blieb
durchgehend unter 0,25. Wir trennen die Auswahl der Partner, die
Häufigkeit ihrer Aktivierung und die Schätzung der Kontaktstärke.

## Gleiche lokale Statistik

In 20 neuen Netzen 22681 bis 22700 betrachten wir bei 32 und
128 Beobachtungen die vier festen Eingänge und vier festen
Ausgänge ohne einen einzigen direkten Kontakt von einem Eingang
zu einem Ausgang. Die Zeichenrückmeldung, Kovarianzwahl und die
Sicherheitsschwelle der Ausgabe bleiben wie bisher.
Die 32 Beobachtungen sind jeweils der Anfang der längeren Folge.

Wir untersuchen die bisherige Platzierung und zwei rein anatomische
Bedingungen. Bei der zweiten muss der Ausgang bereits einen
erregenden inneren Zufluss mit mindestens Gewicht 0,25 haben.
Bei der dritten muss dieser Zufluss zusätzlich eine Zelle mit
Netzhautkontakt sein. Keine dieser Regeln betrachtet ein Zeichen
oder eine Aktivitätsantwort. Die Eingänge bleiben dieselben,
die Ausgänge werden für eine Bedingung einmal vor dem ersten
Reiz gebunden. Die geänderte Auswahl kann andere Zelleigenschaften
mitverändern.

Wir verwenden zwei Anregungen durch unbeschriftete Bilder mit
1/8 und 1/2 weißen Pixeln sowie schwarze Bilder mit ungerichteten
Impulsen an inneren Zellen mit Häufigkeit 1/32 und 1/8.
Keine der acht Portzellen wird direkt zur Ausgabe angeregt.

## Gewicht nach der Wahl

Bei exakt gleicher Quelle vergleichen wir die alte Steigung
mit $0{,}35\max(0,r)$ für die lokale Korrelation $r$.
Ist die Korrelation undefiniert, gilt Gewicht null. Eine weitere
Kontrolle weist allen tatsächlich gewählten Kontakten 0,35 zu.
Wir zählen die richtigen, die fehlenden und die falschen Kontakte
und messen je Variante auch die richtig und falsch gewählten
Kontakte ab Gewicht 0,25. Es gibt keine Rückwirkung während der
Erkundungsphase.

## Entscheidung

Für die nächste Bildprüfung wählen wir zuerst nach der Zahl
vollständig richtig verbundener Graphen, dann nach der Zahl
richtiger Kontakte ab 0,25 bei der Korrelationsregel. Bei
Gleichstand bevorzugen wir mehr richtige Partner, weniger starke
Fehlverbindungen, weniger Durchgänge, die frühere Anatomie und
die zuerst genannte Anregung in dieser Reihenfolge.
Für die Bestätigung verlangen wir mindestens 16 vollständige
Graphen und 76 richtige Kontakte. Eine Verbesserung durch die
Gewichtsänderung verlangt mindestens 16 zusätzliche starke
richtige Kontakte und höchstens zwei zusätzliche starke
Fehlverbindungen gegenüber der Steigung. Diese Auswertung dient
nur der Auswahl einer Bedingung für neue visuelle Versuche.
