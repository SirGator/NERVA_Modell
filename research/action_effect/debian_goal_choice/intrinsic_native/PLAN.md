# Technische Vorprüfung eines intrinsischen Motortreibers

Sechs vorab gewählte Netzstarts 93601–93606 durchlaufen je 128 Gelegenheiten
von 64 ms Simulationszeit. Der Gewebezustand einschließlich lokaler
Feuer- und Anpassungsspuren bleibt über alle Gelegenheiten erhalten.
Ein festes, außerhalb des Gewebes gezogenes Portmapping teilt 16 Zellen
in zwei disjunkte Achtergruppen. Es hat auf Zellparameter,
Eingänge und Entwicklung keinen Einfluss. Während des Versuchs werden
keine Reize, Ziele, sensorischen Bewertungen oder Bewegungsvorgaben in den
Treiber eingespeist. Der Versuch endet nach dem Horizont unabhängig von
seinen Ausgaben.

Die Zellen verwenden aus dem [Baby-1-Motorfeld](../../../examples/baby1_native.rs)
18 ms Membranzeit, 4 ms Refraktärzeit, eine anfängliche Schwelle gleichverteilt
von 0,82 bis 0,94 und Schwellenanpassung um 0,26 mit 22 ms Abklingzeit.
Die bisherigen 34–44 Potentialeinheiten pro Sekunde ergeben bei 18 ms ein
Festpotential von 0,612–0,792 und erreichen bei Ruhe selbst die kleinste
Schwelle nicht. Der technische Pilot setzt deshalb eine konstante intrinsische
Stromstärke von 58–67 Potentialeinheiten pro Sekunde. Die Unterschiede werden
einmalig je Zelle aus dem Startseed gezogen. Der gepaarte Kontrollarm setzt
ausschließlich diesen Strom auf null. Beide Arme haben 16 Zellen und keine
Kontakte. Hier wird keine neue Verschaltung oder Lernregel eingeführt.

Eine Gruppe erreicht ihr Quorum beim Spike ihres sechsten **verschiedenen**
Ports im laufenden Fenster. Nur ein ausreichend frühestes Quorum ergibt A
oder B. Zwei Quoren mit weniger als 390 µs Abstand sind uneindeutig. Bei
Uneindeutigkeit oder vollständig fehlendem Quorum gibt der Host ausdrücklich
Warten aus. Die Auslese verzichtet auf eine Stichentscheidregel und auf
Ersatzaktionen. Die Rohspikes werden pro Fenster gespeichert. Eine zusätzliche
Kontrolle vertauscht für identische Startseeds nur die externe Gruppenbezeichnung.
Spikezeiten müssen unverändert bleiben und A/B-Ausgaben die Bezeichnung wechseln.

Die technische Vorprüfung verlangt in mindestens vier der sechs
eingeschalteten Netzstarts jeweils mindestens 24 eindeutige A- und
24 eindeutige B-Vorschläge innerhalb der gesamten 128 Gelegenheiten. Die
Zahl 24 dient nur der Auswertung und orientiert sich am früheren Erwerbsumfang.
Sie verändert den Ablauf nicht. Alle sechs Drive-off-Sitzungen müssen
vollständig stumm bleiben, und die vertauschte Portbezeichnung muss den
Ausgang exakt spiegeln. Wir berichten A, B, beide Arten Warten, Doppelquoren,
längste Serie derselben Taste, Mindestzahl je Aktion und sämtliche
Einzelsitzungen. Startseeds mit geringer oder einseitiger Aktivität bleiben
im Nenner. Diese Prüfung findet ohne Debian und ohne Lern- oder Zielaufgabe statt.
