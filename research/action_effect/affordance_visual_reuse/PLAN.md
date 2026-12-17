# LR-0090-I · Eine gelernte Tastenwirkung bei verändertem Bild wiederverwenden

## Frage vor der Messung

Führt eine vollständige kontrollierte Beobachtung der Tastenwirkungen
im [ursprünglichen Debian-Leseraum](../affordance_lab/README.md)
zu wirksameren Einzelschritten beim ersten Anblick derselben Zustände
mit [neuer Darstellung](../affordance_transfer/README.md)?
Die Erfahrung umfasst ausschließlich die ursprünglichen Bilder.
Es findet keine Nachkalibrierung, nachträgliche Auswahl günstiger
Netzstarts oder Übernahme von Antworten aus den Prüfläufen statt.

## Gepaartes Design

- Sechs neue Netzstarts 95031–95036. Vier native Arme je Start mit
  identischer Zuordnung der 32 Motorzellen zu vier Gruppen und gleichem
  Graphen. Die Reihenfolge der Anschlüsse lautet Hoch, Runter,
  Eingabe, Escape.
- Primärer Lernarm ist `local_reserve`. Die [lokale Reserve](../affordance_protection/PLAN.md)
  wird unverändert verwendet. Die bisherige Regel `standard`
  erhält dieselbe getrennte Prüfung. Der Vergleich beider Regeln
  dient der Beschreibung und wählt keinen Ersatz für den primären Arm.
- `frozen` deaktiviert Plastizität und `copy_off` unterbricht die
  bestätigte Motorkopie. Beide verwenden den unveränderten
  Standardmodus. `uniform` zieht aus allen vier Tasten ohne Warten
  je Start mit `Random(seed ^ 0x6E34BA18)` in nach ursprünglichem
  Bildhash sortierter Reihenfolge. Dieselbe gezogene Taste gilt je
  logischem Zustand auf allen Darstellungen zu beiden Zeitpunkten.
- Der native Host hat die SHA-256-Prüfsumme
  `b6665d83e8f2382bbbe882f06c9dbc45c46355d0b794aa0ce5f46b22b3f4830f`.
  Er erhält pro Start mit `affordance_policy.study.native_policy`
  dieselbe Gruppenbindung wie der veröffentlichte Viergruppenversuch.

## Erwerb und Einzelschrittproben

Vor dem Erwerb werden alle 21 Ansichten zuerst im Original und je
einmal in den Varianten `palette` und `shift` auf verworfenen Kopien
des gleichen Netzstarts abgefragt. Für die spätere Prüfung zählt
keine Eingangserfahrung aus diesen Kopien. Die erste Erwerbsentscheidung
muss der Vorabprobe auf demselben Originalbild entsprechen.

Jeder native Arm erhält danach in unverändertem Zustand die ersten
168 Zeilen von `affordance_protection.study.nominal_schedule`.
Zwei separat permutierte Blöcke umfassen je alle 21 ursprünglichen
Bildzustände gekreuzt mit den vier physisch beobachteten Tasten.
Je Schritt erhält das Gewebe die tonischen Rezeptorimpulse des
ursprünglichen Bildes. Anschließend werden die tatsächlich im
Referenzkorpus ausgeführte Taste und die kalibrierten phasischen
Differenzimpulse aus dem zugehörigen Bildpaar zugestellt. Die Wahl des
Modells bestimmt die Übungsfolge nicht. Jeder Start verwendet dieselbe
Reihenfolge in allen vier nativen Armen.

Nach Schritt 168 werden alle 63 Abfragen aus dem gleichen fortbestehenden
Zustand auf verworfenen Kopien wiederholt. Es gibt je Abfrage nur einen
tonischen Reiz, keinen Aktuatoraufruf und keine Rückmeldung. Eine
noch aus dem ursprünglichen Erwerb vorgemerkte lokale Spur kann beim
nächsten Merkmalseingang auf der Kopie berücksichtigt werden.
Bildprüfsummen und die Zustandszuordnung bleiben außerhalb des
Motors. Vor der Bewertung wird für jede neue Ansicht und Taste die
exakte Gleichheit des logischen Folgezustands mit dem Original geprüft.

## Vorabkriterien

Wirksam ist die vorgeschlagene Taste, falls ihr tatsächlicher Eintrag
in der physischen Tabelle der geprüften Ansicht das Bild verändert.
Warten und wirkungslose Tasten zählen im Nenner als Misserfolg.
Jedes Kriterium gilt pro Lernarm und pro Darstellung separat.

1. In mindestens fünf der sechs Starts muss der Lernarm nach dem
   Erwerb **alle drei** Kontrollen `frozen`, `copy_off` und `uniform`
   im selben Start strikt übertreffen.
2. Gegen jede dieser drei Kontrollen muss der Median der paarweisen
   Differenzen nach Erwerb mindestens zwei zusätzliche wirksame
   Entscheidungen von 21 betragen.
3. Der Median des eigenen gepaarten Vorher-Nachher-Gewinns muss
   mindestens zwei wirksame Entscheidungen von 21 betragen.

Ein vollständiger Erfolg erfordert alle drei Kriterien im Original
und in beiden zurückgehaltenen Darstellungen unter derselben Regel.
Der ursprüngliche Erwerb und beide Transfers werden auch bei einem
negativen Ergebnis getrennt berichtet. Technisch fehlende Antworten
oder nicht übereinstimmende physische Übergänge schließen eine
Bestätigung aus. Die sechs gepaarten Starts bilden die
Vergleichseinheiten. Innerhalb eines Starts teilen alle 21 Abfragen
denselben Zustand. Der Versuch prüft weder eigene Exploration noch
die Planung von Handlungsfolgen, Textverständnis oder neuen Dateiinhalten.
