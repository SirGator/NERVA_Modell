# Wenn der Cursor das Bild verändert

Ein [früherer Versuch](visual_limits.md) zeigte einen Verlust der
Bewegungswahl, sobald sich im Bild zusätzlich der Cursor bewegte.
Eine Vorstufe aus gewöhnlichen NERVA-Zellen kann die Elektrodenmuster
der ruhigen Aufnahme für alle **42 zurückgehaltenen Bilder** wiederherstellen. Dafür sieht sie vorher in jeder Ansicht drei andere
Zeichen. Die absolute Lage der Veränderung muss stabil bleiben.

![Gemessene Farbänderung beim fetten x, Vorhersage, Rest und ruhige Referenz](figures/foreground.svg)

## Was in den Aufnahmen steckt

Die zwei [Debian-Archive](../sensory_field/README.md) enthalten je
sieben Ansichten mit neun Buchstaben und einer Warteprobe. Wir
vergleichen die vorzeichenbehafteten RGB-Änderungen an allen
1280 × 800 Adressen. In jeder Ansicht ergibt die Differenz der
beiden Aufnahmen für alle neun Buchstaben dasselbe zusätzliche
Muster. An gleich vielen Stellen ändert sich jeder Kanal um +255
und −255. Je nach Ansicht sind insgesamt 380 bis 784 Stellen
betroffen. Das ist eine besonders regelmäßige Störung.

Die Differenz beider Aufnahmen dient allein der Auswertung. Das
[Netz](../examples/sensory_organization/foreground.rs) sieht zu
einem Zeitpunkt nur die Pixeländerungen **einer** Aufnahme.
Als Vorbereitung dienen drei Bilder h, r und y. Es erhält weder
Zeichennamen noch Grenzen eines Buchstabens oder eine Cursoradresse.
Wir messen i, m, c, x, w und g. Die 42 Beispiele sind sechs Zeichen
in sieben Ansichten einschließlich der reinen Verschiebung.
Sie stammen aus einem kleinen bekannten Bestand.

## Wie die Vorstufe funktioniert

Die [Verschaltung][engine] legt acht Zellen pro Pixel an. Berechnet
werden die im Versuch aktiven Adressen und ihr Nachbarring.
Unbeteiligte Stellen außerhalb dieses Rings können wegen der
Reichweite von einem Pixel keinen Effekt haben.

1. Pro Adresse lernen zwei Zellen, ob Helligkeit zu- oder abnimmt.
   Über `PairStdp` kann der gemeinsame Beginn einer Aufnahme die
   passenden Zellen bereits vor dem nächsten Pixelreiz aktivieren.
   Bei der gewählten Rate genügt eine starke Änderung. Auch seltene
   Einzelheiten können so in der Vorhersage landen.
2. Vier weitere Zellen geben eine erregende und eine hemmende Kopie
   je Vorzeichen weiter. Die eigene Vorhersage genügt. Sechs von
   acht Nachbarn desselben Vorzeichens können eine Lücke schließen.
3. Zwei Ausgangszellen integrieren die aktuelle Änderung und die
   vorhergesagte Gegenwirkung. Eine Vorhersage entspricht einer
   ganzen Kontraststufe von 255. Die festen Größen, der zeitliche
   Vorsprung und die lokale Nachbarschaft sind Strukturannahmen.
4. Die verbleibenden Spikes durchlaufen dieselben [Rezeptorfelder](../examples/generalization/retina.rs)
   und [128 Elektroden](../examples/generalization/electrodes.rs)
   wie die archivierten Aufnahmen. Exakt heißt, dass alle 24 aktiven
   Adressen der ruhigen Referenz stimmen. Zusätzlich prüfen wir
   schon davor jede aktive Pixeladresse samt Vorzeichen.

Die erste Schaltung nutzt einen gemeinsamen Impuls bei jeder
Bildänderung. Bei bewegtem Cursor gelingt das in 42/42 Bildern.
Ohne Nachbarwege stimmen 36/42, bei um einen Pixel versetzter
Vorbereitung 0/42. Bei ruhigem Cursor entfernt die Vorstufe Teile
des eigentlichen Zeichens. Auch hier bleiben 0/42 übrig.

## Wie die Überkorrektur verhindert wird

Zwei hinzugenommene Zellen empfangen Änderungen ab 48 Helligkeitsstufen
getrennt nach Vorzeichen. Jede feuert ab 16 passenden Pixeln.
Beide zusammen lösen den gemeinsamen Impuls aus. Die Wirkung dieser
Regel untersuchen wir auf **demselben trainierten Graphen** mit
beiden Aufnahmen. In der Kontrolle genügt jede der beiden Zellen
allein. Zeit und Stärke der folgenden Projektion bleiben unverändert.

| Vorstufe | Bewegter Cursor exakt / 42 | Ruhender Cursor exakt / 42 |
|---|---:|---:|
| Beide Vorzeichen nötig | 42 | 42 |
| Ein Vorzeichen genügt | 42 | 0 |
| Ohne Nachbarwege | 36 | 42 |
| Lernen aus | 0 | 42 |
| Ausgänge der Vorhersage getrennt | 0 | 42 |
| Nur ein Übungsbild h | 18 | 42 |
| Zwei Übungsbilder h, r | 36 | 42 |
| Ruhende und bewegte Aufnahmen abwechselnd geübt | 42 | 42 |
| Abwechselnd geübt, ein Vorzeichen genügt | 0 | 0 |

In diesen Aufnahmen ändern die ruhenden Zeichen ausschließlich
positive Werte. Die Bedingung für beide Vorzeichen trennt die beiden
Aufnahmesituationen hier besonders leicht. Das ist eine vorgegebene
Filtereigenschaft. Ob sie auch andere bewegte Objekte, farbige
Oberflächen oder andere Hintergründe verträgt, bleibt offen.
Die Bilder mit bewegtem Cursor dienen auch zur lokalen Gewöhnung
in jeder Prüfansicht. Die Ergebnisse setzen diese Eingewöhnung
voraus. Erst der nachfolgende Versuch untersucht Bewegungsantworten.

## Reproduktion

[Erste 133 Schaltungen](results/contrast.json.gz) ·
[Ergebnisse](results/contrast-estimates.json.gz) ·
[119 Schaltungen mit getrennten Vorzeichen](results/polar.json.gz) ·
[Ergebnisse](results/polar-estimates.json.gz) ·
[Prüfer](audit_foreground.py)

Die Nachrechnung rekonstruiert aus den ursprünglichen RGB-Änderungen
5.200.578 Spikes, 285.117 Gewichtsänderungen und 280.126 Endgewichte.
Sie bildet auch die räumlichen Felder und die Wahl der 24 aktiven
Elektroden nach. Aus `research` ausführen. Für neue Simulationen
verwenden die Module `foreground` und `signed_onset` denselben
[Befehlsaufbau](COMPETITION_PLAN.md) mit jeweils eigenem Zielordner.

~~~sh
export OPENBLAS_NUM_THREADS=1
p=sensory_organization/results
python3 -B -m sensory_organization.audit_foreground "$p/contrast.json.gz" "$p/contrast-estimates.json.gz"
python3 -B -m sensory_organization.audit_foreground "$p/polar.json.gz" "$p/polar-estimates.json.gz"
python3 -B -m sensory_organization.foreground_figure
~~~

[engine]: https://github.com/SirGator/NERVA_Modell/blob/6094fc709e0f7d532131705139853d12c65526a3/research/examples/sensory_organization/foreground/graph.rs
