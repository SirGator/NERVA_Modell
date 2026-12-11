# Größenversuch in der Mengenwelt

## Versuchsplan vor dem Lauf

Der Versuch prüft, ob ein Sprung der Trefferquote durch die Verfügbarkeit
einer Regel oder durch die Auflösung der Kanäle erklärt werden kann.
Er misst die Übertragung einer Rechenoperation im kleinen Hybridsystem.
Er liefert keinen allgemeinen Intelligenztest.

* 16 feste Zufallsreihenfolgen mit den Seeds 617001 bis 617016.
  Jede Reihenfolge wird bei 16, 48, 96, 160 und 230 Programmen
  abgeschnitten. Innerhalb der Stichprobe bleibt die übliche Reihenfolge
  nach Programmlänge erhalten. Je Programm gibt es zwei Zellen und eine
  Synapse, zusätzlich zwei Referenzzellen. Der vollständige Katalog ist
  in allen 16 Blöcken identisch.
* Für jede Stichprobe drei Auflösungen des beobachteten Resultats.
  Vorhersage und Beobachtung werden unabhängig auf 0 bis 15 begrenzt.
  Es bleiben die oberen 1, 2 oder 4 Bits. Die beiden Eingaben der Aufgabe
  sind stets exakt. Beim Lernen liegen alle echten Anzahlen zwischen 0
  und 9. Die Suche erhält keine Information über den Erfolg im Transfer.
* Die erste, zweite und dritte Beobachtung liefern vorläufige Programme.
  Separat wird das endgültige Programm nach Abschluss der internen
  Kontrollen geprüft. Falls alle Vorschläge ausscheiden, gilt der
  Versuch ab dann als ungelöst.
* Für den Transfer werden 240 Paare von 0 bis 15 geprüft, bei denen
  mindestens eine Eingabe größer als 3 ist. Die Ausgabe sättigt bei
  15, 63 oder 255. Diese Begrenzung ist erst beim Auslesen aktiv.
* Primärmaß ist die Zahl der Stichproben mit 240 korrekten Antworten
  am Ende bei 8 Bit Ausgabe. Zusätzlich zählen wir exakte Einzelantworten
  und ermitteln unabhängig, ob überhaupt ein vollständig übertragbares
  Programm in der Stichprobe lag. Eine fehlende Antwort zählt als Fehler.
* Kontrollbedingung mit unveränderter Ausdrucksstärke. Alle 230
  Vorschläge werden einmal, zweimal und viermal im Netz repräsentiert.
  Der Vergleich verwendet 4 Bit Beobachtung und 8 Bit Ausgabe. Diese
  Kopien sind identisch und erhalten identische Signale.

Netzgröße und Zahl verschiedener Programme wachsen im Hauptversuch
gemeinsam. Der Kontrollversuch variiert nur redundante Zellen. Abrupte
Änderungen in diesen Daten sind keine Evidenz für eine universelle
Schwelle. Die Stichproben eines Seeds sind verschachtelt.
