# Vorabfestlegung · Laufzeit und lokale Kontakte zweier Zusatzregionen

**Geltung ab Veröffentlichung vor dem ersten Lauf 29200 bis 29239.**
Die 40 neuen Startfamilien testen eine Beobachtung aus der
[offenen Suche](regions.md). Dort fielen die Antworten ab, wenn in
beiden Zusatzregionen schnelle und langsame Empfänger nebeneinander
lagen. Jetzt vertauschen wir zusätzlich die räumliche Belegung.

## Schaltung und Bedingungen

Die Schaltung [5b84c39][source] verwendet die kräftige Einstellung
aus der [Vorserie](regional_survey.py), zwei Hemisphären und zwei
Zusatzregionen mit je 120 Zellen. Nur die Hemisphären erhalten visuelle
Impulse. Nur die Zusatzregionen besitzen Ausgänge zu motorischen
Gruppen. Der Weg von den Hemisphären zu beiden Zusatzregionen hat
feste Gewichte. Innerhalb aller Regionen, auf dem Rückweg und zum
motorischen Ausgang wird weiter gelernt. Die lokalen Formen sind
gemischt.

Alle 1.440 Hinwege zu den Zusatzregionen benötigen im Mittel 600 µs.
In vier Bedingungen erhalten 120 Zellen alle ihre sechs Hinwege mit
240 µs, 120 mit 960 µs. Getrennt heißt, dass eine ganze Zusatzregion
die schnellen Wege erhält. Gemischt heißt, dass sich in beiden
Regionen jeweils fünf schnelle und fünf langsame Empfänger abwechseln.
Beide Aufteilungen werden auch umgekehrt. So ist jedes einzelne
Ziel pro Aufteilung einmal schnell und einmal langsam. In der fünften
Bedingung benötigen alle Hinwege 600 µs.

Die [Auswahl der Kontakte](timing.py) umfasst **nur** die je sechs
lokalen Kontakte der 240 Zellen in den Zusatzregionen, insgesamt
1.440. Bei Sperre bleibt das Ereignis mit Gewicht null im Graphen.
Bei einer Sperre während der Übung ist auch die Plastizität dieser
Kontakte ausgeschaltet. Beim Abruf ohne Sperre erhalten sie dann
ihre eigenen Anfangsgewichte zurück. Die Lernhistorie der übrigen
Kontakte bleibt erhalten. Bei einem Eingriff nur zum Test werden
die tatsächlich erreichten Gewichte verwendet und danach exakt
zurückgesetzt.

| Fall | Übung | Abruf |
|---|---|---|
| 00 | unverändert | unverändert |
| 01 | unverändert | gesperrt |
| 10 | gesperrt | wieder freigegeben |
| 11 | gesperrt | gesperrt |

Die Tests vor und nach jedem reversiblen Abrufeingriff müssen
dieselben 32 motorischen Zeiten, Aktivitätszahlen und Gewichte
liefern. Beide Übungsbedingungen starten mit der gleichen freien
Antwort. Alle Proben sind eingefrorene Kopien. Eine technische
Abweichung wird auf denselben Eingaben und Starts untersucht.
Stille, Gleichstände und schlechte Leistungen bleiben im Ergebnis.

## Hauptvergleiche

Y ist der Anteil richtiger [Wechsel](development.md) über beide
Paare auf neuen Darstellungen nach beiden Übungen. Ein Wechsel
erfordert zwei korrekte Antworten unter vertauschter Zuordnung.
Die beiden Lernfolgen, die vier möglichen Zuordnungen und beide
Orientierungen einer Zeitaufteilung werden pro Start zusammengefasst.

Für jeden der vier Fälle sei D die Differenz von Y bei regionaler
Trennung und Y bei Mischung. Der gleichförmige Zeitverlauf gehört
zu den Zusatzkontrollen.

1. Vorhersage für die reguläre Schaltung ist D(00) > 5 Prozentpunkte.
2. Vorhersage für den Beitrag lokaler Kontakte ist
   D(00) − D(11) > 5 Prozentpunkte.

Für beide Vergleiche gelten zweiseitige 97,5-%-Perzentilintervalle
aus 99.999 Ziehungen ganzer Starts mit Zurücklegen, aufsteigend
sortiert, NumPy `default_rng(20261230)`. Nur eine Untergrenze über
fünf Punkten gilt als deutlicher positiver Effekt. Fünf Punkte
entsprechen etwa einem von 20 Wechseln. Für eine Streuung von 15
Punkten ergibt die Planungsnäherung `2,24 × 15 / √40` eine halbe
Breite von 5,3 Punkten. Kleine Wirkungen können unentschieden bleiben.
Es werden keine Starts nachgezogen.

Ergänzend berichten wir D(00) − D(01), D(00) − D(10), alle Zeitlagen
gegenüber der einheitlichen Laufzeit, Erwerb, Erhalt, Neulernen,
Gleichstand, Stille und innere Aktivität mit deskriptiven
95-%-Intervallen. Nur bei erhaltenen Antworten im gesperrten Netz
lässt sich ein Ausgleich des Unterschieds von einem allgemeinen
Ausfall trennen. Die breite Sperre isoliert eine Kontaktgruppe.
Sie kann einzelne verantwortliche Zellen noch nicht bestimmen.

## Wiederholung

Die [Auswertung](timing.py) führt 40 × 5 Zeitlagen × 2 Zustände
während des Lernens × 2 Reihenfolgen × 4 Zuordnungen aus. Jede der
3.200 Simulationen enthält den Abruf mit und ohne Sperre nach
beiden Übungsabschnitten. Die Prüfung umfasst die archivierten
`imcx`-Bilder mit ruhendem Cursor. Für einen neuen Durchlauf sind
freie Pfade für Archiv, Graphdaten und Zwischenergebnisse zu verwenden.

~~~sh
export OPENBLAS_NUM_THREADS=1
python3 -B -m sensory_organization.timing /tmp/timing.json.gz \
  --binary target/release/examples/sensory_organization \
  --folder /tmp/nerva-timing --jobs 6 --estimates /tmp/timing-estimates.json.gz
~~~

[source]: https://github.com/SirGator/NERVA_Modell/tree/5b84c39cbdf625cae923de2ababfb7bb86b4af8b/research/examples/sensory_organization
