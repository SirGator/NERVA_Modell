# LR-0079 · Was bleibt von A, wenn das Netz B erwirbt?

**Der gemeinsame Nachweis für bessere Trennung und stabilen Erwerb
fehlt.** Eine Verstärkung lokaler Hemmung verfehlte den angestrebten
Trenngewinn in beiden Serien. Ein später einsetzender Schutz von
Gewichten verbesserte die Trennung auf neuen Netzstarts deutlich.
Ob dadurch dieselben Zellen A behalten und andere B neu erwerben,
blieb offen. Alle untersuchten Einstellungen bleiben Versuchsparameter.

[Reproduktion und Daten](README.md) · [Primärplan](PLAN.md) ·
[Schutzzeitpunkt](TIMING.md) · [Weitere Kontrollen](CHECKS.md) ·
[Beweise und Grenzen](https://github.com/SirGator/NERVA_Math/blob/main/research/investigations/LR-0079.md)

## Messung

A und B sind zwei zeitliche Reihenfolgen derselben beiden Pulse.
Die Richtung von A wechselt mit dem Netzstart. In 32-ms-Fenstern
folgen 16 A, zwei Leerfenster, 16 B, acht Leerfenster und acht Störungen
mit simultanen Impulsen. Getrennte Kopien liefern die Prüfantworten.
Eine Zelle zählt pro Richtung höchstens einmal. Die 64 Eingangsorte
sind ausgeschlossen. Gemessen wird externe Unterscheidbarkeit im
restlichen Gewebe. Eine interne Auslese durch weitere Zellen oder ein
erlerntes Verhalten ist damit noch offen.

Für zwei aktive Antwortmengen ist S der Anteil der ausschließlich auf
eine Richtung reagierenden Zellen an der Vereinigung. Bei ein- oder
beidseitiger Stille zählt S als null. Der rohe Jaccard-Quotient bleibt
bei leerer Vereinigung undefiniert. Ein höherer Wert von S kann durch
Verlust gemeinsamer Antworten entstehen. Deswegen werden zusätzlich
Kennungen verfolgt.

* Für A muss eine zu Beginn beidseits stille Zelle nach A sowie
  unmittelbar vor B nur auf A ansprechen. Für B muss eine bis
  einschließlich dieser drei Proben stille Zelle nach B nur auf B
  ansprechen.
* Mindestens eine solche Zelle **je Richtung** muss ihre Selektivität
  nach B, nach Ruhe, nach Störung und beim Ausfall jedes vierten
  Eingangs behalten. Innerhalb des B-Blocks fehlen Zwischenproben.
  Veränderungen mit anschließender Erholung bleiben möglich.
* Zwei Serien mit je acht Netzstarts und vier Eingangsbelegungen
  ergeben pro Bedingung 32 gepaarte Sitzungen. Für 95-%-Intervalle
  werden beide Achsen 4000-mal getrennt gezogen, bei gleichem Zug
  über die Arme. Einzelne Zellen und Zeitfenster sind abhängige Daten.
  Alle Zahlenpaare geben die beiden Serien getrennt wieder.

## PS-01 und PS-03 · Größe und Ähnlichkeit

| Zellen | Gemeinsame Eingänge | S mit lokaler Hemmung | Robust A und B je 32 |
|---:|---:|---:|---:|
| 128 | 0 | 0,174 / 0,153 | 1 / 1 |
| 256 | 0 | 0,336 / 0,334 | 16 / 8 |
| 512 | 0 | 0,347 / 0,350 | 10 / 17 |
| 256 | 16 | 0,363 / 0,388 | 10 / 8 |
| 256 | 24 | 0,295 / 0,329 | 7 / 6 |
| 256 | 32 | 0 / 0 | 0 / 0 |

Mit N verändern sich Dichte und Eingangsanteil. Bei 32 gemeinsamen
Eingängen sind die physikalischen Impulsfolgen identisch. Dazwischen
kann ein geteilter Anschluss beim zweiten Impuls noch refraktär sein.
Die gleiche Anzahl vorgegebener Impulse garantiert keine gleiche Zahl
wirksamer Entladungen. Die [vollständige Matrix](results/summary.csv)
enthält beide Hemmstärken. Der [strenge Vergleich](results/checks/strict.csv)
verlangt Aktivität in beiden Richtungen auch in den Vorproben. Unterschiede
zum gemeinsamen Erfolg betreffen nur 512 Zellen bei geteilten Eingängen.

## PS-02 und PS-05 · Hemmung, Ruhe und Ausfall

Bei 256 Zellen und getrennten Eingängen erhielten bestehende hemmende
Kontakte zwischen Nichtanschlüssen bis Abstand 0,9 den Betrag 0,84
statt 0,48. Die Zufallskontrolle verstärkte gleich viele hemmende
Kontakte. Die tatsächliche Zahl der Zustellungen kann sich unterscheiden.
Die Vorlage gibt keine funktionale Region vor.

| Arm | S nach Störung | Robuste neue A-Zellen / alle neuen A-Zellen | Robust A und B je 32 |
|---|---:|---:|---:|
| Standard mit STDP | 0,3291 / 0,3349 | 34/348 und 38/405 | 16 / 6 |
| Lokale Hemmung | 0,3357 / 0,3336 | 38/338 und 34/393 | 16 / 8 |
| Zufällige Verstärkung | 0,3336 / 0,3560 | 36/318 und 35/374 | 17 / 6 |
| Von Eingängen nach innen | 0,343 / 0,322 | 30/310 und 21/376 | 15 / 6 |
| Von innen zu Eingängen | 0,326 / 0,337 | 35/348 und 37/406 | 16 / 6 |
| Lokale kurzzeitplastische Hemmung | 0,322 / 0,339 | 36/345 und 31/394 | 17 / 7 |
| Lokale Hemmung und A/A | 0,3475 / 0,3171 | 45/338 und 48/393 | 5 / 4 |
| Lokale Hemmung, eingefroren | 0,5006 / 0,5315 | kein A-Erwerb | 0 / 0 |

Der primäre Effekt auf S beträgt +0,0065 [−0,0088 bis +0,0241]
und −0,0013 [−0,0134 bis +0,0133]. Gefordert waren mindestens
+0,03 mit positiver Untergrenze je Serie. Gegenüber der eigenen
Ausgangsprobe fiel S unter lokaler Hemmung um 0,166 und 0,199.
Die untere Intervallgrenze für den Unterschied beim A-Erhalt blieb
in beiden Serien über −5 Prozentpunkten. Ein verlässlicher Vorteil
beim gemeinsamen Erwerb gegenüber der Zufallskontrolle fehlt. Nur
in der ersten Serie war die Untergrenze gegenüber A/A positiv.
Auch ein unveränderter Reiz kann mit der Zeit zu neuen Antworten führen.
[Alle Kontraste](results/effects.csv) · [Entscheidung](results/gates.json)

Die veränderten Antworten sind nur in 17 und 16 der 32 Paarungen
reine Teilmengen der Standardantworten. Bei den übrigen Paarungen
kommen auch neue Zellen hinzu. Ein mathematisches Modell reiner
Unterdrückung beschreibt folglich nur einen Teil der Beobachtungen.
Langfristige inhibitorische STDP wurde hier nicht eingeführt.

## PS-04 · Dritte Erfahrung

Der dritte Block verwendet eine neue Aufteilung derselben Eingänge.
Die zusätzliche A/B/A-Kontrolle teilt die gesamte Vorgeschichte mit
A/B/C bis einschließlich der ersten C/D-Probe. Ein gemeinsamer Erfolg
verlangt weiterhin die bisherigen A- und B-Kennungen sowie eine neue,
davon getrennte C-Kennung, die vor C weder auf C noch D reagierte.
Der Standard erreichte bei A/B/C 13 und 3 gegenüber 10 und 6 bei
A/B/A, lokale Hemmung 12 und 5 gegenüber 8 und 4 von jeweils 32.
Die [gepaarten Intervalle](results/checks/effects.csv) schließen null
ein. Die zusätzliche C-Rekrutierung allein belegt keinen dauerhaften
Erhalt dreier Erfahrungen. Die Nachprüfung nutzt dieselben Netzstarts.

## PS-06 · Frühere Referenzen

Bei 36 Sitzungen aus LR-0077 und 64 aus LR-0078 stimmten alle 1400
Richtungsmasken aus sieben Prüfzeitpunkten mit dem Archiv überein.
Diese 100 Sitzungen zählen nur zur Regressionsprüfung. Der [historische
Vergleich](../stationary/README.md) trennt sie von den Aufträgen mit
ursprünglich beweglichen Zellen.

## Zeitskalen und Konkurrenz

Bei lokaler Begrenzung der Gewichtssumme ohne Energiedeckel stieg S
von 0,291 / 0,253 auf 0,369 / 0,370. Der gemeinsame Erfolg fiel
von 17 / 11 auf 7 / 9. Bei halbierten STDP-Schritten waren es 5 / 2,
bei verdoppelten 8 / 12. Zwei homöostatische Uhren von 32 und 128 ms
ergaben 5 / 5 bzw. 7 / 4. Bei Eintrittsgewicht 0,1 brachten eine
langsamere Bestätigung, eine seltenere Strukturfreigabe und beides
zusammen 8 / 6, 11 / 9 und 11 / 7. Diese Vergleiche sind explorativ.

Im Hauptversuch erreichte ein Schutz nach zwei lokalen Bestätigungen
für 16 Fenster S von 0,513 / 0,555 bei nur 0 / 1 robusten Sitzungen.
In der [getrennten Zeitstudie](results/timing/gates.json) erhöhte die
vorab gewählte Schwelle von acht Bestätigungen S gegenüber ungeschütztem
Lernen um 0,156 / 0,169. Der gemeinsame Erfolg sank von 9 / 13 auf 5 / 6.
Die dort explorativ auffällige Schwelle von 16 entspricht genau der
Länge des ersten Blocks. Daher folgte ein neuer, unabhängiger Vergleich.

| 16 Bestätigungen und 16 Schutzfenster | ΔS zum jeweiligen Standard mit 95-%-Intervall | Robust mit / ohne Schutz je 32 |
|---|---:|---:|
| Durchgehend, Serie 1 | +0,0879 [0,0525 bis 0,1250] | 9 / 8 |
| Durchgehend, Serie 2 | +0,1284 [0,0765 bis 0,1752] | 19 / 17 |
| Pause nach acht A, Serie 1 | +0,0273 [−0,0041 bis 0,0569] | 10 / 8 |
| Pause nach acht A, Serie 2 | +0,0670 [0,0363 bis 0,0985] | 18 / 18 |

Bei gleicher Gesamtzahl an Reiz- und Leerfenstern fiel der Trennvorteil
mit früher Pause in beiden Serien kleiner aus. Die Intervalle der
gemeinsamen Erfolgsdifferenz zum Standard schließen in allen vier Fällen
null ein. [Kein Zeitplan erfüllt die gesamten Kriterien.](results/checks/gates.json)

## Leitungszeiten und Ressourcen

Die folgende Tabelle zählt die Quanten der ersten 50 Fenster **aller**
Sitzungen geteilt durch die Zahl robuster Sitzungen. Bei null Erfolgen
bleibt der Quotient undefiniert. Der Suchradius begrenzt Kandidaten
für neue Kontakte. Er beschreibt keine feste Pfadlänge. Die veränderliche
Leitung ist schon vor B aktiv.

| Radius bei Nachschub 29 | Zeit | Robust je 32 | Quanten je Erfolg |
|---|---|---:|---:|
| 0,9 | fest | 11 / 9 | 964617 / 1189343 |
| 0,9 | adaptiv | 14 / 12 | 702686 / 827343 |
| 2,4 | fest | 11 / 8 | 984478 / 1347814 |
| 2,4 | adaptiv | 10 / 11 | 1137900 / 989119 |

Bei Nachschub 20 lagen die vier Varianten bei zwei bis vier Erfolgen
je 32. Die Daten erlauben keine allgemeine Rangordnung von kurzen
und langen Wegen. Eine globale Suche nach den günstigsten Wegen fand
nicht statt. Verfügbare Quanten, tatsächliche Ausgaben, Fehlbedarf,
Anzahl und Änderungen der Synapsen sind separat erfasst.

## Nächster Versuch

Bei neuen Netzstarts die lokale Verstärkung während des Lernens und
auf den abschließenden Prüfkopien unabhängig ein- und ausschalten.
Damit lassen sich eine akute Auslesewirkung und die Wirkung der
vorherigen Entwicklung trennen. Nach jedem B-Fenster auf Kopien den
ersten A-Verlust als Stille, gemeinsame oder umgekehrte Antwort erfassen.
Zufällige Verstärkung, A/A und Einfrieren sowie die gemeinsamen Kriterien
aus dem Hauptplan beibehalten. Diese Hypothese ist ungeprüft.
