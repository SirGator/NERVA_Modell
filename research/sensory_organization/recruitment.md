# Wie stark beeinflusst die innere Verschaltung den Lernversuch?

In der [vorigen Serie](priming.md) erreichte das ungeteilte Netz
77,1 % Wechsel mit wenig verzögerter Aktivität. Hier testen wir die
gleiche Einstellung (`nominal`) an acht weiteren Starts 29018 bis
29025 sowie eine Gegenprobe ohne wirksame innere Verbindungen.
Alle 5.760 rekurrenten Kontakte bleiben angelegt. In `no_inner` haben
sie Gewicht null und können während der Übung nicht lernen.

## Der motorische Lernweg allein trägt schon viel

| Bedingung | Erstes Paar vor dem Weiterlernen | Erstes Paar am Ende | Zweites Paar am Ende | Beide Paare im Mittel | Späte innere Spikes je Bild |
|---|---:|---:|---:|---:|---:|
| Unverändert | 86,5 | 68,2 | 69,8 | 69,0 | 1,2 |
| Ohne Vorimpuls | 70,8 | 32,3 | 8,3 | 20,3 | 1,2 |
| Innere Gewichte null | 86,5 | 70,3 | 70,3 | 70,3 | 0,0 |
| Alle Gewichte fest | 0 | 0 | 0 | 0 | 0,2 |
| Motorische Gewichte fest | 0 | 0 | 0 | 0 | 1,2 |
| Innere Gewichte fest | 86,5 | 69,8 | 69,8 | 69,8 | 0,2 |

Alle Wechsel betreffen neue Darstellungen und sind in Prozent
angegeben. Die letzten beiden Spalten beziehen sich auf den Zustand
nach beiden Übungen. Ein später Spike liegt nach 351 µs. Bei den hier
gleichzeitigen Elektrodenimpulsen kommt nach diesem Zeitpunkt kein
direkter visueller Eingang mehr an. Jede innere Zelle feuert höchstens
einmal pro Bild. Diese zeitliche Zuordnung gilt nur für die synchrone
Prüfung.

## Stärkere innere Kontakte

Pro Zeile ändern sich die anfänglichen inneren Gewichte. Die Spalten
variieren weitere Gewichte und die Lernregel, wie in den
[Versuchsbedingungen](recruitment.py) festgehalten. Jeder Wert ist
der Anteil gelungener Wechsel über **beide** Paare am Ende.

| Inneres Gewicht | same | modest | decay | strong | quiet |
|---|---:|---:|---:|---:|---:|
| 0,140 | 46,4 | 55,7 | 62,2 | 63,3 | 66,7 |
| 0,160 | 35,7 | 49,0 | 54,4 | 54,2 | 54,4 |
| 0,180 | 6,8 | 10,7 | 25,3 | 18,5 | 27,9 |
| 0,200 | 0,0 | 0,0 | 2,3 | 0,8 | 2,3 |

Mit zunehmender Anregung brechen die Wechsel ein. Bei `same200`
feuern im Mittel 357,3 von 480 inneren Zellen. Bei 99,0 % der
Einzelwahlen liegt ein Gleichstand vor. Das ist ein anderer
Fehlermodus als bei fehlender motorischer Plastizität, wo alle
Antworten ausbleiben.

## Auswahl für den offenen Architekturvergleich

Wir setzen als Arbeitspunkt `decay140` ein. Hier bleibt sowohl
Verstärkung als auch Abschwächung möglich. Die ersten Wechsel
gelingen zu 82,3 %, nach dem Weiterlernen noch zu 51,0 %.
48,4 % aller Fälle sind vor und nach dem Weiterlernen richtig.
Beim zweiten Paar gelingen 73,4 %. Im Mittel feuern 17,2 innere
Zellen erst nach der direkten Eingangswelle. Das lässt Raum für
Verbesserungen und Verluste an beiden Paaren. Die stärkste
Trefferquote allein würde die schwach rekurrente Schaltung
bevorzugen. Im Vergleich bleibt eine bei sonst gleichen Parametern
innerlich stumm geschaltete Variante enthalten.

Diese Wahl ist explorativ. Ein Vorteil in der Aufteilung muss sich
später bei neuen Starts und gleicher Lernregel zeigen. Bei schwächerem
Neulernen bleibt offen, ob eine scheinbar höhere Stabilität lediglich
weniger Änderung widerspiegelt.

[Einzelantworten](results/recruitment.json.gz) · [Messgrößen](measures.py)

Die 1.664 Netzläufe mit sechs parallelen Prozessen benötigten
130,32 Sekunden Wandzeit und 768,83 CPU-Sekunden der Kindprozesse.
Der höchste Speicherwert eines Kindprozesses betrug 39.264 KiB.
Für eine Wiederholung gehört die native Schaltung zum Stand `fd93745`.

~~~sh
python3 -B -m sensory_organization.recruitment sensory_organization/results/recruitment.json.gz
python3 -B -m sensory_organization.measures sensory_organization/results/recruitment.json.gz
~~~
