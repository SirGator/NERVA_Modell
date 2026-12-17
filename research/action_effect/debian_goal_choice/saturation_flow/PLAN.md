# LR-0090-I · Ohne Wiederherstellung zwischen Motorentscheidungen

## Vorabfrage und Grenze

Im [vorigen Live-Versuch](../saturation_live/README.md) begann jede
Entscheidung vor einem einheitlichen Text aus 48 gleichen Buchstaben.
Hier bleibt das reale Nachbild als Vorbild der nächsten Gelegenheit
stehen. Kann die bereits erlernte Hemmung auch unter dieser
Bedingung die Zahl sichtbarer Veränderungen erhöhen?

Die GTK-Zeile behält die letzten 48 Eingaben. Mathematisch bleibt ein
Verschieben mit angehängter Taste genau dann unsichtbar im Text, wenn
alle 48 Zeichen gleich sind und die gleiche Taste erneut erscheint.
Bei gemischtem Text ändern beide Tasten die Folge. Diese Eigenschaft
wird erst extern anhand quittierter Tasten geprüft. Es wird keine
folgerichtige Motorwahl aus dieser Regel in das Gewebe zurückgegeben.
Ob Text- und Bildänderung übereinstimmen, ist Gegenstand der Messung.

## Ablauf

Drei neue isolierte Live-Gäste und neuronale Starts 94071, 94072 und
94073 erhalten je beide Anfangslagen. Die Reihenfolge ist A/B, B/A,
A/B. Der einmalig eingerichtete Hintergrund „Formen“ war für die
Kalibrierung der Differenzschwelle, die vorherige Motorstudie und die
Erwerbsspuren dieser Studie unbenutzt. Er ist in demselben Labor keine
neue Anwendung. Es gibt keine nachträgliche Anpassung.

In jedem Gast läuft je Anfangslage und Arm ein eigenständiger
64-Schritt-Verlauf. Die Reihenfolge der Arme ist pro Gast und
Anfangslage vorab durch `Random((seed << 8) ^ ord(letter) ^ 0xD17E)`
permutiert. Vor einem vollständigen Verlauf wird die Zeile durch
48 echte Tastendrücke hergestellt, wobei die vorherigen Zeichen aus
dem Fenster fallen. Das Startbild muss bei jedem Arm mit derselben
Anfangslage identisch sein. Eine stille Kontrollbeobachtung vor dem
Start misst die Bildruhe.

Nach dem ersten Vorschlag bis einschließlich der 64. Auswirkung sind
Löschen, Klicken, künstliche Tastendrücke, Ersatzhandlungen, sonstige
Zustandswechsel von außen und das Zurücksetzen des Gewebes untersagt.
Jeder Schritt übernimmt genau das volle 1280×800-Nachbild des letzten
Schritts. Die tonischen Pulse werden aus der statischen Wiederaufnahme
des aktuellen Bildes berechnet. Die phasischen Differenzpulse folgen
aus dem aktuellen Paar. Das Netzwerk erhält nur diese Impulse und den
bestätigten Motoranschluss oder Warten. Kein Sollzeichen, Bildhash,
Text oder Ergebnis gelangt als Lernsignal zum Netz.

## Arme und Auftrag

| Arm | Anfang des geschlossenen Verlaufs |
| --- | --- |
| `trained` | Lokale Regel nach 36 gepaarten Muster-Erfahrungen, weiterhin plastisch |
| `trained_frozen` | Gleiches Netz und dieselben 36 Erfahrungen mit stets abgeschalteter Plastizität |
| `direct` | Lokale Regel ab frischem Netz |
| `direct_frozen` | Frisches Netz ohne Plastizität |
| `random_ab` | Gleichverteilte unabhängige physische Tasten A/B ohne Warten |
| `alternating` | Externer positiver Deckentest mit fester Alternation ab der Gegentaste |

Die ersten beiden Arme durchlaufen vor dem ersten neuen Gastbild
unverändert die [36 vorgegebenen Wirkungen](../adaptive_motor/PLAN.md)
aus neun gemischten Blöcken aller vier Kombinationen. Die Reihenfolge
ist innerhalb jedes Netzstarts identisch. Dies ist ein Replay der
früher gemessenen Muster-Wirkungen. Beide Arme laufen anschließend
weiter und verbrauchen ihre eigenen physischen Quittungen. Der
Erwerbsschritt selbst war vorgegeben. Die beiden direkten Arme
kontrollieren denselben Ansatz ohne Vorlauf und beginnen bei derselben
Startzeit wie ihr jeweiliger Kontrollarm. Zwischen den Vorlaufstufen
ändert sich auch die neuronale Vorgeschichte.

Beide externen Kontrollen laufen ohne Modell. Die Zufallskontrolle
verwendet je Netzstart dieselbe gezogene Tastenfolge für A und B
(`Random(seed ^ 0xBA54)`). Die deterministische Alternation kennt die
Anfangslage. Sie demonstriert nur die physisch erreichbare Obergrenze.
Eine hohe Quote veränderter Bilder belegt für sich keine Exploration.

## Hauptentscheidung und Diagnose

Primär sind die drei gepaarten Verläufe je Anfangslage mit Vorlauf
maßgeblich, je Arm 192 Gelegenheiten pro Anfangslage. Eine sichtbare
Wirkung verlangt getrennte Bestätigung der gesendeten Taste durch
den Gast und geänderte Bytes des vollständigen Bildes.

1. Je Anfangslage muss der lernende Arm mindestens drei sichtbare
   Wirkungen mehr als sein gepaarter eingefrorener Vergleich erreichen.
   Gegenüber der starken Zufallskontrolle darf er je Anfangslage
   höchstens drei Wirkungen zurückliegen. Beides entspricht einer
   Gelegenheit je 64.
2. Mindestens zwei der drei Gäste müssen über beide Anfangslagen
   zusammengenommen mehr Wirkungen als ihr eingefrorener Vergleich
   erzielen.
3. Der physische Deckentest muss in jedem Verlauf 64 von 64 sichtbaren
   Änderungen erreichen. Alle Quittungen, Bilder und Zeitfolgen müssen
   geprüft und sämtliche geplanten Verläufe vollständig sein.
   Abbruch oder fehlende Schritte verbleiben im Nenner und schließen
   ein Bestehen aus.

Wir berichten getrennt die ersten Entscheidungen, Zeit bis zur
ersten Wirkung, direkte Arme, bestätigte wirkungslose Tasten, Warten,
wiederholte identische Tastendrücke und längste Folge im Tastenzug
ohne Warten, Zahl der benutzten Tasten, Übergänge zwischen bestätigten
Tasten, distinkte Vollbilder, aktuelle gemischte Textzustände und
die Wahrnehmbarkeit veränderter Bilder im Differenz- und
Beobachterpfad. Vergleiche der einzelnen Gelegenheiten sind deskriptiv.
Die unabhängigen Einheiten sind die drei Starts. Aus einer veränderten
Bildfolge folgt weder semantisches Wissen noch absichtsvolles Handeln.
