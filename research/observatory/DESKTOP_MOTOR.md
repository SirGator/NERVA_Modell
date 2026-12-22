# Getrennte Maus- und Tastaturausgabe auf dem Debian-Desktop

Im ersten freien Desktop-Lauf feuerten Richtungskanäle in allen 40
Beobachtungsfenstern. Trotzdem gewann kein Richtungskanal die gemeinsame
Auswahl. In 18 Fenstern erreichte die stärkste Richtung dieselbe Anzahl
von Impulsen wie der stärkste Kanal. Die nächste Prüfung teilte daher
die Auslese nach realen Geräten auf.

Mit `--split-desktop-motor` wählt der vorhandene Spikezähler je einen
Kanal für Tastatur und Maus. Beide Gruppen behalten ihre jeweilige
Spikezahl und die früheste Ankunft zur Auflösung von Gleichständen.
Bei Gleichheit beider Merkmale bleibt die Gruppe still. Die Mausgruppe
entspricht den bestehenden Richtungs-, Klick- und Radkanälen des
numerischen Tastenblocks. Das Modell erhält im folgenden Fenster
die tatsächlich gesendeten Kanäle als Aktionskopie. Der neuronale
Graph und die Lernregel sind in den beiden plastischen Armen gleich.
Der Schalter ändert die Geräteauslese.

Im Archivtest blieben die aufgezeichneten Bilder und Aktionskopien
fest. Mit der neuen Auslese hatten 14 der 40 Fenster einen
Richtungskandidaten, 26 einen Radkandidaten und null einen Klickkandidaten.
Die Spikezählungen und Modellzeitgrenzen stimmten exakt mit der
ursprünglichen Aufnahme überein. Das ist eine Gegenprobe der Auslese
bei festgehaltener neuronaler Vorgeschichte.

Lean formalisiert den Gewinn eines Kanals durch Spikezahl und
früheste Ankunft in einem festen Fenster. Ein vorausgewählter
Kanal gewinnt die gemeinsame Auslese genau dann, wenn er auch
alle Kandidaten der fremden Gruppe strikt übertrifft. Der Satz
gilt für die bereits geschwellten Zählungen und die beobachteten
Zeitpunkte in einem Fenster.
[Formale Auswahlregel](https://github.com/SirGator/NERVA_Math/commit/de6db9a)

## Physischer Vergleich

Alle drei Arme begannen mit pixelgleichem vollständigem
Debian-Desktop und mit geschlossenem Aufgabenblatt. Sie liefen
mit Seed 54, 256 Kernzellen, 64×64 Helligkeit, dem vollständigen
Tastaturprofil und 64 Fenstern. Die Aufgabenstellung verlangte
ein neues Dokument mit dem Wort BLUE.

| Gruppe | Mausbewegungen | Positionsänderungen | Linksklicks | Rechtsklicks | Rad | Neue Synapsen |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Gemeinsame Auslese, plastisch | 0 | 0 | 0 | 0 | 0 | 769 |
| Getrennte Auslese, plastisch | 27 | 24 | 2 | 0 | 35 | 769 |
| Getrennte Auslese, eingefroren | 12 | 12 | 0 | 18 | 34 | 0 |

Die drei Audits ordneten in allen 192 Fenstern die tatsächlichen
Geräteereignisse der zugehörigen neuronalen Ausgabe zu. Die beiden
Linksklicks des plastischen Arms trafen Stellen außerhalb des
Aufgabenblatts. Der eingefrorene Arm öffnete ein Desktop-Kontextmenü.
Der Aufruf des Aufgabenblatts und das Speichern eines neuen
Dokuments blieben in dieser Kurzprobe offen. Die Unterschiede
zwischen plastischer und eingefrorener Motorik stammen aus einem
Seed und einem Startlayout.
[Zähler und Fingerabdrücke](desktop-motor-profiles.csv)

Die Läufe verwenden einen privaten Klon der gewöhnlichen
Beobachtungs-VM. Aus `research` mit vorbereitetem
`$STATE` und dem aktuellen `observe`-Programm wiederholen.
`$OUT` enthält pro Arm ein neues Unterverzeichnis.

```bash
options=(--independent-desktop --fixed-clock --seed 54 --cells 256
         --resolution 64 --keyboard full --mode desktop-peak --distributed
         --verify --delay 0.4 --steps 64
         --task "Write the word BLUE in a new document and save it.")
python3 -m observatory.live "$STATE" "$OUT/baseline" "${options[@]}"
python3 -m observatory.live "$STATE" "$OUT/split" "${options[@]}" --split-desktop-motor
python3 -m observatory.live "$STATE" "$OUT/split-frozen" "${options[@]}" --split-desktop-motor --frozen
python3 -m observatory.audit_task "$OUT"/{baseline,split,split-frozen}
python3 -m observatory.motor_audit "$OUT"/{baseline,split,split-frozen}
```

Private Eingabebilder, Link- und Rechtsklickprotokolle,
Replay und genaue Aufrufe liegen unter
`nerva-split-desktop-FzujLAlp`.

## Lokale Rückmeldung am Bildschirmrand

Bei aktivem `--blocked-motion-inhibition 0.5` meldet das
absolute Gerät einen tatsächlich gesendeten Richtungsbefehl
ohne Ortsänderung zurück. Der betroffene Motorkanal erhält
im Modell einen negativen Eingangsimpuls 250 µs nach dem
vorherigen Fensterende. Teilbewegungen bis zum Rand gelten
als wirksam. Die reguläre Aktionskopie bleibt erhalten.
Das Journal speichert beobachteten Stillstand und zugestellte
Rückmeldung getrennt. Beim Fortsetzen gehört auch ein
noch ausstehender Impuls zum gemeinsamen Checkpoint.

Im Archivtest blieben die ersten 256 Kamerabilder und
ausgeführten Aktionen des Bibliothekslaufs fest. In den
96 Fenstern nach blockierten Bewegungen wiederholte die
Basis denselben Richtungskanal 49-mal. Mit Stärke 0,5
waren es 43 Wiederholungen und mit Stärke 2,0 waren es 35.
Beide Varianten erzeugten in diesen Fenstern null alternative
Richtungen und null Klicks. Eine geringere Wiederholung
einer Richtung kann daher auch durch Radaktionen oder
Stille im Mauskanal entstehen.

Im geschlossenen Regelkreis liefen pro Arm 192 Fenster
auf dem vollständigen Debian-Desktop mit der getrennten
Geräteauswahl. Je Seed waren die verglichenen Startbilder
pixelgleich. Bei Seed 55 musste der Kontrollarm wiederholt
werden, da das ursprüngliche Startbild im oberen Panel
abwich. Das Geräteaudit prüfte für jeden Arm die Reihenfolge
der realen Ausgaben und die zugehörigen Rückmeldungen.

| Seed | Rückmeldung | Blockierte Bewegungen | Ortsänderungen | Klicks | Verschiedene Handlungsmuster |
| ---: | --- | ---: | ---: | ---: | ---: |
| 54 | Aus | 36 | 42 | 9 | 94 |
| 54 | Stärke 0,5 | 45 | 35 | 7 | 92 |
| 55 | Aus | 58 | 36 | 51 | 101 |
| 55 | Stärke 0,5 | 46 | 38 | 56 | 110 |

Der Effekt auf die Exploration hatte bei den beiden Seeds
unterschiedliche Vorzeichen. Der Versuch liefert daher
keinen reproduzierbaren Vorteil für diesen Impuls. Die
Rückmeldung bleibt standardmäßig deaktiviert. Die Armreihenfolge
des zweiten Seeds änderte sich durch die Wiederholung.
Frühe spontane Handlungen und Effekte werden separat von
späterem Wiederabruf und Zielerfolg ausgewertet.
[Zähler und Fingerabdrücke](desktop-blocked-motion.csv)

Zur Wiederholung eignen sich die Aufrufe aus dem physischen
Vergleich mit `--steps 192 --split-desktop-motor --decision-frames-only`.
Der zweite Arm erhält zusätzlich
`--blocked-motion-inhibition 0.5 --match-start "$OUT/baseline/start.png"`.
Originalbefehle, Archivvarianten und Audit der Wiederholung liegen
privat unter `nerva-blocked-desktop-FunkJbJR`.

## Getrennte Richtungsauswahl mit lokaler Regulation

Im regulären Debian-Gast enthielt der festgehaltene
Randabschnitt von Fenster 1.665 bis 1.792 genau 32
blockierte und keine wirksame Bewegung. Die Spikefolgen
lieferten in allen 128 Fenstern mindestens eine Richtung
mit Ausschlag, die den Zeiger aus der Ecke bewegen könnte.
Keine dieser Richtungen erreichte den höchsten
Spikezählerstand der gemeinsamen Mausauswahl.

Mit 32 Fenstern veränderter Bildhelligkeit änderten
die Faktoren 0,75 und 1,5 jeweils 30 Entscheidungen
während des Eingriffs. In den folgenden 96 unveränderten
Fenstern wurde in beiden Armen je einmal eine wirksame
Richtung ausgewählt. Die Vergleichsgruppe reproduzierte
alle archivierten Motorausgaben. Die übrigen Bilddaten
und die tatsächlichen Aktionskopien blieben gleich. Der
Versuch stützt eine Prüfung der Auslese an derselben Stelle
des Desktop-Laufs.

| Retrospektive Auswahl auf denselben Spikefolgen | Wirksame Richtungen | Blockierte Richtungen |
| --- | ---: | ---: |
| Aufgezeichnete Mausauswahl | 0 | 32 |
| Separate Richtungsgruppe | 1 | 127 |
| Gemeinsame Mausgruppe mit Nutzungs- und Randrückmeldung | 3 | 3 |
| Separate Richtungsgruppe mit Nutzungs- und Randrückmeldung | 74 | 54 |

Die 74 Befehle wurden im Archivtest an der jeweils
aufgezeichneten Zeigerposition bewertet. Die neue Auslese
verwendet 16 Punkte pro beobachtetem Spike. Eine
ausgeführte Richtung erhöht ihren lokalen Abzug um drei
Punkte, eine blockierte Richtung um weitere sechs.
Pro Beobachtung fällt der Abzug um einen Punkt und
liegt bei der Auswahl zwischen null und 31.
Zeigerpositionen gelangen nicht in diese Berechnung.
Die getrennte Bewegung findet vor einem unabhängig
gewählten Klick oder Radereignis statt.

`--desktop-direction-regulation` aktiviert diese
Auslese für ein absolutes Mausgerät mit
`--split-desktop-motor`. Der optionale Zustand ist in
Version 2 des CPU-Checkpoints enthalten. Die
Standardauslese speichert weiterhin Version 1.
Ein Neustart übernimmt die örtlichen Abzüge und die
noch ausstehende Bestätigung der letzten Bewegung.
Die archivierten Helligkeits- und Auslesevergleiche
liegen unter `nerva-action-timing-IBUNpeiY`.

```bash
python3 -B -m observatory.pointer_audit "$ARCHIVED_BLOCK" \
  --first 1152 --windows 128 --partial
```

### Geschlossener Gastvergleich

Zwei Netzstarts liefen je 6,4 Modellsekunden pro Arm auf
dem regulären Debian-Desktop. Beide Arme eines Seeds
begannen mit pixelgleichen Startbildern. Seed 54 begann
mit der bisherigen gemeinsamen Mausauswahl, Seed 55 mit
der getrennten Richtungsauswahl. Die Plastizität und
die regulären Aktionskopien waren überall aktiv. Das
QEMU-Geräteaudit prüfte die tatsächlich ausgeführten
Sequenzen einschließlich der Meldungen vom Bildschirmrand.

| Seed | Richtungsauswahl | Ortsänderungen | Blockierte Bewegungen | Klicks | Verschiedene Handlungsmuster | Rückkehr zur vorletzten Position |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 54 | Gemeinsame Mausgruppe | 30 | 21 | 5 | 68 | 5 |
| 54 | Getrennt und reguliert | 126 | 2 | 17 | 98 | 40 |
| 55 | Gemeinsame Mausgruppe | 36 | 38 | 32 | 89 | 1 |
| 55 | Getrennt und reguliert | 120 | 8 | 68 | 101 | 28 |

Ein Fenster kann mit der neuen Auslese eine Bewegung und
ein Klick- oder Radereignis ausführen. Die Effekte des
größeren Ausgabebudgets, der Gruppentrennung und der lokalen
Abzüge sind im Gastvergleich gemeinsam enthalten. Wenn die
vorletzte Zeigerposition erneut erreicht wurde, zählte das
als Rückkehr. Diese Rückkehr trat auch mit der neuen Auslese
auf. Die Messung erfasst motorische Exploration. Ob das Modell
Umweltwirkungen assoziiert und später wieder hervorruft,
bleibt Gegenstand längerer Vergleiche mit eingefrorener
synaptischer Plastizität.

Mit der aufgezeichneten Beobachtungs- und Rückmeldungsfolge
reproduzierte der unabhängige native Replay alle 512 Fenster
und nach einem Neustart jeweils denselben finalen
CPU-Modellcheckpoint. Der Neustart lag nach Fenster 64.
Die physische Probe lief mit einem Vorabstand von
`e843f2b`. Dessen spätere Validierung schließt auch einen
gespeicherten Abzug von 32 aus, der nach dem Abklingen im
regulären Schritt unerreichbar ist.
Die Programmprüfsumme, Startbilder, Journale und
Checkpoints sind verzeichnet. [Messwerte und Prüfsummen](desktop-direction-regulation.csv)

```bash
python3 -B -m observatory.live "$STATE" "$OUT/base" \
  --independent-desktop --split-desktop-motor --decision-frames-only \
  --fixed-clock --cells 256 --resolution 64 --keyboard full \
  --mode desktop-peak --distributed --verify --delay 0.4 \
  --steps 128 --save-model --task 'Explore the desktop.' --seed 54
python3 -B -m observatory.audit_task "$OUT/base"
python3 -B -m observatory.exploration "$OUT/base"
```

Für den regulierten Arm kommen `--desktop-direction-regulation`
und `--match-start "$OUT/base/start.png"` hinzu. Bei Seed 55
spiegeln sich Reihenfolge und Referenzbild. Die unveränderten
Aufrufe und Replays liegen im privaten Archiv
`nerva-action-timing-IBUNpeiY/desktop-direction-pair`.
[Lean-Schranke für die relative Bewertung](https://github.com/SirGator/NERVA_Math/commit/beb5429)

### Sichtbare Xfce-Dialoge

Zwei Bildausschnitte wurden nachträglich über die vier kurzen
Gastläufe verfolgt. Bei Seed 55 war `Create New Folder`
im Basisarm 13 und im regulierten Arm 56 aufeinanderfolgende
Fenster sichtbar. Der regulierte Arm enthielt außerdem zwei
Trefferfolgen für `Create Link`, die zwei und 14 Fenster
dauerten. Eine Unterbrechung kann durch Verdeckung oder
wechselnde Darstellung entstehen. Entsprechend werden
sichtbare Folgen gemessen. Die Stichprobe erfasst zwei
ausgewählte Dialoge und ermöglicht keine Aussage zur
gesamten Anzahl verschiedener Interaktionen.

```bash
python3 -B -m observatory.visual_events \
  "$PAIR/54-base" "$PAIR/54-regulated" "$PAIR/55-base" "$PAIR/55-regulated" \
  --marker folder "$PAIR/55-base" 32 560 365 695 393 \
  --marker link "$PAIR/55-regulated" 96 479 230 553 339
```

### Eine Modellminute freie Exploration

Im längeren regulierten Arm mit aktiver Plastizität und
Seed 54 wurden 1.185 wirksame Bewegungen, 15 blockierte
Bewegungen und 380 Klicks über 1.200 Fenster gemessen.
Von den wirksamen Bewegungen führten 387 zur vorletzten
Zeigerposition zurück. Jedes Zehn-Sekunden-Intervall
enthielt mindestens 193 wirksame Bewegungen.

| Ende in Modellsekunden | Ortsänderungen | Blockierte Bewegungen | Neue Handlungsmuster | Klicks |
| ---: | ---: | ---: | ---: | ---: |
| 10 | 196 | 4 | 120 | 19 |
| 20 | 193 | 7 | 57 | 28 |
| 30 | 198 | 2 | 29 | 21 |
| 40 | 200 | 0 | 79 | 100 |
| 50 | 200 | 0 | 140 | 91 |
| 60 | 198 | 2 | 122 | 121 |

Die Aufnahme zeigt den Dateimanager Thunar, einen
Ordnereigenschaftendialog und den Speicherdialog des
Xfce-Bildschirmfoto-Werkzeugs. Alle 1.200 Entscheidungen
stimmten mit dem parallel mitgeführten Modellprozess
überein. Das gespeicherte CPU-Modell und die letzte
Aktionskopie wurden gegen das Journal geprüft.

Der Minutenversuch verwendet den Aufruf des regulierten
Arms mit `--steps 1200` und dem pixelgleichen Startbild
des Kurzversuchs. Der erste Startversuch wurde vor der
Übergabe wegen eines abweichenden Bildes verworfen. Die
Auswertung verwendet den ersten passenden Start.
Archiv und Befehle liegen unter
`nerva-action-timing-IBUNpeiY/desktop-direction-minute`.

| Artefakt | SHA-256 |
| --- | --- |
| Start-RGB | `98e00a06d8b7f6e4382b8b823264564e52e1eebce8ec4e69666d530840852659` |
| Modellprogramm | `4a9ab3f968f181752ef9769197b199347709b987a31b773a135730d0d6e07453` |
| Journal | `7f3944661935d75a54c43b9cf7138fd51b5ec0e2f09bf72213cce16d86444515` |
| CPU-Modell | `2b470ffa4c4d4a96360d76d4e7a31ac1a13874b42f88807a965fdccc028e19b1` |

Die passende eingefrorene Kontrolle mit Seed 54 erreichte
1.067 wirksame und 133 blockierte Bewegungen. Sie war
ebenfalls in allen 1.200 Fenstern aktiv. 387 wirksame
Bewegungen führten zur vorletzten Position zurück. Der
Arm erzeugte 384 Klicks und 520 erstmals beobachtete
Handlungsmuster. Der plastische Arm erzeugte 547 erstmals
beobachtete Muster. Beide starteten mit demselben
Kamerabild. Der Unterschied in der Bewegungsausgabe
stammt aus einem einzelnen gepaarten Netzstart.

### Gepaarter Minutenvergleich der Lernregime

Nach Wiederherstellung des zweiten Testgasts wurden alle
vier Arme abgeschlossen. Bei Seed 54 lief der plastische
Arm zuerst. Bei Seed 55 begann der eingefrorene Arm.
Die Startbilder waren pixelgleich. Der Geräte-Audit
prüfte alle 4.800 Fenster. In jedem Fenster sandte das
Modell einen Richtungsbefehl. Die Richtungsregel und die
reguläre Aktionskopie blieben in beiden Lernregimen aktiv.
Die Gefrierbedingung schaltet Lernen, Strukturentwicklung
und Homöostase gemeinsam ab.

| Seed | Lernregime | Ortsänderungen | Blockierte Bewegungen | Rückkehr zur vorletzten Position | Neue Handlungsmuster | Klicks |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 54 | Plastisch | 1.185 | 15 | 387 | 547 | 380 |
| 54 | Eingefroren | 1.067 | 133 | 387 | 520 | 384 |
| 55 | Plastisch | 1.166 | 34 | 355 | 583 | 467 |
| 55 | Eingefroren | 1.082 | 118 | 520 | 425 | 583 |

In diesen beiden Netzstarts gab es mit aktiver Plastizität
mehr wirksame Bewegungen und mehr neue Handlungsmuster.
Die eingefrorenen Modelle erzeugten mehr Klicks. Die
Auswertung zählt ausgeführte Befehle und Zeigerpositionen.
Für die Wiederverwendung einer bestimmten Umweltwirkung
sind eigene Messungen nötig.

Der erste Versuch mit Seed 55 verlor während der Erkundung
die Gastverbindung. Seine Aufnahmen sind archiviert. Der
erfolgreiche Neustart verwendete denselben Startcheckpoint und
bestand die pixelgenaue Prüfung vor der Übergabe.

| Arm | SHA-256 des Journals |
| --- | --- |
| 54 eingefroren | `dae8ecae19183bf01604fb0587b0fa340046b3a3e5eaa0eb20b37995ddc312a8` |
| 55 eingefroren | `871d15eb684f693f29c1938d2ada8b0370edc1d7c64f7fb4b1ad8e8bebc4ed47` |
| 55 plastisch | `82a9fa2857b40c0004ce9cc01cbe1d0352440eee55af085c886e76db54e7de1d` |

### Helligkeitsanpassung in freier Erkundung

Zwei weitere physische Paare starteten auf pixelgleichem
Debian-Desktop und verwendeten dieselbe getrennte
Richtungswahl. Pro Arm wurden 256 Fenster beziehungsweise
12,8 Modellsekunden aufgezeichnet. Seed 54 begann mit der
Standardkodierung, Seed 55 mit aktiver Helligkeitsanpassung.
Der Geräte-Audit bestätigte alle 1.024 Fenster. Jede
Entscheidung stimmte im Live-Vergleich mit dem zweiten
Modellprozess überein.

| Seed | Helligkeitsanpassung | Ortsänderungen | Blockierte Bewegungen | Rückkehr zur vorletzten Position | Neue Handlungsmuster | Klicks |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 54 | Aus | 226 | 30 | 74 | 136 | 29 |
| 54 | Aktiv | 250 | 6 | 78 | 131 | 15 |
| 55 | Aus | 222 | 34 | 74 | 168 | 125 |
| 55 | Aktiv | 185 | 71 | 57 | 163 | 130 |

Die Anpassung ging bei Seed 54 mit mehr und bei Seed 55 mit
weniger wirksamen Bewegungen einher. In beiden Seeds
entstanden etwas weniger verschiedene Handlungsmuster.
Die freien Gastverläufe enthalten unterschiedliche
Folgebilder und Aktionskopien. Der Vorteil bei einer
konkreten Abdunkelung wurde separat in
[Replays mit festen Eingaben](../SENSORY_DESKTOP_RESEARCH.md#lokale-helligkeitsanpassung-im-wahrnehmungspfad)
gemessen. Die Option bleibt experimentell.

Alle vier Originalaufrufe und Journale sind unter
`nerva-action-timing-IBUNpeiY/visual-exposure-live-pair` archiviert.

## Lokale Nutzungshemmung für Klicks und Radaktionen

In der physischen Minute mit lokaler STDP-Ratenkorrektur
gewann Abwärtsrollen bei Seed 54 in 977 Fenstern. In 740
dieser Fenster lag der stärkste Klickkanal höchstens einen
Spike dahinter. Mit `--desktop-button-regulation` erhält
die separate Gruppe für Klicks und Radaktionen dieselbe
begrenzte Nutzungshemmung wie die Richtungsauswahl.
Eine tatsächlich ausgeführte Aktion erhöht nur ihren
lokalen Abzug um drei Punkte. Je Fenster fällt jeder
Abzug um einen Punkt und bleibt zwischen null und 31.
Ein Spike zählt 16 Punkte. Kanäle ohne Spike nehmen
weiterhin an keiner Auswahl teil.

Die Gegenprobe verwendete je 192 aufeinanderfolgende
Originalbilder mit den tatsächlich ausgeführten
Aktionskopien beider Netzstarts. Die Entscheidung für
Tastatur und Richtung blieb in sämtlichen Fenstern gleich.
Die ursprünglichen Motorvektoren und Modellzeiten
stimmten exakt mit dem Replay überein.

| Seed | Bedingung | Abwärtsrollen | Aufwärtsrollen | Linksklick | Rechtsklick |
| ---: | --- | ---: | ---: | ---: | ---: |
| 54 | Aufzeichnung | 155 | 16 | 8 | 13 |
| 54 | Nutzungshemmung im Replay | 34 | 49 | 58 | 51 |
| 55 | Aufzeichnung | 1 | 84 | 0 | 107 |
| 55 | Nutzungshemmung im Replay | 61 | 31 | 45 | 55 |

Die veränderten Befehle wurden im Replay nicht an den
Gast gesendet. Der Versuch prüft die Auswahl bei
festgehaltener Vorgeschichte. Die Wirkung im Gast mit
eigener Rückkopplung erfordert den physischen Vergleich.
Der zusätzliche Zustand für Klicks und Rollen wird in
CPU-Checkpoints der Version 4 gespeichert, einschließlich
ausstehender Rückmeldungen. Ohne die Option gilt das
jeweils bisherige Format.

Für die bestehende getrennte Richtungsauswahl wird der
zusätzliche Schalter gemeinsam mit `--split-desktop-motor`
und `--desktop-direction-regulation` gesetzt. Die
Replay-Protokolle liegen unter
`nerva-action-timing-IBUNpeiY/button-regulation.HQwFzm1Y`.

Im ersten physischen Ausschnitt mit Seed 54 waren die
Startpixel identisch. Für beide Varianten bestätigte der
Geräte-Audit alle 192 Fenster. Gegenüber der Minute mit
Ratenkorrektur allein nahm Abwärtsrollen von 155 auf 88
ab. Die Klicks stiegen von 21 auf 69 und die Zahl der
verschiedenen Handlungsmuster von 126 auf 158. Zugleich
sanken die wirksamen Zeigerbewegungen von 187 auf 155.
Der reale Bilderstrom kann sich durch die anderen Klicks
und Radaktionen ändern und damit die Richtungswahl in
späteren Fenstern beeinflussen.

Nach der vollständigen Modellminute bestätigte der
Geräte-Audit alle 1.200 Fenster. Beide Bedingungen
erzeugten in jedem Fenster eine Ausgabe. Die zusätzliche
Nutzungshemmung brachte häufiger Klicks und mehr neue
Muster hervor. Der Zeiger wurde zugleich häufiger am
Bildschirmrand blockiert.

| Maß für Seed 54 | Ratenkorrektur | Ratenkorrektur und Nutzungshemmung |
| --- | ---: | ---: |
| Verschiedene Handlungsmuster | 341 | 447 |
| Links- und Rechtsklicks | 142 | 425 |
| Abwärtsrollen | 977 | 560 |
| Wirksame Zeigerbewegungen | 1.165 | 855 |
| Blockierte Bewegungen | 35 | 345 |

Der zweite gepaarte Versuch zeigte ebenfalls eine größere
Vielfalt. Bei Seed 55 sank die Klickzahl und die Zahl der
wirksamen Zeigerbewegungen nahm zu.

| Maß für Seed 55 | Ratenkorrektur | Ratenkorrektur und Nutzungshemmung |
| --- | ---: | ---: |
| Verschiedene Handlungsmuster | 356 | 527 |
| Links- und Rechtsklicks | 629 | 596 |
| Abwärtsrollen | 7 | 198 |
| Wirksame Zeigerbewegungen | 881 | 988 |
| Blockierte Bewegungen | 319 | 212 |

Die Startpixel waren in beiden Paaren identisch und der
Geräte-Audit bestätigte alle 4.800 Fenster. Die vollständigen
Geräteprotokolle liegen im Unterverzeichnis `physical` des
privaten Archivs.

| Arm | SHA-256 des Journals |
| --- | --- |
| 54 Basis | `17660114682f99cfee280fd205dd970244935fb893b07112777d47cc8a7d6abc` |
| 54 mit Anpassung | `8f0e856531a506152a495a0750a0a2385c4dce2e2e3124cbc91ed0de0528ad9a` |
| 55 Basis | `596960c24d7584865c1a3e08de13fa5ef39f05be12a38a2de6645d513eb9b10c` |
| 55 mit Anpassung | `9c841ce254a80555338b102fcc3337d2d9229cc4d32483398489b580991eba74` |
