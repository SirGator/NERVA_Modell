# Warum die Anzahl der Hemisphären allein wenig erklärt

Im regulären VGA-Versuch mit vier gemischten Teilen sind zunächst
alle 65.280 gerichteten Kernzellpaare erreichbar. Nach zwei Sekunden
sind es im Median **12.337 von 65.280**. Besonders früh ändern sich
die Wege aus erregenden Zellen. Zwischen vier und 16 Teilen beträgt
der gepaarte Unterschied am Ende nur rund 0,57 Prozentpunkte
zugunsten der vier Teile. Das sagt noch nichts über den Nutzen
einer bestimmten Aufteilung bei einer Aufgabe.

[Plan vor der Auswertung](REGIONEN_WEGE_PLAN.md) ·
[288 archivierte Sitzungen](visual_growth.md) ·
[Rechenweg](region_paths.py) · [Zeit und Polarität](region_turnover.py) ·
[Formale Beweise](RegionPaths.lean) · [Tests](test_region_paths.py) ·
[Einzelwerte](results/region-paths.json.gz) · [Zusatzanalyse](results/region-turnover.json.gz)

![Bei 24 Starts pro Schaltung schrumpft der erreichbare Anteil im Kern früh. Nach zwei Sekunden liegt der Median bei den Ringvarianten zwischen 18 und 20 Prozent.](../sensory_organization/figures/region-paths.svg)

## Was wir aus den vorhandenen Sitzungen neu berechnet haben

Die Daten stammen aus dem kortikalen Modell mit 64 × 64
Helligkeitssensoren, lokaler Ein- und Ausgabe, Rückkopplung, 105
Motorzellen und 256 Kernzellen. Pro Konfiguration gab es die gleichen
24 Startwerte von 32000 bis 32023. Jede Sitzung dauerte 40 Fenster
zu 50 ms. Das sind kurze Versuche an einem VGA-Testgast. Die
[Debian-Langzeitbeobachtung](../SENSORY_DESKTOP_RESEARCH.md)
verwendet andere Bildverläufe und teilweise eine andere Verschaltung.

Wir rekonstruieren den Graphen anhand aller 62.471 Bildungen und
183.115 Entfernungen und prüfen ihn gegen die gespeicherten
Endpunkte. Ein geordnetes Paar zählt genau einmal, falls ein Weg
von der ersten zur zweiten Zelle existiert. Rückwege werden separat
gezählt, Selbstpaare ausgelassen. Nur Kernkontakte tragen zum
Ergebnis bei. Eine **stark zusammenhängende Komponente** ist eine
maximale Gruppe, in der jede Zelle jede andere erreichen kann.
Die Tabelle zeigt Mediane der 24 Starts. Halbe Zellzahlen entstehen
durch die beiden mittleren Beobachtungen.

| Anfangsverschaltung | Paare erreichbar am Start | Über höchstens vier Schritte am Start | Erreichbar nach 2 s | Größte Komponente nach 2 s | Zellen ohne Ausgang im Kern | Zellen ohne Eingang im Kern |
|---|---:|---:|---:|---:|---:|---:|
| Räumlich | 98,4 % | 37,5 % | 13,7 % | 67,5 | 155 | 84 |
| 1 Teil | 100 % | 25,1 % | 18,2 % | 67,5 | 157,5 | 74,5 |
| 2 Teile | 100 % | 46,8 % | 19,0 % | 67,5 | 160 | 77 |
| 3 Teile | 100 % | 52,0 % | 18,2 % | 69,5 | 160 | 74,5 |
| 4 Teile | 100 % | 48,5 % | 18,9 % | 70 | 160 | 76 |
| 4 Teile mit 4 Schichten | 100 % | 42,2 % | 18,6 % | 70,5 | 155,5 | 78 |
| 4 Teile mit 4 Zellgruppen | 100 % | 46,0 % | 18,8 % | 68 | 159,5 | 76 |
| 6 Teile | 100 % | 42,3 % | 19,1 % | 72 | 156,5 | 76 |
| 8 Teile | 100 % | 35,9 % | 18,8 % | 72,5 | 158 | 74,5 |
| 16 Teile | 100 % | 22,4 % | 18,9 % | 71,5 | 159 | 74,5 |
| Räumlich, Topologie fest | 98,4 % | 37,5 % | 98,4 % | 252 | 0 | 4 |
| 4 Teile mit Zellgruppen, Topologie fest | 100 % | 46,0 % | 100 % | 256 | 0 | 0 |

Die Anfangsreichweite bei vier Schritten ist ein konkreter Unterschied
zwischen Geweben. Durch die identischen Kontaktanteile am Brückenring
lässt er sich allein nicht erklären. Die lokale Wahl der Endpunkte
entscheidet, wie oft Wege wieder bei denselben Zellen ankommen.

| Erste Variante gegenüber zweiter nach 2 s | Median der Differenz erreichbarer Paare | Mehr / gleich / weniger von 24 |
|---|---:|---:|
| Räumlich mit Umbau gegenüber räumlich fest | −55.683,5 | 0 / 0 / 24 |
| Vier mit Gruppen und Umbau gegenüber gleicher fester Topologie | −53.019 | 0 / 0 / 24 |
| Vier gegenüber einem gemischten Teil | −219,5 | 10 / 0 / 14 |
| Vier mit Schichten gegenüber vier gemischten Teilen | +451,5 | 15 / 0 / 9 |
| Vier mit Gruppen gegenüber vier gemischten Teilen | +386 | 14 / 0 / 10 |
| 16 gegenüber vier gemischten Teilen | −369,5 | 9 / 0 / 15 |

Hier wird zuerst im Startwert subtrahiert und danach der Median
genommen. Dadurch können zwei Schaltungen trotz eines niedrigeren
einzelnen Medians einen positiven gepaarten Unterschied aufweisen.
Es gibt keine unabhängigen 65.280 Versuche pro Netz. Die
[ursprüngliche Studie](visual_growth.md) erklärt, ab wann sich
die tatsächlich gesehenen Bilder der Gastarme unterscheiden können.

Bei vier gemischten Teilen sind am Ende 18,8 % der möglichen
Zellpaare zwischen verschiedenen Teilen erreichbar, bei 16
Teilen 18,6 %. Bei vier Teilen haben nur noch 39 von 256 Quellen die
anfängliche Anzahl von drei lokalen und einem zum nächsten Teil
führenden Kontakt. Diese Zählung verlangt keine identischen
Zielzellen. Im Median führen 108,5 Kontakte in einen anderen Teil
als den eigenen oder den unmittelbar folgenden. Der anfangs
gerichtete Ring ist jetzt als Beschreibung unzureichend.

## Beweis 1 · Wie lange braucht ein Weg im Brückenring?

In der [Anfangsschaltung](../../Modell/src/model/hemispheres.rs#L96-L153)
bleibt ein Schritt im Teil oder führt genau einen Teil weiter.
Seien $H$ die Anzahl der Teile, $n$ die Weglänge und $b$ die
Anzahl benutzter Brücken. Dann gilt

$$
j=(i+b)\bmod H,\qquad 0\le b\le n.
$$

Der leere Weg hat $b=0$. Ein weiterer lokaler Kontakt lässt $b$
unverändert, eine Brücke erhöht $b$ um eins. Damit folgt die Formel
durch Induktion. Vom Teil 0 zum Teil $H-1$ braucht jeder Weg
mindestens $H-1$ Kontakte. Bei 16 Teilen sind das 15 Schritte.
Die Aussage betrifft die Weiterleitung **im Kern**, weder die direkte
Verteilung von Bildsignalen noch die Zeit bis zur tatsächlichen
Auslösung einer Zelle. Sie setzt einen intakten Ring voraus.

Der Beweis steht ausführbar in [Lean](RegionPaths.lean) als `ring`
und `predecessor`. Er gilt auch für ungleiche Teilgrößen. Für den
entwickelten Graphen mit Abkürzungen entfällt die Voraussetzung.

## Beweis 2 · Identische Übergänge können verschiedene Gewebe verdecken

Ein diagnostischer Zufallsweg wählt pro Schritt einen der vier
ausgehenden Kernkontakte gleichverteilt. Besitzt jede Zelle drei
lokale und einen auswärtigen Kontakt, dann ist für jede einzelne
Zelle eines Teils die Wahrscheinlichkeit des Wechsels genau 1/4.
Das bleibt bei beliebiger Verteilung auf den Zellen des Teils
richtig, weil der gewichtete Mittelwert der Konstante 1/4 wieder
1/4 ist. Die Folge der Teile ist folglich selbst eine Markow-Kette.
Das ist ein Spezialfall von [Kemeny und Snell, Satz 6.3.2](https://math.pku.edu.cn/teachers/yaoy/Fall2011/Kemeny-Snell_Chapter6.3-4.pdf).

Für $H$ Teile und die zyklische Verschiebung $S$ ist die Matrix

$$
Q=\tfrac34 I+\tfrac14 S.
$$

Setzt man $v_j=\exp(2\pi i k j/H)$ ein, dann ist
$(Sv)_j=v_{j+1}=\exp(2\pi i k/H)v_j$. Somit sind die Eigenwerte
$3/4+\exp(2\pi i k/H)/4$. Das Quadrat ihres Betrags ergibt
$1-(3/4)\sin^2(\pi k/H)$. Für $H\ge2$ ist der größte Betrag außer
der konstanten Mode bei $k=1$ bzw. $H-1$ erreicht. Die Zahl der
Schritte, bei der ihre Amplitude rechnerisch auf $1/e$ fällt,
beträgt $-1/\log |\lambda_1|$.

| Teile | 2 | 3 | 4 | 6 | 8 | 16 |
|---|---:|---:|---:|---:|---:|---:|
| Betrag | 0,500 | 0,661 | 0,791 | 0,901 | 0,943 | 0,986 |
| Schritte bis 1/e | 1,44 | 2,42 | 4,26 | 9,63 | 17,19 | 69,06 |

**Die Zahl der Hemisphären verändert also eine Zeitskala der
Durchmischung, obwohl der Brückenanteil gleich bleibt.**
Die Messgröße kennt weder Gewichte noch Hemmung, Impulslaufzeiten,
Schwellen oder Lernen. Ihre Einheit ist ein Zufallsschritt. Die
Matrix kann die drei Vierer-Gewebe überhaupt nicht unterscheiden.
In den tatsächlichen Graphen unterscheiden sich deren Reichweiten
bei vier Schritten. Eine Optimierung nur anhand von $Q$ würde
diesen Unterschied übersehen. Der Fall eines einzigen Teils hat
keine nichtkonstante Mode.

## Beweis 3 · Wie viele Paare können bei fehlenden Ausgängen übrig bleiben?

Seien $S$ die Zellen mit mindestens einem ausgehenden Kernkontakt
und $T$ diejenigen mit mindestens einem eingehenden. Jeder nichtleere
Weg beginnt mit einem Kontakt aus $S$ und endet mit einem Kontakt
nach $T$. Daher ist die Menge erreichbarer geordneter Paare in
$S × T$ enthalten. Ihre Größe ist höchstens $|S| · |T|$.
Zählt man verschiedene Zellen, dürfen zusätzlich die $|S ∩ T|$
Diagonaleinträge abgezogen werden. Die [Lean-Sätze `endpoints` und
`bound`](RegionPaths.lean) prüfen die erste Schranke für beliebige
endliche Auflistungen. Der [Archivtest](test_region_paths.py) prüft
sie getrennt für jedes der 288 Netze.

Schon 160 Quellen ohne Kernausgang würden bei 256 Zellen die
Reichweite auf höchstens 96 × 255 von 65.280, also 37,5 %, beschränken.
Ein Tabellenmedian entspricht keinem bestimmten Netz. Um keinen
künstlichen Zustand zu konstruieren, kombinieren wir in diesem
Beispiel keine getrennten Mediane für Ein- und Ausgänge.

## Nachträgliche Ursachenprüfung · Welche Kontakte fehlen?

Nach dem ersten Ergebnis haben wir die [Polarität und den
Zeitpunkt](region_turnover.py) der Änderungen nachgezählt.
Die Ausgangskonfiguration besitzt 205 erregende und 51 hemmende
Kernzellen mit je vier Kernkontakten. Die Unterscheidung bezieht
sich auf die sendende Zelle. Die [Regel im Modell](../../Modell/src/model.rs#L506-L516)
verwendet [`ExcitatoryCausalUtility`](https://github.com/SirGator/NERVA/blob/4f2a8de084ebab9c90eb8ce10b8d6f9ae9946d51/src/learning/excitatory_utility.rs#L61-L76).
Sie unterstützt ausschließlich erregende Quellen. Der
[Abbau im Framework](https://github.com/SirGator/NERVA/blob/4f2a8de084ebab9c90eb8ce10b8d6f9ae9946d51/src/development/pruning.rs#L269-L292)
nimmt Quellen aus, deren Nutzen die Regel nicht beurteilen kann.

| Herkunft | Ursprünglich | Davon nach 2 s erhalten | Neu und nach 2 s erhalten |
|---|---:|---:|---:|
| Erregend | 196.800 | 17.943 (9,12 %) | 44.556 |
| Hemmend | 48.960 | 48.960 (100 %) | 13.657 |

Summen über die 240 Sitzungen mit Umbau. Die 48 topologisch festen
Kontrollen sind ausgeschlossen. Alle 183.115 entfernten Kontakte
hatten eine erregende Quelle, davon 178.857 alte und 4.258 neue.
Damit kamen am Ende 62.499 Kontakte von erregenden und 62.617 von
hemmenden Zellen. Diese nahezu gleichen Anzahlen sagen nichts über
das Verhältnis der wirksamen Ströme aus. Stärke, Vorzeichen,
Abstände, Aktivitätsmuster und Zielzellen spielen dabei mit.

### Vier gemischte Teile im Zeitverlauf

| Modellzeit | Kernkontakte | Alte erregende Kontakte | Alte hemmende Kontakte | Erregende Zellen ohne Kernausgang | Erreichbare Paare |
|---|---:|---:|---:|---:|---:|
| Start | 1.024 | 820 | 204 | 0 | 65.280 |
| 300 ms | 1.163,5 | 820 | 204 | 0 | 65.280 |
| 400 ms | 467,5 | 67 | 204 | 158 | 12.527,5 |
| 2 s | 461 | 60,5 | 204 | 160 | 12.337 |

Die Mediane fallen zwischen zwei Wartungen stark ab. Bei 400 ms
waren fünf der 24 Starts noch vollständig verbunden.
Die [Mindestdauer unter der Nutzenschwelle](../../Modell/src/model/config.rs#L114-L125)
beträgt 300 ms, der erste Prüfpunkt liegt bei 100 ms. Die zeitliche
Übereinstimmung allein identifiziert für einen bestimmten Kontakt
keine Ursache. In dieser Serie war `distributed_io` aus. Bei
verteilten Projektionen verlangt das Modell [zusätzliche Evidenz
vor dem Abbau](../../Modell/src/model.rs#L562-L571). Eine Übertragung
des Zahlenwerts auf die verteilte Debian-Linie wäre unbegründet.

### Beweis 4 · Kontrollrechnung bei gleicher Zahl erhaltener Kontakte

Könnte der Wegfall der Ausgänge allein aus der verbleibenden Anzahl
alter Kontakte folgen? Pro Start halten wir alle tatsächlich
erhaltenen neuen Kontakte und die hemmenden Kontakte fest.
Unter den 820 alten erregenden Kontakten wählen wir genau $m$
gleichverteilt ohne Zurücklegen, mit $m$ gleich der beobachteten
Anzahl erhaltener alter erregender Kontakte. Für jede erregende
Zelle ohne neuen Ausgang müssen die vier ursprünglichen Kontakte in
den $820-m$ entfernten liegen, damit sie am Ende ohne Ausgang bleibt.
Deren Vierergruppe fällt unter dieser Annahme mit Wahrscheinlichkeit

$$
p_0 = {\binom{820-m}{4}} / {\binom{820}{4}}.
$$

Mit $u$ erregenden Zellen ohne neuen Ausgang ist der Erwartungswert
$u p_0$. Dies folgt aus der Summe der Indikatorvariablen, auch wenn
deren Ereignisse abhängig sind. Die [Testrechnung](test_region_paths.py)
zählt für drei Zellen alle Teilmengen und jede Stichprobengröße nach.

Bei vier gemischten Teilen sind es je Start im Median **121,7**
erwartete gegenüber **160** beobachteten Zellen ohne Kernausgang.
Der Median der gepaarten Abweichungen ist +36,4. In allen 240
Sitzungen mit Umbau lag der Wert über dieser Kontrollrechnung.
Die verbleibenden Ausgänge sind also auf weniger Quellen konzentriert,
als diese gleichverteilte Auswahl erwarten lässt. Die Rechnung
konditioniert auf den eingetretenen Neubau. Sie ersetzt keinen
neuronalen Gegenversuch und liefert keinen Signifikanztest aus
240 unabhängigen Netzen.

### Was den Rückgang begrenzt

* Entfernt man am Ende rein rechnerisch alle neuen Kontakte, fallen
  bei vier Teilen im Median weitere **7.802** erreichbare Paare je
  Start weg. Neue Kontakte tragen einen beträchtlichen Teil der
  verbleibenden Wege. Ein echter Lauf ohne Wachstum hätte eine
  andere Vorgeschichte.
* Das Entfernen aller Kontakte mit Gewicht null ändert die
  Erreichbarkeitszahl in keinem der 288 Endgraphen. Bei Beschränkung
  auf rein erregende Zellen sind am Ende im Ring aus vier Teilen 1.933 von
  41.820 möglichen Paaren erreichbar. Wege über hemmende Zellen
  können an einer funktionalen Schaltung beteiligt sein.
* In allen 240 Sitzungen mit Umbau traten in den letzten fünf
  Fenstern noch mindestens 90 Motorimpulse pro Sitzung auf. Wenige
  Wege im Kern schließen also eine aktive Ausgabe nicht aus. Die
  archivierten Graphen enthalten keine ausreichende Information,
  um daraus die Qualität einer Handlung abzuleiten.

## Was zuerst zu prüfen ist

Im nächsten Versuch an identischen Bildfolgen die vorhandene
Abbauregel an und aus kreuzen mit erlaubter bzw. gesperrter
Neubildung. Dasselbe getrennt bei lokaler und verteilter Ein- und
Ausgabe. Die [Entwicklungseinstellungen](../../Modell/src/model/development_policy.rs)
sind ein Ansatzpunkt für die Messung. Ausgänge je Polarität,
wirksame Eingangsströme und den Erhalt der ersten Aufgabe vor
300 ms, nach 400 ms und nach längeren Abschnitten gleichzeitig
erfassen. Die Beibehaltung aller 1.024 Anfangskontakte ist kein
eigenständiges Forschungsziel. Ein kleineres Netz kann funktional
besser abschneiden.

## Nachrechnen

Alle Aufrufe erfolgen aus `research`. Die ersten drei benötigen nur
Python mit Standardbibliothek und das vorhandene Archiv. Für die
Grafik werden NumPy und Matplotlib benötigt.

```sh
python3 -B -S -m sensory_model.region_paths
python3 -B -S -m sensory_model.region_turnover
python3 -B -S -m unittest sensory_model.test_region_paths
lean +leanprover/lean4:v4.36.0 sensory_model/RegionPaths.lean
python3 -B -m sensory_organization.region_paths_figure
```

Die Berechnung verwendet die transitive Hülle. Eine unabhängige
Breitensuche prüft die Endgraphen aller 288 Sitzungen und sämtliche
4.096 gerichteten einfachen Graphen auf vier Zellen. Lean prüft
die mathematischen Sätze unter ihren Voraussetzungen. Die
Rust-Implementierung, die tatsächlichen Graphen und die physiologische
Deutung haben jeweils eigene Prüfschritte.
