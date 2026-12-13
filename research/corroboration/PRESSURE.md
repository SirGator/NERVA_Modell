# Zusatzversuch · Weiterlernen nach der Berichtigung

Bisher ist der Abruf nach einer simulierten Sekunde Ruhe stabil.
Die 128 Plätze der späten Stufe sind belegt. Was geschieht nach
Unterricht an 128 neuen Kombinationen? Die früheren Messungen für
die 32 Paare ab 12601 sind bekannt. Der anschließende Unterricht
und diese Kapazitäten wurden noch nicht geprüft.

## Festgelegter Ablauf

Für jede Seite eines Paares denselben ersten Unterricht und
dieselbe gezielte Berichtigung wie in [WRITEBACK.md](WRITEBACK.md)
wiederherstellen. Die versiegelte Liste der Berichtigungen ist
fest. Vor dem neuen Unterricht müssen frühere und gegenwärtige
Ablesungen von Belegung, inneren Gewichten und allen sechs
Ausgangspotenzialen je Reiz exakt übereinstimmen. Wenn das misslingt,
ist die Kapazitätskontrolle gescheitert. Keine punktuelle
Nachbestellung von Berichtigungen im weiteren Verlauf.

Je 128 neue Reize in einer zufälligen, innerhalb jedes Paares und
aller Kapazitäten identischen Reihenfolge. Die ursprüngliche Regel
bleibt für genau die Hälfte gültig. Für 64 zufällig ausgewählte
neue Reize kehrt sich das Zielbit um. Das Lehrsignal erreicht wie
beim ursprünglichen Unterricht alle drei Ausgangspaare. Nach 64
und 128 Darbietungen jeweils gefrorenen Zweig ohne Zugriff auf
Beobachter prüfen. Keine Wiederholung von Unterricht oder
Berichtigungen. Das Wort neu bezieht sich auf Kombinationen und
deren Unterricht, alle Einzelsignale sind vorher schon aufgetreten.

## Vergleiche

* 128, 192, 256 Zellen in der späten Stufe. Die Zahl der
  Eingänge je solcher Zelle bleibt bei 32. Die Zahl der Kontakte
  steigt mit der Zahl der Zellen. Zusätzlich Zustand mit 256
  Zellen, von denen nur die ersten 128 für die Rekrutierung
  verfügbar sind. Der Rest behält die Eingangsgewichte null.
* Hauptvergleich nach allen 128 Darbietungen ist der Gewinn
  auf neuen Kombinationen von 256 verfügbaren Zellen gegenüber
  256 Zellen mit beschränkter Rekrutierung. Ausweisen, wie viele
  richtige alte Antworten verloren gehen, wie viele falsche
  Antworten sich erholen und wie sich die Treffer auf den 16
  Streitfällen ändern. Soweit möglich die Kosten der engen
  Kontrolle gegen den kleinen Ausgangszustand isolieren.
* Bei halber Folge zuvor unterrichtete und verbleibende neue
  Kombinationen getrennt auswerten. Zu beiden Zeitpunkten die Zahl
  verschiedener aktiver später Zellen angeben. Gepaarte Intervalle
  über 4 000 Wiederziehungen ganzer Lose mit Start 12781. Beide
  Seiten teilen ihren späteren Unterricht. Der Vergleich betrifft
  lokale Verfügbarkeit zusätzlicher Plätze bei fester Lernregel,
  keine Änderung an den großen Netzen.

## Korrektur der Kontrolle vor der Auswertung

Der erste Gleichheitstest scheiterte. Im ersten Los stimmten
die Spannungen, aber die Adressen lagen in den offenen Varianten
um 64 bzw. 128 höher. In NERVA gewinnt bei freien Zellen der
höchste Rang. In der wachsenden Liste standen dadurch zuerst
die neuen Zellen zur Verfügung. Der Vergleich bleibt streng.
Die zusätzlichen Zellen stehen jetzt vor den ursprünglichen
in der Rangliste und werden damit später rekrutiert.
Keine Umnummerierung der gespeicherten Zustände, keine Änderung
der Zahl der Plätze oder der Trefferdefinition. Der abgebrochene
Lauf hat keinen Ergebnisbericht geliefert.
