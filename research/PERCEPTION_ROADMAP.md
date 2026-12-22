# NERVA · Forschungs- und Entwicklungsplan bis Baby-1

*Ausgangsstand LR-0089, 16. Dezember 2026*

Der [Desktop-Forschungsplan](SENSORY_DESKTOP_RESEARCH.md) führt die
Entwicklung in echten Debian-Anwendungen weiter. Die folgenden
Baby-1-Pakete bilden die kontrollierte Referenz für Wahrnehmung,
Plastizität und Motorik.

NERVA soll in einer isolierten Linux-Umgebung durch eigene Erfahrungen
dauerhaft Fähigkeiten entwickeln. Die nächste Forschungsphase untersucht,
wie die bereits erprobten Mechanismen in einem gemeinsamen Gewebe
zusammenwirken. **LR-0090 hat Vorrang.** Es prüft, ob Erfahrung eine
native neuronale Repräsentation verbessert und ob diese Repräsentation
später beim Lernen und bei der Handlungsauswahl nutzbar ist.

## Ausgangslage

Die [mathematische Wissenskarte](https://github.com/SirGator/NERVA_Math/blob/c267a4a54e2d7b53cd2a7490c8bab1866ddb2859/research/KNOWLEDGE_MAP.md)
zählt für diesen Stand 2.406 Lean-Sätze. Davon gehören 123 zur
Bibliotheksverifikation und 2.283 zum Forschungsbereich einschließlich
Hilfssätzen. Die Wissenskarte enthält 1.754 katalogisierte Einträge,
darunter 683 auf der Ebene der allgemeinen Systemgesetze.

| Funktion | Ergebnis und Reichweite |
|---|---|
| Synaptische Plastizität | Nachgewiesen in den untersuchten Modellen. Die Wirkung hängt von Eingang und Konnektivität ab. |
| Strukturelle Plastizität | Lokale Kontaktänderungen sind nachgewiesen. Die selbstständige Bildung komplexer funktionaler Wege bleibt offen. |
| Assoziation, Rekombination und Vorhersage | Nachgewiesen für kontrollierte Reizfamilien und Aufgabenklassen. |
| Konsolidierung | Unter kontrollierten Bedingungen wirksam. Langfristiger Erhalt im integrierten Gewebe bleibt zu prüfen. |
| Erfahrungsverkettung | Teilweise erfolgreich. Überlappung und zeitliche Verteilung begrenzen die Übertragung. |
| Kontextlernen | NDM-2 lernt kontextabhängige Handlungseffekte. Die Auswahl und Speicherung nutzen bis zu 86.016 Gewichte außerhalb des Graphen. |
| Wahrnehmung | Der passende visuelle Zustand kann in der Rangfolge vorne liegen, während ähnliche Alternativen noch dieselbe Ähnlichkeitsschwelle überschreiten. |
| Motorik und Exploration | Motorische Ausgaben funktionieren. Planung bleibt unzuverlässig. Zufallskontrollen waren bei der Vielfalt genutzter Funktionen teilweise überlegen. |

Drei Ergebnisse setzen die Ausgangsbedingungen für die nächsten Versuche.

- **Wahrnehmung.** Bei LR-0088 lag der korrekte Zustand in 24 von 24
  Debian-Proben vorne. An der bisherigen Schwelle von 0,85 waren fünf
  Fälle eindeutig getrennt. Das vorab gesetzte Ziel lag bei zwölf.
  Die zusätzliche Helligkeitsverschiebung in der Wiedergabe ergab
  dieselbe Zählung für die räumlich zentrierte Darstellung.
  [LR-0088](LR-0088.md)
- **Weiterleitung.** Bei je 1.248 Zellen und 3.456 aktiven Synapsen
  gewann der Direktweg den Hauptvergleich für schwache Reize. Ein
  manuell gewählter Gewichtsfaktor von 1,5 zwischen den Bänken stellte
  in der Nachprüfung bei beiden Wegen dieselbe Trefferrate her.
  Der Relay-Empfänger feuerte seltener. Die Spikezahl über das ganze
  Gewebe war beim Banktausch gleich. Die feste Ähnlichkeitsschwelle
  blieb für schwache Reize unzuverlässig. [LR-0089](LR-0089.md)
- **Verschaltung.** Bei 16.384 Zellen ergab die ursprüngliche
  Verschaltung 0 von 42 Treffern. Räumliche Bündelung erreichte 38 von
  42, mit eingefrorenen Gewichten 36 von 42. Das setzt eine starke
  Referenz für späteres Kontaktlernen. [LR-0087](sensor_transfer/README.md)

## Zielarchitektur

Sensorische Zellen erhalten absolute, zeitliche und räumliche Signale.
Ein thalamusähnlicher Bereich reguliert die Weiterleitung. Cortexähnliche
Bereiche bilden und verknüpfen Merkmale. Gedächtnisbereiche tragen
Erwerb, Abruf und Konsolidierung. Motorische Bereiche wählen Handlungen
und führen sie aus. Plastizität, Homöostase, Kontaktwachstum,
Ressourcenregulation und Langstreckenverbindungen wirken in diesem
gemeinsamen Gewebe.

Die Bereiche sind funktionale Organisationszonen mit fließenden
Übergängen und Querverbindungen. Die Kopplung erfolgt über neuronale
Aktivität und lokale Kontakte. Das Framework lässt unterschiedliche
Anordnungen, Größen, Zusammensetzungen und Verdrahtungen zu.

## LR-0090 · Native Wahrnehmung und Kontextbildung

### A · Laterale Hemmung

Aktive Gruppen können konkurrierende Gruppen hemmen. Stärke, Laufzeit
und räumliche Reichweite der Hemmung werden getrennt variiert. Der
Vergleich beginnt mit identischen Reizen, Startzuständen und
Ressourcenbudgets. Innerhalb derselben Bildpaare werden kleine
Darstellungsänderungen von echten Zustandswechseln unterschieden.
Ausgewertet werden Trennbarkeit, erhaltene Gemeinsamkeiten, Stille und
der Verlust schwacher Signale. So lässt sich auch der Fall erkennen,
in dem eine scheinbar schärfere Auswahl eigentlich relevante Antworten
unterdrückt.

[LR-0090-A](LR-0090-A.md) hat diesen Vergleich auf dem
LR-0089-Gewebe ausgeführt. Die ausgewählte Nachbarhemmung
verbesserte die strikte Zuordnung im Raster bei Konkurrenz.
Der vorab festgelegte Margengewinn wurde verfehlt. Eine gezielte
Gegenprobe zeigte die Unterdrückung eines schwachen Signals
durch den verbundenen Pool.

### B · Lokale Aktivitätsregulation

Einzelne Zellen können ihre Schwelle anhand ihrer eigenen
Aktivitätsgeschichte verändern. Ein mögliches Referenzmodell ist

$$
\theta_i(t+1) = \theta_i(t) + \eta\bigl(a_i(t)-a_i^*\bigr).
$$

Dabei ist $a_i^*$ ein optionaler lokaler Referenzwert. Zu prüfen ist,
ob die Regel dauerhaft dominierende oder inaktive Zellen reduziert,
während seltene und schwache Signale abrufbar bleiben. Verglichen
werden feste Schwellen, Adaption allein und ihr Zusammenspiel mit der
Hemmung aus A. Passende Aktivitätskontrollen helfen, veränderte
Feuerraten von besserer Trennbarkeit zu unterscheiden.

[LR-0090-B](LR-0090-B.md) stellte mit langsamer
Schwellenanpassung die Unterscheidbarkeit schwacher
Debian-Reize in der Empfängerbank wieder her. Eine
räumliche Umordnung der erreichten Schwellen lieferte
dieselben Zuordnungen. Der Versuch bestätigt damit
Signalzugang bei gleichem Zell- und Synapsenbudget.
Die Bildung erfahrungsspezifischer Gruppen bleibt offen.

Die [einheitliche Schwellenkontrolle](uniform_threshold/README.md)
erreichte dieselben Zuordnungen für die schwachen Debian-Reize
mit der festen Grundschwelle 0,73. Unter Konkurrenz blieb
das strengere Trennkriterium offen.

### C · Neuronale Spezialisierung

Wiederholte gemeinsame Aktivität kann funktionale Gruppen entstehen
lassen. Zu messen sind Entstehung, Überlappung und Stabilität der
Gruppen, die Rekrutierung weiterer Zellen und die Konkurrenz um
gemeinsame Eingänge. Überlappende Reizfamilien prüfen, ob bereits
entwickelte Merkmale in neuen Kontexten wiederverwendbar bleiben.
Eine eingefrorene Vergleichsgruppe zeigt, welcher Teil der
Trennbarkeit durch Anfangsstruktur und Dynamik bereits vorhanden ist.

[LR-0090-C](LR-0090-C.md) prüft den Einfluss von Pair-STDP und
lokaler Gewichtskonkurrenz bei identischen Sensor- und Relay-Spikes.
Die Gewichte werden anschließend in den Ausgangszustand
übernommen. Die Zuordnung wird auf neuen Rastervarianten
und dem separaten Debian-Replay geprüft.

### D · Kontextabhängige Gedächtnisbildung

[NDM-2](NDM-2.md) bleibt die Referenz. Seine Verfahren werden einzeln
mit einer neuronalen Alternative verglichen.

| NDM-2-Verfahren | Neuronale Zielvariante |
|---|---|
| Kosinusvergleich | Konkurrenz zwischen aktiven Gruppen |
| Gespeicherte Kontextvektoren | Verteilte neuronale Repräsentationen |
| Feste Ähnlichkeitsschwelle | Dynamische lokale Auswahl |
| Vorgegebene Schreibzweige | Durch Aktivität adressierte Lernpfade |
| Externe Gedächtnisspuren | Native synaptische Konsolidierung |

Frühe und späte Abrufproben messen Erwerb, Erhalt und Umlernen separat.
Gezielte Unterbrechungen eines Abrufwegs helfen zu unterscheiden, ob
eine Erfahrung ihre Wirkung verloren hat oder vorübergehend nicht
erreichbar ist. Eine geschlossene Handlungsschleife prüft schließlich,
ob derselbe Befehl je nach gelerntem Kontext unterschiedlich gewählt
wird und ob sich die Wahl nach einer veränderten Wirkung erholt.

[LR-0090-D](LR-0090-D.md) zeigt kontextabhängigen Abruf mit
nativen Gewichten für zwei sensorisch vorgeführte Folgen.
Der Abruf blieb nach kurzer Ruhe und disjunkter Interferenz
erhalten. Der Erwerb einer neuen Zuordnung im selben
fortgesetzten Zustand gelang unter diesen Bedingungen nicht.
Das [C→D-Replay](native_context_bridge/README.md) erhielt
die frühen Spikes aus C und blieb bei 0/10 vollständigen
Kontextwechseln je Arm.

### E · Auflösung und nutzbare Information

[LR-0090-E](LR-0090-E.md) variiert Auflösung, Zellmasse,
Verbindungsgrad, räumliches Layout und Entwicklungsfolge
mit gepaarten Kontrollen. Die Kopie bestehender Sensorwerte
erhöhte die Spikezahl bei unveränderten Cortex-Antworten.
Echte Feinmerkmale blieben als Zeitspuren bis zur
Empfängerbank unterscheidbar. Ihre stabile Nutzung und
der Übergang zum Kontextabruf bleiben Entwicklungsziele.

### F · Zeitübertragung, Kontextabruf und Umlernen

[LR-0090-F](LR-0090-F.md) prüft Integrationszeit, Laufzeit
und Hemmung bei identischen Empfängerspikes. Ein
Laufzeitversatz zwischen den beiden physischen
Rezeptor-Teilpositionen stellte die Trennung im Cortex
wieder her. Die Wirkung neuer visueller Codeformen
auf den Kontextabruf und das Umlernen wurde separat
geprüft. Ein geschlossener Debian-Versuch erfasst zudem
die Auswirkungen eigener Aktionen mit einer
eingefrorenen und einer zufälligen Kontrolle.

### G · Laufzeitentwicklung und funktionale Nutzung

[LR-0090-G](LR-0090-G.md) vergleicht die Entwicklung
afferenter Laufzeiten mit Kontrollen gleicher Ressourcen.
Lokale Anpassung stellte einen Teil der Unterscheidbarkeit
wieder her. Eine passend gematchte Umordnung lieferte
vergleichbare Zuordnungen. Der native Kontext- und
Baby-1-Teil prüft getrennt, wie oft die unterscheidbaren
visuellen Antworten in selektive Ausgaben münden.

### H · Aktionskopie und Motorik

[LR-0090-H](LR-0090-H.md) prüft den Erwerb von Handlungswirkungen
in einer Miniwelt mit nativen Motor-Spikes und zurückgehaltener
sensorischer Folge beim Abruf. Bei festem Hintergrund ist die
Wirkungszuordnung reproduzierbar gelernt. Der kontextabhängige
Abruf gewinnt bei einer festen, unabhängig bestätigten
[Schwellenintervention](action_effect/reserve/CONFIRM.md) an
Zuverlässigkeit. Ein [lokaler Regler](action_effect/adaptive_reserve/confirmation/README.md)
verbesserte den Abruf in der Miniwelt gegenüber deaktivierter
Regelung. Die Übertragung in das dauerhaft lernende Baby-1
bleibt separat zu prüfen. Im
[Debian-Vergleich](baby1_action_copy/README.md) erzeugte die
frühe Kopie lokale Gewichtsereignisse. Die Handlungswahl aller
plastischen Copy-Arme blieb gleich und hinter der
Zufallskontrolle. Zwei Folgefragen sind vorrangig. Welche
physische Bildänderung erreicht als eigenständige Eingangsfolge
das Gewebe? Welche afferente Dosis und zeitliche Streuung
erhält nützliche Motorantworten bei beherrschbarer Konkurrenz?

### I · Aktive visuelle Vorhersage in Blender

[LR-0090-I](LR-0090-I.md) hält die Fortschritte von physischer
Kamerabewegung über lokale Bewegungsverarbeitung bis zum blinden Erwerb fest.
Die getrennte Motorfreigabe und lokale Habituation milderten unterschiedliche
Engpässe. Im Erkundungsvergleich blieb die Zufallskontrolle bei der Zahl neuer
Wege überlegen. [Kontrollierter Motorvergleich](action_effect/active_blender/debian_viewport/plane/recency_habituation/README.md)

Die zeitlich gestaffelte Weiterleitung erhält die relative Bewegung auf zwei
unabhängig aufgenommenen Blender-Familien. Die native Vorhersage lernt in der
geänderten Familie die Richtung der nächsten Kameraaktion. Die relative
Bewegungsordnung vor dem neuen Bild ist beim Fortsetzen noch unzuverlässig.
Getrennte Pfadschnitte und die nur geringe Deckung mit lokal bestätigten
Vorgängerbeziehungen grenzen die Ursache ein. [Blinder Vorhersageversuch](action_effect/active_blender/debian_viewport/parallax/FORECAST.md)

Bei konstantem visuellem Präfix und geänderter Schrittweite gelang die
blinde Vorhersage in der neuen Bestätigungsfamilie bei **15/15** exakt
gematchten Paaren nach Erwerb, in den beiden Erwerbskontrollen bei **0/15**.
Der wiederhergestellte Graph sagte in einer frischen Blender-VM beide
beobachteten Schrittweitenpaare vor dem physischen Tastendruck richtig
voraus. In einem fortgesetzten Replay erwarb er **7/7** veränderte
Rechtswirkungen und behielt **8/8** unveränderte Linkswirkungen. [Unabhängige Familie](action_effect/active_blender/debian_viewport/parallax/STEP_EVIDENCE.md#bestätigung-auf-einer-neuen-bildfamilie) · [Live-Vergleich](action_effect/active_blender/debian_viewport/parallax/step_live/README.md) · [Selektives Umlernen](action_effect/active_blender/debian_viewport/parallax/STEP_RELEARNING.md)

Im laufenden Blender-Gast kehrte sich die erwartete Rechtsordnung nach sechs
tatsächlich bestätigten Erfahrungen um. Die Erwartung für links blieb bei
fortgesetztem Lernen erhalten. Der native Graph erhielt die tatsächlichen
Bildfolgen erst nach Ausführung der jeweils vorab festgelegten Taste.
[Live-Erwerb mit Zustandsfortsetzung](action_effect/active_blender/debian_viewport/parallax/step_live_learning/README.md)

Mehrfach weitergeleitete Träger sind der Engpass beim aktuellen
Bewegungskontext. Der lokale Kontextvergleich senkte ihren Anteil bei
gleichem Budget von **29,1 auf 16,7 Prozent** und verlor eine richtige
Paarantwort. Die geschlossene freie Wahl muss zudem die gelernte Erwartung
über native Verbindungen nutzen. Ein Langlauf setzt reproduzierbaren
Gedächtniserhalt unter weiterer Plastizität und einen Vorteil gegenüber
eingefrorenen und zufälligen Vergleichsarmen voraus. [Kontrollierter Kontextvergleich](action_effect/active_blender/debian_viewport/parallax/STEP_EVIDENCE.md#lokaler-bewegungskontext)

Zwei parallel vorbereitete Vorhersagen erreichen die Motorquoren über
native Synapsen. Bei gleicher Zell- und Kontaktzahl kehrte die örtliche
Konkurrenz die Motorwahl nach verändertem Erwerb in **3/4** gepaarten
Präfixen um. Das verbleibende Präfix und die gleich große
Erregungskontrolle führten zu Warten. In zwei neuen isolierten Gästen
erzeugte die entsprechende Umschaltung bei bytegleichen Startbildern
entweder eine sichtbare Kameraaktion oder Stillstand am Anschlag.
Beide Quittungen wurden dem laufenden Gewebe zurückgemeldet. Ein Lauf
über mehrere selbst gewählte Ansichten bleibt offen.
[Gepaarter Motorvergleich](action_effect/active_blender/debian_viewport/parallax/PROSPECTIVE_COMPARISON.md) · [Physischer Live-Versuch](action_effect/active_blender/debian_viewport/parallax/step_live_choice/README.md)

Mit gleicher Vorgeschichte und zwei tatsächlich wirksamen Alternativen
sagte das Gewebe an Kamerainnenpositionen die Bewegungsrichtung für
**6/6** Rückkehren und **6/6** Fortsetzungen voraus. Die relative
Nah-Fern-Feldordnung stimmte blind nur in je **1/6** Fällen. Sie war mit
dem tatsächlich eingelesenen Folgebild in **5/6** bzw. **6/6** Fällen
zugänglich. Der Vergleich motiviert eine Prüfung der blinden Tiefenordnung
mit neuen Formen und Farben sowie einer Kontrolle mit reiner Drehung.
[Innenraum-Replay](action_effect/active_blender/debian_viewport/parallax/step_confirmation/INTERIOR.md)

In einer neu aufgenommenen Blender-Familie wechselte die physisch
schnellere Bildseite bei gleicher zentraler Ansicht und gleicher
Aktion in **4/4** Tiefenpaaren. Das Gewebe sagte **8/8** Richtungen
voraus. Blind wechselte die Tiefenordnung in **0/4** vollständigen
Paaren und nach Einlesen des tatsächlichen Folgebildes in **4/4**.
Vorrang hat damit die lokale Erhaltung der bereits beobachteten
Relativgeschwindigkeit beim Aufbau einer neuen Vorhersage.
[Unabhängige Formen und Farben](action_effect/active_blender/debian_viewport/parallax/shape_transfer/NATIVE.md)

Ein optionales lokales Relais erhielt die relative Tiefenordnung bei
gleich großen Kameraschritten in **8/8** Fällen und drehte sie in **4/4**
Tiefenpaaren korrekt um. Die Richtung blieb erfahrungsabhängig. Bei
wechselnder Schrittgröße sank die Unterscheidung des größeren Schritts
auf **4/15**. Der ursprüngliche Betragsweg erreichte **15/15**. Die beiden
Vorhersageanteile wurden gemeinsam in einem Gewebe geprüft. Dabei blieben
die **15/15** Schrittweitenordnungen und die **4/4** vollständigen
Tiefentausche erhalten. Der Kaltstart nach 48 Erfahrungen erhält beide
Vorhersagen und den Zustand der lokalen Lernregel. Bei gleichzeitiger
Vorbereitung zweier Aktionen erhält eine portgebundene Verschaltung
beide Codes in je **8/8** Fällen. Ihre kausale Wirkung auf weitere
selbst gewählte Kamerafahrten ist die nächste Prüfung.
[Relais und Kontrollarme](action_effect/active_blender/debian_viewport/parallax/shape_transfer/CARRY.md) · [Gemeinsames natives Gewebe](action_effect/active_blender/debian_viewport/parallax/shape_transfer/DUAL.md)

### Nachweise und Entscheidung

Die Versuchspläne legen Proben, Vergleichsarme und Entscheidungskriterien
vor der Auswertung fest. Bekannte Zustände sollen bei verändertem
Grundpegel, Zeigerposition und kleinen Bildstörungen wiedererkennbar
bleiben. Verschiedene Zustände müssen weiterhin unterscheidbar sein.
Neben der Trennbarkeit zählt der nachgewiesene Nutzen für Erwerb,
Abruf oder Handlungsauswahl. Ein guter externer Kosinuswert dient
dabei als diagnostischer Messwert.

Lean untersucht notwendige und hinreichende Bedingungen für
Trennbarkeit, Grenzen lateraler Hemmung, Stabilität funktionaler
Gruppen, Wiedererkennung und Abruf aus überlappenden Eingängen.
Gegenbeispiele zu Überhemmung und falscher Spezialisierung prüfen,
wie Aktivitätsdichte, gespeicherter Zustand und erreichbarer Abruf
auseinanderfallen können. Rust prüft die tatsächliche Dynamik
der untersuchten Konfigurationen.

## LR-0091 · Selbstorganisierende Verschaltung

Wiederkehrende lokale Aktivitätsbeziehungen können Kontaktwachstum
und Konkurrenz um Ressourcen auslösen. Pruning soll langfristig
wenig wirksame Kontakte entfernen. Kontrollierte seltene Abrufe prüfen,
ob wichtige selten genutzte Wege geschützt werden. Wiederkehrende
Beziehungen über mehrere Bereiche können Langstreckenverbindungen
begünstigen. Die Zellpositionen bleiben fest.

Ein optionales Referenzmodell für Kontaktkosten ist

$$
C_e = c_0 + c_L L_e + c_S S_e.
$$

$c_0$ bezeichnet Grundkosten, $L_e$ die Länge und $S_e$ die Zahl
übertragener Signale im Messintervall. Die Koeffizienten definieren
ein vereinfachtes Kostenmaß. Übertragungsdauer, Zahl der
Zwischenstationen und Zuverlässigkeit werden zusätzlich gemessen.
Das Kostenmaß hat keine physikalisch bestätigten Energieeinheiten.

Für den thalamusähnlichen Übergang ist Faktor 1,5 aus LR-0089 eine
**feste Vergleichsbedingung**. Ein eigener Mechanismus soll prüfen,
ob lokale Regulation verlässliche Kontaktstärken selbst entwickelt.
Zu kontrollieren sind schwache und seltene Eingänge, Sättigung,
wechselnde Eingangsstärke, Rückwirkung cortexähnlicher Bereiche
sowie spärliche Antworten bei erhaltener Unterscheidbarkeit.

Lokal wachsende Varianten treten gegen eingefrorene, zufällige und
räumlich vorgegebene Varianten an. Kontakt- und Ressourcenbudgets
werden erfasst und möglichst gepaart abgeglichen. Der Nachweis
erfordert bessere Übertragung auf neuen Reizfamilien sowie den
Erhalt zuvor gespeicherter Repräsentationen innerhalb des Budgets.
Anfangsverdrahtung und Änderungen während der Erfahrung werden
getrennt ausgewertet.

## LR-0092 · Mathematische neuronale Skalierung

Eine Region lässt sich bedingt durch
$R_i=(N_i,V_i,k_i,a_i,B_i)$ beschreiben.

| Größe | Bedeutung |
|---|---|
| $N_i$ | Neuronenanzahl |
| $V_i$ | Volumen oder abstrakte Ausdehnung |
| $k_i$ | Verbindungsgrad |
| $a_i$ | Aktivitätsdichte |
| $B_i$ | Ressourcenbudget |

Beziehungen wie $N_B=f(N_A,k_A,a_A,B_A)$ sind optionale
Modellfunktionen. Ihre Gültigkeit hängt von der jeweiligen Geometrie,
Konnektivität, Dynamik und Aufgabe ab. Die geplanten Größenstufen
sind **256, 1.024, 4.096, 16.384 und 65.536 Zellen**.
Auflösung, Zellzahl, Eingangs- und Ausgangsgrad, Empfängergröße,
synaptische Gesamtmasse, Laufzeit und Aktivitäts- sowie
Energieversorgung werden zunächst einzeln variiert. Erst dann
werden wichtige Wechselwirkungen gemeinsam untersucht.

Eine eigene Sammlung in Lean soll Bedingungen für Aktivierungswellen,
sensorische Eingangsdichte, Übertragungskapazität, Gedächtnis,
Ressourcen und Gegenbeispiele zu unzureichenden Skalierungsgesetzen
zusammenführen. Empirische Funktionen werden möglichst an kleineren
Konfigurationen bestimmt und an einer zurückgehaltenen größeren
Stufe sowie einer neuen Reizfamilie geprüft.

## LR-0093 · Baby-1

Die integrierte Architektur nutzt eine isolierte Linux-VM mit direktem
visuellem Eingang, Maus, Tastatur, lokalen Programmen, Dateisystem
und einem lokalen Messenger. Browser, komplexe Entwicklungswerkzeuge
und offene Netzwerkzugänge gehören zu späteren Entwicklungsstufen.

| Vergleichsarm | Aufbau |
|---|---|
| Baby-0 | Bestehende Referenz |
| Baby-1 | Integrierte lernende Architektur |
| Eingefroren | Gleiche Architektur ohne Lernen |
| Zufall | Zufällige Aktionsauswahl |
| Teilkontrollen | Einzelne Mechanismen gezielt deaktiviert |

Startzustände, Aktionsmöglichkeiten, Laufzeiten und Umweltbedingungen
werden vergleichbar gehalten. Die primäre funktionale Messung ist
die Vielfalt tatsächlich genutzter Funktionen. Daneben zählen
unterscheidbare Umgebungszustände, Zeit bis zur Entdeckung,
Wiederverwendung von Erfahrungen, wirkungslose Schleifen, Umlernen
und Retention. Neuronale Aktivität, Ressourcenverbrauch und
Stabilität werden separat erfasst. Bildschirmänderungen dienen
als Beobachtung der Umgebung.

| Stufe | Dauer | Ziel |
|---|---:|---|
| A | 10 Minuten | Grundlegende Interaktion und Fehlererkennung |
| B | 1 Stunde | Kontinuierliches Lernen |
| C | 6 Stunden | Entwicklung und Gedächtniserhalt |
| D | 24 Stunden | Stabilität und eigenständige Exploration |
| E | Mehrere Tage | Fortgesetzte Entwicklung |

Auch längere Stufen erhalten Kontrollläufe und unabhängige Starts.
Der angestrebte Meilenstein ist, dass das lernende Gewebe Fähigkeiten
aus selbst erzeugten Erfahrungen erwirbt, sie später erneut nutzt,
auf geänderte Effekte reagiert und die eingefrorene Variante
sowie die Zufallskontrolle auf den vorab gewählten funktionalen
Messgrößen übertrifft.

## Weitere Meilensteine

| Phase | Schwerpunkt |
|---|---|
| Baby-2 | Handlungsfolgen, Kausalitätslernen und Wiederverwendung von Erfahrungen |
| Baby-3 | Planung, Generalisierung und komplexere Desktopaufgaben |
| Baby-4 | Kommunikation und kontextabhängiges Sprachlernen |
| Baby-5 | Browser, VS Code und lokale Wissensquellen |
| Baby-6 | Kontrolliert erweiterte Wissensumgebung mit externen Diensten |

Die Bezeichnungen sind vorgeschlagene Entwicklungsmeilensteine.
Die nächsten Schritte richten sich nach den Ergebnissen der
kontrollierten Vergleiche.

## Grundsätze

- Lernsteuerung entsteht über lokale Dynamik und lokale Plastizität.
  Backpropagation, ein globaler Loss und fest programmierte
  Aufgabenstrategien sind ausgeschlossen.
- Externe Bewertungen dienen der Forschung. Aufgabe, Zielzustand
  und Ergebnislabels bleiben dem Versuchsbeobachter vorbehalten.
- Synaptische Struktur darf sich bei feststehenden Zellpositionen
  entwickeln. Regionale Modellfunktionen bleiben optional.
- Mechanismen werden einzeln, in Kombination und mit passenden
  Kontrollarmen geprüft. Positive und negative Ergebnisse werden
  dokumentiert.
- Lean hält Modellannahmen, Folgerungen und Gegenbeispiele fest.
  Rust-Versuche liefern die getrennte empirische Prüfung.
