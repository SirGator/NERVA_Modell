# Lassen sich die Gewichtsversuche auf das laufende Modell übertragen?

In der [Zeitregion von Sensory](timing_weights.md) störte
das Verschieben von Eingangsgewichten stärker als die gleiche
Operation im Inneren der Zeitregion. Wir prüfen, wie das
[reguläre visuelle Modell](../../Modell/README.md) auf verwandte
Eingriffe reagiert. Die beiden Schaltungen unterscheiden sich.
Das reguläre Modell hat für diese Bilder keine vorgegebene
Tastenzuordnung. Gemessen wird eine Änderung der Antwort.
Eine Bewertung als richtig oder falsch ist hier nicht möglich.

## Ausgangspunkt und Vergleich

Auf Entwicklungsstart 31610 änderte das Verschieben der
Eingangsgewichte nach dem Lernen bei 20 von 48 Bildern die
ausgegebenen Tasten im kortikalen Modell. Das Verschieben
der inneren Gewichte änderte sie bei zehn. Im hippocampalen
Profil waren es 19 und sechs. Bei abgeschaltetem Lernen
war die Eingangsseite ebenfalls empfindlich. Außerdem änderte
das hippocampale Profil mit automatischer Regel ohne
Neuromodulation in dieser Vorserie keine Gewichte.

Wir nehmen die 24 neuen Starts 31620 bis 31643 und wählen
für beide Architekturprofile ausdrücklich `PairStdp`. Die
Neuromodulation, Homöostase, Entwicklung und Handlungsrückmeldung
sind in beiden ausgeschaltet. Pro Start und Profil vergleichen
wir zwei Verläufe ab derselben Initialisierung, einmal mit
und einmal ohne Gewichtslernen. So erfassen wir die
Empfindlichkeit der anfänglichen Verdrahtung gesondert.
Die beiden Profile werden als ganze Schaltungen verglichen.

## Bilder und Ablauf

Das Modell hat 768 deterministische RGB-Kanäle, 256 Zellen
im Verarbeitungskern und die vollständige virtuelle Tastatur.
Eingabe sind die hellen Änderungen der aufgezeichneten Debian-
Bilder bei ruhendem Cursor. Für jede Ansicht verwenden wir ein
einheitliches Fenster von 32 mal 32 Pixeln. Sein Ursprung
liegt fünf Pixel links und zwei oberhalb der kleinsten
Koordinaten der separaten bewegten h-Aufnahme. Das Modell
verkleinert dieses Bild auf 16 mal 16 Pixel je Kanal. Es
erhält keine Namen, Zielbewegungen oder Bewertungen. Es wird
keine Taste an eine Anwendung gesendet.

Die 48 Darbietungen enthalten viermal die Zeichen i, m, c und x
in den Ansichten base, zoom und font in je eigener Reihenfolge.
Dann folgen zwei schwarze Bilder. Jedes Bild dauert 50 ms.
Jede Messung verwendet eine neue eingefrorene Kopie und nur
ein Bild. Geprüft werden dieselben vier Zeichen, dazu w, g, r
und y, jeweils in den drei Übungsansichten und in zoom2, joint
und bold. Das sind 48 Bilder pro Start. Das schwarze Kontrollbild
wird gesondert geprüft.

## Eingriffe

* Die [Diagnosekopie](../../Modell/src/model/sensory/placement.rs)
  behält den gesamten Lernstand, verschiebt pro Ziel und
  Quellpolarität die Gewichte zyklisch oder ersetzt sie durch
  ihren Mittelwert. Das geschieht getrennt für Seheingänge
  und innere Kontakte. Beim Verschieben ist die Reihenfolge
  durch die Kontaktkennungen gegeben. Der Abstand liegt zwischen
  eins und der Gruppengröße minus eins und wird aus Startnummer
  und dreifacher Zielkennung bestimmt. Einzelkontakte bleiben
  erhalten.
* Bei den lernenden Verläufen setzen wir außerdem auf getrennten
  Kopien die Gewichte der Seheingänge, der inneren Kontakte,
  der Motorverbindungen oder aller Kontakte auf die konkreten
  Werte der jeweiligen Initialisierung zurück. Die Dynamik
  der erlernten Schaltung bleibt zunächst erhalten.
* Wir vergleichen die eingefrorene Kontrolle, den erlernten
  Zustand und die Kopie mit vollständig zurückgesetzten
  Gewichten nach insgesamt 100 ms, einer Sekunde und fünf
  Sekunden schwarzer Eingabe. Über die anfänglichen zwei
  Fenster hinaus bleiben sämtliche Lernmechanismen ausgeschaltet.
  Die Messungen speisen nichts in den Verlauf zurück.

## Vorab festgelegte Auswertung

Die 24 Netzstarts sind die Einheiten der Vergleiche. Je Profil
und Bedingung gibt es 1.152 Bildprüfungen. Wir zählen Änderungen
der zeitlich geordneten Impulsfolgen im Kern und an der
Motorik sowie der ausgegebenen Tastenmenge. Wir zählen auch
Änderungen an den Gewichten und kontrollieren jeden Kontakt.

1. Wir erwarten, dass die Verschiebung am Eingang häufiger
   als im Inneren die Tastenmenge ändert. Das gilt als
   erfüllt, wenn die Differenz im lernenden Verlauf in jedem
   Profil mindestens fünf Prozentpunkte beträgt und auf
   mindestens 16 Starts positiv ist. Wir prüfen dieselben
   Grenzen für die Verläufe ohne Gewichtslernen gesondert.
2. Nach Rücksetzen aller Gewichte erwarten wir im hippocampalen
   Profil nach 100 ms häufiger eine abweichende Kernimpulsfolge
   gegenüber der eingefrorenen Kontrolle als nach einer
   Sekunde. Mindestwerte sind fünf Prozentpunkte Rückgang und
   zehn Starts mit Rückgang. Für das kortikale Profil berichten
   wir denselben Vergleich ohne Richtungsannahme.
3. Bei fünf Sekunden Ruhe soll der erlernte Zustand häufiger
   als der vollständig zurückgesetzte Zustand von der
   eingefrorenen Kontrolle abweichen. Wir verlangen für die
   Motorimpulsfolge je Profil mindestens zehn Prozentpunkte
   Unterschied und 16 Starts mit positivem Unterschied.

Der Vergleich der Kontaktgruppen hält das Netz und den
Zielwert jeder Gruppe fest. Die Zahl der verfügbaren Kontakte
ist zwischen Seheingängen und Kern verschieden. Der Versuch
trennt daher keinen Effekt pro Kontakt ab. Eine unterschiedliche
Tastenmenge ist weder ein Beleg für Regelverständnis noch
eine bessere Leistung.
