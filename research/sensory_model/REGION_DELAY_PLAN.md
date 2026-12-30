# Nachprobe zur Kontextdauer im regulären Sehmodell

Der [Vierfaktorenversuch](REGION_JOINT_PLAN.md) ergab nach 16 ms
bei 76,7 % der verschobenen Positionspaare unterscheidbare Hinweise
im zweiten Teil. Nach 80 ms gelang dies bei 7,8 %. Das wirft zwei
Fragen auf. Wie viel davon erfordert Lernen? Wie weit reicht die
Membranspur im Vergleich zur lokalen Rückkopplung?

Diese Zusatzuntersuchung folgt auf die erste Auswertung. Verwendet
werden **neue Starts 32700 bis 32723**. Der Versuchsarm mit allen
vier Eingriffen (15) wird einmal mit Paarlernen und einmal bei
festen Gewichten durch dieselben acht Bildfolgen geführt.
Beide Netze melden die eigene Wahl zurück. Gleicher Reiz bedeutet
daher keine garantierte Gleichheit der ausgeführten Handlung.

Je Lerngeschichte prüfen wir vier Eingriffe auf eingefrorenen Kopien
mit den gleichen sechs Hinweisbildern und 16 bzw. 80 ms Pause.
Erst nach dem Hinweis und der Wahl werden die Kopien getrennt.

1. Unveränderte Pause.
2. Pause mit doppelter Membranzeitkonstante aller 256 Kernzellen
   (40 statt 20 ms). Vor dem Folgebild den Wert wiederherstellen.
3. In der Pause alle 192 lokalen Kontakte in Teil 2 auf null setzen.
   Vor dem Folgebild jedes eigene Gewicht wiederherstellen.
4. Dasselbe in Teil 4, mit gleich vielen Kontakten. Die Gewichte
   und Funktionen sind in den beiden Teilen verschieden.

Die Gewichtseingriffe lassen bereits laufende Signale unverändert.
Sie betreffen in der Pause abgesendete Impulse, die auch etwas später
eintreffen können. Die veränderte Zeitkonstante gilt im gesamten
Kern. Ein Vorteil allein dadurch begründet keine präfrontale Region.

Primärer Vergleich auf den 24 lernenden Netzen ist die Veränderung
der zuvor definierten paarweisen Unterscheidbarkeit im zweiten Teil
nach 80 ms bei doppelter Zeitkonstante. Zusätzlich dieselbe Differenz
ohne Lernen, Ausfall der lokalen Schleife im zweiten gegenüber
dem vierten Teil, kurze Pausen und motorische Zuordnung ausweisen.
Gepaarte Mittel mit beschreibenden 95-%-Perzentilintervallen über
100.000 Ziehungen ganzer Starts. Ein Gleichstand bei null ist kein
Äquivalenznachweis. Das Vergleichsmaß liest Aktivität von außen aus.
