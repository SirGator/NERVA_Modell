# Enthält das Membranpotential ein lokales Lernsignal?

Nach einer [Bildantwort mit nur einem Spike](refinement-event.md)
unterscheidet die Ereignisregel gerade ausreichende von robusten
Antworten kaum. In der [Quellenprüfung](refinement-sources.md) tritt
außerdem starke Konkurrenz auf. Wir prüfen, ob die bereits vorhandene
Membranspannung am Ende der Bildantwort die Regel für die Anpassung
vorhandener Kontakte verbessert. Der Testwert bleibt die Spike-Spur.

## Lernregel

Selbe 64 ersten Paare und gelernte Kontaktlisten wie bisher. Dann
16 Übungszyklen zu je 16 bekannten Paaren bei Lichtstärken 210 und 255
mit den bisherigen Masken. Zeitfolge der Klassen in der Entwicklung
vorwärts und für die Prüfung rückwärts. Zwei Zeitfenster je Paar,
48 ms Bild und 50 ms für den Folgereiz auf dem Symbolport. Die vier
Eingangszellen lernen wie bei der zentrierten Referenz. Für jede
Ausgangszelle wird der eigene Zustand auf einer Kopie bis zum Ende
des Bildfensters fortgeschrieben. Es gelten

    v = begrenze((Potential − Ruhe) / (Schwelle − Ruhe), 0, 1)
    f = 1 bei einem frischen Spike im Bildfenster, sonst 0
    z = 1 bei starker Reaktion des verbundenen Eingangs auf das Symbol
    r = z · max(0, 1 + κ U − f − κ v)
        − (1 − z) · max(0, f + κ v − κ L)

Wie im Ereignisversuch genügt ein frischer Spurenanteil über 0,25
für f und über 2 für z. Die schon vorhandene lokale Paarregel
nutzt x aus der früheren Bildantwort einer möglichen Quelle und r
als Abweichung. Wir vergleichen Produkt und zentriertes Produkt.
Der Kontext dafür sind 16 Beobachtungen je Kontakt. Die Polarität
der Quelle bleibt erhalten. Alle neu gebildeten Kontakte zu einer
Zelle haben zusammen weiterhin höchstens Stärke 1,5, einzeln 0,25.
Mit κ = 0 muss das Resultat die alte Ereignisregel reproduzieren.

## Auswahl und Kontrolle

15481 bis 15490, 10 Grundgraphen. κ aus 0,25 und 1. Für (L,U)
testen wir (0,25, 0,25), (0,5, 0,5) und (0,75, 0,25). Lernraten
0,01 und 0,03. Dazu vier Bedingungen mit κ = 0 und die zentrierte
Referenz auf beiden Spike-Spurwerten. Auswahl unter den 24 Varianten
mit Spannung nach Punkten, vollständigen Bildern, Einzelantworten,
dann der lexikographisch kleinsten Bezeichnung. Für die Wahl sind
keine Daten aus dem Bestätigungslauf zugänglich.

15491 bis 15510, 20 neue Grundgraphen. Gegen die gewählte Variante
prüfen wir folgende Kontrollen mit denselben Graphen und Reizen.

* Die bisherige zentrierte Referenz sowie dieselbe Ereignisregel mit
  κ = 0 bei gleicher Statistik und Lernrate.
* Spannung jeweils durch den eigenen Mittelwert im Übungszyklus
  ersetzen oder um ein Bild im selben Zyklus verschieben.
* Keine neuen Kontakte, zufällige Quellen gleicher Polarität,
  unabhängige Benennung, getrennt gesperrte neu gebildete E und I.

Primär verlangen wir gegen κ = 0 und die verschobene Spannung jeweils
48 Punkte mehr, 14 gewonnene Grundgraphen und keine Einbuße richtiger
Einzelantworten. Gegen die bisherige Referenz wie zuvor 96 Punkte
und 14 Siege ohne Einbuße richtiger Einzelantworten. Mindestens 672
von 960 Testbildern in allen vier Benennungen und 240 mehr als bei
fehlenden, zufälligen oder unabhängig gepaarten Kontakten. Das
Potenzial vor einem Spike und die Folgen zeitlicher Verschiebungen
sind in diesem Experiment nur für das Lernen relevant.
