# LR-0087 · Wirkt dieselbe Handlung in zwei Situationen unterschiedlich?

Ausgangsstände b1ff681 (Modell), 6080dca (Kern), 0bf09dd (Math).
Der Langlauf LR-0086 bleibt unberührt. Keine Lernregel erhält Zustandsnummer,
Belegungsplan, Bildhash, Wirkung, Randkontakt, Funktions- oder Messwerte.

## Prüfung vor der Auswertung

Nur technischer Pilot 87000 × 8700 für Impulsstärken und Ablauf.
Dann getrennt 87101–104 × 8711–13 und 87201–204 × 8721–23,
jeweils vollständig gekreuzt, gepaart je Netz und Raster. Alle 7 Arme
benutzen dieselben Körperzellen und den gleichen Anfangsgraphen.
Motorische Adaptation, spontane Stromschwankungen und sensorischer
Antrieb bleiben auch bei eingefrorenen Gewichten aktiv. Zufall zieht
unabhängig gleichverteilt aus den sieben Ausgaben und kopiert die
ausgeführte Handlung. Pro Schritt 100 ms. Keine Wiederholung einzelner
schlechter Sitzungen. Technische Abbrüche separat ausweisen.

* joint lernt lokale Felder und zwei Spuren bei plastischem Gewebe.
* frozen friert Gewebe und Felder ein.
* random wie frozen, mit zufälliger Ausgabe.
* blind benutzt ein einziges Feld pro Pol für alle Bilder.
* fast verwendet ausschließlich die schnelle Spur.
* leak lässt die langsame Spur bei Nichtbenutzung mit 15/16 abklingen.
* fixed lernt die Felder bei eingefrorenem Körper.

Drei verteilte Lichtmuster aus je 64 zufälligen, disjunkten RGB-Orten
in 16 × 16, sieben weitere Orte werden einzeln umgeschaltet.
Je Familie zufällige Zuordnung. In A wirken drei, in B die vier anderen
Befehle, in C eine neue Mischung aus drei. 36 Blöcke zu 20 Schritten.
Sechsmal AB, sechsmal CB, sechsmal AB, ein durchgehender Zustand.
Die Markierungen überdauern jeden Wechsel. Ein Wechsel tritt gleichzeitig
mit der letzten Rückmeldung des alten Blocks ein. Dieser Störreiz wird
dem Modell nicht verraten. Die Wirkung einer Ausgabe wird im aktuellen
Bildkontext gewertet, ihre sensorische Folge kommt einen Takt später.
Die letzte Ausgabe wird ausgeführt, nicht mehr gelernt.

Primär Anteil tatsächlich wirksamer Ausgaben pro **Takt** bei Rückkehr
zu AB (481–720). Warten zählt als erfolglos. Auch pro Befehl prüfen.
Passendes Verhalten verlangt in beiden Serien mindestens +5 Prozentpunkte
gegen frozen, random und blind mit unterer 95%-Grenze über null und
mindestens 95 % ausgegebenen Befehlen. Getrennte Kontrollen für A und B.
Zweiseitige Perzentilintervalle wie LR-0086 auf gepaarten Differenzen
mit gekreuztem Resampling beider Achsen. Kleine Stichprobe, keine universelle
Fehlerkontrolle. Frühe vs. späte AB-Blöcke und die ersten vier Schritte
nach Rückkehr von A separat ausweisen. Keine Behauptung langfristiger
Retention aus dem Wiedererlernen. Zusätzliche Intervention im joint-Arm
auf Kopien des vollständigen Zustands beim ersten Schritt jedes
zurückkehrenden AB-Blocks. Nur zum Abruf ersetzt der andere tonische
Reiz die Feldanregung bei unverändertem phasischem Input, Lernzustand
vor dem Schritt und Zufallsstrom. Die unberührte Kopie muss die echte
Fortsetzung reproduzieren. Auch Zahl der erschlossenen Bildzustände,
unterschiedliche wirksame Paare, Stille und Sättigung ausweisen.

## Unabhängige Debian-Gäste

Vier Paare 87401–404 mit 8741–44, jeweils joint, frozen und random,
je 600 Schritte, 100 ms Solltakt, isolierte frische Starter, gleicher
Anfangsbildhash. Jede Sitzung mit Journal und geprüftem Zustandspaar.
Primär tatsächlich ausgelöste unterschiedliche Funktionen der zwölf
Baby-0-Kacheln. Entwicklungsvorteil im Desktop-Pilot nur bei mindestens
einer zusätzlichen Funktion im Mittel und strikt mehr Funktionen in
mindestens drei der vier Starts gegen **jede** Kontrolle. Zusätzlich
blockierte Bewegungen pro Bewegung und Takt, Wiederholungen, Bewegungszahl,
visuelle Änderungen und eindeutige RGB-Bilder ausweisen. Keine Aussage
über Verständnis, absichtliche Exploration oder die 24-Stunden-Stabilität.
Ein positives Rasterergebnis ersetzt dieses Kriterium nicht.

## Festlegung nach Techniklauf 87000

Keine Änderung von Parametern nach dem einen technischen Start. Letzte
240 Ausgaben im Pilot joint 191 wirksam, frozen 116, random 112, blind
129, fast 144, leak 146 und fixed 189. Zusätzliche reine Beobachtung der
Zweigzahl je Pol im Debian-Journal. Selektionsschwelle 0,85, maximal
16 Zweige je Pol. Taktstrom mit symmetrischer Schwankung ±0,4,
direktem sensorischem Anteil bis 0,1, positiver Abweichung mal 0,15,
Ermüdung mal −0,18 und gelernter Hemmung mal −2. Die Konfiguration
bleibt für alle Hauptmessungen fest.
