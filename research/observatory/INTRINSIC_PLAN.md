# Intrinsische Plastizität – Versuchsplan

## Fragestellung

Kann lokal zentrierte, kontinuierlich abklingende Evidenz die Funktion der
Paarregel auf denselben Eingaben übernehmen? Der erste Prüfpunkt liegt bei
600 s zusätzlicher Modellzeit. Ein positiver Befund erfordert auslesbare
Information und mehr als eine Änderung der globalen Feuerrate.
Weder der Erhalt alter Gewichte noch Kopplung an das eigene postsynaptische
Potenzial allein zeigen eine erlernte Fähigkeit.

## Hauptvergleich

Start bei Fenster 2.853 von free01, dann das vollständige zweite gesicherte
Debian-Segment mit aufgezeichneten Bildern, Handlungskopien und Zeigergrenzen.
Alle Kopien erhalten exakt dieselben äußeren Ereignisse. Eine unveränderte
Kopie muss den Archivzustand einschließlich der Warteschlange reproduzieren.
Der Gast bleibt während des Vergleichs unberührt.

Alle acht Arme verwenden die gleiche bestehende Kurzzeitfreisetzung der
1.024 Sehkontakte (Ausnutzung 0,9, Erholung 8 ms, keine zusätzliche
Fazilitation), dieselbe Nutzenmessung und zelluläre Homöostase.
Anfangsgewichte und bestehende neuronale Zustände bleiben erhalten.
Neue lokale Spuren beginnen bei null. Die erste Stichprobe initialisiert
die Mittel ohne Lernstoß. Das strukturelle Lernen ist bei A–F aus.

| Arm | Langzeitänderung | Struktur |
|---|---|---|
| A | Paar-STDP | fest |
| B | Paar-STDP mit lokaler Ratenkorrektur über 2 s | fest |
| C | keine | fest |
| D | Produkt der zentrierten Abweichungen ohne Nachlauf | fest |
| E | D mit integrierter Korrelationsspur über 200 ms | fest |
| F | E mit lokaler, aktivitätsabhängiger chemischer Dämpfung | fest |
| G | F | frei |
| H | keine expliziten Gewichtsänderungen, nur vorhandene Mechanismen | frei |

Cplain lässt die kurzfristige Freisetzung weg, Epos schließt hemmende
Kontakte vom Gewichtslernen aus. H gegen C und G gegen F isolieren die
bestehende Strukturregel. Sie bewertet weiterhin nur erregende Kontakte.
Der direkte Vergleich G gegen H prüft das Gesamtpaket inklusive Chemie.
Die ursprüngliche Debian-Linie dient ausschließlich der Reproduktionsprüfung.

## Erwartung und Widerlegung

Bei Abtastung alle 50 ms verwenden D–G die Stärke der tatsächlich
angekommenen Signale und den normierten Membranzustand am Fensterende.
Ein einzelner erregender Kontakt kann den eigenen Zusammenhang über
den Schwellenreset umkehren. Die Vorhersage, dass eine langsamere Spur
zufällige Gewichtsänderungen unterdrückt, wird an D gegen E geprüft.
Gegen die Nützlichkeit spricht insbesondere ein ausbleibender Vorteil
gegenüber C auf fremden Bildern trotz veränderter Gewichte. Die Chemie
soll bei hoher Aktivität den Schritt dämpfen. Ein Vorteil bei der
Informationsübertragung ist offen.

Primäre Maße sind die eingefrorene Auslese der helleren Bildhälfte auf
unbekannten Bildpaaren aus Abschnitt 4 und die Unterscheidbarkeit von
Wiederholung und Wechsel bei identischen Endreizen. Daneben erfassen wir
visuelle Gewichte, Aktivität, Stille, ausgehende Handlungsvorschläge,
Nutzen und Polaritäten. Diagnosen beeinflussen keine Gewichtsänderung.
Auf weiteren Initialisierungen müssen dieselben Kontraste unabhängig
geprüft werden. Nach Kontaktwechseln darf eine neue ID keine alten Spuren
übernehmen. Erst nach überprüfbarem Funktionsgewinn ist eine eigenständig
reagierende Debian-Linie gerechtfertigt.

## Zusatzversuch nach den ersten 50 Sekunden

In beiden frischen Starts stieg die Sehgewichtssumme in D und E. Die
[mathematische Zerlegung](https://github.com/SirGator/NERVA_Math/blob/91ea2e4/research/validation/CenteredPlasticity.md)
und eine instrumentierte Wiederholung bei Seed 33025 ergeben einen
positiven Beitrag der Gewichtsgrenzen und einen negativen Beitrag der
vorzeichenbehafteten Evidenz. Deshalb prüfen wir auf beiden Starts einen
weiteren Arm **Esym** mit derselben Evidenz wie E und dem gleichen Spielraum
nach oben und unten, $\min(w,W-w)$. Erwartet wird ein wesentlich kleinerer
Anstieg, eventuell ein Rückgang. Die Wirkung auf die Funktionen ist offen.
Mit dieser Regel wären null und die Obergrenze absorbierend. Sie wird
ausschließlich auf unabhängigen Kopien getestet. Dieser nachträgliche
Vergleich hat explorativen Charakter.

## Zusatzversuch zur Regeneration

Am Ende des vierten Abschnitts von `free01` sind zahlreiche Sehgewichte
exakt null. Für diesen Zustand ergibt sich eine zweite mögliche Sperre.
Die Regel E bildet ihren Eingang aus der übertragenen Amplitude. Ist der
Betrag null, sind bei neu initialisierten Filtern und ohne frühere,
noch laufende Impulse sowohl der Eingang als auch seine Abweichung
dauerhaft null. Selbst bei starken Spannungsschwankungen der Zielzelle
erwarten wir keinen Wiederanstieg.

Wir verzweigen bei 38.853 und, als Wiederholung mit anderer Vorgeschichte
derselben Linie, bei 50.853 Fenstern. Pro Start verwenden wir die folgenden
1.000 Fenster. E und Esym werden zusätzlich mit der **Zahl** der
Ankünfte je Fenster anstelle der Summe ihrer Beträge getestet. Die
Sättigung `x = s/(1+s)` bleibt gleich. Die Reizfolge enthält weder
Labels noch künstliche Belohnungen. Eine neue Messung beginnt ohne
frühere Kovarianzspuren, alle schon vorhandenen Zellzustände bleiben
erhalten. Weitere Vergleiche sind A, B, C und die unveränderte Referenz.

Erwartung vor der Messung – Bei E mit Ereigniszählung können
Nullgewichte zurückkehren. Bei Esym dürfte auch der Wechsel zum Zählen
keine Rückkehr ermöglichen. Untersucht werden frühere Nullkontakte
anhand ihrer ID, eingetroffene Impulse und erneute Übertragung mit
positivem Betrag. Eine Zunahme allein zeigt weder wiederhergestellte
Information noch nützliche Selektivität. Deshalb prüfen wir die
Auslese auf dem bisherigen Panel gesondert.

## Zusatzversuch zur zeitlichen Zuordnung bei Ecount

Der Wechsel zur Ankunftszahl reaktivierte bei beiden späten Starts alle
früheren Nullkontakte. Da die Gewichtsbegrenzung selbst zu einem Anstieg
führt, genügt dieser Befund noch nicht als Nachweis zeitlicher Zuordnung.

Wir halten die tatsächlichen Folgen von Ankunftszahlen und bereits
zentrierten Spannungen jeder Zielzelle aus Ecount fest. Über 1.000
Fenster verschieben wir die Spannungsabweichungen gemeinsam um jeden
möglichen zyklischen Versatz. Alle Startgewichte dieser Teilgruppe sind
null. Der synaptische Filter und die Gewichtsänderung folgen erneut der
Originalgleichung. Die Verschiebung null muss alle Endbeträge exakt
reproduzieren. Die Läufe mit Verschiebung wirken nicht auf das Netz zurück.

Wir erwarten auch bei vielen Verschiebungen einen deutlichen Anstieg.
Für eine besondere zeitliche Zuordnung spräche eine herausgehobene
Gewichtssumme der unverschobenen Reihe gegenüber dem Spektrum der
999 Kontrollen. Beide Richtungen sind möglich. Zusätzlich prüfen wir
Vorzeichenanteil, Beitrag der Gewichtsgrenzen und die Zahl der Beträge
ab 0,01. Wegen langsamer Änderungen, des künstlichen Übergangs an der
Verschiebungsgrenze und der Kopplung der Signale im ursprünglichen
Verlauf ist der Rang eine beschreibende Größe.

## Zusatzversuch zur chemischen Dämpfung

Bei den beiden 50-s-Starts lagen die mittleren Lernfaktoren von F bei
0,65273 und 0,64637. In beiden Fällen war die absolute Gewichtsbewegung
kleiner als in E. Um den Anteil der langsameren Lernrate abzuschätzen,
ersetzen wir in **Fflat** den aus der lokalen Chemie bestimmten Faktor
bei der Gewichtsänderung durch den gemeinsamen Betrag 0,65. Die Zellen
bilden ihre chemischen Spuren weiter. Die übrigen Bedingungen einschließlich
Start, Kurzzeitfreisetzung, Beobachtungstakt, Bauplan und eingefrorener
Auslese bleiben wie in F. Die früheren E- und F-Verläufe müssen exakt
reproduzierbar sein.

Wenn die Absenkung des mittleren Faktors den größten Teil der verringerten
Bewegung erklärt, sollte die Bewegung von Fflat näher an F als an E liegen.
Ein eigener Nutzen der lokalen Regulation müsste darüber hinaus in
einem funktionalen Vergleich erkennbar sein. Der Faktor ist nachträglich
aus früheren Verläufen gerundet. Änderungen der späteren Aktivität und
eine unterschiedliche Gewichtung der Zielzellen nach ihrer Kontaktzahl
können die effektiven Schrittweiten unterscheiden.
