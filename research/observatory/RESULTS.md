# Was das gemeinsame Modell bisher kann

Stand 12. Dezember 2026 · [Versuchsplan mit Änderungen](PLAN.md) ·
[Aufbau und Reproduktion](README.md) · [Größenvergleich](SCALING.md)

**Bildunterschiede können im rekurrenten Netz eine Tastenentscheidung
verändern.** Der reine Unterschied trat schon im Ausgangszustand auf.
In den bisherigen kontrollierten Bildschirmproben ergibt sich kein
stabiler Lernvorteil mit wachsender Zellzahl. Der pro Kanal ankommende
Antrieb begrenzt, ob ein Unterschied in eine Aktion übersetzt wird.

**Direkte Desktopaufgaben.** [Vier Versuche mit sichtbarer Anweisung](DESKTOP.md)
endeten ohne vollständige Lösung. Das Netz markierte Home und schrieb
in einen falschen Dialog. [Eine Million Kernzellen](MILLION.md) ergaben
einen Tastendruck in zwölf Fenstern. Die älteren, extern gestarteten
Anwendungstests dienen als Kontrollen.

## Einordnung der Belege

| Frage | Beobachtung | Herkunft und Grenze |
|---|---|---|
| Beeinflusst das Bild die Handlung? | In 33 von 36 gepaarten Bildvergleichen unterschieden sich die Aktionsfolgen. Ohne visuelle Übertragung waren es 0. | Neuronales Modell, identischer Ausgangszustand je Bildpaar, externer Blockadetest. Die Unterscheidung existiert schon vor Erfahrung. |
| Beeinflusst die bisherige Dynamik spätere Antworten? | 215 von 540 Entscheidungen ändern sich bei von Anfang an ausgeschalteter Plastizität. | Neuronal. Gewichte, Homöostase und Entwicklung ändern sich gemeinsam. Separater Nachweis eines nützlichen Gedächtnisses fehlt. |
| Entsteht eine spezialisierte Region? | Einzelausfälle nach Kantenblockaden. Vergleichsblockaden erzeugten mehr Ausfälle. | Keine belastbare Zuordnung einer Fähigkeit zu einem Oktanten. |
| Bleibt erworbene Information abrufbar? | Der ältere [visuelle Zuordnungstest](../VISUAL_CONTINGENCY_RESULTS_20261123.md) verfehlte den Abruf auf fünf neuen Seeds. | Neuronaler Negativbefund. Sichern des gesamten Zustands prüft eine andere Eigenschaft als inhaltlicher Abruf. |
| Kann das Netz in Debian handeln? | Auswahlwechsel in Thunar und Zeigerbewegungen in drei Anwendungen. Die Versuchsleitung startete die Programme. | Neuronale Ausgaben über eine feste Geräteschnittstelle. Keine gelernte Zielerreichung nachgewiesen. |
| Hilft eine Million Zellen? | Beim [früheren A/D-Lauf](../dokumentation/million-20261211/) erreichte die verteilte Projektion 6/8 Ziele, der erste Tastendruck war achtmal D. | Frühere, teils extern vorgegebene Erkundung. Die [neue Messprobe](MILLION.md) ergab elf Gleichstände und eine Rücktaste. |
| Kann NERVA Regeln bilden und revidieren? | [Objektlabor](../discovery/lab/README.md), [Zyklen](../discovery/cycles/README.md) und [Mengen](../discovery/README.md) enthalten positive Kontrollen. | Hybrid. Unter anderem Suchraum und Interpretation werden extern bereitgestellt. |
| Kann NERVA programmieren? | Der [Graphenversuch](../discovery/graphs/README.md) korrigierte einen Fehler in einem Python-Werkzeug für Abhängigkeiten. | Hybrid. Ein eigener Programmeditor, eine Grammatik und Testbeobachtungen trugen die Leistung. Für das visuelle Modell bleibt Programmierung offen. |

Frühere Ergebnisse und negative Kontrollen sind im [Forschungseinstieg](../README.md),
in der [mehrstufigen Diagnose](../MULTILEVEL_DIAGNOSIS.md) und in der
[historischen Übersicht](../dokumentation/versuchsreihen/README.md) verknüpft.
Die [mathematische Wissenskarte](https://github.com/SirGator/NERVA_Math/blob/main/research/KNOWLEDGE_MAP.md)
trennt die Aussagen über formale Modelle von den hier gemessenen Eigenschaften.

## Ein Netz über drei Desktopphasen

`transfer42` lief mit Seed 42 in einer separaten KVM-VM mit Debian
Live 13 und Xfce. Die VM hatte keine Netzwerkkarte, Dateifreigabe
oder produktiven Zugangsdaten. Das Hostmodell sah den gesamten
1280×800-Bildschirm über 16×16×3 RGB-Kanäle mit Poisson-Kodierung.
Dazu kamen 256 Kernzellen, davon 51 hemmend, sieben Motorzellen und
sieben Aktionskopien. Das kortikale Profil hatte den Ausgradparameter
4. Paar-STDP, Homöostase, Entwicklung, motorische Rückkopplung und
Aktionskopien blieben aktiv. Ein Modellfenster umfasste 50 ms.

| Von außen gestartete Anwendung | Fenster | Tastenausgaben | Verschiedene Kamerabilder |
|---|---:|---:|---:|
| Thunar | 180 | 30 | 13 |
| Mousepad | 180 | 32 | 2 |
| Thunar erneut | 180 | 50 | 16 |

Die 112 Tastenausgaben waren 51 rechts, 28 hoch, 19 Rücktaste, 11
runter und 3 links. Enter und Escape fehlten. Alle 428 Ruhefenster
hatten einen Gleichstand des höchsten Motorzählers oberhalb oder
auf der Schwelle drei. Im Editor waren die beiden Bilder mit einem
blinkenden Cursor vereinbar. Der Navigationssatz enthält keine
Buchstabentasten. Ein Wechsel der Auswahl sagt nichts über ein Ziel
aus. Die erneute Thunar-Phase hatte auch eine andere Fensteranordnung.

Über 27 s Simulation und 120,5 s Aufnahme entstanden 1.269.170 Spikes.
Bei 4.194 Anfangssynapsen gab es 354 Neubildungen und 599 Entfernungen.
Der Endbestand war 3.949. Es gab 13.109.139 Erhöhungen, 5.753.042
Absenkungen und 107.296 Homöostaseereignisse. Gezählt sind Vorgänge,
mehrfach pro Kante möglich. Alle Einzelspikes wurden gespeichert.
Der Median aktiver Zellen lag bei 717 pro Fenster.
Der Modellprozess mit Kontrollzwilling nutzte im Median 33,8 % eines
CPU-Kerns und 21,52 MiB residenten Speicher. Für die gesamte abgefragte
GPU ergaben sich 25 % und 2.184 MiB. Diese Gerätewerte enthalten andere
Prozesse. Die neuronale Simulation lief auf der CPU.

## Messung und Kontrolle

In allen 540 Fenstern stimmten Modellzustand und Ausgabe des
beobachteten Prozesses mit dem internen, unbeobachteten Zwilling
überein. Für die folgenden externen Wiederholungen waren die gesamten
Bilder und die tatsächlich gesendeten Tasten der Originalhistorie
fest vorgegeben. Geänderte Aktionen wurden nicht an den Gast gesendet.
Die Zahlen messen Abweichungen zur Ausgangsbahn.

| Wiederholung | Veränderte Entscheidungen von 540 | Identische Motorzählvektoren |
|---|---:|---:|
| Ohne Beobachter | 0 | 540 |
| Mit Beobachter, ohne Zwilling | 0 | 540 |
| Ab Start ohne Plastizität | 215 | 6 |
| Ohne motorische Rückkopplung und Aktionskopien | 180 | 15 |
| Seed 43 | 216 | 0 |
| Seed 44 | 189 | 0 |

Bei der externen Zufallskontrolle blieben alle Ruhezeitpunkte
unverändert. Eine gleichverteilte Taste in jedem aktiven Fenster
ergab für die Seeds 42, 43 und 44 jeweils 97, 91 und 94 Unterschiede.
Die Kontrolle bewertet weder Nutzen noch Kompetenz. Der Median der
reinen Schrittzeit betrug 30,69 ms ohne und 31,37 ms mit Beobachtung,
rund 2,2 % mehr. Der jeweilige Gesamtprozess benötigte 17,33 und
18,91 s. Das sind einzelne Zeitmessungen, keine Konfidenzintervalle.

## Kausale Gegenprobe

Die drei Bilder kamen aus der Mitte der ersten beiden Phasen von
`transfer42` und der ersten Phase von `pointer43b`. Je Seed 42–44
wurden bei 0, 180, 360 und 540 Schritten Kopien desselben Zustands
eingefroren. Jede Kopie erhielt viermal dasselbe Bild und keine
neuen externen Aktionskopien. Die interne Rückkopplung blieb erhalten.
Die Originalbahn mit Seed 42 reproduzierte alle 540 Ausgaben. Die
leere Blockade stimmte an jedem Prüfpunkt mit der intakten Kopie überein.

Alle 36 Bildpaare unterschieden sich in mindestens einem Motorzähler.
In 33 unterschieden sich auch die Aktionsfolgen. Die drei
Ausnahmen traten bei Seed 44 nach 180 Fenstern auf. Ohne ausgehende
Bildsynapsen blieben beide Unterschiede in allen 36 Fällen aus.
Beim Start waren bereits 9/9 Aktionskontraste vorhanden. Dieses Maß
hatte dort keinen Spielraum für einen Zuwachs.

Die acht räumlichen Oktanten sind Messbereiche. Ausgehende
Kernverbindungen wurden einschließlich unterwegs befindlicher
Übertragungen blockiert. Von 10.848 über alle Prüfungen gezählten
Kanten ließen sich 4.528 mit gleichem Ziel und gleicher Ausgangspolarität
außerhalb des Oktanten paaren. Gewichte, genaue Herkunft und
Verzögerung wurden nicht gleichgesetzt. Der Gesamtblock verlor 9
und erzeugte 11 Aktionskontraste. Beim paarweisen Eingriff gingen
12 verloren, bei der Vergleichssperre 25. Davon waren 8 bzw. 21
ausschließlich auf der jeweiligen Seite verloren. In keiner der
regionalen Sperren verschwand der Unterschied der Motorzählfolgen.
Kein Oktant zeigte einen exklusiven Ausfall in allen drei Seeds.
Die wiederverwendeten Bilder, Zeitpunkte und Kanten sind abhängig.
Damit bleibt funktionale Spezialisierung offen.

## Zeiger und Wiederaufnahme

`pointer43b` wechselte mit Seed 43 von Ristretto über Mousepad zu
Thunar. In 360 Fenstern gab es 67 Bewegungsbefehle, vier Linksklicks,
19 Scrollbefehle und 270 Ruhefenster. 29 Bewegungen wiederholten am
Bildrand dieselbe Position. Der letzte Stand war links unten.
Auch hier stimmten die 360 internen Zustandsvergleiche überein.
Die Steuerung sendete echte Geräteereignisse. Eine sinnvolle Auswahl
oder selbständige Eröffnung der Programme ist nicht belegt.

Nach dem Ende von `transfer42` stellten zwei Folgeläufe den Gast
aus dem gleichen Snapshot und das Modell aus seinem Eingabeverlauf
wieder her. Im gemeinsamen Abschnitt von 40 Fenstern waren Bilder,
Motorzählungen und Ausgaben gleich. Beide starteten bei 27.000.001 µs.
In `return42` folgten insgesamt 204 Fenster einschließlich Ristretto
bis 37,2 s Simulationszeit. Alle 204 Zustandsvergleiche waren positiv.
In der frühen Fortsetzung zeigte die Strukturansicht zu Beginn
fälschlich das neue Netz. Die korrigierte Ansicht beginnt mit dem
letzten realen Strukturstand bei Schritt 540 und 3.949 Synapsen.

## Fehler und Herkunft

* Der erste Pilot öffnete den Editor nicht zuverlässig. Die Eingabe
  blieb im Programmstarter. Eine Pause vor Enter wurde ergänzt.
  Der erste Pilot und die Wiederholung sind separat archiviert.
* Beim ersten Snapshot endete die Wartefrist der Steuerung zu früh.
  Der gespeicherte Snapshot war vorhanden. Metadaten wurden nach
  Kontrolle der 540 Fenster und der Kameradatei als wiederhergestellt
  markiert. Die Frist beträgt jetzt 900 s.
* Der erste Zeigerprozess erhielt nach 172 Fenstern ein Abbruchsignal.
  Das unvollständige MP4 ist keine auswertbare Gesamtaufnahme. Die
  Wiederholung lief separat aus dem Ausgangssnapshot durch. Die Kamera
  schreibt jetzt ein fortlaufendes, fragmentiertes MP4.
* Im ersten beschleunigten Export waren zwei Anfangsbilder zusätzlich
  enthalten und zwei Endbilder fehlten. Der korrigierte Export setzt
  beide Eingänge auf dieselbe Zeitbasis. Messfilm und Kurzfilm von
  `transfer42` haben jeweils alle 1.205 Bilder. Im bildweisen Vergleich
  des Gastbereichs mit der skalierten Rohaufnahme lag der kleinste
  SSIM-Wert bei rund 0,995. Dieses Maß prüft die Bildähnlichkeit,
  die zeitliche Zuordnung erfolgt über die Protokolle.
* Stand der Hauptaufnahme in NERVA, NERVA_Modell und NERVA_Math
  war `4df9d6c`, `f390ae4` und `f8a3f8b`. Für die Zeigerprobe
  waren es `4df9d6c`, `18ca83f` und `57df339`. Das ausführbare
  Modell beider Läufe hatte SHA-256
  `f627f597e01f80aea51711e87c4f7e846c60eaac25efdbd3ee3cb9f9d5350114`.
  Die vollständigen Protokolle verbleiben lokal. Die Messreihen
  sind aus dem Code neu erzeugbar. Ein neu gebooteter Desktop kann
  andere Fensterpositionen und Zeitpunkte aufweisen.

[Lean über passive Messung](https://github.com/SirGator/NERVA_Math/blob/main/research/lean/Research/Model/Observation.lean)
und [Lean über gepaarte Blockaden](https://github.com/SirGator/NERVA_Math/blob/main/research/validation/CheckObservation.lean)
prüfen Folgerungen unter angegebenen Voraussetzungen. Die Übereinstimmung
des Rust-Modells mit diesen Voraussetzungen ist eine eigene empirische
Prüfung. Das Netz erhält keine formalen Prüfergebnisse.
