# LR-0080 · Fortgesetzter Erwerb von vier Unterscheidungen

Vor Messbeginn. Wir testen, ob dieselbe Population mit der dritten
Erfahrung eine zusätzlich robuste Antwort erwirbt und die ersten beiden
behält. Die vierte Erfahrung und die Ruhephase prüfen die Grenze.
Die Reihenfolge der Erfahrungen ist ein Versuchsparameter. Während
der Sitzung ändert der Beobachter sie aufgrund der Antworten nie.

## Eingang und Entwicklung

* N = 256, 64 zufällige Anschlüsse, 2048 Kontakte, fester Ort,
  8 Eingänge je Zelle, zwei Fernwege. Unverändertes Rust-Beispiel
  `separation` aus LR-0079. Identische 32-ms-Fenster, Paar-STDP,
  Ladung, Kosten und lokale Vorräte wie im dortigen Standard (64/29).
* Vier unterschiedliche zeitliche Muster derselben 64 Eingänge.
  Jedes Muster aktiviert 32 Eingänge nach 1 ms und den Rest nach 3 ms.
  A und B geben die beiden Hälften in entgegengesetzter Folge,
  C und D die geraden und ungeraden Anschlüsse, ebenfalls gegenläufig.
  Austausch der beiden Achsen und der Richtungen abhängig vom Netzstart.
  Dadurch setzt C einen neuen Unterschied voraus. D kehrt die Folge
  um. Die vier Muster sind keine Befehle oder kompletten Aufgaben.
* 16 Fenster je Erfahrung, jeweils zwei Leerfenster, nach dem
  vierten Block weitere acht Leerfenster. Nur im Training gemeinsamer
  Impuls 0,2 bei 4,2 ms. Kein Lernsignal aus der Beobachtung.
  Messzeitpunkte vor Beginn, am Ende jedes Blocks einschließlich
  seiner Pause und nach der zusätzlichen Ruhe. An jedem Zeitpunkt
  alle vier Muster sauber und mit acht ausgelassenen Eingängen prüfen.
  Auslassung nach dem Schema
  `port % 16 in {0, 3}`, gleichmäßig auf beide Hälften und Paritäten
  verteilt. Prüfungen auf isolierten Kopien ohne STDP. Im Training
  werden nie Anschlüsse ausgelassen. Die Muster werden in der
  fortgesetzten Sitzung erst ab dem jeweiligen Block erlebt.
* Je Serie acht Graphen × vier Anschlussbelegungen. 80001–80008 mit
  8101–8104 und 80011–80018 mit 8111–8114. Techniktest 80000/8100.
  Paare teilen Graph und Anschlüsse. Die zweite Serie wird nach
  Fixierung der Messregel geöffnet. Sämtliche Sitzungen auswerten.

## Gruppen und Gegenproben

Standard, lokaler Gewichtsschutz ab 16 aufeinanderfolgenden Bestätigungen
für 16 Fenster, verteiltes Wiederholen älterer Reize und zufällige
zeitliche Belegung der Anschlüsse bei gleicher Dosis als zusätzliche
Kontrolle. Beim verteilten Wiederholen enthält der erste Block nur A.
Ab dem zweiten Block folgen jeweils drei neue Darbietungen und eine
ältere, zyklisch aus den früheren Blöcken gewählt. Die geringere Dosis
des neuen Musters gehört zu diesem Vergleich. Das ist extern
vorgegebene Erfahrung, keine selbstständige Wiederholung.

Standard, Schutz und verteiltes Wiederholen jeweils als A/B/C/D
und mit Ersatz der Zielerfahrung B, C oder D durch A. Bei Ersatz
nur den ausgewählten Block verändern. Vergleiche ausschließlich
bis zu dessen Ende, bei D auch nach Ruhe. Gleiche Vorgeschichte
bis vor diesem Block einschließlich aller Prüfungen verlangen.
Zusätzlich A/B/C/D eingefroren und viermal A bei Standard-STDP.
Zufällige zeitliche Belegung bedeutet je Trainingsfenster eine
frische balancierte Aufteilung der 64 Anschlüsse. 15 Arme je Start.

## Messung und Entscheidung

Primär Merkmale (Zelle, 2-ms-Zeitbin). Sekundär gleiche Zellen ohne
Bin. 64 Eingänge ausschließen. Eine neue Antwort für Muster i ist die
Menge der in beiden Darstellungen ausschließlich auf i unter den vier
Mustern aktiven Merkmale abzüglich aller unmittelbar vor diesem
Block in irgendeiner Darstellung auf i aktiven Merkmale. Auch den
strengeren Ausschluss aller vorangegangenen Antworten dokumentieren.
In späteren Proben muss genau dasselbe Merkmal in beiden Varianten
exklusiv bleiben. Für gemeinsamen Erfolg mindestens ein erhaltener
Träger je bisher geforderter Erfahrung. Stille ist kein Erfolg.
Zusätzlich gemeinsame Exklusivität ohne Neuheit, Rekrutierung, Kosten,
bloße Zahl hinzugewonnener C-Merkmale und Verlust der alten Träger.
Die Merkmale der Zeitmessung können sich eine Zelle teilen.

Primärer Kontrast ist der gemeinsame Erwerb A/B/C nach dem dritten
Block im Standard gegenüber gleicher A/B-Vorgeschichte mit A an
Stelle von C. Pro Serie mindestens +10 Prozentpunkte und positive
untere 95-%-Grenze sowie positive Untergrenze gegen eingefroren und
zufällige zeitliche Belegung. Gepaarte 4000 gekreuzte Bootstrapzüge
über Netzstarts und Belegungen, Seed 8009, Perzentile 2,5 und 97,5.
Beide Serien müssen bestehen. Geordnet erst nach diesem Erfolg
denselben Test für A/B/C/D nach Ruhe gegen Ersatz von D und dieselben
Kontrollen. Der Test gilt den angesetzten Antworten, kein Nachweis
einer Handlung. Alle weiteren Ergebnisse einschließlich Schutz und
Wiederholungsplan sind Diagnosen. Keine Einstellung als Standard
übernehmen. Neue Hypothesen mit frischen Netzstarts prüfen.
