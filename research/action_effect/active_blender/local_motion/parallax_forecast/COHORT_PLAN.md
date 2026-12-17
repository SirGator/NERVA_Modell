# Örtlich geteilte Gewichte für nachfolgende Bewegung

Ausgangsstand `b3ba88666a5e0c1f4d12d3b30fa7d1ec7c559d9c`. Die vorherige
Vorhersage lernte je Rezeptoradresse eigene Kandidaten. Der neue optionale Arm
lernt pro überlappendem Feld, früherem signiertem Versatz, Motorkopie und
möglichem nachfolgenden signierten Versatz einen gemeinsamen Kontakt. Die
vier Motorports sind gleich verdrahtet und haben im Graphen keine Bedeutung
für Richtung, Dosis oder einen bestimmten Zielzustand.

Ein nativer Korrespondenzspike `A → B` und das tatsächliche `B`-Signal an
seinem Endpunkt geben gemeinsam einen lokalen Trägerimpuls frei. Die aktive
Offsetgruppe muss mit einer Motorkopie zusammen eintreffen. Der gemeinsame
Kandidat beginnt bei 0,005, die Schwelle liegt bei 0,05. Bei aktiver
Vorhersage koinzidiert das Freigabesignal jeweils mit den einzelnen
Trägerimpulsen. Die Träger werden mit der ursprünglichen Rasterphase im
40-µs-Abstand an die Felder geleitet. Die ursprüngliche Paargeometrie
bestimmt die Feldzugehörigkeit des möglichen nächsten Versatzes.

Der spätere Kontakt erhält ausschließlich ein Signal aus der tatsächlichen
Korrespondenz. Zwei native Summen im selben Feld vergleichen ihr Vorzeichen
mit der Gegenrichtung und die Offsetgröße mit der anderen Größe desselben
Vorzeichens. Gleichzeitige erregende und gespiegelte hemmende Beiträge haben
je Betrag 0,125. Die Schwelle 0,18 erfordert einen lokalen Vorsprung. Nur wenn
beide Summenzellen und der feste Beobachtungstakt am Ende der Probe treffen,
wird der Kandidat über seinen separaten Bestätigungskontakt bestätigt.
Das Vorhersagesignal hat keinen Pfad zu diesem Kontakt. Die lokale Regel
verwendet 20 ms, +0,030 und −0,022. Der stille oder mehrdeutige Feldzustand
kann deshalb zu fehlender Bestätigung führen. Andere Teile des Graphen
bleiben in den Vergleichsarmen erhalten.

Die Eingabe von `C` folgt weiterhin erst nach dem vollständig gelesenen
Vorhersagefenster. Die neue Auswertung zählt vorhergesagte Träger, einmalige
Feldphasen sowie Träger, die mehrere Folgeversätze gleichzeitig erreichen.
Ein kurzer synthetischer Test verlangt drei bestätigte Darbietungen je Port,
erhaltene einzelne Feldphasen, den Wechsel der vorhergesagten Offsetgröße bei
gleichem `A/B`, gleiche Frühantwort ohne `C`, null Mehrfachrouten sowie
Unterdrückung durch jeden der drei Pfadschnitte. Fehlende Bestätigungen und
eingefrorene Gewichte sind Kontrollen. Im physischen Versuch wird ein
mehrfach gerouteter Anteil über 10 % vorab als Verlust der Selektivität
gewertet und zusammen mit dem Transfermaß berichtet.

Als ortsbezogene Kontrolle tauscht `cohort_permuted` die Bestätigung zwischen
paarweise benachbarten Feldern. Die Zahl der möglichen Kontakte, ihre
Laufzeiten, die Trägerwege und dieselben Lernregeln bleiben in beiden
Kohortenarchitekturen gleich. Der frühere adressgebundene Graph bleibt als
separate Referenz auswählbar. Seine Budgets und Portzahl unterscheiden sich
von diesen Kohortenarmen.
