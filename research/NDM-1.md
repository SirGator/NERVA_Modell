# LR-0086 · Verändert Erfahrung die nächste Handlung?

**Ja, unter den kontrollierten Bedingungen des Rasterversuchs.** Wenn
eine zuvor verlässliche Wirkung ausblieb, gab das lernende Gewebe
seltener einen blockierten Befehl aus. Auch bei gleich vielen
veränderten Pixeln beeinflusste eine unerwartete Wirkung die Wahl.
Im isolierten Debian-Gast wiederholte das Gewebe Befehle seltener,
erschloss aber keine verlässlich größere Vielfalt an Funktionen.
Der 24-Stunden-Versuch hat begonnen. Dieser Bericht erfasst seine
ersten zehn simulierten Minuten.

[Versuchsplan](ndm_choice/PLAN.md) · [Daten und Wiederholung](ndm_choice/README.md) ·
[Baby-0](baby0/README.md) · [Massenstudie](ndm_scale/README.md) ·
[Mathematisches Modell](https://github.com/SirGator/NERVA_Math/blob/main/research/investigations/LR-0086.md)

![Lesende Ansicht des laufenden Debian-Gasts nach 880 Takten](ndm_choice/results/baby0.png)

## Was im Gewebe verändert wurde

Der [Rust-Host ndm1](examples/ndm1.rs) bezeichnet hier den ersten
Auswahlversuch auf dem **256-Zellen-Gewebe** von [NDM-0](NDM-0.md).
Größen stehen in den Daten immer explizit als Zellzahl. Der Langlauf
verwendet dieses kleine Modell. Die vier größeren Stufen sind
separate Messungen. Der Framework-Kern blieb unverändert.

Sieben motorische Zellen behalten ihren intrinsischen Antrieb und
sieben Zellen geben die beabsichtigte Ausgabe ins Gewebe zurück.
Die 242 übrigen Zellen, die Pair-STDP, die lokalen Kontaktbudgets,
die Konsolidierung und der Aufbau zusätzlicher Kontakte stammen aus
demselben [Modellcode](examples/ndm0/organism.rs) wie in LR-0085.
Positionen sind stationär. NDM-0 bleibt über seinen alten Einstieg
und sein Checkpointformat ausführbar.

Zusätzlich hat jede Motorzelle 242 lokale Erwartungswerte q an
rezeptiven Kontakten. Diese 1694 Werte und vierzehn schnelle Zustände
liegen im Rust-Host neben dem Graphen und sind in der Synapsenzahl
des Kerns nicht enthalten. Die Zuordnung der Kopie zum eigenen Pol
und die Rezeptoranbindung sind vorgegeben. Welche Anregung zu
welcher Handlung gehört, muss das System erfahren.

Bei Kopie einer Handlung wird für diesen Pol die vorherige Erwartung
mit dem nächsten transduzierten RGB-Differenzreiz verglichen. Die
positiven und negativen Differenzen werden getrennt summiert, jeweils
mit s/(1+s) gesättigt und als Strom in dieselbe Motorzelle zurückgeführt.
Erst nach Ermittlung der Differenz folgt q dem Eingang um ein Achtel.
Die lokale Adaptation klingt mit dem Faktor 3/4 ab. Eine Spur des
fehlenden Anteils klingt langsamer ab. Bei 2501 µs erreicht der
Zusatzstrom die Motorzelle. Die erste spätere motorische Entladung
im Takt bestimmt die Aktion. Bei Gleichzeitigkeit oder Stille wartet
das Modell. LR-0085 verwendete die letzte Entladung. Für diesen
Wechsel gibt es mit `early` eine eigene Kontrolle.

Kein Randbit, kein Funktionsname und keine externe Messgröße gelangt
in die neuronale Regel. Die Zusatzspur ist eine Annahme über lokale
Erwartung. Sie unterscheidet keine Verursacher eines identischen Bildes
und repräsentiert keinen expliziten Bildschirmort als Kontext.
Das Ausgangssignal kann auch neue, nützliche Abweichungen unterdrücken.

## Auslassen einer bekannten Wirkung

Jeder der sieben Befehle schaltet zunächst ein eigenes Feld um. Nach
20 s sperrt die Umgebung zwei Wirkungen. Nach 40 s öffnet sie diese
und sperrt zwei andere. In jeder Serie liefen vier Netzstarts mit
drei Feldbelegungen und acht Bedingungen. Je Sitzung wurden die letzten
400 von 600 Takten auf blockierte Befehle geprüft. Die 4800 Takte
pro Arm sind wiederholte Beobachtungen aus zwölf Sitzungen.

| Bedingung | Serie I, blockiert / 4800 | Serie II, blockiert / 4800 |
|---|---:|---:|
| Gemeinsames Modell | **969 (20,2 %)** | **890 (18,5 %)** |
| Nur zusätzliche motorische Adaptation | 1384 (28,8 %) | 1280 (26,7 %) |
| Feste Gewichte und feste Erwartung | 1299 (27,1 %) | 1392 (29,0 %) |
| Gleichverteilte Zufallsaktionen | 1311 (27,3 %) | 1361 (28,4 %) |
| LR-0085 | 1240 (25,8 %) | 1514 (31,5 %) |
| Erwartung auf null, sensorischer Antrieb aktiv | 1380 (28,8 %) | 1426 (29,7 %) |
| Erwartung ohne langsame Nachwirkung | 1281 (26,7 %) | 1218 (25,4 %) |
| Nur frühere Abtastung | 1323 (27,6 %) | 1301 (27,1 %) |

Die Differenz zur motorischen Adaptation betrug −8,65 Prozentpunkte
mit einem 95%-Intervall von −11,58 bis −5,81 und in der zweiten Serie
−8,13 mit einem Intervall von −10,33 bis −6,02. Der Vergleich zur
Variante ohne langsame Nachwirkung ergab −6,50 und −6,83 Punkte.
Netz- und Belegungsachsen wurden jeweils mit Zurücklegen gezogen.
Die Zahl der unabhängigen Starts ist klein. Die
[gepaarten Schätzungen](ndm_choice/results/effects.csv) betreffen
diese Versuchsfamilie.

Das Modell gab in den beiden Testfenstern 4799 und 4796 von jeweils
4800 möglichen Befehlen aus. Der Vorteil blieb je ausgegebenem Befehl
erhalten. 76 und 78 der je 84 Zuordnungen bestanden nach Exposition
die Erwerbsprüfung bei vorher negativem Befund. Alle 154 bestanden
auch die Prüfungen nach 40 und 60 s. Das Kriterium verlangt
mindestens vier Zielzellen, strikten Vorsprung und Ausfall beim
Abtrennen der jeweiligen Kopie. Es prüft die Reaktivierung des
Gewebes unabhängig vom Zusatzstrom des Motorpols.

Bei 22 von 24 und 24 von 24 wieder geöffneten Möglichkeiten trat die
Wirkung bis zum Ende erneut auf. In der freien Anfangsphase sah das
Modell pro Sitzung durchschnittlich 81,6 bzw. 95,1 verschiedene Bilder,
die Zufallskontrolle 93,3 bzw. 92,3. Weniger blockierte Befehle
reichen damit schon im Raster für keinen stabilen Erkundungsvorteil.

## Ersetzen statt Auslassen

Bei **1199** gespeicherten Zuständen mit ausstehendem Befehl wurden
je neun getrennte Fortsetzungen um einen Takt gebildet. Bei passender
Wirkung wiederholte das Modell 157-mal den Befehl, bei Auslassung
einmal und bei anderer Wirkung zweimal. Nullsetzen der Erwartung bei
sonst gleichem Zustand änderte die nächste Wahl in 211, 160 und 228
Fällen. Versetzen derselben Erwartungswerte um 121 Rezeptoradressen
änderte die Wahl in 156, null und einem Fall. Bei fehlender Anregung
bleibt die Erwartungssumme durch diese Permutation erhalten.
Die [Einzelmessungen](ndm_choice/results/forks.csv) teilen dieselben
Vorgeschichten und sind keine unabhängigen Starts.

Im [Zusatzversuch](ndm_choice/TRANSFER.md) mit zwölf neuen Netz- und
Belegungspaaren wurden zwei Wirkungen vertauscht. Jede Aktion änderte
weiterhin genau 16 Pixel mit maximalem absolutem Kontrast. Die
neuronale Ladung kann wegen der Rezeptorfelder variieren. In den
ersten 50 Takten nach dem Tausch wählte das lernende Modell die
betroffenen Kanäle 127- statt 196-mal unter 600 Gelegenheiten.
Das sind −11,50 Prozentpunkte, 95%-Intervall −15,34 bis −6,50.
Im selben Fenster reagierten die beiden Kontrollen mit +5,00 und
+1,83 Punkten. Bei der Rückkehr zur alten Belegung lagen die ersten
50 Takte des zuvor umgestellten Arms erneut um 11,67 Punkte
unter dem ungestörten Verlauf. Der [Verlauf](ndm_choice/results/transfer_effects.csv)
belegt eine Abhängigkeit von der Vorgeschichte. Die geänderten
Wirkungen hatten keinen definierten externen Wert.

## Baby-0 im Debian-Gast

Am 15. Dezember 2026 um 22:18 Uhr MEZ startete die erste Kampagne.
Drei getrennte, netzlose Gäste erhielten zunächst dieselbe
1280 × 800 große Oberfläche. Dateien, Nachrichteneingabe, Zähl-,
Formen- und weitere Aktivitäten liegen im Gast. Zwölf Funktionen
lassen sich unabhängig zählen. Ein Klick zum Lesen einer fehlenden
Datei zählt beispielsweise nicht. Die Steuerung kennt vier Richtungen,
Klick und die Tasten a und b. Die operative Nutzung des Messengers
belegt kein Sprachverständnis. Die Oberfläche bleibt eine geschlossene
GTK-Anwendung.

| Netzstart, 600 Takte | Funktionen lernend / fest / zufällig | Blockierte Bewegungen lernend / fest / zufällig | Direkte Wiederholungen lernend / fest / zufällig |
|---|---:|---:|---:|
| 86010 | 3 / 4 / 7 | 191 / 111 / 0 | 54 / 83 / 85 |
| 86401 | 4 / 3 / 4 | 0 / 16 / 0 | 10 / 72 / 84 |
| 86402 | 3 / 5 / 5 | 38 / 16 / 2 | 12 / 153 / 76 |
| 86403 | 4 / 6 / 7 | 44 / 50 / 5 | 21 / 110 / 88 |

Die letzten drei Starts wurden [nach der ersten Minute geplant](ndm_choice/DESKTOP.md).
In jeder dieser drei Sitzungen nahm die unmittelbare Wiederholung ab.
In keiner Sitzung erschloss das Modell mehr Funktionen als die
Zufallsausgabe. Im ersten Start entfielen 177 Befehle auf links und
nur vier auf rechts. Von 373 Bewegungsversuchen blieben 191 am Rand.
Dieser starke Richtungseffekt war nicht in jedem Netzstart vorhanden.

### Zehn Minuten in denselben drei Gästen

Der [Zehn-Minuten-Vergleich](ndm_choice/results/desktop.csv) endet für
alle drei Arme bei Takt 6000. Die erste Minute ist darin enthalten.
Gastbild, Modell, Aktionsjournal und Prüfsummen wurden gemeinsam
gesichert. Es gab keine Bedienereingriffe.

| Messung | Lernend | Fest | Zufall |
|---|---:|---:|---:|
| Tatsächlich genutzte Funktionen von zwölf | 3 | 5 | 10 |
| Am Rand blockierte Bewegungen | 1810/3293 | 1256/3926 | 55/3417 |
| Unmittelbare Befehlswiederholungen | 561 | 783 | 861 |
| Takte mit Bildwechsel | 1628 | 2771 | 5862 |
| Verschiedene Folgebilder | 153 | 291 | 5169 |

**Wiederkehrende Zustände.** Das lernende Modell betätigte das Bilderbuch
dreimal und die lokale Post einmal. 1258 weitere Betätigungen
speicherten eine Datei. Derselbe Inhalt kann ohne sichtbare Änderung
gespeichert werden. Schon nach 1000 Takten waren 149 der 153
Folgebilder erreicht. Die letzten 2000 Takte brachten kein neues
Bild und keinen neuen Kontakt, aber 287139 gemeldete Änderungen von
Synapsengewichten. Im letzten Tausender wechselte das Bild nur
zwischen acht bereits gesehenen Ansichten. Das zeigt, wie ein
System direkte Wiederholungen reduzieren und dennoch in einer
kleinen Gruppe wiederkehrender Zustände bleiben kann.
[Zeitfenster](ndm_choice/results/windows.csv)

**Erwartung am Bewegungsrand.** Nach 600 Takten lag der mittlere
fehlende Anteil am linken Motorpol bei 0,908. Im anschließenden
Abschnitt fiel er auf 0,347, obwohl 1323 von 1347 ausgewerteten
Linksbewegungen blockiert waren. Die Einheit ist die Summe
normierter fehlender Rezeptoranteile. Zu jedem Befehl gehört der
nächste Reiz. Der noch offene Befehl bei Takt 6000 entfällt in
diesem Vergleich. Das passt zur lokalen Gleichung, nach der eine
anhaltend ausbleibende Wirkung die Erwartung selbst abschwächt.
Wechselnde Bilder und die allgemeine Richtungsneigung sind
Miterklärungen. [Rückmeldungen je Kanal](ndm_choice/results/residuals.csv)

**Neuronale Antwort.** Das Gewebe hatte 174 zusätzliche Kontakte.
Im gespeicherten Graphen erzeugten sechs von sieben isolierten
Aktionskopien eine innere Antwort nach 1,5 ms. Jede dieser Antworten
blieb beim Kontrollschnitt erhalten und verschwand beim Abtrennen
der eigenen Kopie. Nur die Kopie für rechts blieb stumm. Beim
eingefrorenen Vergleich reagierten zwei von sieben. Diese
[Probe](ndm_choice/results/branches.csv) misst eine Verbindung im
Gewebe. Sie prüft weder ein Verständnis der Notizfunktion noch den
gezielten Einsatz der Richtung. Für spätere Vergleiche bildet der
erste Abzug die Referenz.

Der lernende Gast läuft als zeitlich begrenzter Benutzerdienst bis
zum Ziel von 864000 Takten weiter. Die reale Dauer hängt vom Host
ab. Für den weiteren Verlauf fehlt eine gleich lange Kontrollserie.
Ein Abschluss oder eine stabile Tagesleistung wird hier nicht behauptet.

## Skalierungsgrenze

In der [separaten Größenreihe](ndm_scale/README.md) mit 95 Starts
erreichte der Rust-Kern 65.536 Zellen und 4.193.968 Synapsen.
Bei wachsendem Netz, 64 inneren Eingängen je Ziel und gleich
vielen direkt erregten Zellen blieben ab 16.384 Zellen alle inneren
Folgeantworten der optischen Proben aus. Bei jeder Größe erreichte
die direkte Anregung ihre Ziele. Die zweite Serie bestätigte die
Grenze in dieser Familie. Breitere Projektion mit zugleich mehr
Ladung half bei mittleren Größen. Der isolierte Beitrag der Breite
bleibt offen. Die großen Kurzläufe verwendeten feste Graphstruktur,
lokale synaptische Plastizität und Budgets. Keine Hochrechnung auf
lange Sitzungen mit wachsendem Gewebe.

## Nächster entscheidender Versuch

Die gleiche Bewegung verschiebt in der VM an vielen Positionen
verschiedene Rezeptororte. Eine einzige Erwartung pro Aktionskanal
könnte deshalb die Folgen wirksamer Bewegungen ebenso unterdrücken
wie wirkungslose. Zusätzlich kann häufiges Scheitern eine alte
Erwartung gegen null treiben und die Abweichung wieder verschwinden
lassen. Beides sind Hypothesen.

Für die nächste Serie aus denselben Modell- und Gastzuständen die
Achsenzuordnung vertauschen und den gleichen Bewegungsbetrag an
verschiedenen Positionen zulassen oder sperren. Eingriffe am
Motorantrieb und an der räumlichen Erwartung getrennt prüfen.
Entscheidend sind die Zeit bis zur ersten wirksamen Gegenbewegung,
Wiederverwendung nach Freigabe und neu betätigte Funktionen bei
unveränderter Zahl angebotener Funktionen. Ein häufigerer
Richtungswechsel allein soll nicht genügen.
