# EFR2 · Bleibt eine bevorzugte Frage bei anderem Wortlaut erhalten?

Wir prüfen die 36 Entwicklungen von [EFR1b](EFR1-results.md)
auf den Fragebildern von [H271](../intrinsic/H271.md).
Die Netze sagen verdeckte Pixel voraus. Sie haben weder Zugriff
auf den Gast noch auf Tasteneingaben oder die richtige Antwort.
Die Einteilung in Frage und Liste dient der externen Auswertung.

## Gleiche Entwicklung

Wir verwenden dieselbe Stichprobe aus je 128 Bildstellen der Frage
und der Liste. Die 16 Bilder von H268 werden unverändert zwölfmal
in derselben Reihenfolge dargeboten. Für die Arme A bis D und
die drei Größen und drei Startwerte aus EFR1b müssen die 192
Antworten und Austauschzahlen mit dem Archiv übereinstimmen.
Wir prüfen die Graphen, lokalen Bestätigungen, Schwellen und die
verdeckten Antworten am Ende gegen die ursprünglichen Messungen.
Danach bleiben die Netze für alle Prüfungen eingefroren.

Für jedes Netz übernehmen wir die gespeicherte Gruppeneinteilung,
die ausgewählte Gruppe und ihre auf H268 bevorzugte Frage.
H271 hat keinen Einfluss auf diese Auswahl. Wie in EFR1b bleiben
bei vier getrennten Proben alle Kopien je eines Viertels der
Bildstellen ohne Eingang. Die letzte, rein rekurrente Antwort
jeder dieser Zellen schätzt das verdeckte Bit. Eine Probe
beginnt immer am selben Lernstand.

## Wortlaut und Bildvergleich

Wir lesen Fenster 9 aller 16 Aufnahmen. Je vier Durchgänge
verwenden die frühere Fassung mit Give und letter, Show statt
Give, symbol statt letter oder eine umgestellte Wortfolge.
In jedem Block stehen dieselben beiden Listen mit je beiden
Fragen. Die frühere Frage ist Referenz für die spätere Fassung
bei derselben Liste und Rolle. Wir zählen die veränderten Bits
in der gesamten Bildansicht und in der Stichprobe getrennt.
Nur in der Stichprobe können Unterschiede das Netz erreichen.
Gleiche Sensorfolgen müssen bei gleichem Zustand gleiche Antworten
ergeben. Wir prüfen auch die entsprechenden Fragen aus H269.

Je Formulierung messen wir die Trefferquote der verdeckten
Stellen mit gleichem Gewicht beider Bitwerte. Wir trennen
Frage und Liste. Für die geänderten Stellen vergleichen wir
mit der unveränderten Antwort auf die frühere Fassung.
Fehlt eine Bitklasse, bleibt der balancierte Wert offen.
Ergänzend zählen wir einfache Treffer und geänderte Antworten.

## Ausfälle

Primärmaß ist die Differenz der Leistungsverluste auf der
bevorzugten und der anderen Frage, bereinigt um dieselbe
Differenz beim Kontrollausfall mit gleicher Eingangsbelegung
und minimaler Überlappung. Wir unterbrechen nur die ausgehenden
synaptischen Beiträge, wie bei EFR1b. Feld und Konkurrenz
bleiben aktiv. Wir vergleichen je vier Kontrollziehungen.

1. Wir vertauschen die Zugehörigkeit innerhalb der Kopien
   jeder Bildstelle.
2. Wir erhalten dieselben Zahlen je Bildstelle und lassen
   bei k ausgewählten unter n Kopien genau max(0, 2k − n)
   Zellen gemeinsam. Diese Grenze ist unvermeidlich.
3. Wir erhalten die Zahl je Kombination aus Bildstelle und
   Ausgangsgrad. Innerhalb dieser kleineren Mengen minimieren
   wir erneut den Schnitt. Diese Kontrolle erhält die Zahl
   unterbrochener Kontakte exakt, kann aber weniger Zellen
   austauschen.

Zusätzlich prüfen wir, ob sich die Aktivitätsdifferenz der
gewählten Gruppe zwischen beiden Fragen in derselben Richtung
wie in H268 zeigt. Für jede Messung berichten wir Mittelwerte
über die neun Läufe je Arm und die Zahl positiver Vergleiche.
Die wiederverwendeten Bilder und dieselben Anfangszustände
sind gepaarte Beobachtungen.

## Geometrische Gegenprobe zu B

Für jede der neun Entwicklungen von B übernehmen wir den
ersten Graphen und den vollständigen Austauschplan aus dem
Originalprogramm. An denselben Zeitpunkten, Zielzellen und
Kontaktplätzen ziehen wir die neue Quelle zufällig aus den
je 16 Nachbarn links und rechts. Die aktuelle Quelle und
bereits belegte Nachbarn scheiden aus. Die geschützte erste
Kante bleibt erhalten. Der neue Kontakt startet ohne
Bestätigung und lernt wie in B. Für die Quellenwahl gibt
es keinen Test auf Mitaktivität. Zeitpunkt und Platz hängen
weiterhin von der ursprünglichen Entwicklung ab.

Eine getrennte Implementierung muss bei Verwendung der
tatsächlichen Quellen zunächst die Entwicklung von B
reproduzieren. Wir vergleichen anschließend den ursprünglichen
und den zufälligen lokalen Umbau bei gleicher Zahl von
Austauschvorgängen. Die aus B übernommenen Gruppen bleiben
auch in der Gegenprobe fixiert. Der Vergleich untersucht
die Wahl der Quelle bei vorgegebenem Austauschplan.

Die Originalbilder und alle Messreihen bleiben lokal. EFR2
prüft die Übertragung von Bildreaktionen. Eine richtige
Rekonstruktion kann auf wiederkehrenden Schriftmustern beruhen
und belegt kein Verständnis der Frage.
