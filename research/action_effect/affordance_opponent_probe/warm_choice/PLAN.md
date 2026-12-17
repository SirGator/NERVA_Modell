# Vorabfestlegung · Fortgesetzte Wahl nach vollständiger Beobachtung

Die ersten zwei kontrollierten Starts der [Vierkanalprüfung](../forecast_vote/PLAN.md)
gaben in beiden Richtungen an allen acht Zentren mit zwei Ausgängen die
geforderte Alternative aus. Jedes Zentrum hatte dafür ein eigenes Netz.
Dieser separate Versuch prüft, ob ein einziges Netzwerk nach gemeinsamem
Erwerb in einer fortgesetzten Umgebung mehr verschiedene Ansichten erreicht.

## Eingänge und Start

Vier neue gekoppelte Netzstarts 95511–95514. Jeder native Arm verwendet
denselben [Host](../forecast_vote/PLAN.md) mit früher vorbereitungs- und
vorhersageabhängiger Motoranregung. Langsamer Zugang ohne Vorhersage
bleibt möglich. Für jeden Start werden Motorzuordnung und Übungsfolge
wie im [Einzelschrittversuch](../../affordance_visual_reuse/PLAN.md)
aus dem Startwert bestimmt. Die Anschlusszuordnung ist die zufällige
Permutation von vier Tasten gemäß [Vierkanalprüfung](../study.py).

Jeder native Arm beginnt mit zwei vollständigen permutierten Blöcken
der 84 gemessenen Bild-Tasten-Kombinationen des ursprünglichen
[Debian-Leseraums](../../affordance_lab/README.md). Der zweite Block
wird nach der Permutation zyklisch verschoben, sodass die physisch
unveränderliche Ausführung von Hoch im Anfangsbild `1` zuletzt kommt.
Somit beginnen alle selbst gewählten Folgen im regulären Startzustand
mit quittiertem vorigem Anschluss und leerer sensorischer Spur.
Im Original stimmt das Schlussbild der letzten Erfahrung exakt mit
dem ersten Einzelbild überein. Für den Übertrag beginnt eine eigene
Sitzung mit demselben Originalerwerb. Die erste selbst gewählte Handlung
sieht das entsprechende Anfangsbild mit zuvor unbeobachteten Farben und
Schriften. Dieser einmalige Darstellungswechsel wird nicht als eigene
Tastenwirkung eingespeist. Kein weiterer externer Szenenwechsel folgt.

## Ab da 64 selbst gewählte Möglichkeiten

- `gated` behält den erworbenen Zustand, den Vergleichspfad zur
  Unterdrückung des Rückwegs und die fortgesetzte lokale Plastizität.
- `cut` erhält denselben Erwerb ohne die Hemmverbindung zur Motorik.
  Die Erwerbsquittungen beider aktiven Bedingungen müssen übereinstimmen.
- `frozen` verwendet dieselbe Anatomie und alle Erfahrungen bei
  abgeschalteter Plastizität. Der späte Motorweg bleibt erhalten.
- `uniform` zieht gleichverteilt aus allen vier Tasten mit
  `Random(seed ^ 0x6E34BA18)` ohne Abwarten.

Jede Entscheidung erhält ausschließlich die tonischen Rezeptorsignale
des erreichten Bildes. Anschließend kommen der bestätigte Motoranschluss
und die zugehörigen gemessenen Differenzimpulse. Warten erhält weder
Motorkopie noch Differenz. Ein wirkungsloser Tastendruck wird trotzdem
quittiert. Zwischen den 64 Gelegenheiten fehlen Zurücksetzen, erzwungene
Ausweichhandlung, vorgeplante Route sowie Bewertung durch den Beobachter.
Die Auswertung prüft den vollständigen physischen Folgezustand und den
Beginn der nachfolgenden Probe gegen die tatsächliche vorherige Wirkung.

## Explorative Entscheidung vor den Verläufen

In jeder Darstellung separat muss der intakte Arm bei mindestens drei
der vier gepaarten Starts mehr verschiedene Ansichten einschließlich
des Anfangsbilds als alle drei Kontrollen im selben Start erreichen.
Die drei Mediane der paarweisen Zugewinne müssen jeweils mindestens
zwei Ansichten betragen. Außerdem muss die Gesamtzahl sichtbarer
Wirkungen mindestens die jeder Kontrolle erreichen. Beide Darstellungen
müssen bestehen, um hier eine unabhängige physische Folgeprüfung
anzuregen. Diese kleine Serie prüft Machbarkeit. Sie liefert keine
Populationsschätzung über Anwendungen und Betriebssysteme hinweg.

Der Rückwegzähler erfasst einen sichtbaren Übergang P → Q unmittelbar
gefolgt von Q → P. Der Nenner sind alle sichtbaren Vorgängerschritte
mit verbleibender Gelegenheit und physisch möglicher direkter Rückkehr.
Ein separater Zähler erfasst Warten, wirkungsloses Wiederholen und die
produktive Weiterführung derselben Taste P → Q → R mit drei
verschiedenen Bildern. Bei fehlenden Gelegenheiten ist eine Quote
undefiniert. Sichtbare Übergänge, verschiedene gerichtete Verbindungen,
Dokumente, Vorhersageaktivität und neue Bildansichten werden rein
extern beschrieben. Eine bloße Abnahme der Rückkehrzahl kann auch
durch Stillstand entstehen.

Die bereits beobachteten Einzelschrittproben sind keine zusätzlichen
Stichproben. `palette` ist für den Erwerb jedes Graphen zurückgehalten,
aber als Darstellungsfamilie aus früheren Untersuchungen bekannt.
Alle Proben verwenden veröffentlichte gemessene Umweltübergänge.
Eine neue physische Ausführung oder die Erkundung unbekannter
Programme wird hier nicht behauptet.
