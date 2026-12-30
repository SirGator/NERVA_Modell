# Langzeitforschung mit NERVA Sensory in der virtuellen Maschine

[Problemanalyse und Gegenversuche](SENSORY_TIEFENRECHERCHE.md) ·
[Hemisphären und Gewebearchitektur](REGIONEN_UND_GEWEBE.md)

## Direkt verwendbarer Goal-Prompt

```text
/goal Erforsche am regulären NERVA-Sensory-Modell in einer fortlaufenden isolierten Debian-VM, wie Erfahrung die Aktivität, den Aufbau des Netzes, das Gedächtnis und die Wirksamkeit eigener Handlungen verändert. Arbeite nach research/SENSORY_LANGZEITFORSCHUNG_GOAL.md in NERVA_Modell. Beginne mit dem Nachweis lückenloser Fortsetzung. Verfolge dieselben lernfähigen Netze über 1, 6, 24 und 72 Stunden sowie 7 und 30 Tage neuronaler Zeit. Miss die tatsächlich verstrichene Zeit separat. Vergleiche Architekturen unter gepaarten Umweltbedingungen, prüfe alternative Erklärungen auf unabhängigen Kopien und dokumentiere auch Gegenbefunde. Veröffentliche geprüfte Zwischenstände regelmäßig mit Commit und Push.
```

## Forschungsauftrag

**Was wird aus einem Netz, das über lange Zeit eigene Erfahrungen
sammelt?** Verfolge dieselben Individuen von ihrem Anfangszustand
bis zum letzten gültigen Messpunkt. Ermittle, welche Veränderungen
sich auf die Abfolge der Erfahrungen zurückführen lassen, welche
durch die Anfangsverschaltung begünstigt werden und welche auch
ohne wirksame Handlung entstehen.

Untersuche insbesondere, ob NERVA bei einer veränderten Oberfläche
eine früher gelernte Beziehung zwischen Wahrnehmung, Handlung und
Wirkung wiederverwenden kann. Vergleiche den Erhalt dieser Beziehung
mit dem Erhalt eines einzelnen Bildes, Ortes oder Tastencodes.

Arbeite im regulären Repository `NERVA_Modell`. Verwende das
bestehende Modell, seine lokalen Lernregeln und seine vorhandenen
Sensoren und Aktoren. Der Ordner `stuff` und die adaptive API bleiben
unberührt. Behalte die Referenzkonfiguration bei. Untersuche
Architekturänderungen als auswählbare Varianten. Führe für diese
erste Versuchsreihe keine neuen Zellfunktionen ein.

## 1. Beginne mit einer nachgewiesenen Fortsetzung

1. Prüfe den tatsächlichen Pfad vom Gastbild bis zur ausgeführten
   Aktion und ihrer Rückmeldung. Identifiziere das geladene
   Modell, das ausführbare Programm, das verwendete Framework,
   die aktive Lernregel, die Gerätebelegung und den Gastzustand.
   Protokolliere Commit, Binärdatei, Prüfsummen, Parameter und
   Zufallsquellen. Weise aus, wo der Desktop-Beobachter und die
   reguläre Modellanwendung unterschiedliche Einstellungen nutzen.
2. Verwende den [Debian-Desktop](SENSORY_DESKTOP_RESEARCH.md) mit
   echten lokalen Anwendungen als Hauptumwelt. Prüfe die vorhandene
   [Netzbeobachtung](observatory/README.md), den
   [Fortsetzungstreiber](observatory/continuous.py) und die
   [Blockprüfung](observatory/campaign_audit.py). Die kleine
   [VGA-Testumgebung](sensory_model/visual_guest.md) dient der
   technischen Kontrolle von Bild, Aktion, Zeit und Protokoll.
3. Zeige vor dem ersten langen Lauf anhand einer gespeicherten
   Eingangsspur, dass eine durchgehende Verarbeitung und eine
   Fortsetzung in einem frischen Prozess dieselben Ereignisse,
   Aktionen, Gewichte, Lernspuren und Folgezustände erzeugen.
   Prüfe Grenzen mit laufenden Verzögerungen, Restbeträgen,
   neu gebildeten Kontakten und ausstehenden Aktionskopien.
   Vergleiche zusätzlich einen echten Gast vor und nach der
   Wiederaufnahme. Melde die erste Abweichung und ihre Zeitebene.
   Nutze die [Prüfung mit drei Prozessneustarts](observatory/PARTITIONS.md)
   als technischen Einstieg. Sie deckt die neuronale Fortsetzung
   bei festem Bild ab. Ein gemeinsamer Abgleich mit dem fortlaufenden
   Debian-Gast steht noch aus.
4. Überprüfe, dass die Beobachtung selbst die neuronalen Ergebnisse
   bei identischen Eingaben unverändert lässt. Miss separat ihren
   Einfluss auf den Takt des Gastes, die Bildfolge und die
   tatsächlich zugestellten Aktionen.
5. Leite aus einem kurzen Probelauf den Durchsatz, die Messkosten
   und die Kapazitätsgrenzen ab. Schreibe vor der Hauptreihe für
   jede Hypothese Vergleich, Messgröße, erwartete Richtung,
   Entscheidungsschwelle, Zahl der Starts und Abbruchkriterien
   in einen versionierten Plan. Verwende für die Bestätigung
   neue, vorher unbenutzte Starts und Aufgabenvarianten.

## 2. Verfolge eine einzige Entwicklungslinie je Netz

Lasse das Hauptmodell auch bei Umweltwechseln, Prüfungen und
Ruhephasen lernfähig. Gewichtsanpassung, lokale Lernspuren,
Neuromodulation, Homöostase und strukturelle Entwicklung laufen
gemäß der jeweiligen Ausgangskonfiguration weiter. Erhalte
Zellzustände, Leitungsverzögerungen, Ereigniswarteschlangen,
kurzzeitige Freisetzung, Restbeträge, Zufallszustände, die vorherige
Wahrnehmung und die Rückmeldung der ausgeführten Aktionen.

Ein Sicherungspunkt dient der Fortsetzung und der Analyse. Setze das
Netz dort weder zurück noch auf einen früheren erfolgreichen Zustand.
Nimm keine periodische Neunormierung oder Wiederherstellung verlorener
Fähigkeiten vor. Jede geplante Intervention erfolgt auf einer
separaten Kopie. Kein Testergebnis fließt aus dieser Kopie in die
Hauptlinie zurück.

Sichere nach einem vollständig erfassten Handlungsfenster den
[Modellzustand](../Modell/src/model/checkpoint.rs), den zeitlich
passenden Gast-Snapshot und den Zustand der Geräte, einschließlich
gehaltener Tasten, Zeigerposition und offener Aktionen. Erfasse auch
den Stand der Umweltfolge, den Zufallsgenerator der Versuchsleitung,
die Modelluhr und die letzte bestätigte Journalposition.
Prüfe diese Teile und die Herkunft gemeinsam, bevor ein Sicherungspunkt
als vollständig gilt. Eine einzelne `.nvm`-Datei enthält keinen Gast.

Unterbrich im Probelauf gezielt während eines Schreibvorgangs und
unmittelbar nach einer Aktion. Prüfe fehlende, beschädigte und falsch
gepaarte Dateien. Nach einem Ausfall darf nur die letzte vollständig
geprüfte Kette fortgesetzt werden. Bewahre Teilprotokolle getrennt auf,
vermerke verlorene Zeit und zähle erneut bearbeitete Fenster genau
einmal. Bei unklarer Kontinuität endet die bestätigte Linie am letzten
gültigen Punkt. Eine neue Linie erhält eine eigene Kennung.

## 3. Führe drei Uhren und eine Erfahrungsbilanz

* **Hostzeit** umfasst monotone Laufzeit, aktive Rechenzeit,
  Wartezeit, Unterbrechungen und Kalendereinträge in UTC. Halte
  fest, wie viel reale Zeit zwischen zwei Messpunkten verstrichen ist.
* **Neuronale Zeit** ergibt sich aus den bestätigten Zeitgrenzen
  der verarbeiteten Modellfenster. Ziehe bei einer Fortsetzung den
  Anfangsstand ab. Berichte zusätzlich das gesamte Alter des Netzes.
* **Gastzeit** erfasst die im Gast verstrichene Zeit, sichtbare
  Bildwechsel sowie Latenzen von Aktion, Ausführung und Wirkung.
  Kennzeichne fehlende Messungen und Schätzungen ausdrücklich.
* **Erfahrung** zählt tatsächliche Handlungsmöglichkeiten,
  ausgeführte Handlungen, unabhängige Umweltwechsel, erfolgreiche
  Folgen und Rückkehrgelegenheiten. Trenne gleiche Standbilder,
  neue Beobachtungen und vom eigenen Handeln verursachte Änderungen.

Die folgenden Messpunkte sind kumulativ auf derselben Hauptlinie.
Die Fensterzahlen gelten bei der aktuellen Fensterlänge von
[50.000 Mikrosekunden](../Modell/src/model.rs). Ein Abschnitt von
12.000 Fenstern entspricht zehn Minuten neuronaler Zeit.

| Neuronale Zeit | Fenster seit Beginn | Abschnitte insgesamt | Primäre Prüfung |
|---|---:|---:|---|
| 1 Stunde | 72.000 | 6 | Bleibt das Netz reizabhängig aktiv und handlungsfähig? |
| 6 Stunden | 432.000 | 36 | Welche Kontakte entstehen, überdauern und verschwinden? |
| 24 Stunden | 1.728.000 | 144 | Welche früheren Wirkungen kann das Netz nach Gegenübung erneut hervorrufen? |
| 72 Stunden | 5.184.000 | 432 | Welche Zellgruppen tragen wiederholt spezifisch zu einer Fähigkeit bei? |
| 7 Tage | 12.096.000 | 1.008 | Welche Ordnungen bilden sich über mehrere Umweltwechsel hinweg selbstständig? |
| 30 Tage | 51.840.000 | 4.320 | Welchen kumulativen Vorteil hat die erfahrene Linie bei neuen Kombinationen? |

Prüfe an jedem Messpunkt auch alle früheren Fragen erneut.
Definiere eine zusätzliche Auswertung nach vergleichbarer
Interaktionszahl und realer Laufzeit. Ein Modell kann bei gleichem
neuronalen Alter deutlich weniger Handlungsgelegenheiten erlebt haben.
Halte innerhalb jedes Architekturvergleichs die Sensorauflösung konstant.
Untersuche eine andere Auflösung als eigene Versuchsbedingung.

Der bisherige [Desktop-Treiber](observatory/live.py) sieht mit
`--delay 0.4` einen Abstand von 400 ms auf dem Host für ein Fenster
von 50 ms Modellzeit vor. Bereits dieser Solltakt entspricht acht
Hoststunden je neuronaler Stunde und 240 Hosttagen für 30 neuronale
Tage. Das ist eine Planrechnung. Zusätzliche Arbeit und Wartezeiten
können die Dauer erhöhen. Miss deshalb vor der Freigabe langer Läufe
den realen Durchsatz im vorgesehenen Gast und prüfe kürzere Intervalle.

### Beschleunigung zuerst nachweisen

Miss den Quotienten aus fortgeschrittener neuronaler Zeit und
verstrichener Hostzeit mit und ohne Protokollierung. Berichte die
Verteilung der Rechendauer pro Fenster, ausgelassene Bildwechsel,
Gerätelatenzen und Spitzenbedarf an Speicher. Rechne den Bedarf für
alle sechs Stufen und alle gleichzeitig laufenden Varianten hoch.

Beschleunige zunächst durch weniger Ausgabe, gebündelte Schreibvorgänge
und voneinander unabhängige Gastinstanzen. Prüfe bei verändertem Takt
gegen eine langsamere Referenz, ob Bild, Eingabequittung, Reihenfolge
und Folgereaktion erhalten bleiben. Eine Kürzung der Hostwartezeit
kann Tasten und Gastreaktionen verändern. Verwende sie erst nach einem
gepaarten Äquivalenztest. Behalte die neuronale Integrationsauflösung,
Lernzeitkonstanten und Ereignisreihenfolge bei. Kennzeichne eine
schnelle Wiedergabe aufgezeichneter Eingaben als eigene Kontrolle.
Sie misst keine neue Wechselwirkung mit dem Gast.

## 4. Gestalte eine veränderliche, wiedererkennbare Umwelt

Verwende pro Individuum eine eigene, isolierte Debian-VM mit lokalen
Dateien und Anwendungen. Bereite die Materialien vor Beginn vor.
Das Modell erhält die sichtbare Oberfläche und die vorhandene
Rückmeldung tatsächlich ausgeführter Aktionen. Die Versuchsleitung
darf den Zustand der Aufgabe getrennt auswerten. Halte Dateipfade,
Objektkennungen, Lösungsschritte, Belohnungstabellen und interne
Programmzustände aus dem neuronalen Eingang heraus. Aktionen bleiben
im jeweiligen Testgast. Nutze keine privaten Daten oder produktiven
Konten.

Entwickle mehrere Umweltfolgen mit kontrollierter Schwierigkeit. Ein
möglicher erster Zyklus dauert zehn Minuten Modellzeit. Die Verteilung
unten ist ein Vorschlag für die Kalibrierung. Passe sie anhand der
beobachteten Gastlatenzen und verfügbaren Gelegenheiten an und lege
sie vor der Bestätigung fest.

| Abschnitt | Fenster im Beispiel | Erfahrung | Externe Beobachtung |
|---|---:|---|---|
| Exploration | 2.400 | Unbekannte Symbole, Fenster und Anordnungen | Welche unterscheidbaren Zustände erreicht das Modell selbst? |
| Erfahrung in A | 3.600 | Eine Handlung erzeugt wiederholt eine wahrnehmbare Folge | Tritt diese Handlung später bei passender Ausgangslage häufiger auf? |
| Ruhe | 1.200 | Eine reizarme Umgebung lässt interne Dynamik und Lernen weiterlaufen | Wie verändern sich Aktivität, Lernspuren und spätere Leistung? |
| Veränderung in B | 2.400 | Verschiebe Bedienelemente oder ändere eine einzelne Handlungsfolge | Bleibt das Netz bei alten Mustern oder passt es sich an? |
| Rückkehr zu A | 2.400 | Bekannte Wirkungen und zuvor zurückgehaltene Varianten erscheinen wieder | Was gelingt beim ersten Versuch und was erst nach erneuter Erfahrung? |

Variiere Inhalte, Dauer und Reihenfolge nach dem festgelegten Plan.
Wechsle die Reihenfolge A–B–A und B–A–B zwischen gepaarten Starts.
Lasse einzelne Aufgabenfamilien für Stunden oder Tage aus der Umwelt
verschwinden. Prüfe bei ihrer Rückkehr die erste unbeeinflusste
Reaktion, bevor das Netz Gelegenheit zur erneuten Übung hatte.
Behalte seltene Testvarianten bis zu ihrem vorgesehenen Messpunkt
zurück. Wechselnde Aufgaben dürfen keine unbemerkten Neustarts des
Netzes oder des Gastzustands auslösen.

**Beispiel für einen Transfervergleich.** In A öffnet eine sichtbare
Aktion einen lokalen Ordner. In B liegt das bisherige Symbol an
einer anderen Stelle. Eine weitere Variante behält die Stelle bei
und ändert die Wirkung. Bei der Rückkehr erscheinen neue Ordner mit
derselben Bedienregel. Miss getrennt, ob NERVA zum alten Ort
zurückkehrt, das Symbol wiedererkennt und die passende Wirkung in der
neuen Anordnung hervorruft. Vergleiche mit gleich vielen zufälligen
Aktionen und einem Verlauf mit zeitlich verschobener Rückmeldung.
Berücksichtige Situationen, in denen das Bedienelement verdeckt oder
die Aktion gesperrt war.

Eine Ruhephase verändert die Umwelt. Ein angehaltener Prozess,
ein gestoppter Simulator und eine eingefrorene Lernregel erfüllen
diese Bedingung nicht. Protokolliere spontane Aktivität und eigene
Handlungen auch in der Ruhe. Prüfe Konsolidierung auf gepaarten
Abzweigungen desselben Zustands mit gleich langen Abschnitten
ruhiger, unveränderter und abwechslungsreicher Eingabe. Trenne den
möglichen Nutzen der Ruhe vom bloßen Ausbleiben einer Gegenübung.

## 5. Vergleiche Architekturen unter fairen Bedingungen

Führe die Referenz und die wichtigsten Gegenproben parallel in
getrennten Gästen aus, soweit die gemessene Kapazität dies zulässt.
Bei begrenzten Ressourcen wechsle die Ausführungsreihenfolge
zwischen vollständigen Paaren. Stelle alle Varianten derselben
Folge äußerer Ereignisse, demselben Material und denselben
Handlungsmöglichkeiten gegenüber. Lasse die Konsequenzen der
eigenen Aktionen zu. Ab dem ersten unterschiedlichen Verhalten
können die tatsächlich gesehenen Bilder auseinanderlaufen.
Protokolliere diesen Zeitpunkt und prüfe auf einem zweiten
Messweg dieselbe aufgezeichnete Bildfolge für beide Netze.

| Vergleich | Gezielte Veränderung | Beizubehaltende Gegenprobe |
|---|---|---|
| Referenz | Reguläre räumliche Anfangsverdrahtung | Unveränderte Standardeinstellungen der jeweiligen Anwendung |
| Hemisphären | 1, 2, 3, 4, 6, 8 und 16 Teile, danach ungleiche Größen und verschiedene Brückenzahlen | Gleich viele Zellen, Ausgangskontakte und identische Sensor- und Motorbelegung |
| Gewebe | Gemischte Verschaltung, Schichten, Zellgruppen und lokale Schleifen | Gleiche Teilzahl, Brücken, Startgewichte, Verzögerungen und Lernregeln, soweit technisch möglich |
| Regionen | Räumliche Anordnung und Kopplung von Vorhersage, zeitlicher Koordination, Auswahl, Weiterleitung, Kontext und Regulation | Gleiche Ressourcen, vertauschte Verbindungen und einzeln ausgelassene Regionen auf Kontrollkopien |
| Entwicklung | Freies Wachstum und Abbau bei unveränderter Zellzahl, später kontrollierte Erweiterung | Feste Topologie bei weiterhin lernfähigen Gewichten |
| Plastizität | Paarregel, Dreifaktorregel, Neuromodulation und Speicherung kleiner Beiträge | Ändere pro Vergleich möglichst nur einen Mechanismus |

Unterscheide die räumliche Referenz von einer einzelnen gemischten
Hemisphäre. Beginne mit einer kleinen Zahl gut begründeter Paarungen.
Nutze kurze Vorversuche zur Auswahl und bestätige Kandidaten auf
getrennten Starts. Halte die ursprüngliche Referenz auch dann in
der Langzeitreihe, wenn sie im Vorversuch schwächer abschneidet.
Dokumentiere abweichende Rechenkosten, Eingangsstärken, Zellzahlen
und Kontaktbudgets. Miss bei wachsender Topologie die tatsächlichen
Werte über die Zeit.

Nutze [Hemisphären und Gewebe](sensory_model/visual_hemispheres.md),
[Wachstum im VGA-Gast](sensory_model/visual_growth.md),
[die Architekturwahl im Desktop-Beobachter](observatory/README.md#hemisphären-und-gewebe-im-desktop-beobachter),
[Zeitkoordination](sensory_model/timing_pairs_confirmation.md)
und [regionale Vorhersage](sensory_model/regulation.md) als
begründete Kandidaten. Prüfe zuerst, welche Varianten im regulären
Desktop-Pfad tatsächlich verfügbar sind. Falls die Verbindung zum
laufenden Modell fehlt, ergänze und teste sie einzeln vor der
Hauptreihe. Eine anatomische Bezeichnung beweist keine Funktion.
Lasse Spezialisierung durch neuronale Verbindungen und Erfahrung
entstehen. Vermeide fest programmierte Auswahl-, Ziel- und
Gedächtnisfunktionen zwischen Regionen.

## 6. Miss kontinuierlich auf mehreren Ebenen

Speichere pro Fenster eine kompakte Folge aus Zeit, Eingabe,
ausgeführter Aktion, Aktivität und Änderungen. Verdichte sie zusätzlich
über Minuten, Umweltphasen und ganze Messpunkte. Stichproben mit
vollständigen Impulszeiten, Gewichten und Kontakten müssen im Voraus
ausgewählt werden. Erfasse bei auffälligen Übergängen zusätzlich ein
begrenztes Intervall vor und nach dem Ereignis. Trenne solche
anlassbezogenen Proben von der repräsentativen Stichprobe.

| Bereich | Fortlaufend erfassen | Entscheidende Gegenprüfung |
|---|---|---|
| Aktivität | Impulse je Zelle und Sekunde, aktive Zellanteile, längste Stille, Gleichlauf, wiederkehrende Zyklen | Reaktion auf einen standardisierten Reiz und Erholung nach stärkerer Aktivität |
| Wachstum | Neue Verbindungen je Modellminute, Distanz, Quelle, Ziel, Lebensdauer | Welchen Beitrag leisten überdauernde neue Kontakte zu späteren Reaktionen? |
| Abbau | Abgebaute Kontakte nach Alter, früherer Nutzung und Region | Vergleiche mit gleich alten erhaltenen Kontakten und mit fester Topologie |
| Gedächtnis | Ersterfolg nach Abwesenheit, Verlust seit Erwerb, Übertragung, Aufwand bis zum Wiedererwerb | Geübte Fälle, unbekannte Varianten, frische Netze und Netze mit gleicher Gegenübung |
| Verhalten | Gelegenheiten, wirksame Aktionen, Zielerreichung, Zeit und Schritte bis zur Wirkung, blockierte Versuche und Schleifen | Ohne Aktion, zufällige Aktion und zeitlich verschobene Aktion bei vergleichbarer Ausgangslage |
| Gewebe | Lokale Dichte, Erregung und Hemmung, räumliche Reichweite, Gruppenbildung, Beständigkeit von Zellgruppen | Gleich große neu zugeteilte Gruppen und Vergleich mit der Ausgangsverschaltung |
| Regionale Interaktion | Gerichtete Impulsankünfte, aktive Brücken, Verzögerungen und zeitliche Kopplung | Gezielte Störung auf einer Kopie gegenüber gleich starker verteilter Störung |
| Neuromodulation | Lernsignale, markierte Kontakte, Überlappung, angeforderte und tatsächlich gespeicherte Änderungen | Fehlendes Signal, Begrenzung, Rundung und Restbeträge auseinanderhalten |
| Ruhe und Konsolidierung | Spontanaktivität, Änderungen ohne äußeres Ereignis, Leistung vor und nach der Ruhe | Gleich lange Gegenphasen mit identischem Ausgangszustand |

Verwende die Ergebnisse der Kurzversuche, um die Messungen zu prüfen.

* **Wachstum im laufenden Gast.** In den [kurzen VGA-Versuchen](sensory_model/visual_growth.md)
  lagen bei vier Hemisphären rund 75 Prozent der erhaltenen alten
  Kontakte innerhalb einer Hemisphäre. Bei den erhaltenen neuen
  Kontakten waren es je nach Gewebe 22,5 bis 24,1 Prozent. Prüfe
  an jedem Messpunkt, welche Zielzellen räumlich erreichbar und
  noch frei waren. Vergleiche die Neubildungen mit dieser Verteilung,
  bevor du einen Trend zur Arbeitsteilung annimmst.
* **Bildreaktion bei fester Eingabefolge.** Im [Lernvergleich](sensory_model/visual_carry.md)
  änderten sich mit Restbeträgen mehr als doppelt so viele Endgewichte.
  In allen 2.304 Bildpaaren blieben die gewählten Tasten gleich.
  Trenne deshalb Gewichtsänderungen, Impulszeiten, motorische
  Auswahl und die Wirkung im Gast. Ein Bildwechsel kann durch Uhr,
  Cursor oder Anwendung entstehen. Zähle eine Wirkung erst dann als
  handlungsabhängig, wenn die passende Gegenprobe sie stützt.

Verwende die vorhandene [Lernbeobachtung](sensory_model/visual_spacing.md)
für ausgewählte Diagnosefenster. Prüfe insbesondere, ob die Beträge an
den betreffenden Kontakten die Auflösung des Gewichts erreichen.
Protokolliere die messbare Last dieser Beobachtung. Speichere über
Wochen keine unbeschränkten Einzelprotokolle, bevor Durchsatz und
Speicherbudget dafür belegt sind.

## 7. Prüfe, was Lernen und Vergessen hier bedeuten

Lege für jede Aufgabenfamilie vor Beginn ein extern erkennbares
Erfolgskriterium fest. Nenne Zeitfenster, erlaubte Handlungen,
erforderliche Anzahl unabhängiger Gelegenheiten und das Kriterium
für den ersten gesicherten Erwerb. Erfasse Treffer und Gelegenheiten
immer gemeinsam. Ohne gültige Gelegenheit bleibt der Wert offen.

* **Erwerb und Erhalt.** Weise zuerst nach, dass das Individuum
  die Fähigkeit erworben hat. Berichte den Anteil der Individuen
  mit Erwerb und den Erhalt unter den zuvor erfolgreichen
  Individuen getrennt. Berichte zusätzlich den gemeinsamen Erfolg
  über alle gestarteten Netze. So kann schwacher Erwerb den Erhalt
  nicht künstlich hoch erscheinen lassen.
* **Übertragung und Rekonstruktion.** Verändere Ort, Darstellung,
  Kontext und Handlungsfolge einzeln. Entferne einen vertrauten
  Hinweis, lasse aber eine zweite Informationsquelle verfügbar.
  Prüfe, ob die frühere Wirkung daraus erneut abgeleitet wird.
* **Robustheit und Abruf.** Prüfe auf Kopien mehrere vorab
  festgelegte Störstärken. Versuche bei einem Verlust zunächst
  eine andere Darstellung, einen bekannten Kontext oder die
  Rücknahme einer reversiblen Störung. Halte Gewichte und
  Topologie während dieser Abrufprüfung fest. Protokolliere
  genau, welche übrigen Zustände sich ändern durften.
* **Wiedererlernen.** Zähle bis zum erneuten Erreichen desselben
  Kriteriums die benötigten Erfahrungen, Handlungen und
  Modellsekunden. Vergleiche mit einem frischen Netz und einem
  Netz, das nur die Gegenübung erhalten hat. Kennzeichne Fälle,
  die bis zum Ende des Beobachtungszeitraums erfolglos bleiben.
* **Spezialisierung.** Verlange einen wiederkehrenden selektiven
  Beitrag über unbekannte Beispiele hinweg. Prüfe auf Kopien,
  ob die Störung einer Region eine Fähigkeit stärker beeinträchtigt
  als eine andere und ob eine andere Region das umgekehrte Muster
  zeigt. Kontrolliere Zellzahl, Aktivitätsniveau, Verbindungszahl
  und Störstärke. Ein Aktivitätsmaximum allein reicht dafür nicht.

Führe zwei verschieden gelernte Vorgeschichten bei identischem
späterem Eingang als besonders strenge Gedächtnisprobe. Falls
derselbe Eingriff beide früheren, entgegengesetzten Antworten
ohne erneutes Lernen zurückbringt, spricht das für erhaltene
Information und einen gestörten Abruf. Prüfe zugleich, ob die
zuletzt gelernte Regel weiter verfügbar ist.

Bezeichne gelungene Übertragung als Hinweis auf eine verallgemeinerte
Regel. Behalte Auswendiglernen, gestörten Zugang und den Verlust
eines funktionalen Zusammenhangs als konkurrierende Erklärungen bei.
Ein gescheiterter Abruf oder Wiederherstellungsversuch belegt keine
Zerstörung. „Entverstanden“ bleibt eine Arbeitshypothese. Verwende
bei unzureichender Evidenz die Kategorie „nicht unterscheidbar“.
Nutze dafür die [bisherigen Gegenproben](sensory_model/forschung.md)
und die [Messung des Wiedererwerbs](sensory_model/reacquisition.md).

## 8. Sichere die Aussagekraft langer Verläufe

Vergleiche innerhalb desselben Starts und derselben Umweltfolge.
Trenne den Zufall der Initialisierung vom Zufall der Aufgabenfolge.
Gib die Zahl unabhängiger Netze, die vollständigen Paare,
die Zahl der Begegnungen und Ausfälle je Bedingung an. Behandle
aufeinanderfolgende Fenster desselben Netzes als abhängige Messungen.

Zeige pro Messpunkt Einzelverläufe, gepaarte Unterschiede und
Unsicherheitsintervalle über unabhängige Starts. Berücksichtige
die Zahl der Hauptvergleiche und der wiederholten Zwischenanalysen.
Leite die Fallzahl für lange Läufe aus der Streuung der Vorversuche
und einer fachlich bedeutsamen Mindestwirkung ab. Bei zu wenigen
Starts bleibt die Aussage beschreibend. Veröffentliche auch
Nullbefunde, instabile Kandidaten und früh abgebrochene Linien.

Eine Architektur gilt nur dann als Verbesserung, wenn ein vorab
festgelegter Vorteil auf unabhängigen Starts wiederkehrt und die
Schutzkriterien für Neueslernen, frühere Fähigkeiten, Stabilität
und Ressourcen eingehalten werden. Lege offen, wenn ein Vorteil
ausschließlich unter einer bestimmten Hemmung, Bildrate oder
Aufgabenreihenfolge auftritt. Ändere die Referenz während eines
Vergleichs nicht.

### Technische und wissenschaftliche Haltepunkte

| Beobachtung | Vorgehen |
|---|---|
| Defekter Sicherungspunkt, doppelte Fenster, unklare Geräteaktion, fehlende Herkunft | Unterbrich die betroffene Linie und grenze die letzte bestätigte Fortsetzung ein. |
| Wachsende Warteschlange, unvollständiges Protokoll, Speichergrenze | Sichere den letzten vollständigen Stand, kennzeichne die Lücke und prüfe eine sparsamere Beobachtung an einer Kopie. |
| Dauerstille, gleichförmige Aktivität, Zusammenbruch des Netzes oder stereotype Handlung | Behandle den Verlauf als Befund. Prüfe zuerst Sensor, Aktor, Gast und Modelluhr. Führe Diagnosen an Abzweigungen aus. |
| Abweichende Geschwindigkeit oder unterschiedliche Umweltchancen | Weise den Unterschied aus und wiederhole den Vergleich mit passenden Kontrollen. |
| Valide, aber erfolglose Hauptlinie | Erhalte ihren Verlauf. Starte veränderte Parameter unter einer neuen Versuchskennung. |

Definiere technische Grenzen, Mindestbeobachtungszeiten und
Schutzkriterien vorab. Ein ausbleibender Lernerfolg ist für
sich allein kein Grund, den Ausgangszustand erneut zu laden.

## 9. Praktischer Einstieg im aktuellen Repository

Die folgenden Beispiele beginnen in `NERVA_Modell/research`.
Die ersten drei Aufrufe benötigen keinen laufenden Gast.
Der [Zeitplaner](observatory/longitudinal.py) berechnet die
sechs Schwellen und die zusätzlich benötigten Abschnitte.
Die zweite Prüfung verwendet synthetische Sitzungen und die
dritte archivierte Kurzprotokolle.

```sh
python3 -B -S -m observatory.longitudinal --delay 0.4
python3 -B -m unittest observatory.test_continuous observatory.test_campaign_audit observatory.test_longitudinal
python3 -B -S -m sensory_model.visual_spacing
```

Der [bestehende Treiber](observatory/continuous.py) erwartet
einen gültigen Checkpoint einer unabhängigen Desktop-Sitzung
mit Zeigersteuerung. Prüfe vor dem Start das zugehörige
[Gast- und Geräteprotokoll](observatory/README.md).
Verwende für die Fortsetzung dieselbe Beobachterdatei wie beim
Anlegen des Ausgangspunkts. Die [Bauanleitung für neue Versuche](observatory/README.md#zeitplan-und-fortschritt)
zeigt, wie ein separater Beobachter gebaut und getestet wird.
`STATE` bezeichnet den isolierten Testgast, `START_CHECKPOINT`
den passenden Quellordner und `CAMPAIGN` ein neues Ziel.
`AUDIT` ist ein getrenntes Ausgabeverzeichnis für die Prüfung.

```sh
python3 -B -m observatory.continuous "$STATE" "$START_CHECKPOINT" "$CAMPAIGN" \
  --blocks 6 --windows 12000 --delay 0.4
python3 -B -m observatory.campaign_audit "$CAMPAIGN" "$AUDIT"
python3 -B -m observatory.longitudinal "$CAMPAIGN"
```

Dieser Aufruf plant eine zusätzliche neuronale Stunde freier
Exploration. `--delay` ist eine Einstellung des Gasttreibers.
Er ersetzt weder die Modelluhr noch den Nachweis gültiger
Handlungsmöglichkeiten. Prüfe die tatsächliche Differenz der
Modellstände. Der Aufruf allein realisiert noch keinen
abwechslungsreichen Umweltzyklus und keinen Architekturvergleich.

Zum Wiederaufnehmen eines unterbrochenen Plans verwende denselben
Aufruf mit `--resume` und unverändertem Plan. Für die nächsthöhere
Stufe verwende den letzten gültigen gemeinsamen Stand als Quelle
eines neuen Abschnitts mit der **Differenz** zur nächsten Schwelle.
Nach einer bestätigten Stunde fehlen bis sechs Stunden noch
30 Abschnitte zu 12.000 Fenstern. Halte die Herkunft über die
Abschnittsgrenzen hinweg prüfbar. Übergib der Zeitauswertung alle
bisherigen Versuchsordner vom ältesten zum neuesten. Die
[Anleitung](observatory/README.md#zeitplan-und-fortschritt) erklärt
die Trennung von Modellalter, Fortschritt, Hostzeit und fehlenden
Messungen der Gastzeit. Eine erreichte Zeitschwelle allein schließt
die zugehörige Forschungsfrage noch nicht ab.

Die [reguläre Kommandozeile](../Modell/src/main.rs) akzeptiert
derzeit höchstens 10.000 Fenster pro Aufruf. Das entspricht
500 Sekunden Modellzeit. Wiederholte `demo`-Starts beginnen mit
einem neuen Modell und einem neuen Testgast. Nutze sie nur für
technische Gegenproben. Prüfe und ergänze die benötigten Funktionen
gezielt im durchgängigen Desktop-Pfad.

## 10. Verlangte Ergebnisse und Abschluss

Liefere nach jeder Stufe einen reproduzierbaren Zwischenstand.

1. **Versuchsplan und Herkunft** mit Hypothesen, Konfigurationen,
   Startwerten, Umweltfolge, Programmständen, Messkosten und
   überprüfter Kette der Sicherungspunkte.
2. **Verlauf je Individuum** mit allen drei Uhren, Gelegenheiten,
   tatsächlichen Eingaben und Aktionen, Wachstum, Abbau,
   Aktivität, lokalem Lernsignal, Ruhe und Gedächtnisproben.
3. **Vergleich der Architekturen** mit identischen Prüfbedingungen,
   mehreren unabhängigen Starts, Unsicherheiten und getrennten
   Ergebnissen für Erwerb, Erhalt, Übertragung und Wiedererwerb.
4. **Übersicht der Entwicklung** mit Zeitreihen, markierten
   Umweltwechseln und einer Darstellung erhaltener, neu gebildeter
   und entfallener Verbindungen innerhalb und zwischen Regionen.
5. **Entscheidungsbericht** mit der stärksten gestützten Aussage,
   der wichtigsten offenen Alternativerklärung und dem nächsten
   Versuch, der zwischen diesen Erklärungen unterscheiden kann.

Prüfe Code, Archiv, Auswertung und Wiederaufnahme vor der
Veröffentlichung. Committe und pushe nachvollziehbare Teilstände
regelmäßig. Halte VM-Abbilder, Bildschirmaufnahmen, private Daten,
große Sicherungspunkte und unverarbeitete Dauerprotokolle außerhalb
der Git-Historie. Veröffentliche kompakte, geprüfte Messwerte,
Herkunftsnachweise und Anweisungen zur Reproduktion.

Ein Zeithorizont ist erst erreicht, wenn die bestätigte Modellzeit,
die Kontinuität und die zugehörigen Prüfungen belegt sind. Trenne
im Bericht klar zwischen geplant, begonnen, unterbrochen und
abgeschlossen. Schließe die Langzeitforschung mit der Frage ab,
welche Fähigkeiten und Organisationsformen erst im Verlauf der
Erfahrung entstanden sind, woran sie kausal erkennbar waren und
welche davon eine neue Umwelt überstanden haben.
