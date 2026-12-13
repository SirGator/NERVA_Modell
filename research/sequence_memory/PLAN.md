# Vom Wortstrom zur Antwort · Plan vor den Messungen

Stand 12. Dezember 2026. Kann ein aus vollständigen Antworten trainiertes
System seine Bindungen und den Aufbau der Antwort selbst lernen?
Im bisherigen Versuch waren die möglichen Speicheroperationen, das
Gruppieren gleich langer Fragen und das Einsetzen eines Werts in ein
Satzmuster vorgegeben. Hier stehen im Training ausschließlich Aussagen,
Frage und vollständiger Antworttext zur Verfügung. Keine Angabe der
Personen, Orte, Gegenstände, Wortrollen, Satzarten, relevanten Zeilen
oder hilfreichen Zwischenschritte wird ins Modell übertragen.

## Arbeitshypothese

Ein rekurrenter Leser steuert einen schnellen Speicher mit einer Zeile
je im Beispiel vorkommender Wortform. Die Auswahl der Wörter als
Schlüssel und Inhalt, die Stärke des Schreibens und die Entscheidung,
ob einer älteren Bindung gefolgt wird, hängen vom gelesenen Satz ab.
Beim Antworten wählt ein rekurrentes Netz schrittweise zwischen Wörtern
seines Vokabulars, Kopien aus der Frage und Abrufen der gelernten
Bindungen. Der nächste Schritt erhält das vorher ausgegebene Wort.
Ein eigenes Endsymbol schließt die Antwort ab. Die Zahl der gesuchten
Wörter und die Art der jeweiligen Frage werden beim Test nicht übergeben.

Motivation sind schnelle synaptische Gewichte mit Fehlerkorrektur
[Schlag et al.](https://proceedings.mlr.press/v139/schlag21a.html)
und die Mischung von Kopieren und Erzeugen
[See et al.](https://aclanthology.org/P17-1099/).
Wir untersuchen eine eigene Kombination mit expliziten Wortadressen.
Wortgrenzen, Satzgrenzen, die Trennung von Aussagen und Frage,
die maximale Tiefe von zwei Verweisen und die Operationen zum
Schreiben sowie zum Kopieren gehören zur Architektur.

## Vorab festgelegte Prüfung

* Deutscher synthetischer Unterricht mit Ortswechseln, Mitnehmen,
  Ablegen, Ablenkung, Kurzantworten und Fragen zu zwei Personen.
  Nur die erzeugenden Programme und die Auswertung kennen die
  Situationen. Die Rollen werden beim Einlesen nicht markiert.
* 6 144 Trainingsfälle mit Startwert 8301 und 384 Entwicklungsfälle
  mit Startwert 8302. Wörter unter 50 Vorkommen werden im Leser
  gleich eingebettet. Eine lokale Adresse pro unterschiedlicher Wortform
  erlaubt trotzdem exaktes Kopieren. Das Vokabular entsteht nur aus
  dem Unterricht. Keine vortrainierten Parameter.
* Messung mit Startwert 8303 erst nach Festlegung der Parameter.
  384 Situationen mit je drei sprachlichen Fassungen. Die erste benutzt
  bekannte Bauformen mit neuen Namen, die zweite neue Kombinationen
  bekannter Wörter, die dritte neue Verben oder Fragewörter. Alle drei
  Fassungen beschreiben dieselbe Situation. Es gibt keine Rückmeldung
  zwischen Fassungen. Alle Antworten werden frei bis zum Endsymbol
  oder zur festen Grenze von 24 Schritten erzeugt.
* Hauptmaß ist der Anteil vollständig richtiger Wort- und
  Satzzeichenfolgen einschließlich korrektem Ende. Gesonderte Auswertung
  je Fragetyp. Zum Vergleich dienen der Entzug des Speichers, der
  Entzug der zweiten Verknüpfung und ein vertauschter Schreibvorgang.
* Paare mit einem geänderten Ziel, ohne geänderten Wortschatz der
  Frage. Beide Antworten müssen stimmen. Die Änderung der Handlung
  nach dem Ablegen darf den abgelegten Gegenstand nicht mitbewegen.
  Zusätzlich Gegenprobe mit umbenannten Inhaltswörtern.
* Kontinuierliche Lernrechnung und diskrete Ausführung im
  NERVA-Speicher getrennt messen. Der Übergang durch Auswahl
  des stärksten Eingangs ist eine eigene Hypothese. Eine unabhängige
  Tabellenrechnung prüft alle Speicherabrufe. Die Aussagen in Lean
  betreffen idealisierte Rechengesetze und keine allgemeine
  Sprachkompetenz.

Der erste Trainingslauf hat Seed 3481, 20 Epochen, 96 Fälle je Schritt,
AdamW mit 0,004, ab Epoche 16 mit 0,001. Das früheste Maximum der
gemeinsamen Trefferzahl aus kontinuierlichem und diskretem Abruf auf
der Entwicklungsmenge entscheidet. Die Testmenge bleibt dabei unberührt.
Die Antwortverteilung hat neben Vokabular und Kopien eine lernbare
Restverteilung für fehlende Informationen.

## Änderung nach dem ersten Entwicklungsversuch

Die erste Variante erreicht auf den Entwicklungsfällen 320/384.
Kein einziger der 64 Fälle ohne bekannte Ortsangabe hat die passende
Antwortform. Typische Ausgaben entsprechen „Name ist in Unbekannt.“
Der Speicher beeinflusst die erste Satzauswahl zu spät. Vor der
Testmessung ergänzen wir einen gelernten Lesezugriff auf die Frage.
Die Stärke der gefundenen Verbindung wird bereits im Anfangszustand
des Ausgabenetzes berücksichtigt. Unterricht, Startwert, Zeitbudget
und Auswahlregel bleiben gleich. Ein zusätzlicher Vergleich unterdrückt
dieses Signal bei sonst identischen Parametern.
