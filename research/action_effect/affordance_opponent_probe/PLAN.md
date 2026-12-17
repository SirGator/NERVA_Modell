# LR-0090-I · Zwei Ankünfte am selben Bildschirm

## Frage vor dem nativen Versuch

Kann die Spur eines tatsächlich gemessenen Übergangs P → Q im bereits
trainierten Gewebe den unmittelbaren Rückweg hemmen und dadurch eine
andere wirksame Aktion ermöglichen? Bei stattdessen gemessener Ankunft
R → Q soll sich der Gewinner bei **demselben Q und denselben Gewichten**
umkehren. Die aktuelle Wahl bleibt bei vier motorischen Anschlüssen und
gegebenenfalls Warten. Keine Kandidatenmaske, Zustandsnummer, Bewertung
oder Information über zukünftige Tasteneffekte geht an das Gewebe.

## Festlegung allein aus den physischen Übergängen

Der [ursprüngliche Leseraum](../affordance_lab/README.md) hat 21 Ansichten
und 84 gemessene Tasteneffekte. Das [Auswahlskript](fixture.py) zählt 49
sichtbare Änderungen. 40 davon erlauben die direkte physische Gegenrichtung.
In jeder Gegenrichtung stimmt die komplette Impulsfolge bis auf die
Polung der Adresse überein. Für jede Ansicht Q ziehen wir alle ungeordneten
Paare verschiedener wechselseitig erreichbarer Nachbarn P und R heran.

- Acht Paare haben genau zwei wirksame Ausgänge von Q. Das ist die
  primäre Prüfung. Sieben dieser acht Zentren lagen auch außerhalb der
  bisherigen Vorhersageversuche. Das Zentrum `3` kam bereits in der
  Ergänzung der früheren Vorhersagemessung vor. Die sieben neuen werden
  zusätzlich separat ausgewiesen.
- Bei vier weiteren Paaren bewirkt **dieselbe** Taste wie bei der Ankunft
  den gewünschten produktiven nächsten Schritt über Q hinaus, in beiden
  Richtungen. Diese Fortsetzungsprüfung trennt die Hemmung des Rückwegs
  von einem generellen Verbot, dieselbe Taste erneut zu betätigen. Es
  gibt dort eine dritte wirksame Taste, die als sichtbare Wirkung, aber
  nicht als exakte Fortsetzung zählt.
- Elf weitere Nachbarpaare mit drittem Ausgang sind im Geometrieverzeichnis
  enthalten und aus der ersten neuronalen Prüfung ausgenommen. Für die
  primären zwölf Paare werden zusätzlich die unabhängig aufgenommenen
  [Darstellungen](../affordance_transfer/README.md) `palette` und `shift`
  ausschließlich als Abrufproben verwendet. Beide Darstellungen müssen
  dieselben physischen Übergänge aufweisen.

## Erwerb und unabhängige Kopien

Sechs gekoppelte Starts 95111–95116. Je Start und Zentrum wird ein
eigener Graph mit vier Motoranschlüssen initialisiert. Deren Zuordnung
ist eine zufällige Permutation der Reihenfolge Hoch, Runter, Eingabe,
Escape mit `Random(seed ^ 0xC824BCA4)`. Jede Schaltung erlebt in acht
separat permutierten Blöcken alle vier physischen Q-Übergänge aus dem
Original, einschließlich wirkungsloser Tasten. Die Reihenfolge verwendet
`Random(seed ^ 0x746B115A)` und ist für alle Zentren und Arme eines Starts
identisch. Die acht Wiederholungen folgen der bisherigen Messung zur
vorzeichenbehafteten Wirkungsvorhersage. Es sind vorgegebene Erfahrungen
mit bestätigtem Motoranschluss und gemessenem Signal der RGB-Differenz.
Die zwölf getrennten Graphen pro Start prüfen den Mechanismus innerhalb
eines einzelnen erlernten Zustands. Sie belegen keine gleichzeitige
Beherrschung der zwölf Zentren.

Von den trainierten Gewichten aus erhält jede Probe auf einer verworfenen
Kopie das tonische Q sowie den bestätigten vorausgegangenen Motoranschluss
und die signierten Impulse seiner realen P → Q bzw. R → Q-Wirkung aus
der jeweiligen Aufnahme. Kein Abruf erhält einen zukünftigen Effekt.
Es wird die unmittelbare sensorische Vorgeschichte auf dem Fork
wiedergegeben. Der Versuch prüft keine selbst erzeugte Anfahrt. Alle
nachstehenden Originalkontrollen werden pro Richtung vom gleichen
elterlichen Zustand gebildet, außer den eigenen eingefrorenen Graphen.

1. Intakter Pfad mit lokal erworbenen Gewichten.
2. Unterbrechung der Hemmung vom Vergleichspfad zur Motorik bei
   unveränderten erworbenen Gewichten.
3. Fehlende sensorische Spur bei erhaltenem vorherigem Motoranschluss.
4. Austausch der beiden gemessenen Ankunftssignale bei unveränderter
   Zuordnung der vorherigen Motoranschlüsse. Diese gezielte Entkopplung
   erhält die gesamte Ladung und die Zeitstruktur über beide Versionen.
5. Als strengere Kontrolle der Empfindlichkeit gegenüber der konkreten
   Spur werden die 24 Ankünfte innerhalb derselben Taste nach den Paaren
   ursprünglicher Bildprüfsummen sortiert und um die abgerundete halbe
   Gruppenlänge rotiert. Sechs physisch verschiedene Geber liefern hier
   identische Impulslisten. Diese Fälle bleiben im Nenner.
6. Eingefroren mit genau derselben Erwerbsfolge und intaktem Vergleich.
   Eine Vorabprobe und eine zusätzliche Probe nach Warten ohne vorherige
   Motorkopie dienen der Diagnose fehlender positiver Vorhersagen. Die
   Raumtabelle enthält **keinen** Zustand ohne wirksame Taste. Ein
   Gewebe ohne erworbene Wirkung ist die getrennte technische Kontrolle
   für fehlende Kandidaten. Warten ist beobachteter Ausgang und wird
   niemals von außen als Ersatz für einen Vorschlag eingesetzt.

## Kriterien vor Einsicht in die Entscheidungen

Ein exaktes Paar verlangt P → Q → R **und** R → Q → P. Jeder der beiden
Gewinner muss einen gemessenen sichtbaren Übergang auslösen. Warten,
Rückkehr, ein dritter Ausgang oder Gleichstand ohne gültiges Quorum
zählen als Fehlschlag. Alle Paare bleiben im Nenner. Wir erfassen getrennt,
ob beide Kandidaten vor der Entscheidung eine native Vorhersage haben,
ob deren Adressen stimmen und ob es vor dem wirksamen Motorquorum am
Rückweg ein Vergleichssignal gab. Ein beobachteter Gewinnerwechsel ohne
dieses zeitliche Zeugnis genügt nicht als Nachweis des Mechanismus.

Das Hauptkriterium verlangt im Original gleichzeitig

- einen Median von mindestens vier exakten Paaren mit zeitlichem Zeugnis
  pro acht Zweierzentren,
- einen strikten Vorteil bei der Zahl exakter Entscheidungen in beiden
  Richtungen gegenüber *jeder* Kontrolle 2 bis 6 im selben Start in
  mindestens fünf von sechs Starts,
- einen Median von mindestens zwei exakten produktiven Wiederholungspaaren
  mit zeitlichem Zeugnis pro vier Fällen.

Kontrolle 6 meint hier die eingefrorenen Graphen. Zusätzlich berichten
wir je Start die sieben zuvor nicht untersuchten Zentren und den
Übertrag auf die beiden zurückgehaltenen Darstellungen. Dies sind
beschreibende Ergebnisse. Die sechs Starts sind die Vergleichseinheiten.
Mehrfach genutzte Übergänge und gleiche Zustände liefern keine unabhängigen
Wiederholungen. Auf Basis dieser Serie wird kein nachträgliches Zentrum
als neuer Erfolg ausgewählt.

## Getrennter späterer Schleifentest

Eine eigenständige Folgeprüfung kann denselben Host fortlaufend wählen
lassen. Der physische Replay folgt dann vom Anfangsbild aus ausschließlich
der gewählten Taste und bestätigt deren gemessene Differenz. Bei Warten
bleibt das Bild stehen. Keine externe Auswahl von Rückweg oder Ziel,
keine Rücksetzung des Gewebes und keine Ersetzung wirkungsloser Tasten.
Eine solche Messung benötigt einen getrennten Versuch mit eigenem Nenner.

## Technische Durchführung

Der erste Test der vollständigen Schnittstelle verwendet den ersten
primären Mittelpunkt nach ursprünglicher SHA-256 und Start 95111.
Er misst Ressourcen, überprüft die Protokollierung und geht mit
denselben Bedingungen regulär in die Messreihe ein. Die Reihenfolge
aller weiteren Starts steht fest. Für beide Lernzustände sind alle
Originalproben je Richtung vorgesehen. Die vier Eingriffe 2–5 dienen
dem trainierten Graphen. Beim eingefrorenen Graphen bleiben der
intakte Vergleich und die Warteprobe erhalten. Die beiden unbekannten
Darstellungen werden am trainierten Graphen mit intaktem Mechanismus
getestet. Jede Probe wird mit vollständiger Antwort oder ausgewiesenem
Fehler gespeichert. Jede Kombination kann über die unveränderten
Quellen und die physische Referenztabelle reproduziert werden.

Für das zeitliche Zeugnis müssen die Vorbereitung und mindestens
ein Vorhersagespike beider betrachteten Kandidaten vor dem ersten
Quorum vorliegen. Zusätzlich muss der Vergleich am Kandidaten des
Rückwegs vor der Entscheidung feuern. Die exakte Übereinstimmung
der signierten Vorhersagemengen mit den gemessenen Ausgangswirkungen
prüfen wir getrennt. Auch Kandidaten ohne Vorhersage bleiben in der
Wertung. Ein späterer Motorimpuls auf einem zuvor gebremsten Weg
bleibt messbar. Die beobachteten Versuche ohne positive Kandidaten
werden jeweils auf Warten, wirkungslosen Tastendruck und trotzdem
gewählte wirksame Taste aufgeteilt.
