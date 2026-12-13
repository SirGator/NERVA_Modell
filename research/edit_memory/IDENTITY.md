# Ausgetauschte Namen und Zahlen

Der Versuch mit einem kleinen Speicher zeigte, dass ohne weitere
Konkurrenz selbst eine thematisch andere Frage oft beantwortet
wird. Die 9 000 weiteren Unterrichtsfragen erhalten in der Anwendung
deshalb keinen Antwortkanal. Sie dürfen die Wahl verhindern.
Die Auswahl aus allen tatsächlich eingelernten Antworten bleibt
möglich. Im ursprünglichen Belastungstest waren alle 9 551
Antwortkanäle aktiv.

Die vorsichtige Schwelle sprach trotz dieser Konkurrenz auf die
identische Frage zu einem anderen Ort an. Deshalb prüfen wir
zusätzlich zwei Bedingungen für den vorsichtigen Modus. Die Folge
von Ziffernblöcken muss übereinstimmen. Nach Entfernen des gleichen
Wortanfangs und Wortendes der beiden Fragen darf die verbleibende
Änderung nicht auf beiden Seiten ausschließlich aus Wörtern
bestehen, die in höchstens einer der 9 000 Hintergrundfragen
vorkommen. Diese zweite Sperre verlangt wenigstens ein gemeinsames
Randwort und nichtleere Reste auf beiden Seiten. Die Betrachtung
ist eine Heuristik. Synonyme können ebenfalls selten sein.

Vor dem Test dieser Heuristik wird der Eingriff wie folgt festgelegt.
Bei den 551 deutschen Lernfragen werden alle Fälle genommen, bei
denen das angegebene Subjekt genau einmal wörtlich nach
Adressnormalisierung in der Frage steht. An seine Stelle tritt
ein Subjekt des Lernteils. Startposition im Lernteil ist der
Fallindex modulo 128, danach die erste Auswahl, die einen anderen
Text und keine bereits gespeicherte Frage ergibt. Das geänderte
Subjekt wurde nicht als Ziel der Korrektur benannt. Gewertet wird,
wie oft dennoch eine Antwort aus dem Speicher kommt. Die Fragen
sind künstlich verändert und können grammatisch unpassend sein.
Diese Diagnose misst keine allgemeine semantische Genauigkeit.
Wir berichten auch die Veränderung bei sämtlichen 413
Umformulierungen und den bekannten Kontrollfragen sowie die
Auswirkung auf die weiteren Fragen der GermanQuAD-Absätze.
