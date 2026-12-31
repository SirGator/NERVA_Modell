# Was kann in NERVA die Paar-STDP übernehmen?

**Bestandsaufnahme vom 31. Dezember 2026** · [Versuchsplan](INTRINSIC_PLAN.md) · [Debian-Vergleich](RATE_COMPARISON.md)

**Für vorhandene Sensory-Kontakte ist `CenteredDynamics` ein erster Ersatzkandidat.** Er kann erregende und hemmende Gewichte aus
lokal gemessenen Signalen ändern. Die Regel kann den Unterschied zwischen zwei Reihenfolgen verlieren. Über den Erhalt eines
Kontakts entscheidet ein eigener Mechanismus.

| Geprüfter Quellstand | Geltungsbereich der folgenden Pfade |
|---|---|
| [NERVA 2b5264e](https://github.com/SirGator/NERVA/tree/2b5264e670ad6496bb074e954208c9d256ff0e41) | Framework. Die Debian-Archivläufe verwendeten [4f2a8de](https://github.com/SirGator/NERVA/tree/4f2a8de084ebab9c90eb8ce10b8d6f9ae9946d51). |
| [NERVA_Modell f3b2989](https://github.com/SirGator/NERVA_Modell/tree/f3b2989770a2eded44595de46bba99d31f332187) | Reguläres Sensory in [Modell](../../Modell/src/model.rs), Experimente und Messwerte in [research](../). |
| [Nerva-Token a2f09f2](https://github.com/SirGator/Nerva-Token/tree/a2f09f21a6709f14bf33c66d2b3ad801836c12b8) | Direkte Tokenmodelle und ihre getrennten Trainings- und Inferenzpfade. |
| [NERVA_Math 893a5b8](https://github.com/SirGator/NERVA_Math/tree/893a5b8f89624637294b7528332a636bf492ce15) | Lean-Modelle mit expliziten Annahmen. Die nachfolgenden Zahlen stammen aus den verlinkten Versuchsberichten. |

## 1. Welche lokalen Zustände sind vorhanden?

| Ort | Zustand und Wirkung | Abgrenzung |
|---|---|---|
| [Ereigniszelle](https://github.com/SirGator/NERVA/blob/2b5264e/src/core/dynamics.rs) | Membranpotenzial, Leck, Schwelle, Rücksetzung und Refraktärzeit. Eingänge derselben Mikrosekunde werden gemeinsam integriert. | Die Spannung am Fensterende kann gerade wegen einer Entladung niedrig sein. |
| [Eigenströme](https://github.com/SirGator/NERVA/blob/2b5264e/src/core/intrinsic.rs) | Grundstrom, positiver Burst-Nachstrom, bremsender Nachstrom, Schwellenadaptation und positiver Rebound nach Hemmung haben getrennte Zustände. | Das Zellprofil bestimmt die Stärke. Welche Ströme aktiv sind, muss je Netz geprüft werden. |
| [Kurzzeitfreisetzung](https://github.com/SirGator/NERVA/blob/2b5264e/src/core/short_term.rs) | Ressourcenverbrauch, Erholung und Fazilitation verändern die nächste Freisetzung an derselben Synapse. | [Übertragung](https://github.com/SirGator/NERVA/blob/2b5264e/src/runtime/propagation.rs) fixiert Polarität, Gewicht, räumliche Dämpfung und Verstärkung bei der Aussendung. Spätere Änderungen erreichen laufende Impulse nicht. |
| [Langsame Regulation](https://github.com/SirGator/NERVA/blob/2b5264e/src/learning/homeostasis.rs) | Lokale Eingangs- und Feuermittel steuern Eigenstrom und den Bedarf an neuen Eingängen. | Die [Modellvorgabe](../../Modell/src/model.rs) prüft alle 100 ms mit Zielrate 8 Hz und Eingangsziel 50. Schwacher Eingang erhöht den Suchdruck. Die Topologie ändert sich erst durch einen eigenen Entwicklungsschritt. |
| [Kontinuierliche Zelle](https://github.com/SirGator/NERVA/blob/2b5264e/src/core/continuous.rs) | Rückkopplung, optionaler langsamer Zustand, Bias, Identität, Tanh, ReLU oder SiLU. Ein sigmoidales Gate kann alte Aktivität und Kandidat mischen. | Die Schrittzahl allein liefert keine Dauer in Mikrosekunden. Lernbare Rückkopplung und die Membranzeit einer Spike-Zelle sind verschiedene Größen. |
| [Signalwege](https://github.com/SirGator/NERVA/blob/2b5264e/src/runtime/iterative/routing.rs) | Feste, weiche, schwellenbasierte und zielabhängige Weiterleitung auf bestehenden Kanten. [Weitere Übertragungszustände](https://github.com/SirGator/NERVA/blob/2b5264e/src/runtime/iterative/transmission.rs) sind für kontinuierliche Inferenz verfügbar. | Das Gate kann eine Übertragung abschwächen. Die Polarität der Quelle bleibt erhalten. |
| [Schreibereignis](https://github.com/SirGator/NERVA/blob/2b5264e/src/learning/activity_release.rs) | Eine hinreichend große Aktivitätsänderung aktiviert einen Detektor. Beim Abfallen unter einen Teil des bisherigen Spitzenwerts löst er aus. | Dieser lokale Takt für kurzzeitige Spuren unterscheidet sich von der Ressourcenerholung einer Spike-Synapse. |

### Drei verschiedene Anwendungen von Koaktivität

* [`ActivityFormation`](https://github.com/SirGator/NERVA/blob/2b5264e/src/development/activity_formation.rs) vergleicht den
  früheren Aktivitätsbetrag der Quelle mit dem aktuellen des Ziels.
  [`SpikeFormation`](https://github.com/SirGator/NERVA/blob/2b5264e/src/development/activity_formation/spiking.rs) nutzt dazu
  abklingende Impulsspuren. Es entstehen Vorschläge für fehlende Kontakte. Die erste Probe einer unabhängigen Folge liefert nur den
  Ausgangswert. [Lean](https://github.com/SirGator/NERVA_Math/blob/893a5b8/src/NERVA/Development/ActivityFormation.lean) behandelt
  die zentrierte Summe, konstante Quellen und Scheinübergänge zwischen Folgen.
* [`LocalOja`](https://github.com/SirGator/NERVA/blob/2b5264e/src/training/local.rs) akkumuliert für eine plastische Kante den
  Beitrag `g y (s x − w y)`. Dabei ist `x` die vorherige Quellaktivität, `y` die neue Zielaktivität, `g` die Durchlässigkeit und
  `s` die vorzeichenbehaftete Gewichtsempfindlichkeit. Die Regel mittelt über die aufgezeichneten Schritte bei festen
  Vorwärtsgewichten. Die Begrenzung der Gewichtsbeträge übernimmt der aufrufende Trainer.
* [`CenteredDynamics`](https://github.com/SirGator/NERVA/blob/2b5264e/src/learning/centered.rs) verarbeitet normierten Eingang und
  normierte Zielspannung. Beide Abweichungen beziehen sich auf die bisherigen lokalen Mittel. Ihr Produkt wird sofort verwendet
  oder exponentiell geglättet. Die Polarität bestimmt, wie das Vorzeichen der Evidenz wirkt. Der Betrag des Gewichts nähert sich
  anteilig der Obergrenze oder null. Die Schrittweite ist ein Anteil **pro Probe**. Ein anderer Abtasttakt ändert damit auch das
  Lernen pro Sekunde. Die Regel koppelt die Filter in diskreten Zeitschritten.

Die erste Probe initialisiert die Mittel ohne Gewichtsänderung. Die Regel benötigt zwei zusätzliche FP32-Werte je Kontakt und
einen je Ziel. Eine Sperre mit Faktor null lässt die Mittel und die Evidenz weiterlaufen. Vollständiges Einfrieren erfordert auch
das Aussetzen der Beobachtung. Bei Kontaktwechseln gehört die Spur zur jeweiligen Synapsen-ID.

Die [Lean-Rechnung](https://github.com/SirGator/NERVA_Math/blob/893a5b8/research/validation/CenteredPlasticity.md) gibt für
dieselben Spuren, Modulation und Polarität den verbleibenden Anteil einer anfänglichen Gewichtsdifferenz an. Er beträgt
`∏ᵢ(1 − qᵢ)` mit `qᵢ = Schrittweite × Lernfaktor × |neue Evidenz|`. Starten beide Mittel und die Spur bei null, führen vertauschte
gleich starke Einzelimpulse bei gleicher Glättung beider Mittel zur selben Evidenz. Schon ein um einen Takt verschobenes
Lernsignal kann das Vorzeichen der Gewichtsänderung umkehren.

## 2. Welche Funktionen erfüllt STDP im regulären Sensory?

Der [Modelltyp](../../Modell/src/model.rs) verwendet `Simulation<PairStdp>`. Die allgemeinere
[`PlasticityRule`](https://github.com/SirGator/NERVA/blob/2b5264e/src/learning/rule.rs) kennt Ankunft, Zielentladung,
Zeitfortschritt und Entfernung. Ein Wechsel der Regel im Framework ersetzt den Typ und das
[Speicherformat](../../Modell/src/model/checkpoint.rs) eines bestehenden Sensory-Modells nicht automatisch.

| Funktion | Tatsächlicher Mechanismus | Kontrolle für einen Ersatz |
|---|---|---|
| Zeitliche Zuordnung | [`PairStdp`](https://github.com/SirGator/NERVA/blob/2b5264e/src/learning/pair_stdp.rs) vergleicht jedes Ereignis mit dem letzten Ereignis der Gegenseite. Eine Zielentladung nach einer Ankunft begünstigt Verstärkung, die umgekehrte Reihenfolge Abschwächung. | Verzögerung, Reihenfolge und gleichzeitige Ankünfte bei gleichen Impulszahlen variieren. |
| Wiederkehr und Hintergrund | Wiederholung erzeugt weitere Paargelegenheiten. Die optionale Ratenkorrektur zieht den erwarteten maskierten Beitrag unabhängiger Poisson-Ereignisse bei jeder Gelegenheit ab, auch ohne Partner im Fenster. | Wiederholung gegen Wechsel bei gleichem Endreiz und zeitverschobene Kontrollen prüfen. Die lokale Ratenschätzung kann einer veränderten Umwelt nachlaufen. |
| Gewicht und Gedächtnis | Das rekurrente Modell verwendet Amplituden 0,00010 und 0,00012, standardmäßig 20 ms Abklingzeit, [100 ms Paarfenster](https://github.com/SirGator/NERVA/blob/2b5264e/src/config/learning.rs) und Beträge von 0 bis 2. | Zellzustand, Kurzzeitspur und bleibende Gewichte getrennt zurücktauschen. Feste Ausleser prüfen, ob der alte Zugang erhalten ist. |
| Entwicklung | [Kandidatensuche](https://github.com/SirGator/NERVA/blob/2b5264e/src/development/candidate_search.rs) kombiniert Aktivität, zeitliche Nähe, Aktualität und Abstand. `Model::develop` beschränkt den gewöhnlichen Umbau auf Kernkontakte. | Paarlernen beeinflusst das Wachstum mittelbar über die Aktivität. Gewichtslernen und Umbau getrennt variieren. |

Die [maskierte Rechnung](https://github.com/SirGator/NERVA_Math/blob/893a5b8/src/NERVA/Learning/STDP.lean)
`expectedUpdateMasked_eq_zero` verwendet den passenden Erwartungswert zum abfallenden Fensterrand. Daraus folgt keine
Driftfreiheit für ein rückgekoppeltes Netz mit geschätzten Raten und begrenzten Gewichten.

**Wichtig für den Nullversuch.**
[`set_learning_enabled(false)`](https://github.com/SirGator/NERVA/blob/2b5264e/src/runtime/simulation.rs) unterbricht auch die
Erfassung des strukturellen Nutzens bei Ankünften und Zielentladungen. Seit `2b5264e` lässt `set_pair_rule_enabled(false)` diese
Erfassung bei laufendem Lernen bestehen. Die Paarhistorie bleibt gespeichert, Ereignisse der Pause werden später nicht
nachgetragen. Weitere Gewichtsschreiber wie die Eingangskonkurrenz müssen separat kontrolliert werden. Der
[Versuchsplan](INTRINSIC_PLAN.md) trennt feste und veränderliche Struktur und sieht zusätzliche Kontrollen für Kurzzeitfreisetzung
und hemmende Gewichtsänderungen vor.

[Nach 1.200 s auf derselben Bildfolge](RATE_COMPARISON.md) blieb mit Ratenkorrektur eine Sehgewichtssumme von 398,93 gegenüber
205,52 nach gleicher Umschaltung ohne Korrektur. Trotz freigegebener Entwicklung gab es mit Korrektur keinen Kernumbau. Bei
eingefrorenem Hintergrund und eigener Kalibrierung pro Zweig erkannte der Ausleser die hellere Bildhälfte mit Korrektur in 31/48
Fällen, im Vergleichszweig in 29/48. Mit der festen Kalibrierung des Vergleichszweigs erreichte die Korrektur 24/48. Der Vorteil
hängt also vom Ausleser ab.

## 6. Erregung, Hemmung und lokaler Nutzen

Die [Starttopologie](../../Modell/src/model/topology.rs) wählt bei 256 Kernzellen 51 hemmende Quellen. Diese Vorgabe betrifft
Zellen. Kontaktzahlen, übertragene Amplituden und die Wirkung auf Entscheidungen sind getrennte Größen.

* Die Paarregel bewertet nur erregende Quellen. Daneben bewertet
  [`ExcitatoryCausalUtility`](https://github.com/SirGator/NERVA/blob/2b5264e/src/learning/excitatory_utility.rs) bei Zielentladung
  die lokale Ankunftsspur `e` mit `1 − exp(−e)`. Eine fehlende Bewertung unterscheidet sich von expliziter Nullevidenz.
* Im rekurrenten Modell zerfällt diese Spur mit 20 ms, der Nutzen mit 500 ms.
  [Abbau](https://github.com/SirGator/NERVA/blob/2b5264e/src/development/pruning.rs) erfordert anhaltend niedrigen Nutzen. Die
  [Modellvorgabe](../../Modell/src/model/config.rs) beträgt 300 ms unter 0,01. Bei verteilten Anschlüssen verlangt das Modell
  zudem vorherige Evidenz.
* Für die gegenwärtige Regel gilt bei fester Polarität
  [`I′ = I + Bᵢ`](https://github.com/SirGator/NERVA_Math/blob/893a5b8/research/validation/SensoryPolarity.md). Die Zahl hemmender
  Kernkontakte kann durch Neubildungen steigen und durch diese Regel nie sinken. Auf `free01` stieg sie von 390 auf 650. Die
  [Blockade der 260 neuen Kontakte](ATTENUATION.md) beseitigte 28 stille Fenster unter 200. Der Nutzen der zusätzlichen
  Auslösungen ist unbekannt.

Ein lokales Maß könnte Ankünfte erfassen, die eine Schwellenüberschreitung verhindern. Ob eine solche Unterdrückung nützt, lässt
sich an getrennten Fällen mit erwünschtem und unerwünschtem Auslösen prüfen. Bei gleicher Fehlergewichtung zählt
[zweimal die Zahl hilfreicher Wechsel abzüglich aller Wechsel](https://github.com/SirGator/NERVA_Math/blob/893a5b8/research/validation/InhibitoryUtility.md).
Die Sollwerte bleiben außerhalb der Lernregel. Dieses Kriterium benötigt keine feste Quote erregender und hemmender Kontakte.

## 7. Chemie, Konsolidierung und Erholung

[Quellprofile](../../Modell/src/model/area.rs) legen die Freisetzung fest. Quellimpulse speisen das
[räumliche Feld](https://github.com/SirGator/NERVA/blob/2b5264e/docs/neuromodulation.md). Diffusion und Abbau verändern lokale
Konzentrationen. Die synthetische [Rezeptorantwort](https://github.com/SirGator/NERVA/blob/2b5264e/src/core/modulation.rs) sättigt
mit `C/(1+C)`. Ihre Wirkungen bleiben bis zur nächsten Aktualisierung erhalten.

| Einfluss | Schwelle und Eigenstrom | Übertragung und Lernfaktor |
|---|---|---|
| Dopaminartige D1-/D2-Anteile | D1 senkt, D2 hebt die Schwelle | Gegenläufige Beiträge zum Lernfaktor |
| Acetylcholinartiger Anteil | Erhöht den Eigenstrom | Senkt die Übertragung und erhöht den Lernfaktor |
| Noradrenalinartiger Anteil | Senkt die Schwelle und erhöht den Eigenstrom | Erhöht beide Faktoren |

Der Dreifaktorpfad speichert Paarbeiträge mit ihrem Vorzeichen und integriert sie mit dem lokalen Rezeptorsignal. Er verwendet weiterhin
Paar-STDP. Das hippocampale Profil wählt ihn im Automatikmodus auch bei abgeschaltetem Feld. Die unmittelbare
[Metaplastizität](https://github.com/SirGator/NERVA/blob/2b5264e/src/learning/metaplasticity.rs) ist mit diesem verzögerten Modus
unvereinbar. Die optionale [Nutzenkonsolidierung](https://github.com/SirGator/NERVA/blob/2b5264e/src/learning/utility.rs)
verlängert den Erhalt wiederholt bestätigter Nutzenwerte. Sie ist unabhängig von der kurzfristigen Erholung der
Freisetzungsressourcen und den chemischen Lernspuren.

Im [Versuchsplan für die Kopien](INTRINSIC_PLAN.md) dämpft in F und G die eigene Aktivität der Zielzelle den Lernschritt. Dieser
Vergleich prüft lokale Rückkopplung. Die räumliche Ausbreitung eines chemischen Signals erfordert einen eigenen Vergleich.

[Ein konstanter Lernfaktor](../CONTINGENCY_CHEMICAL_RESULTS_20261123.md) vergrößerte die Norm rekurrenter Änderungen um das 81-
bis 406-Fache. Keine der 120 verglichenen Kernimpulsfolgen änderte sich beim Abruf. Im
[Debian-Wahltest](../intrinsic/I01-results.md) standen 1.012 zyklischen Bewegungen 1.013 pseudozufällige gegenüber, bei 23 Pausen.
Kein Lernverfahren erreichte das vorab gesetzte Ziel. Ein Aktivitätsdefizit liefert einen lokalen Bedarf. Eigenständige Auswahl
lehrreicher Erfahrungen und Konsolidierung während Ruhe bleiben gesondert zu prüfen.

## 12. Gewebe, Hemisphären und Spezialisierung

[Hemisphären](../../Modell/src/model/hemispheres.rs) bestimmen die anfängliche Verdrahtung bei gleicher Zahl ausgehender
Kernkontakte. Unterschiedliche Größen sind möglich. Brücken führen zum nächsten Teil im Ring. Das gemeinsame Profil wählt
gemischte Verbindungen, zyklische Schichten oder Gruppen. Auf `free01` starten vier Teile mit je 64 Zellen und vier Gruppen. Die
[räumlichen Profile](../REGIONEN_UND_GEWEBE.md) für Cortex, DG, CA3 und CA1 können die Teile überlagern. Später zählt der
tatsächliche Graph. Eine Gruppennummer belegt keine funktionale Arbeitsteilung.

| Prüfung | Beobachtung | Grenze |
|---|---|---|
| [Erhalt einer ersten Bildreaktion](../sensory_model/visual_hemispheres.md) | Bei vier Teilen mit Zellgruppen statt gemischten Verbindungen stieg der exakte Erhalt im kortikalen Profil von 17 auf 22 von 288, im hippocampalen fiel er von 18 auf 12. | Keiner der vier geplanten Vergleiche erreichte die gesetzte Verbesserung. |
| [Brücken und Membranzeit](../sensory_model/region_interaction.md) | Nach 80 ms gelang im vollen Aufbau die Auslese im zweiten Teil in 12/48 Fällen, bei normaler Membranzeit in 0/48. | Der Motor zeigte in keinem Arm eine stabile Unterscheidung. |
| [Selbstorganisation bei festem Eingangsgrad](../regionalization/RESULTS.md) | Neue Familienmitglieder waren nach Umbau zu 96,29 % zuordenbar, nach gradtreuer Umverdrahtung zu 83,24 %. Allein die Sensoren erreichten 94,88 %. | Eigener [Versuchsgraph](https://github.com/SirGator/NERVA/blob/2b5264e/src/development/regionalization.rs) mit Einheitsgewichten und externer Auslese. |
| [Freisetzung und Stabilität](https://github.com/SirGator/NERVA/blob/2b5264e/docs/tissue-stability.md) | Bei 4.096 Zellen erfüllten 16 von 16 Starts mit halber Freisetzung und 1 µs Erholung Ruhe und Reaktionsfähigkeit gemeinsam. Mit voller Entleerung und 12 ms Erholung gelang das bei einem Start. | Beide Parameter ändern sich. Das Ergebnis gilt für den geprüften Gewebeaufbau. |

## 13. Gemeinsames Framework, Token und Rechenkosten

[Token](https://github.com/SirGator/Nerva-Token/blob/a2f09f2/src/model/neural_token.rs) bindet Ein- und Ausgabezellen an feste
IDs. Strukturvorschläge, lokales Oja und überwachtes Training durch Rückwärtsrechnung über die Zeit sind getrennte Mechanismen.
Der [Phasenplan](https://github.com/SirGator/NERVA/blob/2b5264e/src/training/phases.rs) liefert Vorgaben an das Modell.
`form_activity_synapses` halbiert das Budget in der Konsolidierung aufgerundet und sperrt den Einbau bei fester Topologie und
Inferenz. Die [eingefrorene Sitzung](https://github.com/SirGator/Nerva-Token/blob/a2f09f2/src/model/neural_token/inference.rs)
behält Aktivität und kurzzeitige Synapsenspuren über erzeugte Tokens hinweg.

| Prüfpunkt | Stand und Reichweite |
|---|---|
| Lernbare Zeitskalen | [Gemeinsame Rückkopplung](https://github.com/SirGator/Nerva-Token/blob/a2f09f2/docs/benchmarks/direct-timescales.md) brachte bei Geschichten 96 von 96 gültige freie Paare, einzelne Zellfaktoren bei gleicher Lernrate kein einziges. Die Aufteilung der Parameter verändert die Größe der Gradienten. |
| Takt und Transfer | [Zwei Leertakte nach erzeugten Tokens](https://github.com/SirGator/Nerva-Token/blob/a2f09f2/docs/benchmarks/dialog-assistant-timing.md) erhöhten die Treffer bei drei mehrteiligen Aufgaben von 122 auf 158 von 288. Bei Umformulierungen über acht Bereiche sanken sie von 141 auf 117 von 768. Ein Start je Taktung. |
| CPU und CUDA | [CUDA-Aktivität](https://github.com/SirGator/NERVA/blob/2b5264e/src/compute/cuda/activity.rs) unterstützt deterministische Tanh-Zellen, FP32-Kanten, feste Quellgates, unmittelbare Schreibereignisse und Oja über echte Folgenlängen. Zielabhängiges Routing und individuelle langsame Retentionsversätze sind hier ausgeschlossen. Der lokale Kontakteinbau im Tokenmodell verlangt den CPU-Pfad. |
| Speicher | Für `B` Folgen, `E` Kanten, `N` Zellen und `T` Schritte benötigt die [CUDA-Trainingsaufzeichnung](https://github.com/SirGator/NERVA/blob/2b5264e/docs/research/cuda-activity.md) Größenordnung `B E √T` für Spurwerte und `B N T` für Zellhistorien. Der [laufende langsame Zustand](https://github.com/SirGator/NERVA/blob/2b5264e/docs/research/cuda-slow-cell.md) kostet zusätzlich vier Byte je Zelle und Folge. |
| Numerik | In einer [kleinen Wortaufgabe](https://github.com/SirGator/Nerva-Token/blob/a2f09f2/docs/benchmarks/direct-local-bounds.md) sank die größte CPU/CUDA-Differenz auf 20 Graphen mit geändertem Schreibprofil von 0,10108 auf 0,00005639 bei gleichen richtigen Antworten. Mehrere Parameter änderten sich. |

Die [Stabilitätsrechnung](https://github.com/SirGator/NERVA/blob/2b5264e/src/runtime/iterative/stability.rs) setzt begrenzte
Eingänge und geeignete Tanh-Dynamik voraus. Harte Schaltgrenzen können eine globale Kontraktionsschranke verhindern. Auch die
[Lean-Schranke für langsame Zellen](https://github.com/SirGator/NERVA_Math/blob/893a5b8/docs/slow-drift.md) gilt für gleiche
Stromfolgen ab Ruhe. Bei Rückkopplung können schon die nächsten Ströme abweichen. Für einen Ersatz der Paarregel bleiben daher
drei getrennte Nachweise nötig – stabile Aktivität, erhaltener Zugriff und Transfer auf neue Reize.
