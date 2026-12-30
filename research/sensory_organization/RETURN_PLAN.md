# Vorabfestlegung · Frühe Reaktion und Korrektur

Führt eine gelernte Vorhersage zu einer passenden zweiten Bewegung?
Und wechselt NERVA nur dann die Bewegung, wenn die wirkliche Folge
von der Erwartung abweicht?

## Drei Lernphasen in einer simulierten Umgebung

1. Wie im [Vorhersageversuch](FORECAST_PLAN.md) lernt das Netz in 36
   Übungen, auf zwei Bilder mit verschiedenen Bewegungen zu reagieren.
   Die Gewichte gehen in einen erweiterten Graphen über.
2. In 48 Übungen hängt die spätere Lampe von der tatsächlichen Bewegung
   und dem sichtbaren Zustand ab. Die Rückmeldung erfolgt 3.450 bis
   4.050 µs nach Bildbeginn. Wir verwenden die dort geprüfte Bedingung
   mit zwei Hauptteilen und sechs gebündelten Eingängen.
3. Der [Rückweg][engine] führt von allen 32 Lampenzellen zu allen
   16 Motorzellen der beiden noch freien Gruppen. Diese 512 Kontakte
   haben bis hier Gewicht null. Sie starten mit je 0,001 und üben
   achtmal eine isolierte Zuordnung von einer real angeregten
   Lampengruppe zu einer Motorgruppe. Der äußere Zielimpuls folgt
   jeweils 1.900 µs nach dem Lampenreiz. Beide Lampen kommen gleich
   oft vor. Die Leitungszeit beträgt 1.300 µs. Der Graph besitzt
   948 Zellen und 18.992 Kontakte.

Die dritte Phase ist beaufsichtigtes Üben. Sie enthält keine Bilder
und keine Kombination von erster Bewegung und Zustand. Bei den
Tests gibt es keine äußeren Motorimpulse und kein Lernen. Die zweite
Bewegung ergibt sich aus den Spikes der beiden freien Auslöser.
Kein außerhalb des Netzes berechneter Gewinner wird zurückgegeben.

## Fünf Verläufe auf identischen Kopien

Eine richtige Folge verlangt die passende erste Handlung bis
einschließlich 3.300 µs. Für dieselben Bilder testen wir zusätzlich
die gesamte Reaktion bis zum Ende des 64-ms-Fensters.

| Rückmeldung | Geforderter Verlauf an den beiden anderen Auslösern |
|---|---|
| Keine | Die gelernte Antwort auf die erwartete Lampe vor 5.200 µs, danach Ruhe |
| Erwartete Lampe bei 5.200 µs | Derselbe Verlauf |
| Vertauschte Lampe bei 5.200 µs | Derselbe Anfang, dann genau die andere Antwort innerhalb von 2.500 µs nach der Rückmeldung |
| Vertauschte Lampe bei 7.000 µs | Derselbe Anfang, dann genau die andere Antwort innerhalb von 2.500 µs nach der Rückmeldung |
| Erwartete Lampe bei 7.000 µs | Derselbe Verlauf wie ohne Rückmeldung |

Alle fünf Verläufe müssen bei beiden entgegengesetzten
Lampenbelegungen stimmen. Schweigen vor der Frist, verfrühtes
Umschalten, konkurrierende und überzählige Bewegungen sind Fehler.
Die Aktivität vor dem tatsächlichen Umweltreiz muss mit derjenigen
der Kopie ohne Rückmeldung übereinstimmen.

## Hauptvergleiche

Der Mittelwert auf neuen Darstellungen umfasst je Netzstart
48 Fälle aus zwei ersten Motorbelegungen, zwei Belegungen der
zweiten Handlung, drei Ansichten, zwei Handlungsbildern und zwei
Zuständen. Zwei getrennte Gegenproben verkehren in genau der
Hälfte der Begegnungen mit jeder Eingabe entweder die Lampenfolge
in Phase 2 oder die Zuordnung zur zweiten Bewegung in Phase 3.
Die Anzahl von Rückmeldungen und Übungen bleibt je Eingabe gleich.

Wir vergleichen die vollständige Lerngeschichte mit jeder
Gegenprobe über 32 Starts. Je Vergleich ziehen wir in aufsteigender
Folge der Starts mit NumPy `default_rng(20261230)` 99.999-mal
ganze Starts mit Zurücklegen. Für die zwei Differenzen gelten
zweiseitige 97,5-%-Perzentilintervalle. Eine Untergrenze über null
stützt einen Vorteil der konsistenten Übung. Für einen praktisch
bedeutsamen Gewinn wird eine Untergrenze über fünf Prozentpunkten
verlangt. Weitere Kontrollen unterbrechen ausschließlich den
Rückweg beim Test, verspäten die Bewegungskopie bei der Prüfung oder
blockieren das Lernen der Vorhersage. Die zugehörigen Intervalle
sowie die Treffer für sämtliche Kombinationen einer Ansicht werden
beschreibend berichtet.

Die [Versuche](return_confirmation.py) umfassen die Starts 30200
bis 30231, sechs Bedingungen, je zwei Belegungen der beiden
Motoraufgaben und zwei Lampenbelegungen. Das ergibt 1.536
Simulationen. Beginn nach Veröffentlichung, keine Nachziehung.

~~~sh
export OPENBLAS_NUM_THREADS=1
python3 -B -m sensory_organization.return_confirmation /tmp/return.json.gz \
  --binary target/release/examples/sensory_organization --folder /tmp/nerva-return \
  --jobs 4 --estimates /tmp/return-estimates.json.gz
~~~

[engine]: https://github.com/SirGator/NERVA_Modell/blob/0a97a7b73fa6d15ad6dec3fdda381662e0044368/research/examples/sensory_organization/forecast/return_path.rs
