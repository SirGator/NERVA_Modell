# Vorabfestlegung · Beitrag der Gewichtsänderungen von früh nach spät

Vor dem ersten Lauf der Starts 29400 bis 29439 wird der Vergleich
aus der [Vorserie](pathways.md) auf zwei Fragen begrenzt. Das
Netz entspricht der gemischten Bedingung im [Laufzeitversuch](timing.md).
Es werden beide Zeitbelegungen, beide Lernreihenfolgen und alle
vier Zuordnungen wiederholt.

## Haupteingriffe

1. **Nur Abruf.** Auf einer eingefrorenen Kopie werden die
   Gewichte aller lokalen Kontakte von frühen zu späten Empfängern
   auf ihren Ausgangswert 0,1 zurückgesetzt. Der Vergleich benutzt
   denselben Eingriff auf allen Kontakten von späten zu frühen
   Empfängern. Nach jeder Messung muss die ursprüngliche Antwort
   beim Lösen des Eingriffs exakt zurückkehren.
2. **Lernen und Abruf.** Die entsprechenden Kontakte beider
   Vergleichsgruppen bleiben jeweils über den gesamten Verlauf
   unverändert bei 0,1. Die übrigen Wege lernen normal weiter.

Die Kontakte bleiben leitend. Über beide Zeitbelegungen hinweg
betrifft jeder Eingriff genau dieselben physischen Kontaktplätze
wie sein Vergleich. Die Richtung der zeitlichen Zuordnung kehrt
sich um. Die [Auswertung](pathways.py) prüft diese Gleichheit
und die identischen freien Antworten bei den Eingriffen nur zum
Abruf. Zusätzlich werden nach der [Methode der Vorserie](matched.md)
Kontakte zum selben späten Ziel nach Vorzeichen und Anzahl der
Aktivierungen auf zwölf Übungsbildern vor dem Training gepaart.
Diese engere Auswahl wird gesondert ausgewiesen.

## Auswertung

Hauptgröße ist für beide Eingriffe der Unterschied im Anteil
richtiger Wechsel beider Paare nach beiden Übungen auf drei neuen
Darstellungen. Positive Werte begünstigen die Intervention von
früh nach spät. Pro Start werden zunächst beide Reihenfolgen
und Zeitbelegungen sowie die alternativen Zuordnungen gemittelt.
Die 40 Starts sind die Einheiten der Unsicherheit.

Vorab gelten zwei zweiseitige 97,5-%-Perzentilintervalle mit
99.999 Ziehungen ganzer Starts mit Zurücklegen und NumPy
`default_rng(20261230)` in aufsteigender Startreihenfolge. Eine
Untergrenze über fünf Punkten gilt als deutlicher funktionaler
Vorteil. Ein Intervall ganz innerhalb von ±5 Punkten gilt für
diese Messung als kleiner Unterschied. Eine Obergrenze unter −5
Punkten gilt als deutlicher Nachteil. Ansonsten bleibt die Größe
offen. Es werden keine Starts nachgezogen. Fehler, Stille und
Gleichstand bleiben in der Messung.

Zum Verständnis des Effekts berichten wir auch den Unterschied
zum unberührten Netz, die engere Gegenprobe, Erhalt, Neulernen,
Gleichstände, Stille und Aktivität mit beschreibenden 95-%-Intervallen.
Die [5.120 Simulationen](path_confirmation.py) verwenden
[diesen Simulator][engine]. Die zusätzlichen Vorabmessungen für
die Auswahl der Kontakte enthalten ausschließlich Übungsbilder
und ein leeres Bild ohne Unterricht.

~~~sh
export OPENBLAS_NUM_THREADS=1
python3 -B -m sensory_organization.path_confirmation /tmp/path-confirm.json.gz \
  --binary target/release/examples/sensory_organization \
  --folder /tmp/nerva-paths --jobs 5 --estimates /tmp/path-estimates.json.gz
~~~

[engine]: https://github.com/SirGator/NERVA_Modell/tree/43718e35409ddaad0cd8f257bec5bc9c8a6a5a99/research/examples/sensory_organization
