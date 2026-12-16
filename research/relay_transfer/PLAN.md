# LR-0089 · Vorabplan zur Übertragung schwacher Kontraste

## Versuch

Drei Bänke S, R und O mit je 384 Zellen. Acht mal acht
Rezeptorfelder, RGB-Kanäle jeweils mit einer ON- und einer OFF-Zelle.
Hinzu kommen 96 lokale hemmende Zellen I, je eine für ein
2 × 2-Feld in jedem Vorzeichen- und Farbkanal. Insgesamt 1.248 Zellen
und 3.456 aktive, positive Kontaktbeträge je Hauptarm. Das Vorzeichen
des Signals bestimmt die sendende Zelle. Alle Positionen und Kontakte
sind fest. Die Gewichte lernen in dieser Reihe nicht.

Jede Zelle in S sendet an den entsprechenden Platz und einen
benachbarten Platz der Eingangsbahn sowie an I. R und O sind je
Platz gegenseitig erregend verbunden. Beide senden lokal an I
und erhalten lokale Hemmung von I. R und O liegen spiegelbildlich
zur Ebene mit S und I. Paarweise besitzen sie gleiche Zellparameter,
Kontaktbeträge und Laufzeiten. Unerwartete Unterschiede zwischen den
Spiegelfällen werden geprüft. Die Endpunkte dieser Rückwege
werden in keinem Hauptarm verändert.

Die Direktvariante beginnt mit S→O. Der Relay-Weg beginnt mit S→R.
Der primäre Beobachter sitzt immer bei O. Beim Direktweg kann R
weiterhin aktiv sein und an O zurücksenden. Die beiden Wege haben
die gleiche Anzahl Zellen und Kontakte, gleiche aktive Kontaktzahlen,
gleiche Laufzeiten je Kante und gleiche Anfangsgewichtsbeträge.
Eingangsgrade von R und O wechseln beim Tauschen der Eingangsbahn.
Ein Impuls erreicht O je nach Weg zu verschiedenen Zeiten.
Wir melden den primären Vergleich bei gleicher Fensterlänge.

Ein 2×2-Versuch kreuzt Direkt und Relay mit fester beziehungsweise
spikeabhängiger Schwelle. In den beiden adaptiven Armen steigt
die Schwelle in beiden Bänken je Spike um 0,34 und klingt mit
einer Zeitkonstante von 8 ms ab. So ist Adaption in der direkten
Kontrollgruppe ebenfalls verfügbar. Diese Regel braucht nur den
lokalen Spike und die verstrichene Zeit.

Für schwache Proben mit Hintergrund wird zusätzlich der Rückweg
O→R vor der Probe in einer Kopie blockiert. Die Vergleichssperre
betrifft O→I. Beide betreffen je 384 Kontakte derselben sendenden
Zellen mit denselben nominalen Beträgen und Laufzeiten. Die
Kopien stammen aus demselben gedämpften Vorzustand. Die
Vergleichssperre kann selbst eine kausale Wirkung haben. Laufende
Ankünfte der gesperrten Kanten werden atomar verworfen.

## Reize

Der native Rust-Rezeptor aus LR-0088 verarbeitet die Rohbilder.
Für diese Reihe treibt sein stationärer räumlicher RGB-Kontrast die
ON- und OFF-Eingänge getrennt an. Absolutkanal und Zeitspur werden
hier nicht hinzugemischt, damit der Einfluss der Weiterleitung bei
einer einzigen festgelegten Eingangsrepräsentation messbar ist.
Ein starker Reiz nutzt bis zu acht mögliche Pulse je Rezeptor.
Der schwache Reiz ist die feste Teilfolge der Pulse an Position
eins und fünf. Das Vorzeichen und die räumliche Verteilung
der verfügbaren Reize bleiben dieselben. Für die Zählungen gilt
schwach im Sinn einer geringeren Pulsdosis.

Das Raster nutzt je sechs unabhängige Netze 89001–89006
und sechs Belegungen 8911–8916 mit vier Zielmustern. Dieselben
Rezeptororte tragen gemeinsame und unterschiedliche Kanten.
Zu jeder Referenz gehört eine neue Probe mit kleinen zusätzlichen
Pixelmustern an anderen Feldpositionen. Die Positionsbelegung
ist für alle Übertragungsarme identisch. Für eine separate rechnerische
Wiederholung werden die 48 Rohaufnahmen aus den vier unabhängig
gestarteten Debian-Gästen von LR-0088 genutzt. Der Zeiger variiert
zwischen Referenz und Probe. Die Rohbilder wurden vor LR-0089
aufgenommen und wurden für diese Studie nicht verändert.

Pro Familie und Netz gibt es reizarme Arme und konkurrierende
Arme. Rund ein Drittel der Eingangszellen erhält im konkurrierenden
Arm dieselbe starke Pulsfolge während der Eingewöhnung und Prüfung.
Die Hintergrundmaske hängt von der Familie ab und bleibt für
alle Ziele und Kontrollarme identisch. Jede Prüfung beginnt aus
einer unabhängigen Kopie des Zustands vor dem Zielreiz. Ein
Hintergrundlauf ohne Ziel wird ebenfalls gemessen.

## Auslese und Entscheidung

Messergebnis ist die strikte Zuordnung der gehaltenen Testprobe
zur eigenen Referenz unter allen Konkurrenten, mit gleicher
Pulsdosis und Hintergrundbedingung. Die Zuordnung vergleicht
die quadratische Länge und den Kosinus der Spikezählungen je
Zelle und 2-ms-Zeitabschnitt. Der primäre Empfänger ist O.
Fenster 10 ms ab Beginn der Probe. Stille und Gleichstände
innerhalb 10⁻⁶ zählen als Fehler. Die Schwelle 0,85 aus LR-0088,
Marge vor dem besten Gegenkandidaten und eine zweite Auslesung
nach Abzug der Hintergrundvektoren werden separat berichtet.
Stille, mindestens 90 % aktive Zellen im Messfenster, erste
Spikes, abgeschnittene Antworten und lokale Beträge werden
pro Bank gemessen.

Primär vergleichen wir Relay mit Direkteingang bei aktiver
Schwellenanpassung im schwachen Rasterreiz mit Hintergrund.
Ziel sind mindestens zehn Prozentpunkte mehr strikte Treffer,
eine untere Grenze des gepaarten 95%-Intervalls über null sowie
höchstens fünf Prozentpunkte Verlust beim starken Reiz mit
demselben Hintergrund. Zusätzlich höchstens zehn Prozentpunkte
mehr Stille im schwachen Arm. Mindestens 90 % der schwachen
Eingangsproben müssen an S selbst strikt zugeordnet werden
können. Die beiden Stichprobenachsen werden getrennt mit
Zurücklegen gezogen. Die Netzwerk- und Belegungshistorien
werden als gepaarte Einheiten betrachtet.

Für eine Replikation auf den Debian-Bildern gelten dieselben
Kriterien. Bei vier Aufnahmeeinheiten ist die Unsicherheit getrennt
von der Rasterserie zu lesen. Die Aufnahmen werden im Replay
und nicht als geschlossene motorische Schleife untersucht.
Kantensperren, feste Schwellen und die Hintergrunddifferenz
erklären mögliche Teilwirkungen. Sie ersetzen das Hauptkriterium
nicht.
