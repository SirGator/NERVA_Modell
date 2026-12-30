# Wiederlernen auf 48 neuen Netzstarts

**NERVA profitiert von der früheren Übung im Vergleich zu gleich
langer fremder Übung. Auf den stabil verlorenen Fällen lernt ein
frisches Netz desselben Starts jedoch schneller.** Eine generelle
Ersparnis gegenüber beiden Kontrollen ist damit nicht belegt.
Besonders auffällig ist der Verlust der zweiten Fähigkeit während
der Auffrischung.

[Vorabfestlegung][plan] · [Vorserie](relearning.md) ·
[Rohdaten](results/savings.json.gz) · [Lernkurven je Fall](results/savings-estimates.json.gz) ·
[Gesamtauswertung](results/savings-report.json.gz)

## Welche Fälle waren stabil verloren?

Ein Wechsel verlangt bei demselben Bild zwei richtige Antworten auf
entgegengesetzte motorische Belegungen. Das andere Zeichenpaar behält
dabei seine Belegung. A und B stehen für nacheinander geübte Paare.
C ist ein anders geübtes Paar mit denselben Ausgängen wie A. D kommt
erst in einer getrennten Kontrollaufgabe vor. Die Zeichenpaare
`im`, `cx`, `wg` und `hr` wechseln über die Starts durch diese Rollen.

Auf neuen Ansichten gelingen nach 36 A-Beispielen 634 von 1.152
Wechseln. 540 davon gelingen auch schon nach 30 Beispielen.
Nach 36 weiteren B-Beispielen fehlen 362 der ursprünglich 634.
Die strengere Auswahl verlangt, dass der Wechsel bei den letzten
beiden Prüfungen von A gelingt und bei den letzten beiden Prüfungen
von B fehlt. Es bleiben **190 Fälle aus 46 Netzstarts**.
Die zwei weiteren Starts bleiben mit null Fällen in den Ziehungen.

![Rückkehr der 190 stabil verlorenen Wechsel bei vier Vorgeschichten](figures/savings.svg)

## Wie viele A-Beispiele sind nötig?

Jede Vorgeschichte erhält dieselbe neue Reihenfolge von
36 A-Beispielen. Messungen erfolgen alle sechs Beispiele auf
getrennten, eingefrorenen Kopien. Die erste von zwei
aufeinanderfolgenden erfolgreichen Prüfungen bestimmt die Wartezeit.
Ein erster Erfolg nach 30 Beispielen ist der letzte, der sich noch
bestätigen lässt. Alle nicht bestätigten Fälle zählen bis zu diesem
Zeitpunkt mit. Die begrenzte Wartezeit kann deshalb auch bei sehr
wenigen Erfolgen höchstens 30 Beispiele betragen.

| Vorgeschichte | Zweimal in Folge richtig | Ohne bestätigte Serie | Begrenztes Mittel | Fläche¹ | Nach 36 A richtig | Davon nach 12 B noch richtig |
|---|---:|---:|---:|---:|---:|---:|
| A und B | 83 | 107 | 23,65 | 26,58 % | 72 | 48 |
| Frisch | 188 | 2 | 18,92 | 56,40 % | 186 | 160 |
| C und B | 31 | 159 | 28,89 | 7,89 % | 40 | 25 |
| Nur B | 13 | 177 | 29,91 | 2,98 % | 30 | 9 |

¹ Mittlerer Anteil richtiger Wechsel über 0 bis 36 Beispiele,
mit linearer Verbindung der sieben Messpunkte. Beim frischen
Netz sind die letzten zwölf B-Beispiele die erste Begegnung mit B.

Die beiden Hauptvergleiche messen Wartezeit der Kontrolle minus
Wartezeit nach A und B. Die 97,5-%-Intervalle beruhen auf
99.999 Ziehungen ganzer Starts mit Zurücklegen. Zähler und Nenner
werden je Ziehung neu summiert. Keine Ziehung blieb ohne Fall.

- **Gegenüber dem frischen Netz** ergibt sich eine Ersparnis von
  −4,74 Beispielen [−8,16 bis −1,38]. Das ist ein Rückstand.
- **Gegenüber C und B** werden 5,24 Beispiele gespart
  [+3,76 bis +6,84]. Die Untergrenze bleibt unter dem
  vorgegebenen deutlichen Vorteil von sechs Beispielen.

## Was erklärt den Unterschied?

Die folgenden Prüfungen sind ergänzend. Intervalle haben 95 % Abdeckung.

**Auswahl der Fälle.** Das Kriterium „einmal schon stabil beherrscht“
begünstigt Fälle, die dasselbe frische Netz von Beginn an lernen kann.
Über alle 1.152 Wechsel liegt A und B gegenüber frisch um **2,48
Beispiele** vorne [+0,89 bis +4,04]. In diesen Vergleich gehen 299
Wechsel ein, die vor der Auffrischung bereits richtig sind. Die
bestätigte Serie gelingt dabei nur 511-mal gegenüber 682-mal beim
frischen Netz. Ein früher Startvorteil und eine höhere Zahl bis zum
Ende erfolgreicher Fälle sind getrennte Eigenschaften. Mit dem
einfacheren Verlustkriterium der Vorserie beträgt die Ersparnis
gegenüber frisch −1,59 [−3,72 bis +0,51] auf 362 Fällen.

**Restleistung.** Ein fehlender Wechsel kann noch eine einzelne
richtige Antwort enthalten. Vergleicht man nur gleich viele
richtige Einzelantworten vor der Auffrischung, beträgt der Abstand
gegenüber frisch −7,36 [−10,50 bis −4,27] auf 119 Fällen. Gegenüber
C und B beträgt er +2,78 [+1,69 bis +4,00] auf 136 Fällen.
Das gleicht die Zahl richtiger Antworten an. Stimmenabstände und
innerer Zustand können sich weiterhin unterscheiden.

**Rückkehr ohne Übung.** Eine kurzzeitige Sperre der 1.440 lokalen
Kontakte in beiden Zusatzregionen bringt auf der Testkopie 45 der
190 Wechsel zurück. Davon entwickeln 19 mit normaler Auffrischung
eine bestätigte Serie. Bei 145 hilft diese Sperre nicht. Von ihnen
erreichen später 64 durch Übung trotzdem eine bestätigte Serie.
Das Scheitern eines einzelnen Abrufversuchs erlaubt damit keinen
Schluss auf endgültig zerstörte Zusammenhänge.

**Spezifität.** Auf allen A-Fällen beträgt die Ersparnis gegenüber
C und B +8,43 Beispiele, bei der neu zu lernenden Aufgabe D −0,20.
Der zusätzliche Vorteil für A beträgt +8,63 [+7,38 bis +9,87].
47 Starts zeigen einen Vorteil, einer Gleichstand. Der Vergleich
enthält erhaltene A-Fälle und kann deren Vorsprung nicht von
Reststruktur nach einem Verlust trennen.

**Neue Übungsbilder.** Mit nur einer zuvor untrainierten Ansicht
zur Auffrischung erreichen auf den beiden übrigen Ansichten 49 von
128 stabil verlorenen Fällen eine Serie, beim frischen Netz 78,
nach C und B 17. Für die strengere Übertragung bestimmt nur eine
Ansicht den Zeitpunkt. Von 73 verlorenen Fällen auf dieser Ansicht
erreichen nach A und B 29 eine Serie. Bei deren zweitem Treffer
sind 15 auch auf der dritten, unabhängig geprüften Ansicht richtig.
Frisch sind es 34 von 48 erreichten Serien, nach C und B drei von
neun und nach B allein zwei von vier. Auf den bereits bekannten
Ansichten der ursprünglichen A-Übung erreichen 37 von 102
stabil verlorenen Wechselfällen eine Serie, frisch 102.

## Was kostet die Auffrischung für B?

![Entwicklung beider Aufgaben während und nach den 36 A-Beispielen](figures/interference.svg)

Die Abbildung zählt alle Fälle des jeweiligen Paars. Von 385
anfangs richtigen B-Wechseln bleiben am Ende der 36 A-Beispiele
34 richtig. Ein weiterer gelingt erstmals. Von den **351 verlorenen
B-Wechseln** kehren nach zwölf B-Beispielen 60 zurück. Weitere 15
gelingen dann erstmals unter den drei verglichenen Zeitpunkten.
26 der 34 erhaltenen bleiben richtig. Damit ergibt sich die Summe
von 101. Auch die Zahl der richtigen A-Wechsel erreicht ihr Maximum
an den gemessenen Punkten bereits nach 18 Beispielen. Das ist eine
nachträgliche Beobachtung. Eine Entscheidung über den besten
Zeitpunkt müsste auf neuen Starts geprüft werden.

## Reproduktion

Die [native Serie](savings_confirmation.py) umfasst 4.608
Simulationen in 1.152 Familien. Mit sechs Prozessen betrug die
Wandzeit für die Simulationen 1.008 s und die CPU-Zeit 5.958 s.
Die [zweite Auszählung](audit_savings.py) prüft 36.864 Lernkurven
für 4.608 Fallidentitäten aus den Spikezeiten und reproduziert die
beiden Hauptintervalle. Die [Auswertung](savings_report.py)
speichert fehlende Erfolgsserien gesondert. Alle Ansichten sind
aufgezeichnete Bildreize aus dem [Sensory-Archiv](README.md).
Der Versuch misst erlernte visuelle Zuordnungen. Eine übertragene
abstrakte Regel ist eine weitergehende Anforderung.

~~~sh
export OPENBLAS_NUM_THREADS=1
p=sensory_organization/results
python3 -B -m sensory_organization.savings_confirmation "$p/savings.json.gz" --estimates "$p/savings-estimates.json.gz"
python3 -B -m sensory_organization.savings_report "$p/savings-estimates.json.gz" "$p/savings-report.json.gz"
python3 -B -m sensory_organization.audit_savings "$p/savings.json.gz" "$p/savings-estimates.json.gz" "$p/savings-report.json.gz"
python3 -B -m sensory_organization.savings_figure
~~~

[plan]: https://github.com/SirGator/NERVA_Modell/blob/85a1723879a33457e6c4f7a5dcccc464f84d2302/research/sensory_organization/SAVINGS_PLAN.md
