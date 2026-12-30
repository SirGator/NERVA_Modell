# Vorabfestlegung zum direkten Vergleich mit RGB-Eingaben

Die zusätzliche Auswahlregion soll auch nach dem Speichern und Laden
eines Modells funktionieren. Für den Vergleich sind die bisherige
[Prüfung der Grundschaltung](validation.md), die
[elektrischen Vorversuche](REGULATION_PLAN.md) und die lokale
Demonstration mit Start 30530 bekannt. Die gesonderte Prüfung des
Mechanismus auf den Starts 30600 bis 30635 läuft noch.

Wir verwenden 24 weitere Startnummern von 30640 bis einschließlich
30663. Jeder Start durchläuft mit und ohne zusätzliche Region
alle drei zurückgehaltenen Ansichten und beide Bedeutungen. Die
Bilder, Impulszeiten, einmalige Eingewöhnung an h und die Ausgabe
nach dem Laden entsprechen der [ursprünglichen Prüfung](PLAN.md).
Die [Messung](regulation_reload.py) verwendet die unveränderten
Parameter des vorab ausgewählten Vorschlags. Die unterbrochene
Variante erhält die RGB-Änderungen. Ihre Referenz verwendet die
ruhigen Elektroden in einer durchgehenden Simulation.

Pro Schaltung prüfen wir wieder 34.704 Entscheidungen auf technische
Übereinstimmung. Schon eine Abweichung im vollständigen Mustercode,
einer Stimmenzahl oder der Entscheidung verfehlt das technische Ziel.
Inhaltlich berichten wir getrennt, wie oft das Modell bei einer
leeren Zielposition vollständig still bleibt, wie oft es bei einem
vorhandenen Einzelzeichen richtig reagiert und wie viele Paare in
allen 64 Varianten gelingen. Verglichen werden die pro Start
zusammengefassten Werte beider Schaltungen. Motorentscheidungen
bei r und y werden gesondert ausgewiesen, da hierfür keine Bewegung
geübt wurde. Es gibt keine Auswahl zwischen weiteren Einstellungen
auf diesen Starts.
