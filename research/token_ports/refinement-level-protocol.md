# Lokaler Abgleich der mittleren Abweichung bei der Kontaktbildung

Die frühe Variation V ergab im [Vorzeichenversuch](refinement-polarity.md)
mehr hemmende Kontakte als die Wiederholung F. Nun berücksichtigen
wir den Mittelwert bei der [lokalen Auswahl](https://github.com/SirGator/NERVA_Math/blob/97b15fd/docs/recruitment-level.md).

    g = Cov(x,r) + a Mittel(x) Mittel(r)
    q = Var(x) + 0,01 + a Mittel(x)²

x ist die frische Spike-Spur der Quelle während des Bilds, r die
Änderung der Empfängerantwort vom Bild zum Zeichen. Die Rangfolge
folgt p g / √q bei Polarität p. Nach einer Auswahl subtrahiert
die empfangende Zelle vom verbleibenden r den geschätzten Anteil
x g / (16 q). Bei a = 0 bleibt der bisherige zentrierte Abzug
mit identischer Kovarianz bestehen. Es gibt keine Vorgabe, wie viele
E oder I wachsen. Übung und Gewichtsänderungen bleiben unverändert.

## Entwicklung

Auf 22021 bis 22030 mit je vier Zuordnungen zunächst 64 Paare wie
bei V, danach die 256 Paare des vorigen Versuchs. Parameter a aus
0, 1/256, 1/64, 1/32, 1/16, 1/8, 1/4, 1/2 und 1. Wir wählen unter
den positiven Werten nach Punkten, dann vollständigen Bildern, dann
Einzeltreffern und schließlich kleinerem a. Die Punkte zählen Bilder
mit vier richtigen abzüglich der Bilder mit vier falschen Antworten.

## Bestätigung

Auf 22031 bis 22050 prüfen wir bei umgekehrtem Klassenzyklus alle
vier Kombinationen aus F und V mit a = 0 und dem gewählten a. Jede
Bedingung behält den eigenen vollständigen Verlauf. Primär vergleichen
wir die veränderte Auswahl bei V mit der bisherigen Auswahl bei V.
Ziel mindestens 48 zusätzliche Punkte, 14 positive Grundgraphen und
keine Verringerung der Einzeltreffer. Für die erwartete Verringerung
der Hemmung zählen wir alle neu gebildeten I auf jedem Grundgraphen
und verlangen einen Rückgang auf 14 Grundgraphen bei gleicher
Gesamtzahl von Kontakten.

Für V mit dem gewählten a prüfen wir außerdem Wachstum aus, gleiche
Polaritäten bei zufälligen Quellen, wechselnde Benennung sowie
separate Sperren neuer E und I. Qualitätsgrenze 816 vollständige
Bilder von 960 und mindestens 240 mehr als jede der drei grundlegenden
Lernkontrollen. Die Zuordnung in der wechselnden Benennung bleibt
je Klasse und Lichtstärke ausgeglichen. In der ersten V-Phase tritt
jede einzelne Pixelanordnung je Lichtstärke nur einmal auf.
