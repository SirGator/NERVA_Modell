# Kann NERVA überhaupt eine Taste auslassen?

## Messplan

Die [vorherige Reihe](PACED.md) endete in allen 16 Dateiprüfungen mit
zusätzlichen Zeichen. Wir rekonstruieren die Impulse am A/D-Ausgang
einschließlich der Zustandsgrenze und trennen fünf Ereignisse.

- Kein Impuls kommt im betrachteten Zeitfenster an.
- Beide Zähler sind positiv und ihre Zahl und erste Ankunft stimmen überein.
- Bei gleicher positiver Zahl entscheidet der frühere erste Impuls.
- Eine Taste hat mehr Impulse.
- Eine im Modell gewählte Taste wird vom externen Takt zurückgehalten.

Nur der erste Fall zählt als impulsfreie Pause. Ob eine solche Pause mit
einer Aufgabe zusammenhängt, ist gesondert zu prüfen.

**Vor dem festen Nachlauf festgelegt.** Wir verwenden ausschließlich die
ersten 96 bereits aufgezeichneten Beobachtungen des Dialogs pacestartI71
mit den damals tatsächlich ausgeführten Tastenkopien. Drei Initialisierungen
71, 72 und 73, je zehn anfängliche Faktoren 0,25, 0,5, 1, 1,5, 2, 2,5, 3,
4, 6 und 8 geteilt durch 102. Sonst bleibt der neuronale Aufbau gleich.
Der Referenzfall 71 mit 8/102 muss Zählungen, Tasten und Modellzeiten
exakt reproduzieren. Alle alternativen Entscheidungen bleiben offline.

Wir zählen A, D und impulsfreie Pausen in vier Blöcken zu 24 Fenstern.
Für jeden Faktor entscheidet das kleinste Vorkommen eines der drei
Ereignisse über alle zwölf Blöcke. Bei Gleichheit entscheidet die Summe
der zwölf blockweisen Minima, dann der größere Faktor. Ohne positives
Summenergebnis entfällt die Auswahl. Keine Aufgaben, Solltasten oder
Treffer gehen in die Auswahl ein. Die übrigen Netze beginnen jeweils
neu. Nach dem Start wird kein Gewicht von außen verändert.

## Vor dem ersten Dateitest festgelegt

Ein explorativer Vergleich mit Seed 71. Als Referenz R dient die
abgeschlossene erste freie Sitzung pacestartF71 mit 8/102. Mit dem
ausgewählten Faktor beginnen wir je eine frische freie Sitzung F und
eine Sitzung K mit sichtbarer Mengenkorrektur. Je 96 Schritte im
Klassenraum, Mindestabstand 1,05 s, 64² Graustufen, 256 Kernzellen,
lokale Ratenkorrektur, Ausgänge A und D. Der Unterricht behandelt
Mengen. Ein Transfer auf Buchstaben wäre eine weitergehende Leistung.

Pro Zustand zwei neue Aufgaben in einem eigenen Debian-13-Gast ohne
Chatgerät, jeweils aus genau demselben Speicherstand einschließlich
der letzten Aktionskopie. Der Versuchsleiter tippt und speichert
Aufgabe.txt über die GUI. Die Datei bleibt für diesen frühen Test
geöffnet. „Type only the first letter of a7“ und „Type only the first
letter of d7“ unterscheiden sich beim ersten Zeichen des Kürzels. Alle
24 Fenster im Mindestabstand von 800 ms können einen Anschlag auslösen.
Der Versuch läuft unabhängig vom Inhalt bis zum Ende. Die Uhr zeigt
einen festen Strich. Abweichende Vorbereitungen dürfen nur vor der
Übergabe wiederholt werden. Derselbe Auftrag muss in allen Bedingungen
mit demselben Startbild übergeben werden.

Technisches Ziel ist mindestens je ein A, D und impulsfreies Fenster
in jedem der vier Übungsblöcke sowie in jedem der beiden folgenden
Tests. Primärer Aufgabenerfolg erfordert über alle 24 Fenster genau
einen richtigen Anschlag und das sichtbare Ergebnis, bei beiden
Kürzeln. Daneben zählen wir die erste Taste, den ersten Unterschied
zwischen den beiden Eingabefolgen, zusätzliche Tasten und die Länge
der letzten Pause. Eine zufällige Übereinstimmung oder weniger Tasten
allein belegt kein gelerntes Anhalten.

## Ergänzung vor dem ersten eingefrorenen Versuch

Nach Sichtung der Referenz und des Anfangs der neuen freien Übung
ergänzen wir Z. Diese weitere Kontrolle beginnt wie F, aber mit
abgeschaltetem Lernen, Strukturentwicklung und Homöostase. Der Zustand
der Zellen und die sichtbaren Folgen ihrer Handlungen können sich
weiter verändern. Z erhält dasselbe Prüfungspaar. Wir vergleichen die
Aktionsvielfalt und die Aufgabenleistung mit F. Bereits bei Z auftretende
Pausen wären ohne plastischen Erwerb möglich. Ein Unterschied zwischen F
und Z schließt veränderte Folgeerfahrungen ein. Dieser Zusatz ist eine
explorative Kontrolle und bleibt getrennt vom ursprünglichen Vergleich.
