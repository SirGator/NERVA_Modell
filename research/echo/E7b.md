# E7b · Vorhersage der sensorischen Wirkung

Festlegung vor den E7-Terminalaufnahmen. Die motorische Reproduktion
in [E7](E7.md) könnte auch ohne jede Kenntnis der Wirkung gelingen.
Wir ergänzen die Vorhersage der nächsten sichtbaren Veränderung in
einem getrennten Nachlauf aus demselben motorischen Lernstand.

## Anordnung

Das eingefrorene E7-Netz verarbeitet wieder die vollständigen Bilder.
Es erzeugt die Tasten selbst und führt die vorige motorische Wahl
intern zurück. Jede Wahl muss mit dem realen Lauf übereinstimmen.
Es gibt pro Fenster nur die zwei Vollbilder, keinen Tasten-, Aufgaben-
oder Phaseneingang. Der Prozess gibt die Prognose aus, bevor das
Labor ihm die nächste Bildbeobachtung sendet. Der Nachlauf greift
nicht in die VM ein.

Ein nachgeschaltetes NERVA-Netz erhält dieselbe motorische Wahl
und die aktiven Kanäle derselben Netzhaut. Es hat einen eigenen
Simulationszustand mit derselben lokalen Wachstumsregel. Eine feste
Beobachtungsleitung verbindet jeden der 1.152 Sensorkanäle mit einer
analogen Vorhersagezelle. Aus der motorischen Vorgeschichte können
Verbindungen zu diesen Zellen wachsen. Die Prognosen werden an
keinen Motor weitergereicht. Der gemeinsame Speicherstand enthält
Motorik, letzte Wahl, Wirkungsnetz und beide Modelluhren.

* Die Abstände der motorischen Rückmeldungen betragen 50 ms.
  Wie in E6d hat jede zusätzliche Zelle einen starken Eingang mit
  Gewicht 0,92 und zwei schwache mit 0,84 aus drei verschiedenen
  zufälligen Aktionskopien. Laufzeit 10 µs am starken Eingang. An
  den schwachen Eingängen 49.410 µs, damit die zurückliegende
  Aktion 600 µs vor der aktuellen ankommen kann. Die Schaltung kennt
  keine Bedeutung einer Taste. Diese Taktabstimmung ist vorgegeben.
* An jedem Zeitschritt trifft die Sensorkopie der sichtbaren Folge
  nach 8.000 µs ein. Angelegte Vorhersageleitungen benötigen 7.500 µs.
  Die Prüfung des Potenzials erfolgt nach 7.510 µs und damit vor der
  Beobachtung. Die Abstände bis zur Bestätigung betragen 500 oder
  510 µs. Es gilt dasselbe Fenster von 800 µs wie in E7.
  Das Netz sieht auch die Effekte der einzelnen Buchstaben, Ruhe
  und Anfangsreize. Es erhält kein besonderes Signal für Enter.
* Je Gast lernen wir an den zwei ersten Verzeichnissen in der
  Originalreihenfolge, also Heimatordner und /usr. Die 96 Fenster
  enthalten vier Ausführungen je Kombination. Neustart mit eingefrorenem
  Zustand vor dem dritten Verzeichnis /var mit 48 Fenstern. Aus
  demselben Zustand gesonderte Prüfung des Heimatordners und von
  /usr als bekannte Ansichten. Keine Wahl nach Treffern.
* Primär 4.096 zusätzliche Zellen bei Verdrahtung 91, außerdem
  256, 1.024 und 16.384 bei gleicher Verdrahtung. Vergleich ohne
  Zusatzpopulation, mit Blockade ihrer gewachsenen Ausgänge nach
  der Übung, mit zu kurzer Leitungslaufzeit (10 µs statt 49.410 µs)
  und ohne Wirkungsübung. Auch bei abweichenden Vorhersagen muss
  die motorische Wahl identisch bleiben. Eine unterbrochene
  Verarbeitung soll nach dem Laden dieselben Ergebnisse liefern.

## Unabhängige Auswertung

Nur außerhalb der Schaltung ordnen wir die nach Enter aktiven
80 Kanäle den vier Eingaben je Block zu. Die Summe der prognostizierten
Potenziale auf den tatsächlich aktiven Kanälen muss größer sein als
auf den drei alternativen Ausgaben desselben Blocks. Gleichstand zählt
nicht. Eine unveränderliche Prognose kann höchstens einmal pro Block
streng gewinnen. Zusätzliche Auswertungen betreffen die Rangfolge
gegen die jeweils andere Gruppe aus gültigen bzw. ungültigen Eingaben,
die Überlappung der 80 stärksten Kanäle bei fairer Behandlung von
Gleichständen und alle 24 möglichen Neuordnungen eines Blocks.

Ein positives Transfersignal für das Primärnetz verlangt pro Gast in
beiden Blöcken von /var mindestens drei von vier strikten Treffern
und jeweils mehr als die vier Kontrollen. Vorhersagen zu identischen
Ausgaben und dieselben wiederholten Befehle sind keine unabhängigen
Proben. Dies prüft die Ähnlichkeit einer räumlichen Veränderung mit
dem vorhergesagten Muster. Eine korrekte Vorhersage von Dateinamen,
Fehlererkennung oder die Auswahl eines Befehls nach einem sprachlich
beschriebenen Ziel sind gesonderte Aufgaben.

## Ergebnisse vom 12. Dezember 2026

**Das vorab festgelegte Kriterium für `/var` ist in beiden Gästen
erfüllt.** Mit 4.096 Zusatzzellen traf die Prognose in 7711 in
beiden Blöcken dreimal von vier, in 7713 jeweils viermal von vier.
Jede der vier Kontrollen erreichte höchstens einen Treffer pro Block.
Die Prognose für dieselbe Eingabe blieb über alle Verzeichnisse
identisch. Das Ergebnis belegt, dass ein aus der Tastenfolge
abgeleitetes Muster die beobachteten Folgen im dritten Verzeichnis
häufig richtig zuordnet. Ob das Netz Änderungen des Verzeichnisinhalts
vorhersagen kann, bleibt offen.

### Treffer je Ansicht

Die bekannten Ansichten und `/var` wurden getrennt aus demselben
eingefrorenen Lernstand geprüft. Jede Zelle der Tabelle gibt die
strikten Treffer von acht an. In Klammern stehen die beiden einzelnen
Viererblöcke der Übertragungsprüfung. Alle Blöcke waren vollständig.

| Zusatzzellen des Vorhersagenetzes | 7711 Home | 7711 /usr | 7711 /var | 7713 Home | 7713 /usr | 7713 /var |
|---|---:|---:|---:|---:|---:|---:|
| 0 | 2 | 2 | 2 (1+1) | 2 | 2 | 2 (1+1) |
| 256 | 4 | 2 | 2 (1+1) | 4 | 2 | 2 (1+1) |
| 1.024 | 6 | 4 | 4 (2+2) | 4 | 2 | 2 (1+1) |
| **4.096** | **8** | **4** | **6 (3+3)** | **8** | **6** | **8 (4+4)** |
| 16.384 | 8 | 6 | 8 (4+4) | 8 | 6 | 8 (4+4) |
| 4.096, Ausgänge blockiert | 2 | 2 | 2 (1+1) | 2 | 2 | 2 (1+1) |
| 4.096, kurze Laufzeit | 2 | 2 | 2 (1+1) | 2 | 2 | 2 (1+1) |
| 4.096, ohne Wirkungsübung | 0 | 0 | 0 (0+0) | 0 | 0 | 0 (0+0) |

Ohne Wirkungsübung lagen alle vier Summen stets bei null. Diese
Gleichstände ergaben keine Treffer. In allen übrigen Varianten gab
es keinen Gleichstand des richtigen Ziels an der Spitze. Die drei
Kontrollen ohne Zusatzpopulation, mit Blockade ihrer Ausgänge und
mit kurzer Laufzeit lieferten je Gast in jeder Testzeile exakt
dieselben Prognosewerte. Die größte Variante traf in `/var` bei
beiden Gästen durchgehend. Die zwei Gäste und eine einzige
Verdrahtung erlauben keine Aussage über eine allgemeine Mindestgröße.

### Welche Wirkungen wurden verwechselt?

Die Zeilen benennen die tatsächlich abgeschickte Eingabe. In den
vier mittleren Spalten steht die Summe ihrer Prognose über die
80 aktiven Kanäle der jeweiligen möglichen Antwort in `/var`.
Der Abstand ist die Summe für die tatsächliche Wirkung abzüglich
des größten konkurrierenden Werts. Die Auswertung vergleicht die
exakten Summen. Die Tabelle rundet erst danach.

| Gast | Eingabe | ls | pwd | zq | vjk | Abstand |
|---:|---|---:|---:|---:|---:|---:|
| 7711 | ls | 124,13 | 95,21 | **150,28** | 150,27 | −26,15 |
| 7711 | pwd | 91,34 | **183,10** | 154,04 | 155,52 | +27,58 |
| 7711 | zq | 69,68 | 103,50 | **225,72** | 220,64 | +5,08 |
| 7711 | vjk | 121,45 | 167,63 | 381,98 | **383,74** | +1,76 |
| 7713 | ls | **136,75** | 96,03 | 131,94 | 128,62 | +4,81 |
| 7713 | pwd | 83,75 | **162,01** | 145,24 | 146,92 | +15,09 |
| 7713 | zq | 83,23 | 108,72 | **224,67** | 219,46 | +5,21 |
| 7713 | vjk | 97,26 | 144,32 | 258,89 | **260,25** | +1,36 |

Damit ordnete die Auswertung die Prognose von `ls` in 7711 zweimal
der Wirkung von `zq` zu. In `/usr` war in beiden Gästen die
Wirkung von `zq` bei der Vorhersage für `vjk` vorn. In 7711 kam
dort die Verwechslung von `ls` mit `vjk` hinzu. Im Heimatordner
trafen alle vier Zuordnungen in beiden Gästen.

Pro Gast, Variante und Verzeichnis waren Prognose und aktive
Kanäle je Eingabe in beiden Wiederholungen identisch. Nur die
Reihenfolge der Eingaben änderte sich. Bei allen 24 bijektiven
Zuordnungen der vier Prognosen zu den vier Zielbildern eines
`/var`-Blocks erreichten in 7711 jeweils zwei Zuordnungen mindestens
drei Treffer, in 7713 jeweils eine Zuordnung vier Treffer. Für
null bis vier Treffer waren die Anzahlen 8, 10, 4, 2, 0 bzw.
9, 8, 6, 0, 1. Diese Zählung enthält die Originalzuordnung.
Sie beschreibt dieselben vier Messungen. Die Wiederholungen liefern
keine unabhängigen Stichproben.

### Gruppen und räumliche Überlappung

Ein Gruppentreffer verlangt, dass die tatsächliche Wirkung beide
Alternativen der jeweils anderen Gruppe strikt übertrifft. Die
Gruppen sind `ls` und `pwd` sowie `zq` und `vjk`. Diese Einteilung
ist nur der externen Bewertung bekannt. Für die Überlappung zählen
wir, wie viele der 80 stärksten Prognosekanäle tatsächlich aktiv
waren. Bei einem Gleichstand an der Auswahlgrenze wird jeder dort
liegende Kanal mit demselben Anteil der verbleibenden Plätze gewertet.
Der Vergleichswert für gleichförmige Auswahl ist 80² / 1.152 = 5,56.

| Variante | 7711 Gruppe von 8 | 7713 Gruppe von 8 | 7711 mittlere Überlappung in /var | 7713 mittlere Überlappung in /var |
|---|---:|---:|---:|---:|
| 0 | 4 | 4 | 46,08 | 44,00 |
| 256 | 4 | 4 | 43,75 | 42,97 |
| 1.024 | 4 | 4 | 46,15 | 44,88 |
| **4.096** | **6** | **8** | **42,38** | **42,60** |
| 16.384 | 8 | 8 | 42,75 | 42,75 |
| Blockade oder kurze Laufzeit | 4 | 4 | 46,08 | 44,00 |
| Ohne Wirkungsübung | 0 | 0 | 5,56 | 5,56 |

Die mittlere Überlappung des Primärnetzes lag in beiden Fällen
unter derjenigen ohne Zusatzpopulation. Die beiden Maße beantworten
verschiedene Fragen. Eine für viele Eingaben ähnliche Prognose kann
viele gemeinsame Kanäle treffen und zugleich die vier Folgen schlecht
auseinanderhalten. In 7711 entfielen zwei der sechs Gruppentreffer
auf gültige Eingaben und vier auf ungültige. In 7713 waren es jeweils
vier. Eine Erkennung von Fehlermeldungen ist daraus nicht ableitbar.

Für jede Eingabe ergab sich in allen drei Verzeichnissen pro Netz
derselbe Vektor aus 1.152 Vorhersagewerten. Die tatsächlich aktiven
Kanäle der beobachteten Wirkungen überschnitten sich dagegen
unterschiedlich stark. Die Werte waren in beiden Gästen gleich.

| Eingabe | Home und /usr | Home und /var | /usr und /var |
|---|---:|---:|---:|
| ls | 28 | 31 | 29 |
| pwd | 38 | 37 | 76 |
| zq | 53 | 53 | 79 |
| vjk | 50 | 50 | 80 |

Gerade bei `ls` änderte sich das räumliche Muster deutlich. Drei
der vier Wirkungen in `/var` teilten mindestens 76 von 80 Kanälen
mit der bereits gesehenen Wirkung in `/usr`. Entsprechend eng ist
die Aussage über Übertragung auf unbekannte Bilder.

### Kontrolle der Ausführung und des Lernens

Das [Vorhersagenetz](../examples/echo/effect.rs) mit 4.096 Zusatzzellen
hat insgesamt 6.427 Zellen. Die 5.302 Zellen für die eingefrorene
Motorik kommen separat hinzu. In beiden Gästen entstanden 1.045
direkte Verbindungen und 11.109 bzw. 10.779 Verbindungen aus
Zusatzzellen. Zusammen mit den festen Leitungen ergaben sich
25.594 bzw. 25.264 Synapsen des Vorhersagenetzes. Die Variante mit
kurzer Laufzeit bildete keine Ausgänge aus den Zusatzzellen.

Der [Nachlauf](effect.py) prüfte die beiden vollen RGB-Bilder,
Sensoraktivität, Spikezeiten, sämtliche Motorpotenziale, Auswahl und
Aktionskopien gegen die Aufnahme. Beim erneuten Zeigen bekannter
Ansichten verschob sich lediglich der absolute Zeitpunkt der
Motorfenster. Eine eigene Rechnung rekonstruierte die gerichteten
Eingänge und die lokalen Änderungen der Gewichte. Alle 1.152
Prognosewerte jeder Zeile stimmten vor dem Absenden des nächsten
Bildpaars exakt überein. Das Auslesen lag in Modellzeit 490 µs vor
dem nächsten sensorischen Eingang. Der Python-Prozess wartete für
jede Zeile auf die vollständige Ausgabe des Rust-Prozesses.

Für alle sechs lernenden Varianten je Gast wurde die Verarbeitung
zusätzlich nach Schritt 19 innerhalb eines Versuchs unterbrochen.
Die neu geladenen Läufe reproduzierten alle 96 Fenster und den
gemeinsam gespeicherten Endzustand bytegenau. Die Blockade benutzte
denselben Endzustand wie das Primärnetz. Die ungeübte Kontrolle
startete je Verzeichnis mit neuem Vorhersagenetz bei derselben
eingefrorenen Motorik.

## Reproduktion unter Linux

Ab `NERVA_Modell/research` mit Python ab 3.10, Pillow und den
Abhängigkeiten des E7-Labors. `LAB` enthält die privaten E7-Aufnahmen
`7711-normal` und `7713-reverse` mit den zugehörigen Bildarchiven,
Protokollen und Modellständen sowie die gesicherten Programme
`echo` für die Aufnahme und `echo-effect` für den Nachlauf. Die
folgenden Befehle arbeiten vollständig offline. Für eine neue
Berechnung muss `OUT` ein frischer Ausgabeordner sein.

```bash
LAB=../../Messungen/Symbolerwerb/07
OUT="$LAB/effects-replay"
python3 -B -m unittest echo.effect_test echo.effect_score_test
python3 -B -m echo.effect "$LAB" "$OUT" --both --jobs 2
python3 -B -m echo.effect "$LAB" "$OUT" --both --check
```

Für die reine Nachprüfung der bestehenden Ergebnisse genügt
`python3 -B -m echo.effect "$LAB" "$LAB/effects" --both --check`.
Ohne `--both` bezeichnen die beiden Verzeichnisse eine einzelne
Gastaufnahme und deren Ausgabe. Separate Programmpfade lassen sich
über `--motor-binary` und `--binary` angeben. Der Quellstand des
Rust-Beispiels lässt sich mit `cargo build --locked --release --example echo`
bauen. Die gespeicherten Prüfsummen identifizieren die verwendeten
Programme.

In jedem Gastordner liegen die gemeinsamen Modellstände einschließlich
des Zwischenstands, die komprimierten Rohdaten je Variante sowie
`results.json` mit allen Einzelbewertungen und Prüfsummen.
`comparison.json` enthält den Vergleich beider Gäste. Die
[Bewertungsroutine](effect_score.py) weist unvollständige Viererblöcke
ausdrücklich aus. Die Option `--check` liest die Rohdaten erneut,
prüft Modelluhren, Eingaben, Gewichte und Ausgaben und liefert
zusätzlich die Vergleiche der Vorhersagevektoren und Sensormengen.
Die Laufzeitstempel des Hostsystems ändern sich bei einer Wiederholung.
