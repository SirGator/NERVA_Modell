# NDM-0 · Tatsächlicher Bildstrom und manuelle Übernahme

**Technischer Befund.** In einem offline gestarteten Debian-Live-Gast
änderte sich das folgende Bild bei 148 von 200 Modellaktionen. Die
übrigen 52 Richtungsbefehle stießen am Rand auf die Bewegungsgrenze.
Eine einzige Sitzung mit einem Netzstart und einer Rezeptorbelegung
belegt hier die Kopplung. Der Versuch enthält kein Erfolgskriterium
für erworbenes Wissen.

[Vorab festgelegter Test](PLAN.md) · [Reproduktion](README.md) ·
[Zähler](results/summary.json) · [Eingabeprotokoll](results/journal.jsonl.gz) ·
[Sensorarchiv](results/frames.xor.gz) · [Antworten](results/replay.json.gz)

## Erfassung und Wiederholung

Der schreibgeschützte Debian-Live-Datenträger war die einzige von
QEMU gemeldete Platte. Kein vorhandener Gast wurde verwendet.
Unmittelbar vor den 200 Modellschritten wurden 200 passive Aufnahmen
ohne Modell gemacht. Alle 200 Vollbilder von 1280 × 800 Pixeln waren
identisch. Nach dem letzten Modellschritt folgte noch eine Aufnahme
ohne Rückgabe an das Modell. Die insgesamt 401 Abtastungen enthielten
131 verschiedene Vollbilder. Vor dem Archivieren wurden sämtliche
verschiedenen Darstellungen auf Fremdinhalte geprüft.

Der Modellstart verwendete Netzseed 85010 und Rezeptorseed 8510.
Der erste Vollbildreiz gegenüber Schwarz bewirkte 1.023.950 veränderte
Pixel, 250 Spikes und einen Klick. Alle drei Auswertungen stimmen
für diesen ersten Schritt überein. Die verbleibenden 199 Eingaben
enthalten 147 Bildwechsel. Der 148. Wechsel in der Aktionsbilanz
ist die zusätzliche Aufnahme nach der letzten Taste.

Nach Schritt 100 wurde der Modellprozess beendet und aus der lokalen
Zustandsdatei fortgesetzt. Bei der unabhängigen technischen Prüfung
ohne Prozesswechsel stimmten alle 200 Antworten einschließlich
Spikeprüfsummen sowie die SHA-256 der Zustände nach 100 und 200
Schritten überein. Die Datei enthält auch die vorherige
Rezeptoreingabe und die beabsichtigte Motoraktion. Das Sensorarchiv
stimmt für jedes rekonstruierte Bild mit seinem ursprünglichen
SHA-256 überein. Die Kontrolle hat außerdem die Menge veränderter
RGB-Pixel unabhängig nachgezählt.

Die 20 s simulierte Zeit dauerten von der ersten Modelleingabe bis
zur Abschlussaufnahme 31,356 s auf der Hostuhr. Reale Abstände der
Abtastungen lagen zwischen 134,050 und 230,656 ms mit einem Median
von 152,739 ms. Die Aufnahme ist synchron zur Modellantwort. Sehr
kurze Ereignisse zwischen den Abtastungen sind damit nicht abgedeckt.

## Physische Folgen

| Modellaktion | Ausgegeben | Nächstes Bild verändert | Am Rand vollständig begrenzt |
| --- | ---: | ---: | ---: |
| Links | 10 | 10 | 0 |
| Rechts | 45 | 28 | 17 |
| Unten | 44 | 9 | 35 |
| Klick | 56 | 56 | – |
| Taste b | 45 | 45 | – |
| Oben, a, Abwarten | 0 | 0 | – |

Der getrennte lokale Rückkanal registrierte 45-mal b in der erwarteten
Reihenfolge. [Nachträgliche Randprüfung](bounds.py) ergab bei allen
52 unveränderten Folgebildern die identische, durch die
Bewegungsbegrenzung festgehaltene Sollposition. Bei allen 47
veränderten Sollpositionen änderten sich Pixel. Das ist eine
Beobachtung von Bediengrenze und Bildwechsel. Ob das Modell einen
ausbleibenden Effekt erkennt oder die Richtung gezielt ändern kann,
bleibt offen.

## Eingefrorene und unbewegte Kontrollen

Nur die erste Zeile hatte eine physische Rückwirkung. Die beiden
Kontrollläufe verarbeiteten archivierte Bilder mit denselben Seeds
und ihrer jeweils eigenen internen Kopie der vorgeschlagenen Aktionen.

| Schritte 2 bis 200 | Spikes | Gewichtsmeldungen | Neue Kontakte | Identische Aktionswahl zum Live-Lauf |
| --- | ---: | ---: | ---: | ---: |
| Plastisch, eigener Gast | 7.903 | 14.216 | 131 | 199/199 |
| Eingefroren, dieselben Bilder | 6.874 | 0 | 0 | 70/199 |
| Plastisch, ruhende Bilder | 5.018 | 85 | 2 | 54/199 |

Die Gewichtsmeldungen zählen Ereignisse der nativen Ausgabe.
Mehrere Änderungen können denselben Kontakt betreffen.
16.048 Kontakte zu Beginn wurden im Live-Lauf zu 16.179.
Alle drei Auswertungen nutzten dieselben fünf Aktionsarten.
Auch bei konstantem Bild blieb Aktivität bestehen. Der intrinsische
Motorantrieb und die intern rückgeführten Motorvorschläge erlauben
dies im Modell. Die Abweichungen zwischen den drei Verläufen zeigen
keinen isolierten Nutzen der Plastizität und keinen Erwerb einer
gezielten Steuerung. Eine abweichende Wahl in der offenen Kontrolle
konnte das nächste Bild nicht ändern. Die 199 Entscheidungen hängen
voneinander ab und liefern keine 199 unabhängigen Replikationen.

## Getrennter Bedienertest

Eine zweite, kurzlebige Testinstanz diente ausschließlich der
Bedienprüfung. Das [Übergabeprotokoll](results/handover.json)
enthält nur Kontrolldaten, keine Texte oder Bilder.
Der Adapter übernimmt `result.action` als `intended`, den
beabsichtigten neuronalen Motorbefehl. `pending` im Rust-Modell
kopiert diesen Vorschlag in den folgenden Schritt. `applied` erfasst
getrennt die an QEMU ausgegebene Handlung. Eine QEMU-Eingabe
garantiert noch keine sichtbare Änderung.

* Ein lokaler Testtext erschien in der oberen Anzeige. Der Buchstabe
  a konnte manuell getippt und am lokalen Rückkanal gelesen werden.
* Nach 18 Modellschritten erfolgte eine Pause. Bei der Übernahme
  verschob eine manuelle Linksbewegung den Punkt. Erst nach Freigabe
  lief die Modelluhr mit Schritt 19 weiter.
* Der Bediener beendete die Sitzung während Schritt 37.
  Der laufende Modellschritt lieferte noch `intended = right`.
  Der Adapter protokollierte `applied = null`. Die Sollposition
  (704, 679) und die RGB-Prüfsumme blieben über diesen Versuch gleich.

Das [Prüfskript](handover.py) überprüft die getrennte Herkunft der
37 Modellantworten und der zwei manuellen Handlungen. Die exakten
Zeitpunkte eines neuen Bedienertests werden abweichen. Ein
[deterministischer Test](test_live.py) deckt zusätzlich eine Pause
während der Inferenz mit anschließender Wiederaufnahme ab.
Bei unterdrückter Ausgabe bleibt der Vorschlag intern erhalten.
Für kausale Versuche mit absichtlich unterbrochenen Aktionen muss
dieser Unterschied gesondert behandelt werden.

## Nächste Prüfung

Vor einem Lernnachweis sollte derselbe Zustand nach einer
Richtungsentscheidung auf einem unveränderten und einem versetzten
Arbeitsfeld getestet werden. Den Bewegungsrand getrennt variieren,
die Ausführung auf Kopien gezielt unterlassen und anschließend die
nächste Bewegungswahl mit gleich gestarteten eingefrorenen Netzen
vergleichen. Erst ein vorab festgelegter Vorteil gegenüber den
Kontrollen auf neuen Starts könnte für eine erlernte Reaktion auf
ausbleibende Wirkung sprechen.
