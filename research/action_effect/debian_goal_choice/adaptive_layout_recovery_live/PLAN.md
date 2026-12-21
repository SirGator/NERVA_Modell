# Live-Prüfung begrenzter Erkundung nach A/B-Umkehr

Zwei bisher ungetestete Netzstarts verwenden das Protokoll
der vorhandenen A/B-Umkehr. Seed 94541 erlebt den Kontext a,
Seed 94542 den Kontext b. Beide Gäste führen nacheinander
je 16 Gelegenheiten mit normaler, getauschter und
wiederhergestellter Tastaturbelegung aus.

Je Gast werden zwei lokal plastische Hosts mit identischer
Initialisierung gepaart. Einer besitzt den bereits im Replay
getesteten Erkundungsregler. Die Schwelle von vier Fehlversuchen
und das Wiederfreigeben erst nach beobachteter Wirkung bleiben
unverändert. Der Regler verarbeitet nur den nativen Vorschlag
und die native Rückmeldung zur ausgeführten HID-Taste.
Beide Hosts erhalten ihre eigene physisch gemessene Rückmeldung.
Jeder Eingriff beginnt am gleichen, wiederhergestellten RGB-Bild.

Primärmaß sind wirksame, unveränderte native Vorschläge in den
letzten acht Gelegenheiten mit getauschter Belegung. Ein Vorteil
erfordert mindestens 12 von 16 im Reglerarm und mehr Treffer als
im Kontrollarm. Nach Rückstellung muss der Reglerarm mindestens
12 von 16 erreichen. Ein erzwungener Test belegt eine Gelegenheit
und zählt nicht als wirksamer nativer Vorschlag. Alle
Interventionen und Gesamtwirkungen werden zusätzlich berichtet.
