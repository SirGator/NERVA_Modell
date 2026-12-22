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
