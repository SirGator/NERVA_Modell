# Wiederanpassung an eine unsichtbare Tastenbelegung

Zwei isolierte Debian-Gäste verwenden je eine feste sichtbare
Ausgangslage mit 48 gleichen Buchstaben in der Musterszene.
Netzstart 94531 verwendet a, Netzstart 94532 verwendet b.
Jeder Gast durchläuft 16 Gelegenheiten mit normaler, 16 mit
vertauschter und 16 mit wiederhergestellter Tastenbelegung.

Ein lokal lernender und ein eingefrorener Motorhost desselben
Seeds treffen pro Gelegenheit unabhängig je eine Entscheidung.
Die Ausführungsreihenfolge ist vorab über Seed und Gelegenheit
festgelegt. Vor jedem Eingriff wird dasselbe RGB-Bild geprüft
und anschließend physisch wiederhergestellt. Beide Hosts
erhalten nur die eigene quittierte HID-Taste und daraus
gemessene Differenzpulse. Die Gastbelegung und das gelieferte
Zeichen bleiben Messdaten des Labors.

Primärmaß ist die sichtbare Wirkung in den letzten acht
Gelegenheiten je Phase. Für einen Vorteil durch Wiederanpassung
muss der lokale Arm im getauschten und im wiederhergestellten
Abschnitt, jeweils über beide Gäste, mindestens 12 von 16
Gelegenheiten nutzen und den eingefrorenen Arm in beiden
Abschnitten übertreffen. Eine uniforme Wahl aus beiden Tasten
hat hier je Gelegenheit die Chance 1/2. Sie ist eine
analytische Referenz. Warten zählt als wirkungslos.
Die jeweils erste Gelegenheit dokumentiert die Reaktion
unmittelbar nach dem Wechsel. Die zwei Netzverläufe erlauben
keine Aussage über unabhängige Einzelgelegenheiten.
