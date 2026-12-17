# Vorabfestlegung · Vorhersage des Bildwechsels aus einer bestätigten Motorkopie

**Frage.** Können zwei gleichartig angebundene Motorpopulationen die
Zuordnung zur späteren Richtung der Netzhautbewegung allein aus lokalen
neuronalen Bestätigungen erwerben? Untersucht wird ausschließlich das
Vorzeichen horizontaler Bewegung. Der Konstruktionsplan bindet keine
konkrete Taste an eine erwartete Richtung.

## Zeit, Verschaltung und lokale Regel

Wir übernehmen die [lokale Schaltung](../native/PLAN.md) aus
`f73e7a590b048b546419298b224b808a826392e2` unverändert in denselben
Simulationsgraphen. Ihre horizontalen Ausgabespikes für Versatz ±1
oder ±2 Felder erregen die Zelle derselben Richtung und hemmen über
eine eigene Zwischenzelle zeitgleich die Gegenrichtung. Beide Beiträge
haben Gewicht 1/16 vor räumlicher Dämpfung. Eine Aktivierung erfordert
das Überschreiten der normalen Zellschwelle 1. Diese anatomische
Bündelung nach Bewegungsrichtung ist vorgegeben.

- Das erste Bild trifft bei 1–3.000 µs ein. Bei 4.000 µs erhält
  die ausgeführte motorische Gruppe einen Kopieimpuls je Zelle.
  Beide Gruppen haben acht Zellen. Jede besitzt die gleichen plastischen
  Kontakte zu beiden Vorhersagezellen bei 100 µs Leitung und Gewicht
  0,02. Nur Spikes bis 8.000 µs gelten als Vorhersage. Erst danach
  werden die späteren Bildimpulse eingebucht.
- Das zweite Bild trifft bei 8.001–11.000 µs ein. Bewegungsmerkmale
  entstehen bei 12.500 µs. Die beiden Summenzellen können bei
  12.700 µs feuern. Ein gerichteter fester Kontakt mit Gewicht 1,25
  ermöglicht einen späten Beobachtungsspike bei 12.800 µs.
- Wir verwenden NERVAs `PairStdp` mit `ArrivalConfirmationConfig`.
  Der feste sensorische Kontakt ist der einzige Bestätigungsweg.
  Ein frühes Feuern der Vorhersagezelle zählt nicht als Bestätigung.
  Pro Motorkontakt gelten 12.000 µs Beobachtungszeit und die
  bereits verwendeten Schritte +0,030 bzw. −0,022 bei fehlender
  Bestätigung. Die Regel schreibt erst bei erneutem Eintreffen
  auf demselben Kontakt. Die letzte Erfahrung jeder Gruppe wird
  beim Einfrieren ohne künstlichen Abschlussimpuls verworfen.
  64.000 µs trennen die Anfänge aufeinanderfolgender Bewegungen.
  Auch bei bereits aktiver Prognose muss jede intakte sensorische
  Bestätigung einen eigenen späten postsynaptischen Spike auslösen.

## Herkunft und Bedingungen

Die einzigen Trainingsdaten sind die je 16 tatsächlich ausgeführten
Übungsbewegungen der beiden aktiven GTK-Gäste 95601 und 95602 aus dem
[Debian-Versuch](https://github.com/SirGator/NERVA_Modell/tree/3ca810c2a3a05cc513f960a5c745c7096c76dfc1/research/action_effect/active_blender/debian_choice).
Das zugrunde liegende Quittungsarchiv hat SHA-256
`452a4b6f00af03005d40164ae6f464382f2b6e8fd80fec0eaffc0378c18b3d36`.
Die Bildpaare werden vor dem Versuch mit dem unveränderten passiven
32×20-Sensor neu exportiert. Die Eingaben bleiben danach als
öffentliche Impulslisten für eigenständige Wiederholungen erhalten.
Durch die zwei Übungsverläufe ändern sich Reihenfolge und der
verwendete Bildausschnitt der Szene. Dies sind zwei deterministische
Zuordnungsprüfungen, keine unabhängigen Bildstichproben.

Jede der sechs Bedingungen beginnt vom selben neuen Graphen.
Die Bildfolgen stimmen innerhalb jeder Serie exakt überein.

1. `learned` erhält die Motorgruppe der quittierten Taste.
2. `frozen` erhält dieselben Erfahrungen ohne Gewichtsänderungen.
3. `mixed` vertauscht beide Motorkopien jedes zweiten Hin- und
   Rückwegs. Beide Kopien erscheinen je achtmal und jede ist mit
   vier Bewegungen jeder Richtung kombiniert.
4. `crossed` vertauscht die Motorgruppen im gesamten Erwerb.
5. `disconnected` unterbricht beim Erwerb allein die beiden
   Beobachtungskontakte von den Summen- zu den Vorhersagezellen.
6. `passive` sieht die gleichen Bildfolgen ohne Motorkopie.

Nur beim Erwerb variieren die Eingriffe. Die Tests verwenden stets
den tatsächlichen Anschluss, intakte Sensorwege und eingefrorene
Kopien desselben Endzustands. Vor dem Erwerb werden die beiden ersten
Eingaben auf getrennten Kopien desselben Anfangszustands geprüft.
Die Rust-Simulation erhält ausschließlich beide Impulslisten,
eine optionale Motorgruppennummer und den Versuchsmodus. Keine
Kameradaten, Raumpositionen, Objektmarkierungen, Erfolgszahlen
oder Richtungsvorgaben gelangen als Lernsignal zum Gewebe.

## Kriterien und Grenzen

Die primäre Prüfung jedes Endzustands umfasst 16 Translationen
auf den vier vom Erwerb ausgeschlossenen Offset- und Silhouetten-
Anordnungen an Kameraausgangspositionen ±2. Die Schaltung selbst
wurde bereits auf den [Bildern](https://github.com/SirGator/NERVA_Modell/tree/f9bc3805243f9524e16c914c6ef1687700b4bec4/research/action_effect/active_blender/local_motion)
geprüft. Neu ist die Anwendung der gelernten Motorzuordnung.
Bei beiden Endzuständen verlangen wir mindestens 14/16 richtige
eindeutige Frühantworten, bei mindestens 14/16 davon zusätzlich das
spätere passende neuronale Richtungssignal, null Frühantworten vor
Erwerb sowie bei eingefrorenem, entkoppeltem und passivem Erwerb.
Die Mischung darf höchstens 8/16 richtige Frühsignale ergeben.
Vollständiger Kopientausch soll mindestens 14/16 Gegensignale
erzeugen. Nichtantwort und Doppelsignal sind bei Bewegung Fehler.
Aktivität bei Warten wird getrennt als Fehlalarm gezählt.

Zusätzlich prüfen wir 16 Rotationen und 16 Wartefälle derselben
Anordnungen je Endzustand. Die 96 freien physischen Schritte aus
den sechs Gastverläufen werden je dem passenden Erwerbsstart
zugeordnet und mit tatsächlichen Tastaturquittungen wiederholt.
Bei unbewegtem Bild ist jede Richtungsantwort falsch, auch wenn
eine Taste wirksam bestätigt wurde. Wir berichten wechselnde Bilder
und blockierte Anschläge getrennt. Das Modell hat keinen
kontextuellen Eingang zur frühen motorischen Vorhersage. Die
richtige Richtung eines eintretenden Bildwechsels und das Eintreten
eines Bildwechsels sind entsprechend getrennte Fragen. Die
wiederholte Anwendung derselben zwei Mappings auf viele Bilder
beweist keine visuelle Generalisierung.
