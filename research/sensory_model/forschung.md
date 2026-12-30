# NERVA Sensory und das reguläre Sehmodell

[Vier Regionsfunktionen im Experiment](../REGIONEN_TEST.md) ·
[Welche Regionen und Gewebe braucht NERVA?](../REGIONEN_UND_GEWEBE.md) ·
[Kleinhirn und Zeitsteuerung](../KLEINHIRN_MATHEMATIK.md) ·
[Erreichbarkeit im Kern mit Lean-Beweisen](../sensory_model/region_paths.md)

[Wie Anfangsverschaltung und Lernen die Tastenauswahl verändern](visual_paths.md) ·
[Ursachen motorischer Stille](../SENSORY_TIEFENRECHERCHE.md) ·
[Forschungsauftrag für fortlaufende VM-Sitzungen bis zu 30 Tagen Modellzeit](../SENSORY_LANGZEITFORSCHUNG_GOAL.md)

**Was bleibt von einer Regel, wenn NERVA die richtige Antwort
nicht mehr gibt?** Ein Beispiel liefert die Frage nach der
Position eines Zeichens. Zwei Netze sehen dasselbe Bild und
lernen zunächst entgegengesetzte Antworten. Nach dem Weiterlernen
versagen beide. Wenn jedes Netz nach demselben Eingriff seine
eigene frühere Antwort zeigt, muss noch Information über seine
erste Lernerfahrung vorhanden sein. Das gelang in der
[Schwellenprobe](question_shift_confirmation.md) in **225 von
864 Fällen**, ohne ein Gewicht zu verändern.

## Welche Frage beantwortet welcher Versuch?

| Frage | Befund | Ausprobieren |
|---|---|---|
| Kann NERVA eine Auswahlregel auf ungeübte Zeichen übertragen? | Mit verzögerter Hemmung und 22 frühen Eingängen stimmte die innere Auswahl in [1.728 von 1.728 Prüfungen](time_gate_confirmation.md). Für diese Zeichen war keine Bewegung geübt. | [Zeitliche Störung](full_cue.md) |
| Kann es ein Bild aus überlagerten Signalen rekonstruieren? | Eine örtliche Vorhersage mit kleinen Zellgruppen und Nachbarverbindungen rekonstruierte [252 von 252 Bildern](field_regions.md) mit korrekten Pixeln und Elektroden. Die sechs Cursororte waren bekannt. | [Bewegte RGB-Bilder](question_model.md#die-vorhersage-auf-aktive-bereiche-begrenzen) |
| Wie viel Störung verträgt der Abruf? | In der [Zeitprüfung](time_gate_confirmation.md) blieben bei 22 frühen Eingängen alle 432 Entscheidungsfälle erhalten. Bei 23 scheiterten alle. | [Vollständige und abgebrochene Fragen](full_cue.md) |
| Bleibt die erste Regel nach weiteren Übungen abrufbar? | Bei einer Gewichtsgrenze pro Quelle gelangen nach 192 neuen Übungen [216 von 432 Fällen für beide Regeln](question_confirmation.md). Bei gleicher erlaubter Summe pro Ziel gelang keiner. | [Zwei Regeln speichern und laden](question_model.md) |
| Kehrt eine verlorene Regel beim Wiederlernen schneller zurück? | Nach 192 Gegenübungen hatte das früher geübte Netz [7,03 Prozentpunkte Vorsprung](reacquisition.md) bei der Positionsregel gegenüber der gleichen Gegenübung ohne Vorerfahrung. Ein frisches Netz lag seinerseits 6,74 Punkte vor ihm. | [Gewichte zwischen Netzen übertragen](exchange_confirmation.md) |

Die Zahlen stammen aus getrennten Versuchen. Ein vollständiger
Entscheidungsfall verlangt oft viele richtige Einzelantworten
einschließlich Stille bei leerem Ziel. Die Rekonstruktion betrifft
die Sensorik. Bei einer ungeübten Bewegung kann die innere
Auswahl richtig sein, ohne dass es eine Solltaste gibt. Wiederholte
Bilder desselben Starts sind voneinander abhängig.

## Vier mögliche Deutungen

* **Auswendig gelernt.** Nur die geübten Fälle gelingen. Dieses
  Muster ist mit Auswendiglernen vereinbar. Bei einem neuen Zeichen
  kann aber schon die sensorische Erkennung scheitern. Deshalb
  messen wir auch das [weitergeleitete Bild](field_regions.md).
* **Verstanden.** Als Hinweis auf Regelübertragung verlangen wir
  neue Kombinationen, andere Bildansichten und entgegengesetzte
  Bedeutungen bei gleichem Eingang. In der [Umkehrprüfung](reversal.md)
  gelangen 420 von 432 Fällen über drei aufeinanderfolgende
  Zuordnungen hinweg. Der Befund gilt für diese Aufgabenfamilie.
* **Zugriff verloren.** Bei zwei früher gegensätzlich trainierten
  Netzen muss jedes seine eigene alte Regel zurückgewinnen.
  Bei einer [zweiten Stichprobe](question_paths.md) half die
  Schwellenänderung allein in 189 Fällen, die Begrenzung der
  Fragegewichte allein in 81. In 15 Fällen half jeder Eingriff
  einzeln. Das ergibt 285 verschiedene Fälle. Die Eingriffe wurden
  getrennt geprüft. Ein gleichzeitiger Abruf beider Regeln gelang
  dabei nicht.
* **Entverstanden.** Diese Arbeitsbezeichnung meint einen Verlust
  der gelernten Zusammenhänge selbst. Ein vergeblicher Abruf
  reicht als Beleg nicht aus. In der zweiten Stichprobe erfüllten
  sechs der 864 Fälle schon die Anfangsbedingung nicht. Bei den
  übrigen 573 Fällen ohne Rückkehr bleibt die Ursache offen.
  Im [Langzeitvergleich](return_curve.md) verschwand auch der
  messbare Vorsprung beim erneuten Üben. Weitere Spuren in
  ungeprüften Zuständen bleiben möglich.

## Was wir am regulären Modell prüfen können

Die [laufende Anwendung](../../Modell/README.md) verbindet
Bildeingang, Verarbeitung, Gewichtslernen, Entwicklung und
Tastatur. Die gleichen Rust-Komponenten lassen sich auf
reproduzierbaren Bildfolgen mit festen Kontrollen messen.
In diesen Versuchen gibt es keine vorgegebene korrekte Taste.

| Eingriff oder Vergleich | Was sich damit trennen lässt |
|---|---|
| [Gewichte am Eingang und im Kern vertauschen](visual_placement.md) | Schon der untrainierte Aufbau reagiert empfindlich auf die Eingangsgewichte. Eine starke Reaktion allein lokalisiert den Speicher der Übung nicht. |
| [Freisetzung zurücksetzen](visual_release.md) und [Zellzustände übertragen](visual_cell.md) | Bei gleichen Gewichten reproduzieren kurzzeitige Ströme und Schwellenanpassung im hippocampalen Profil 177 von 220 unterschiedlichen Kernantworten. Die Spannung allein reproduziert 37. Die ursprüngliche Nachwirkung verschwindet nach fünf Sekunden. |
| [Lernregel und Pause](visual_rules.md) | Nach dem letzten Bild änderten sich in einer halben Sekunde ohne Impulse 5.944 Gewichte im kortikalen und 3.432 im hippocampalen Profil, summiert über je 24 Starts. Das Löschen der kurzfristigen Spuren verhinderte diese Änderungen. |
| [Restbeträge nach zwei Bildfolgen](visual_carry.md) | Die Zahl veränderter Endgewichte stieg von 50.532 auf 105.040. Bei 2.304 Bildpaaren wichen elf Kernimpulsfolgen und acht motorische Impulsfolgen ab. Alle Tastenauswahlen blieben gleich. |
| [Hemisphären und innere Verschaltung](visual_hemispheres.md) | 672 Schaltungen mit 1, 2, 3, 4, 6, 8 oder 16 Teilen und der räumlichen Referenz durchliefen beide Übungsreihenfolgen. Keiner der vier geplanten Vergleiche erreichte den geforderten Erhalt. |
| [Kleine Gewichtsänderungen im VGA-Gast](visual_guest.md) | Bei einem Start gingen alle Beiträge durch Rundung verloren. Mit Restbeträgen änderten sich 524 Endgewichte. Die Tastenauswahl blieb gleich. |
| [Dasselbe Bild auf 24 neuen Starts](visual_frame.md) | Im räumlichen Kern erfüllten 23 von 24 Starts das Kriterium für vollständigen Rundungsverlust, bei vier Teilen mit Zellgruppen 22 von 24. Beide Speicherverfahren führten in allen 96 Paaren zu denselben Impulsen und Tasten. |
| [Wachstum in 288 kurzen VM-Sitzungen](visual_growth.md) | Bei vier Hemisphären lagen rund 75 % der erhaltenen alten Kontakte und 22,5 bis 24,1 % der erhaltenen neuen Kontakte innerhalb eines Teils. Die räumliche Verteilung freier Nachbarn ergibt ähnliche Anteile wie die beobachteten Neubildungen. |

### Welche Regionen lohnen sich?

Eine [Vorhersageregion](regulation.md) unterdrückte in allen
1.728 Fällen mit leerer Zielposition die Bewegung. Ohne sie blieb
das Modell 1.105 Mal still. Mit besetztem Ziel trafen beide
Varianten 1.724 Mal. Bei der [Zeitregion](timing_pairs_confirmation.md)
hing die Wirkung des Lernens von der Hemmung ab. Mit vier Teilen
und 22 gleichzeitigen Störimpulsen traf sie bei einem Gewicht von
0,10 den Zeitpunkt 2.273 von 3.120 Mal, mit festen Kontakten 845 Mal.
Bei 0,13 lautete das Verhältnis 2.388 zu 3.105. Die Stärke der
Hemmung änderte damit die Rangfolge.

Diese Befunde begründen gezielte Versuche mit zusätzlichen
Verbindungen. Anatomische Namen sind hier Orientierungshilfen.
Die [zusätzlichen Regionen](../sensory_organization/regions.md),
die [lokale Kontaktbildung](../sensory_organization/local_development.md)
und die [Zeitregion](timing_tissue.md) verwenden das gemeinsame
Framework. Im regulären Modell legt die Aufteilung nur die
Anfangsverdrahtung fest. Neue Kontakte können die Grenzen
überschreiten. Die [Tokenports](../token_ports/README.md)
sind gesondert dokumentiert.

## Lokal nachprüfen

Die folgenden Aufrufe beginnen in `NERVA_Modell/research`.
Das [Buildskript](build.py) liest die benötigte Framework-Version
aus dem Git-Archiv des benachbarten Projekts `NERVA`. Es wechselt
dort keinen Branch. Für `--offline` müssen die Rust-Abhängigkeiten
lokal verfügbar sein. Die Aufrufe starten keinen Gast und senden
keine Tasten.

```sh
python3 -B -S -m sensory_model.build --offline --test --vm
target/release/nerva-vm inspect --hemispheres 4 --clusters 4 --architecture hippocampal
python3 -B -S -m sensory_model.visual_frame
python3 -B -S -m sensory_model.visual_growth
python3 -B -S -m sensory_model.build --offline --test --visual-placement
python3 -B -S -m sensory_model hemispheres --seed 31720 --hemispheres 4 --layers 4
python3 -B -S -m sensory_model rules --seed 31650 --architecture hippocampal --neuromodulation
python3 -B -S -m sensory_model.build --offline --test
python3 -B -S -m sensory_model recall --seed 31580 --motion 111 --regional --question-cap 1.3
```

Der [Einstieg in Sensory](README.md) enthält eigene Bildfolgen,
Training und Speicherung. Die [Anleitung für das laufende Modell](../../Modell/README.md#hemisphären-und-innere-verschaltung)
erklärt den separaten Test in einem eigenen VGA-Gast. Die
[Übersicht zur Netzorganisation](../sensory_organization/README.md)
führt zu den Einzelversuchen und Kontrollbedingungen.
