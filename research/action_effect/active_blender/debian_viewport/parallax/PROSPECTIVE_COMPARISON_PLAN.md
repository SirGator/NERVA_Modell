# Erregungskonkurrenz bei zwei vorausschauenden Motorpfaden

Im ersten Motor-Replay führten beide erlernten Vorhersagepfade in allen
vier Prüfpräfixen zu gleichzeitigem frühem Quorum. Die Aktion blieb Warten.
Der wirksame Anschluss erzeugte in drei Fällen mehr lokale Vorhersagespikes.
Im vierten waren die Anzahlen gleich. Die erste motorische Verbindung
verstärkte jedes verfügbare Signal so weit, dass dieser Unterschied im
Quorum verschwand.

Der nachfolgende native Eingriff gibt jedem Vorhersageereignis einen
gleich großen erregenden Beitrag beim zugehörigen Motor und einen über eine
lokale Spiegelzelle vermittelten hemmenden Beitrag beim gleichzeitig
vorbereiteten Konkurrenten. Beide Wege erreichen die lokalen Empfänger
zur gleichen Zeit. Die für andere lokale Vergleiche bereits verwendeten
Beträge **0,125** und die Schwelle **0,18** bleiben fest. Ein Unterschied
von mindestens zwei gleichzeitig eingetroffenen Ereignissen kann unter
den Voraussetzungen des Vergleichs ein frühes Quorum auslösen. In einem
späten konstanten Fenster bleibt bei Gleichstand die bisherige Warteoption.
Die Programmgrenze verwendet ausschließlich native Quorumzeiten.

Vergleiche bei gleichem anatomischem Budget den bisherigen gemeinsamen
Vorschub für jeden aktiven Pfad mit der neuen örtlichen Konkurrenz. Die
Erwerbsfolgen, die erwarteten Wirkungen je Port und das Ausgangsgewebe
bleiben gleich. In einer Zustandskopie werden ausschließlich die Kontakte
zwischen Vorhersage und motorischem Vergleich getrennt. Dann müssen
Vorbereitungszeiten und gelernte Vorhersagen weiter beobachtbar bleiben.
Geänderte Motorentscheidungen dürfen nur aus dem Ende des motorischen
Signalwegs folgen.

Die vier bereits geprüften Bildpräfixe sind Diagnosefälle und bleiben
vollständig enthalten. Die vorherige Anforderung von vier paarweisen
Umschlägen muss in einem späteren unabhängigen Satz erneut geprüft werden.
Berichte für die vorliegenden Präfixe jeden richtigen Wechsel, jede falsche
Wahl und jedes Warten. Die Zählung verfügbarer Spikes dient ausschließlich
der Diagnose und wird weder ausgeführt noch an die Umgebung übergeben.
