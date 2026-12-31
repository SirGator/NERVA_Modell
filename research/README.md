# Research-Harness

[Intrinsische Plastizität und der Vergleich mit Paar-STDP](observatory/INTRINSIC.md) ·
[Langzeitvergleich mit Ratenkorrektur, Abbau und Motorzubau](observatory/RATE_COMPARISON.md) ·
[Warum wird NERVA bei weiterem Lernen stiller?](observatory/ATTENUATION.md) ·
[Wiederkehrende Synapsen, Bildinformation und Verhalten auf derselben Entwicklungslinie](observatory/LINE_RESEARCH.md) ·
[Freie Debian-Beobachtung, Dunkelphasen und Kontaktabbau](observatory/OPEN_LINE.md)

[Zusammenspiel der vier Funktionen](REGIONEN_ZUSAMMENSPIEL.md) ·
[Vier Regionsfunktionen im Experiment](REGIONEN_TEST.md) ·
[Welche Regionen und Gewebe braucht NERVA?](REGIONEN_UND_GEWEBE.md) ·
[Kleinhirn und Zeitsteuerung](KLEINHIRN_MATHEMATIK.md) ·
[Erreichbarkeit im Kern mit Lean-Beweisen](sensory_model/region_paths.md)

[Tiefenrecherche zu Motorik, Lernen und Langzeitstabilität](SENSORY_TIEFENRECHERCHE.md) ·
[Langzeitforschung mit NERVA Sensory von einer Stunde bis 30 Tage](SENSORY_LANGZEITFORSCHUNG_GOAL.md)

[Was bleibt von einer gelernten Regel?](sensory_model/forschung.md) ·
[Hemisphären im regulären Sehmodell](sensory_model/visual_hemispheres.md)

[Sensory lokal trainieren und anwenden](sensory_model/README.md) ·
[Leere Zielpositionen](sensory_model/regulation.md) ·
[Hemisphären und innere Verschaltung](sensory_organization/README.md)

[Ursprünglicher Katalog H01–H74 und Bezüge zu späteren Versuchen](katalog/README.md)

[LR-0086 · Handlungsauswahl und Baby-0](NDM-1.md) ·
[Messungen und Replay](ndm_choice/README.md) ·
[Isolierte Entwicklungsumgebung](baby0/README.md) ·
[Skalierung bis 65.536 Zellen](ndm_scale/README.md)

[LR-0085 · NDM-0](NDM-0.md) ·
[Gemeinsames Gewebe](ndm0/README.md) ·
[Späte Handlungswirkungen](ndm_late/README.md) ·
[Debian und Forschungsansicht](ndm_desktop/README.md)

[LR-0084 · Lokale Signalweiterleitung und Exploration](LR-0084.md) ·
[Budget und Verkettung](flow_control/README.md) ·
[Visuelle Regulation](field_regulation/README.md) ·
[Motorik und Gewöhnung](action_loop/README.md)

[LR-0081 bis LR-0083 · Robuste Verkettung](LINK_ROBUSTNESS.md) ·
[Grad und Masse](density_links/README.md) ·
[Überlappung](overlap_learning/README.md) ·
[Zeitliche Übertragung](timing_links/README.md) ·
[Zwischenantworten](dense_transfer/REENTRY.md)

[LR-0080 · Fortgesetzter Erwerb und Verkettung](LR-0080.md) ·
[Getrennt gelernte Reizpaare](link_learning/README.md) ·
[Erwerb und Erhalt](experience_ladder/README.md) ·
[Hemmung beim Abruf](recall_switch/README.md) ·
[Übertragung bei konkurrierenden Zeichen](local_vision/README.md)

[Sensory · Hemisphären, Regionen und innere Verschaltung](sensory_organization/README.md)

[LR-0079 · Entwicklung an festen Zellorten](STABLE_ORGANIZATION.md) ·
[Mustertrennung und Gedächtnis](separation/REPORT.md) ·
[Archiv und Checkpoints](stationary/README.md) ·
[Sensorik und Rückwege](fixed_vision/README.md) ·
[Reifung](maturation/README.md) ·
[Regionale Größen](relay_scaling/README.md)

Der Harness führt kontrollierte Versuche mit festen Konfigurationen,
Parameterrastern, Seeds und Kontrollgruppen aus. Er prüft Replay und
Ergebnisintegrität und stellt externe Analysen sowie einen SQLite-Katalog
bereit. Neuronale Mechanismen stammen aus NERVA und dem laufenden Modell.

[Einstieg](../README.md#einstieg) · [Lean-Prüfungen](https://github.com/SirGator/NERVA_Math) ·
[Protokolle und Methoden](dokumentation/README.md) ·
[Ablage und Reproduktion](ARCHIVING.md) · [Modell und Versuche](../README.md)

[Lokale Konkurrenz und Erhalt selektiver Antworten](selectivity/README.md)
untersucht die Wirkung neuer Kontakte und ihrer anfänglichen Stärke.
Ergänzend prüfen [zwei Debian-Bildreihen](selective_vm/README.md)
den Darstellungstransfer und [Wachstumsversuche](child_integration/README.md)
die erste Aktivität und ausgehenden Signale neuer Zellen.

[Räumlich-zeitliche Selbstorganisation unter lokalen Ressourcenlimits](aesm/README.md)
prüft veränderliche Kontakte und Laufzeiten, den Erhalt neuer Reaktionen
und Wachstum. Die [Folgeversuche zu Fernkontakten und Tochterzellen](aesm_paths/README.md)
prüfen die Wirkung unterbrochener Wege und eine Erreichbarkeitsgrenze.

[Framework und Regression](framework/README.md) beschreibt die beiden
Bauwege, den Vergleich der VM-Checkpoints und die Wiederholungen von
LR-0072 bis LR-0074.

[Zeitliche Verarbeitung und Erwerb](temporal_access/README.md) prüft
verschiedene Vorlaufzeiten sowie den nacheinander erfolgenden Erwerb
zweier Impulsfolgen in einer kleinen Funktionskontrolle.

[Räumliche Skalierung](spatial_scaling/README.md) vergleicht feste Dichte
und festes Volumen. Ankunft einer Nachricht, Entladung der Zielzelle
und Erhalt der zeitlichen Struktur werden getrennt gemessen.

[Neuronale Dimensionierung und regionale Abhängigkeiten](neural_scaling/README.md)
vergleicht Auflösung, Zellzahl, Kontaktbudget und zeitliche Auslese.
Der [Forschungsbericht](neural_scaling/REPORT.md) enthält den vorab
festgelegten Vorhersagetest, die frischen Debian-Aufnahmen und die
Gegenproben zu lokaler Entwicklung und Gedächtnis.

[Sensorische Wahrnehmung und lokale Regulation](sensory_field/README.md)
vergleicht adressierte RGB-Änderungen, räumlich wiederholte Rezeptorfelder,
Lernen in einer fortlaufenden Debian-Sitzung und kausale Unterbrechungen
der Rückwege im selben Gewebe.

[Räumliche Entwicklung im Debian-Versuch](morphogenesis/README.md)
vergleicht überlagerte Wachstumsvorräte, den Erhalt früher Antworten
bei weiterem Lernen und Rückwege einer nachträglich gebildeten Schicht.

[Lernbare Generalisierung im Debian-Gast](generalization/README.md)
vergleicht zeitliche Bildpaarung, fortgesetztes Lernen zweier Befehle
und lokale Konkurrenz bei unerwarteten Tastenwirkungen. Einzelwerte,
Gegenproben und die Nachrechnung der Sensorverläufe sind enthalten.

Der [schnelle synaptische Speicher](fast_memory/README.md) verbindet
Versuche zur visuellen Übertragung mit mehrstufigem Abruf, einer
[Textfortsetzung](fast_memory/INDEX.md) und einer
[Lesedemo](fast_memory/READING.md). Die Auswertung trennt die
Vorgaben des Versuchsprogramms von den gemessenen NERVA-Potenzialen.

Der [deutsche Leser mit Satzbezug](sequence_memory/README.md) lernt aus
Geschichten und vollständigen Antworten, welche Wortadressen er speichert
und wie er die nächsten Wörter ausgibt. [Die Messungen](sequence_memory/RESULTS.md)
zeigen, wann ein früherer Name hilft und wie die Genauigkeit bei
frei formulierten Fragen abfällt.

Der [Leser für deutsche Sachfragen](passage_memory/README.md)
gibt Textstellen mit Zeilennummer aus. Die [Vergleiche](passage_memory/RESULTS.md)
trennen selbst gelernte Merkmale, einen zusätzlichen Sprachencoder,
die Entscheidung durch NERVA-Zellen und die Belegprüfung.

Die [Suche in einer Textsammlung](document_memory/README.md)
verbindet den Leser mit einer gelernten Quellenprüfung. Die
[Auswertung](document_memory/RESULTS.md) vergleicht 3 394 Fragen
mit und ohne gezieltes Weiterlesen.

Mit [zwei Lesern](context_memory/README.md) kann NERVA die Grenzen
einer Antwort gemeinsam auswählen und auf Wunsch kürzere Zitate
bevorzugen. Die [Auswertung](context_memory/RESULTS.md) trennt
Wortüberlappung, exakte Antworten und Übertragung auf neue Fragen.

Mit dem [lokalen Lernspeicher](edit_memory/README.md) lassen sich
deutsche Antworten lehren, korrigieren und nach einem Neustart
abrufen. Die [Versuche](edit_memory/RESULTS.md) messen, wann eine
Erinnerung zur Frage passt und wie sich die Verlässlichkeit
widersprüchlicher Beobachtungen einschätzen lässt.

Das [visuelle Arbeitsgedächtnis](working_memory/README.md) verbindet
die Impulse des H100-Rings mit einer späteren Anweisung. Die
[Messungen](working_memory/RESULTS.md) prüfen die Reihenfolge der
Ausgabe, die Anpassung an eine zweite Schrift und den Nutzen einer
gezielten zweiten Aufnahme.

Der [Seitenleser](visual_reader/README.md) kann eine getippte Frage
an Bilder und gerasterte PDF-Seiten beantworten und die Fundstelle
markieren. Die [Vergleiche](visual_reader/RESULTS.md) trennen
Schrifterkennung, Wahl der Seite und Auswahl der Antwort. Zwei
Kontrollen lernen mit jeweils nur einem der beiden Eingangssignale.

Der [Leser mit zeitlicher Kopplung](binding_reader/README.md) hält
den Anfang eines Zitats in NERVA-Zellen und bewertet das Ende mit
dem verbliebenen Potenzial. Die [Vergleiche](binding_reader/RESULTS.md)
umfassen deutsche Texte, Bildseiten und eine externe Referenz.
Ein [Zusatzversuch](binding_reader/CHOICE.md) untersucht, wann
eine kurze Hemmung nach einem Quellenwechsel hilft oder schadet.

Der [Satzschreiber](answer_memory/README.md) verbindet eine oder
zwei Textstellen mit Wörtern der Frage. Die
[Auswertung](answer_memory/RESULTS.md) trennt den Einfluss
zweier Zellspuren von der Wahl des Belegs und der Satzqualität.

Das [Forschungsprogramm für 20 Fähigkeiten](capability_lab/PROGRAMM.md)
untersucht die Voraussetzungen von Lernen und Übertragung.
Im [Lernlabor](capability_lab/README.md) lassen sich Zellzahl,
Verschaltung, Erfahrung und die Hemmung zwischen zwei gelernten
Stufen getrennt prüfen. Die [Ergebnisse](capability_lab/RESULTS.md)
umfassen auch neue Zuordnungen, Korrekturen und Lehrfehler.

Die [Versuche zu Rückfragen und Lernkapazität](corroboration/README.md)
prüfen, welche Antworten NERVA durch zusätzliche Beobachtungen
berichtigen kann. Die [Ergebnisse](corroboration/RESULTS.md)
trennen die Grenze einer additiven Ablesung vom Nutzen freier
Zellen und vom Einfluss vortrainierter Sprachmodelle.

Der [Versuch zu deutschen Absichten und Ausnahmen](allocation/README.md)
verbindet eine gelernte Zuordnung mit begrenzten Speicherplätzen.
Die [Auswertung](allocation/RESULTS.md) trennt Erwerb, Erhalt und
Übertragung und vergleicht die Antworten mit GELECTRA und Qwen.

Der [Versuch zu Rückfragen](clarification/README.md) prüft
zweite Formulierungen und ausdrücklich bestätigte Bedeutungen.
Die [Messungen](clarification/RESULTS.md) trennen fehlende
Information, begrenzten Speicher und Fehler der Lernregel.

Der [Versuch zu deutschen Aufträgen](role_memory/README.md)
verbindet Absichten mit Wortrollen und prüft, wann eine Korrektur
auch in anderen Sätzen gelten darf. Die [Ergebnisse](role_memory/RESULTS.md)
enthalten den Vergleich mit GELECTRA und die Grenzen der Übertragung.

Der [Rückweg von den Wortrollen zur Absicht](role_feedback/README.md)
prüft an deutschen Aufträgen, ob eine zweite Sicht die erste Wahl
verbessert. Die [Ergebnisse](role_feedback/RESULTS.md) trennen
richtige Vorschläge von tatsächlich gewählten Antworten.

Der [Leser für eingebettete Aufträge](segment_memory/README.md)
verbindet getrennte Satzteile und kann in einer Erinnerung einen Anruf
mit eigener Kontaktsuche erkennen. Die [Auswertung](segment_memory/RESULTS.md)
trennt gespeicherte Teilaufträge, neue Kombinationen und die Grenzen
der Wortkopie.

Die [Wortgruppen aus dem Satzumfeld](category_memory/README.md)
entstehen ohne markierte Rollen. Die [Messungen](category_memory/RESULTS.md)
zeigen, welche Information beim Zusammenfassen verloren geht und
wann die Gruppen beim Lesen deutscher Aufträge helfen.

Der [zweisprachige Leser](continual_reader/README.md) lernt im
gespeicherten Zustand eine zweite Sprache. Die [Auswertung](continual_reader/RESULTS.md)
zählt alte Verluste, neue Treffer und vollständig gelöste Auftragspaare.
Ein eigener Zeichenleser erschließt die Wortgrenzen bei freier Eingabe.

Der [Schreiber](response_memory/README.md) formuliert gelesene Aufträge
und englische Dialogantworten aus vorgegebenen Angaben. Die
[Auswertung](response_memory/RESULTS.md) prüft Wiederholungen, vertauschte
Rollen und was ein einzelnes zusätzliches Beispiel verändern kann.

Der [Leser für Satzrollen](event_memory/README.md) beantwortet verschiedene
englische Fragen zum selben Satz. Die [Auswertung](event_memory/RESULTS.md)
trennt die Wirkung der Eingangsbreite, der Frageform und der Wortbezüge.
Sie prüft auch, wann ein vollständiger Tausch von drei Antworten die
einzelnen Paarvergleiche widerlegt.

Die [zweite Wahl](revision_memory/README.md) prüft bis zu acht eigene
Antwortvorschläge zu einem Satz oder Absatz. Die [Ergebnisse](revision_memory/RESULTS.md)
zeigen, wie viele Antworten der zweite Leser verbessert, welche er
verschlechtert und wie oft er bei fehlenden Belegen trotzdem antwortet.

Der [Belegleser](support_memory/README.md) lernt aus englischen
Rezensionen und behält den bisherigen Leser für Sachtexte.
Die [Messungen](support_memory/RESULTS.md) zeigen getrennt, wie oft
er den passenden Leser wählt, die Antwort findet und sie freigibt.

Der [Zahlenleser](quantity_memory/README.md) wählt für jede Frage
zwischen Textstellen und vorgegebenen Rechenwegen. Die
[Gegenproben](quantity_memory/RESULTS.md) prüfen geänderte Operanden
und den Verlust früherer Antworten nach zusätzlichem Unterricht.

## Selbstorganisation und synaptische Plastizität

[Emergent Functional Regionalization](regionalization/README.md)
untersucht die Entstehung funktionaler Gruppen ohne vorgegebene Rollen.
Die [kontrollierte Reihe EFR-01](regionalization/RESULTS.md) vergleicht
fünf Netzgrößen, gleiche Sensoren und wechselnde Umwelten. Der
[Desktop-Versuch EFR1](regionalization/EFR1-results.md) prüft
getrennt davon echte Bildschirmreize.

Der [zeitlich verzögerte Abruf](regional_recall/README.md) prüft,
ob ein späterer Hinweis einen von zwei gespeicherten Werten auswählt.
Die [Gegenproben](regional_recall/RESULTS.md) trennen den Einfluss
der Gruppengrenzen von der bloßen Zahl übertragender Kontakte.

Der [Versuch zur Metaplastizität](plastic_memory/README.md)
untersucht, wann wiederholte Impulsfolgen eine Zuordnung stabilisieren
und wie gut sich die Zuordnung danach ändern lässt.

## Beobachtung und Skalierung

Die [Netzbeobachtung in Debian 13](observatory/README.md) verbindet
ein durchgehend plastisches Modell mit einem isolierten Desktop.
Die [Ergebnisübersicht](observatory/RESULTS.md) trennt neuronale
Reaktionen, hybride Referenzen und externe Prüfungen.

[Kleine Welten für die Regelentdeckung](discovery/README.md) untersuchen
Mengen, logische Schlüsse, Listenprogramme und die Wiederverwendung des
synaptischen Gedächtnisses. Der [Versuch mit zyklischen Programmen](discovery/cycles/README.md)
prüft, wie viele einzelne Beobachtungen ausreichen, um eine verborgene
Operationsfolge zu entdecken, zu korrigieren und zu übertragen.

[Python-Code erzeugen und reparieren](discovery/coding/README.md) zeigt
die Programmierung aus Beobachtungen und die Anwendung der gelernten
Bausteine auf vorhandene Quelldateien. Die [Graphenversuche](discovery/graphs/README.md)
übertragen Klauseln aus dem Objektlabor auf Softwareabhängigkeiten.

## Voraussetzungen und erster Lauf

[Debian-Desktop und Lernlänge](dokumentation/gui-skalierungsversuch.md)
beschreibt die Navigation in Thunar, die A/D-Aufgabe im GTK-Fenster und
das reproduzierbare [Experiment mit fünf Lernlängen](config/gui_navigation.toml).
Die [Untersuchung zur Lernstabilität](dokumentation/gui-skalierungsversuch.md#lernstabilität)
vergleicht nach 256 Trainingsepisoden die Weiterleitung der Bildsignale
und die tatsächlichen Tastendrücke auf 24 weiteren Seeds.
Der [Vergleich der Projektionen](dokumentation/gui-skalierungsversuch.md#verteilte-projektion-für-größere-netze)
prüft die Signalübertragung mit einer eingefrorenen Kontrolle.
[Eine Million Verarbeitungsneuronen in Debian 13](dokumentation/million-20261211/)
zeigt beide durchgehenden Filme und dokumentiert die Grenzen der Richtungswahl.

[Visuelle Kontingenz](VISUAL_CONTINGENCY.md) testet auf entwickelter Struktur,
ob unverstärkte rekurrente Gewichte den Abruf einer zeitlich folgenden,
räumlich getrennten Seheingabe tragen. Zwei gegensätzliche Zuordnungen und
eine balancierte Belichtung dienen als Kontrollen.
[Ergebnisse auf fünf neuen Seeds](VISUAL_CONTINGENCY_RESULTS_20261123.md).
[Elektrische Pfaddiagnose der zehn Records](CONTINGENCY_ELECTRICAL_RESULTS_20261123.md).
[Modulationsvergleich auf identischer Trainingshistorie](CONTINGENCY_CHEMICAL_RESULTS_20261123.md).
[Rekurrente Abrufkapazität auf fünf neuen Seeds](CONTINGENCY_CAPACITY_RESULTS_20261123.md).
[Herkunft der Gewichtsänderungen auf stillen Abrufpfaden](CONTINGENCY_ELIGIBILITY_RESULTS_20261123.md).
[Core-Homöostase auf diesen Pfaden](CONTINGENCY_CORE_HOMEOSTASIS_RESULTS_20261123.md).
[Strukturplastizität und Abruf aus dem trainierten Zustand](CONTINGENCY_STRUCTURAL_RESULTS_20261123.md).
[Kandidatenscores und Nutzungszeitgeber an den Wartungszeitpunkten](CONTINGENCY_STRUCTURAL_DECISIONS_RESULTS_20261123.md).
[Explorative Synapsenbildung und Kantenerhalt im Gegenversuch](CONTINGENCY_STRUCTURAL_EXPLORATION_RESULTS_20261123.md).
[Gewichtskonsolidierung nach Rekrutierung stiller Relais](CONTINGENCY_CONSOLIDATION_RESULTS_20261123.md).
[Normgleicher Abrufvergleich auf gewachsenen Graphen](CONTINGENCY_GROWN_DOSE_RESULTS_20261123.md).
[Abruf nach Abzug des balancierten Gewichtsmusters](CONTINGENCY_GROWN_RESIDUAL_RESULTS_20261123.md).
[Lokale Ratenkorrektur und Abruf nach zwei aufeinanderfolgenden Lernphasen](CONTINGENCY_LIVE_RATE_RESULTS_20261123.md).
[Erwartungstreue lokale Ratenkorrektur, gepaarter Ratefix-Vergleich](CONTINGENCY_LIVE_RATE_RATEFIX_RESULTS_20261125.md).
[Kausale Prüfung neuer Kanten und älterer Gewichte beim B-Abruf](CONTINGENCY_B_FACTOR_RESULTS_20261123.md).
[A-Erhalt und B-Erwerb bei gekreuzten Bildungsregeln](CONTINGENCY_LIVE_GROWTH_RESULTS_20261123.md).
[A-Abruf nach Blockade und Transfer neu gebildeter Kanten](CONTINGENCY_A_TRANSFER_RESULTS_20261123.md).
[A-Abruf nach gezieltem Quellentausch und Einzelblockaden](CONTINGENCY_A_SOURCE_RESULTS_20261123.md).
[A-Abruf bei gleicher Dosis und verschobenen Ankunftszeiten](CONTINGENCY_A_TIMING_RESULTS_20261124.md).
[Prospektiver A/B-Test mit vorlaufbasierter Kantenwahl](CONTINGENCY_LEAD_GROWTH_RESULTS_20261124.md).
[Aufgeschobene explorative Kantenbildung im A/B-Lernen](CONTINGENCY_DEFERRED_GROWTH_RESULTS_20261125.md).

[MLD-03](MLD03.md) trennt Gewichtswirkung von künstlich veränderter Core-Schwelle
und Integrationszeit. Ein zweiter Abschnitt vergleicht Sensor-/Core-Homöostase
auf genau derselben entwickelten Struktur, mit vollständigen Probe-Spikezeiten.
Die fünf MLD-02-Seeds dienen als gepaarter Folgeversuch.
[Ergebnisse, Populationseffekte und Probe-Timelines vom 12.11.2026](MLD03_RESULTS_20261112.md).

```bash
./NERVA_Modell/research/run.sh mld03 plan NERVA_Modell/research/config/mld03_20261112.toml
./NERVA_Modell/research/run.sh mld03 run NERVA_Modell/research/config/mld03_20261112.toml
```

[MLD-02](MLD02.md) prüft lokale Information, Synapsenauswahl, Vorzeichen,
Änderungsstärke, neue Cue-Fragmente und aktive Homöostase/Konkurrenz auf einer
gemeinsamen entwickelten Struktur. Zwei bekannte und drei neue Seeds werden
vor Ausführung registriert und mit archivierten Programmen ausgeführt:

[Vollständige Ergebnisse und Historien: MLD-02 vom 12.11.2026](MLD02_RESULTS_20261112.md).

```bash
./NERVA_Modell/research/run.sh mld02 plan NERVA_Modell/research/config/mld02_20261112.toml
./NERVA_Modell/research/run.sh mld02 run NERVA_Modell/research/config/mld02_20261112.toml
./NERVA_Modell/research/run.sh mld02 report NERVA_Modell/research/config/mld02_20261112.toml
```


Die [mehrstufige kausale Lerndiagnose](MULTILEVEL_DIAGNOSIS.md) kombiniert eine
reine Lernfaktor-Kontrolle, lokale Regeln auf derselben Spikehistorie und einen
Vergleich der Gewichtsrichtungen bei gleicher Stärke.
[Ergebnisse auf Haupt- und neuem Modellseed](MULTILEVEL_RESULTS_20261111.md).

```bash
./NERVA_Modell/research/run.sh run NERVA_Modell/research/config/multilevel_smoke.toml
```


[Learning History & Causal Trace](LEARNING_HISTORY.md) verbindet die nativen
Lern-, Chemie- und Elektroereignisse für ausgewählte Neuronen und Synapsen,
mit netzweiten Statistiken und geprüftem Gewichts-Reset beim Abruf.
[Gezielter Seed-7-Folgeversuch](LEARNING_HISTORY_FOLLOWUP_RESULTS_20261111.md):
negative Eligibility an den stärksten Abschwächungen bei positivem chemischem Faktor.

```bash
./NERVA_Modell/research/run.sh run NERVA_Modell/research/config/learning_history_smoke.toml
```


Der [Vierfeldervergleich von Richtung und Stärke](DIRECTION_STRENGTH.md)
kreuzt natürliche und künstlich erfolgreiche Gewichtsdeltas bei kontrollierter
L2-Stärke. Zusätzliche rein rekurrente Kontrast- und Relaisrichtungen suchen
nach einem wirksamen internen Abrufpfad:

```bash
./NERVA_Modell/research/run.sh control run NERVA_Modell/research/config/direction_strength_pilot.toml
```

[Pilot und Aussagegrenzen](DIRECTION_STRENGTH_RESULTS_20261110.md).

Die [Richtungs- und Abrufpfadanalyse](DIRECTION_PATH.md) vergleicht natürliche
Gewichtsänderungen mit kontrolliert wirksamen künstlichen Referenzen und
bilanziert Ankünfte, Schwellen, Refraktärzeit und Potenzialänderungen.
Sensor→Core-Eingriffe und rein rekurrente Eingriffe werden getrennt geprüft:

```bash
./NERVA_Modell/research/run.sh control run NERVA_Modell/research/config/direction_path_pilot.toml
```

[Pilotbefunde und Aussagegrenzen](DIRECTION_PATH_RESULTS_20261110.md).

Der [Präzisionsvergleich](PRECISION.md) prüft jetzt unveränderte f32-
Direktupdates gegen einen synapsenlokalen f64-Restbetrag, mit eingefrorenen
und entkoppelten Kontrollen:

```bash
./NERVA_Modell/research/run.sh control plan NERVA_Modell/research/config/precision_pilot.toml
./NERVA_Modell/research/run.sh control run NERVA_Modell/research/config/precision_pilot.toml
```

Erhaltene Änderungsmasse, native Spikewirkung und Assoziationsgewinn werden
getrennt ausgewertet.
[Ergebnisse des festen Piloten](PRECISION_RESULTS_20261110.md).

Die [kausale Diagnosekette A–D](CAUSAL_CHAIN.md) ergänzt garantierte
Positivkontrollen und einen festen Gewichtsverstärkungsvergleich:

```bash
./NERVA_Modell/research/run.sh control plan NERVA_Modell/research/config/causal_chain_pilot.toml
./NERVA_Modell/research/run.sh control run NERVA_Modell/research/config/causal_chain_pilot.toml
```

Deterministische Kalibrierungen werden einmal gemeinsam ausgeführt; nur der
Hippocampus-Vergleich wird über die Modellseeds wiederholt.
[Pilotbefunde und unabhängige Prüfung](CAUSAL_CHAIN_RESULTS_20261110.md).

Für den gezielten Hippocampus-Vergleich dient der Harness als
[Forschungskontrollzentrum](CONTROL.md): Neuromodulation an/aus, Drei-Faktor-
gegen Pair-STDP und die Diagnose Eingang → Aktivität → Gewicht → Abruf.
Ein fester Datensatz bedient alle drei Prioritäten, mit Wiederaufnahme,
begrenzten parallelen Seeds und archiviertem Programmstand:

```bash
./NERVA_Modell/research/run.sh control plan NERVA_Modell/research/config/hippocampal_control_pilot.toml
./NERVA_Modell/research/run.sh control run NERVA_Modell/research/config/hippocampal_control_pilot.toml
./NERVA_Modell/research/run.sh control status NERVA_Modell/research/config/hippocampal_control_pilot.toml
```

[Erster 256-Zellen-Pilot und unabhängige Prüfung](HIPPOCAMPAL_CONTROL_RESULTS_20261110.md):
kein positiver gewichtsbedingter Abrufgewinn auf den beiden geprüften Seeds.

Alle Befehle beginnen in **`DSVLM/main/`**. Benötigt werden Rust/Cargo und
Python **3.11+**. TOML und SQLite verwenden die Python-Standardbibliothek.
Der Einstieg baut den Rust-Runner mit `--offline --release`; Cargo-Pakete
müssen vorher lokal vorhanden sein. Der M0-Kurzlauf braucht keine QEMU-VM.

```bash
# Adapter, Parameter, Metriken und Kontrollen anzeigen:
./NERVA_Modell/research/run.sh list

# Den kleinen Beispielplan validieren und speichern:
./NERVA_Modell/research/run.sh plan NERVA_Modell/research/config/smoke.toml --output /tmp/nerva-erster-versuch

# Ausführen oder einen identischen unterbrochenen Lauf fortsetzen:
./NERVA_Modell/research/run.sh run NERVA_Modell/research/config/smoke.toml --output /tmp/nerva-erster-versuch

# Vorhandene Records prüfen und Tabellen/Datenbank neu aufbauen:
./NERVA_Modell/research/run.sh report NERVA_Modell/research/config/smoke.toml --output /tmp/nerva-erster-versuch
```

`plan` schreibt bereits Manifest und Quellkonfiguration, startet aber keine
neuronalen Läufe. Der Kurzlauf enthält **2 Varianten × 2 Seeds × 4 Kontrollen =
16 Läufe**, mit vollständigem Replay 32 Ausführungen. Er ist eine technische
Prüfung. Die größere [stdp_learning.toml](config/stdp_learning.toml) enthält
12 Varianten × 6 Seeds × 4 Kontrollen = 288 Läufe und 576 Ausführungen.

Ohne `--output` werden Ergebnisse unter
`NERVA_Modell/research/results/<experiment.name>/` abgelegt. Dieser Bereich ist
von Git ausgeschlossen. Dauerhafte Ergebnisse separat sichern; `/tmp` dient
nur dem Beispiel. Bei geänderten Parametern oder Quellen einen neuen Ausgabeordner
verwenden. Gleicher Plan und gleicher Build ermöglichen die Wiederaufnahme.

Negative wissenschaftliche Ergebnisse sind reguläre Ergebnisse. CLI-Fehler
bedeuten ungültige Eingaben, beschädigte Archive oder fehlgeschlagene
Ausführung; ein nicht bestandenes Lernkriterium allein ist kein CLI-Fehler.

## Den passenden Ablauf wählen

Die Befehlsfamilien verwenden unterschiedliche Konfigurationsverträge.
Zuerst die jeweilige Planfunktion verwenden, um Umfang und Budget zu prüfen.

| Aufgabe | Planen / Ausführen / erneut auswerten | Anleitung und Beispielkonfiguration |
| --- | --- | --- |
| Festes Raster eines Szenarios | `plan` / `run` / `report` | Diese Seite; [smoke.toml](config/smoke.toml) |
| Screening, Zustandskarten, gepaarte Eingriffe und MAP-Elites | `research-plan` / `research` / `research-report` | [Forschungsmethoden](HARNESS.md); [research_smoke.toml](config/research_smoke.toml) |
| Externe S1/S2-Selektion mit Abschlussvalidierung | `select-plan` / `select` / `selection-report` | [Selektion](SELECTION.md); [selection_smoke.toml](config/selection_smoke.toml) |
| Retrospektiver Decoder auf M9-Archiven | `diagnose-plan` / `diagnose` / `diagnosis-report` | [Diagnostik](DIAGNOSTICS.md); [diagnosis_m9.toml](config/diagnosis_m9.toml) |
| Vorregistrierter Homöostasevergleich | `confirm-homeostasis plan` / `run` / `report` | [Protokoll](HOMEOSTASIS_CONFIRMATION.md) |
| Homöostase nach Zellpopulation | `localize-homeostasis plan` / `run` / `report` | [Protokoll](HOMEOSTASIS_POPULATIONS.md) |

Bei den beiden letzten Zeilen wird der Präfix beibehalten, zum Beispiel
`./NERVA_Modell/research/run.sh confirm-homeostasis report`.
Die retrospektive M9-Diagnose benötigt die archivierten Daten, aber keinen
Rust-Build und keine neue neuronale Simulation.

## Szenarien und Protokolle

| Thema | Dokumentation |
| --- | --- |
| Feste native M0-Referenz | [Baseline und Messbericht](PHASE1_BASELINE.md) |
| Sensorimotorik und persistente Bewegungswelt | [Adapter](SENSORIMOTOR.md), [Größen-/Umweltvergleich](SENSORIMOTOR_RESULTS_20261105.md) |
| Skalierbare Core-Größen und Ressourcenbudgets | [Skalierung](SCALING.md), [Diagnoselauf](SCALING_RESULTS_20261105.md) |
| Homöostase und visuelle Auslesbarkeit | [Bestätigung](HOMEOSTASIS_RESULTS_20261105.md), [Populationsvergleich](HOMEOSTASIS_POPULATIONS_RESULTS_20261106.md) |
| Hippocampus und Neuromodulation | [Bildprotokoll](HIPPOCAMPAL.md), [Integration und Befunde](HIPPOCAMPAL_RESULTS_20261109.md) |
| Kleine Gewichtsänderungen und ihre Wirkung | [Gewichtsdiagnostik](WEIGHT_DIAGNOSTICS.md), [kausales Protokoll bei 256 Zellen](CAUSALITY_256.md) |
| Historische M3–M11-Reihen | [Protokollarchiv](dokumentation/versuchsreihen/README.md), [Migration](dokumentation/versuchsreihen/MIGRATION.md) |

Die früheren eigenständigen Experimentprogramme sind entfernt. Neue Studien
verwenden den Harness; vorhandene historische Startbefehle benötigen ihren
damaligen Quellstand. Ein neuer Harness-Kurzlauf repliziert oder bestätigt
keinen früheren M11-Piloten.

Der Sensorimotorik-Adapter enthält den externen Centroid-Decoder und
`mechanisms.synaptic_competition` (Standard: `false`). Konkurrenz benötigt
`mechanisms.development = false` und `mechanisms.homeostasis = false`.
[Technische Beispielkonfiguration](config/competition_smoke.toml).

## Konfiguration

```toml
[experiment]
name = "stdp_learning_test"
scenario = "m0_sequence"
seeds = [7, 19, 41, 73, 101, 149]
verify_replay = true
max_runs = 1000

[[parameters]]
name = "learning.a_plus"
values = [0.01, 0.02, 0.04, 0.08]

[[parameters]]
name = "learning.a_minus"
values = [0.01, 0.02, 0.04]

[measurements]
metrics = ["sequence_score", "stability", "firing_rate"]
```

`[base]` setzt gemeinsame Werte; Parameterachsen überschreiben diese Werte.
Beispielsweise reduziert `training_repetitions = 4` unter `[base]` die Trainings-
länge. Verschachtelte Basiswerte wie `[base.learning] a_plus = 0.02` sind möglich.
Die Achsennamen sind ausdrücklich Zeichenketten, beispielsweise
`name = "learning.a_plus"`.

Ein leeres Raster ergibt eine Variante. Seeds, Achsen, Achsenwerte, Metriken
und Kontrollnamen müssen eindeutig sein. Unbekannte Felder/Parameter/Metriken,
ungeeignete Typen, nicht unterstützte Eingriffe und doppelte effektive Varianten
durch f32-Rundung werden abgewiesen. **Alle Kombinationen** werden vor der ersten
Simulation validiert. Ungültige Kombinationen werden nicht still ausgelassen.
`max_runs` zählt inklusive Kontrollgruppen, standardmäßig höchstens 10.000;
explizit sind 1 bis 100.000 möglich.

Welche Parameter ein Szenario tatsächlich unterstützt, zeigt `list`. Im ersten
M0-Adapter sind Lernraten, STDP-Zeitskalen/-Fenster, ausgewählte Homöostase- und
Neuronparameter sowie die vorhandenen Sequenz-/Gewichts-/Zeitparameter verfügbar.
Seed und Gruppen-Schalter werden nicht als freie Parameter überschrieben.

## Kontrollgruppen und Messungen

Der M0-Adapter bietet die vorhandenen Gruppen an:

| Name | Native Gruppe | Verhalten |
|---|---|---|
| `none` | G1 | Geordnete Sequenz mit STDP |
| `disable_stdp` | G2 | Gleiche geordnete Sequenz, Gewichte eingefroren |
| `shuffle_input` | G3 | Zufällige Sequenz mit STDP |
| `enable_homeostasis` | G4 | Geordnete Sequenz mit STDP und Homöostase |

Ohne Auswahl werden alle vier ausgeführt. Eine explizite Auswahl steht unter
`[experiment]`, zum Beispiel `interventions = ["none", "disable_stdp"]`.
Dann werden die Metriken berechnet, das vollständige M0-Erfolgskriterium bleibt
wegen fehlender Kontrollen **nicht bewertet** (`passed = null`). Gleiches gilt
bei ausgeschalteter vollständiger Wiederholung (`verify_replay = false`).

`stability` bezeichnet das bestehende binäre M0-Kriterium zum Abklingen der
Aktivität; `firing_rate` ist die mittlere Populationsrate der eingefrorenen
Probe. `training_rate_hz` erfasst die Trainingsrate getrennt. Gespeichert werden
auch Treffer, falsche Übergänge, stille/persistente Zellen und Freeze-/Replay-
Prüfungen. Die angeforderten Metriken bestimmen die CSV-Zeilen und Zusammenfassung;
die JSONs und SQLite enthalten alle Metriken für die Szenarioauswertung.

Die M0-Entscheidung reproduziert das vorhandene Kriterium: vollständige Sequenz,
Nichtkollaps, Stabilität, vollständige/frozen Wiedergabe und positive Vorteile
gegenüber G2/G3 mit den bestehenden einseitigen Vorzeichentests. Gleichstände
werden dort wie bisher ausgeschlossen. Tests vergleichen die Adapterergebnisse
und Entscheidung mit dem nativen `ExperimentRunner::run_study`. Der M0-Adapter
vergleicht bei vollständiger Wiedergabe die kompletten nativen Ergebnisse
inklusive Ereignisfolgen, bevor er die kompakten Messwerte sammelt.

Eine Entscheidung gilt **je Parametervariante**. Sie enthält keine Korrektur
über das Parameterraster und keinen Nachweis auf unabhängigen Aufgaben/Seeds.
Ein M0-Befund ist kein Nachweis gelernter Handlungswirkungen aus M9–M11.
Der einfache Rasterlauf (`run`) wählt keinen Sieger und startet keine weitere
Generation. Die gesonderten Selektionsbefehle stehen in [SELECTION.md](SELECTION.md).

## Ergebnisablage

| Datei | Inhalt |
|---|---|
| `manifest.json` | Normalisierte Spezifikation, vollständiges Raster, Seeds, Eingriffe, effektive Konfigurationen, Ausführungszahlen und Build-Fingerabdruck |
| `source.toml` | Erste verwendete TOML-Datei |
| `records/*.json` | Pro Lauf Identität, alle Metriken, vollständige native Konfiguration, Anfangs-/Endgewichte, Sequenzantworten und native Ereignis-Digests |
| `metrics.csv` | Angeforderte Metriken je Variante/Seed/Kontrollgruppe |
| `summary.json`, `summary.md` | Deskriptive Zusammenfassung und Entscheidung je Variante |
| `results.sqlite` | Abfragbarer lokaler Katalog aller Varianten, Versuche, Metriken und Entscheidungen |
| `catalog-provenance.json` | SHA-256 von Manifest, Original-TOML, Frontend und ausgeführter Binärdatei |

Effektive Konfigurationen enthalten die vollständige native Rust-Debugdarstellung
einschließlich nicht frei einstellbarer Defaults. Das Build bindet die Inhalte
der NERVA-/Research-Rustquellen und Cargo-Konfigurationen/-Lockdatei an das Archiv.
Es werden keine vollständigen Ereignisprotokolle in die Datenbank kopiert;
native Digests und Konfigurationen ermöglichen eine erneute Wiedergabe.

Gleiche Ausgabeordner dürfen nur mit genau gleichem normalisiertem Plan und
Build wiederverwendet werden. Vollständige Records werden auf Identität,
Metrikvertrag und Fingerabdruck geprüft und nicht überschrieben. Fehlende Läufe
werden nachgeholt. Teilweise geschriebene Dateien werden atomar veröffentlicht;
der Ausgabeordner ist während Rust-Ausführung durch eine Betriebssystemsperre
geschützt, die auch bei Prozessabbruch freigegeben wird. Bei geänderten Parametern,
Quellen oder Defaults ist ein neuer Ausgabeordner erforderlich.

Die internen FNV-1a-Fingerabdrücke sind deterministische Prüfungen gegen
versehentliche Beschädigung, **keine kryptografische Absicherung**. SQLite
enthält zusätzlich SHA-256 jedes verwendeten Roh-Records. Host-Laufzeiten
werden separat gespeichert und nicht auf deterministische Gleichheit geprüft.
`results.sqlite` ist eine nach vollständiger Auswertung atomar neu aufgebaute
Momentaufnahme; JSONs und Manifest bleiben die maßgeblichen Originale.

Beispiel einer SQLite-Abfrage (über Python `sqlite3` oder ein SQLite-Werkzeug):

```sql
SELECT t.variant_id, t.intervention, AVG(m.value)
FROM trials AS t JOIN metrics AS m ON m.trial_id = t.id
WHERE m.name = 'sequence_score'
GROUP BY t.variant_id, t.intervention;
```

Seeds werden als Dezimaltext gespeichert, damit auch alle gültigen u64-Seeds
ohne SQLite-Integerüberlauf erhalten bleiben.

## Architektur und Erweiterung

- `spec.rs`: `ExperimentSpec`, strikte Eingabeprüfung und `VariantGenerator`.
- `scenario.rs`: `Scenario`, `Intervention` und `TrialMetrics` als Schnittstelle.
- `runner.rs`: Raster, Seeds, Replayprüfung und Auswertung ohne M0-Sonderlogik.
- `collector.rs`: Sperre, atomare Records, Integrität und abgeleitete Tabellen.
- `scenarios/m0.rs`: Konfiguration, vier native Eingriffe, Metriken und M0-Kriterium.
- `main.rs`: explizite Adapterregistrierung und JSON-CLI.
- `scenarios/m0_selection.rs`: kontrollierte Mechanismen und verzögerte Endpunkte.
- `scenarios/continual.rs`: A/B-Akquisition mit plastischen Lernphasen und eingefrorenen Proben.
- `scenarios/sensorimotor.rs`: Größen-/Rückkopplungsassay mit bestehendem Modell und persistenter Bewegungswelt.
- `scenarios/hippocampal.rs`, `scenarios/hippocampal/`: Bildpilot, Gewichts- und kausale Lerndiagnose.
- `readout.rs`: externer Centroid-Decoder des Sensorimotorik-Adapters.
- `planning/profiles.py`, `analysis/size_environment.py`: szenariospezifische Kontroll-/Bewertungsverträge und gepaarte Größenvergleiche.
- `diagnostics/`, `analysis/diagnostic_decoder.py`, `analysis/bottleneck_diagnostics.py`: externe Decoder, Kontrollgates und Fehlerhypothesen ([Details](DIAGNOSTICS.md)).
- `evolution/`: Population, Mutation, Auswahl, Bewertung, Generationen und Historie.
- `analysis/`, `planning/`, `research_memory/`, `harness.py`: gemeinsame Forschungspläne,
  Analysen, MAP-Elites, Scheduler und regelbasierte Folgeversuche ([Details](HARNESS.md)).
- `run.py`: TOML-Eingang und SQLite-Katalog, ausschließlich Standardbibliothek.

Ein neues Szenario implementiert `Scenario` mit eigenem Konfigurationstyp,
Parameterzuordnung, Eingriffen, Ausführung und optionaler wissenschaftlicher
Entscheidung. Es wird einmal an der Anwendungsgrenze registriert; Parameterraster
und neue Seeds benötigen danach keinen neuen Runner-Code. Ein zweites neutrales
Testszenario prüft diese Unabhängigkeit.

Der Rasterlauf führt Studienjobs nacheinander aus. Die externe S1/S2-Selektion
ist als eigene Anwendungsschicht implementiert. Neue biologische Regeln,
generische Sperren beliebiger Synapsen während M0 und ein KI-Agent sind keine
implementierten Suchmöglichkeiten. Insbesondere wird `BlockSynapses` nicht als scheinbar
wirksamer Eingriff angeboten: Ein weiterer Szenarioadapter muss dessen Zeitpunkt
und Semantik explizit mit der vorhandenen Runtime-Sperr-API definieren.
Der bisherige `nerva::experiment::ExperimentRunner` und die vorhandenen M0-
Aufrufe behalten ihr Verhalten. Die Referenzversuchs-API ergänzt explizite
Mechanismusschalter und zusätzliche Ruhe vor der eingefrorenen Probe für den
neuen `m0_selection`-Adapter. Die Library hängt nicht von `research` ab.

## Lokale Aufnahme der Schläger-Ball-Probe

`paddle_ball_tracking` zeichnet Sensorpixel, native Motorpulse,
Schlägerbewegung und den ersten Ballkontakt auf. Im Video stehen die
laufende Sicht und eine Kontrollspur mit eingefrorenem Ball- oder
Schlägerbild nebeneinander. Der Export vergleicht die angezeigten
Kamerapixel mit den protokollierten Eingangsspikes. Er verwendet
Python mit PyGObject und GdkPixbuf samt SVG-Loader sowie FFmpeg mit
VP9-Unterstützung.

Aus `NERVA_Modell/research`:

```bash
./run.sh run config/paddle_ball_tracking_validation.toml --output results/paddle_tracking
/usr/bin/python3 record_paddle_tracking.py \
  results/paddle_tracking/records/v00000-s16729-i000.json \
  results/paddle_tracking/records/v00000-s16729-i002.json \
  results/paddle_tracking/records/v00000-s16729-i001.json \
  --output results/recordings/nerva-spielt-pong.webm
```

Ohne `--all` enthält die Aufnahme drei vorab festgelegte Aufschläge.
Mit `--all` enthält sie alle Aufschläge des gewählten Seeds.
Neben dem WebM entstehen ein Vorschaubild und die Hashes der
verwendeten Rohspuren. `results/` ist für lokale Dateien vorgesehen.

`paddle_ball_intercept` ergänzt eine gelernte Vorhersage des
Kontaktbereichs. Im gleichen Aufnahmeprogramm zeichnet `--intercept`
den nativen Vorhersagespike und die Kurzzeitspur neben dem
Kontrollversuch auf. Die Markierungen unten im Spielfeld zeigen die
Ausgaben des Netzes. Der Sensor rechts oben zeigt weiterhin das
tatsächlich präsentierte Raster.

```bash
./run.sh run config/paddle_ball_intercept_validation.toml --output results/paddle_intercept
/usr/bin/python3 record_paddle_tracking.py --intercept \
  results/paddle_intercept/records/v00000-s16829-i000.json \
  results/paddle_intercept/records/v00000-s16829-i002.json \
  --output results/recordings/nerva-sagt-ballkontakt-voraus.webm
```

## Verifikation

```bash
cargo test --offline --manifest-path NERVA_Modell/research/Cargo.toml
cargo clippy --offline --manifest-path NERVA_Modell/research/Cargo.toml --all-targets -- -D warnings
python3 -W error::ResourceWarning -m unittest discover -s NERVA_Modell/research/tests -p 'test_*.py' -v
```

Geprüft werden native M0-Gleichheit, Erfolgskriterium, Rasterzählung,
Validierungsfehler, andere Szenarien, Wiederaufnahme, manipulierte Records,
Replayabweichungen, Ausgabesperre und Schutz fremder Dateien sowie TOML/SQLite
einschließlich unveränderter Rohdaten bei erneuter Auswertung.
