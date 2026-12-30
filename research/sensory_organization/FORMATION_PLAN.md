# Vorabfestlegung · Entstehen Bewegungsbündel aus lokaler Aktivität?

[Der frühere Versuch](effects.md) gab vor, wo sechs Kopien
derselben Bewegung zusammenlaufen. Diesmal startet jeder Empfänger
mit sechs zufällig gemischten Quellen von 16. Wir testen, ob sich
die Bündel durch eine lokale Umordnung entwickeln und ob davon
die Vorhersage der eigenen Handlungsfolge profitiert.

## Eingriff vor dem ersten Lampensignal

Der [Ablauf](FORECAST_PLAN.md) mit 36 Übungen der Motorik, 48
Handlungen in der simulierten Umgebung und der Prüfung ohne
Rückmeldung bleibt gleich. **Zwischen** Motortraining und erstem
Erkunden der Umgebung sieht das Netz die sechs Übungsbilder von
`i` und `m` auf getrennten eingefrorenen Kopien. Die [Regel][rule]
erhält ausschließlich die ersten Spikezeiten der 16 Bewegungskopien.

Je zwei der 128 Empfänger können einen Eingang tauschen, wenn
dadurch bei ihnen häufiger Spikes derselben Episode im Abstand von
höchstens 200 µs zusammenlaufen. Schweigen zählt nie als Gleichzeitigkeit.
In jeder der 32 Runden werden die Zellen neu gepaart. Die Regel
prüft die 36 möglichen Tauschpaare, verwirft doppelte Eingänge und
wählt den stärksten positiven Zuwachs, bei Gleichstand in vorgeloster
Reihenfolge. Alle Quellgrade, Zielgrade, Kontaktstärken und Laufzeiten
bleiben beim Tausch gleich. Der Graph enthält 948 Zellen und 18.480
Kontakte. Die zwei Motorgruppen und die Vervielfachung ihres Signals
sind vorgegeben. Entwickeln kann sich die **Verteilung** der Kontakte.

## Primäre Vergleiche

Ein Treffer erfordert die richtige Bewegung und die richtige
Lampenvorhersage vor der Rückmeldung unter **beiden** gegensätzlichen
Umgebungen. Die 24 Fälle je Start umfassen beide Motorbelegungen,
zwei Bewegungsbilder, zwei Zustandsbilder und drei neue Ansichten.
Schweigen und Mehrdeutigkeit bleiben im Nenner. Wir vergleichen
die entwickelte Verteilung bei Stärke 0,115 mit zwei Varianten.

* Beim Mischen der Episoden erhält jede Quelle eine eigene
  zufällige Reihenfolge. Die Anzahl und Zeiten ihrer Spikes bleiben
  erhalten. Dieselbe Regel bewertet dieselben vorgeschlagenen Paare.
* Bei fest gemischten Kontakten erhöhen wir die Stärke auf 0,160.
  In der [Vorserie](results/formation-estimates.json.gz) war dies
  unter sechs Stärken der erfolgreichste Wert für die unbekannten
  Ansichten und ergab eine ähnliche mittlere Aktivität wie 32
  Entwicklungsrunden. Die Aktivität auf den neuen Starts wird
  gemessen, eine exakte Übereinstimmung ist nicht erzwungen.

Die [32 neuen Starts](formation_confirmation.py) 30260 bis 30291
laufen mit zwölf Varianten, zwei Motorbelegungen und zwei
Lampenbelegungen, insgesamt 1.536 Simulationen. Wir schätzen die
gepaarten Differenzen der Trefferanteile. Für jede der zwei
Hauptfragen gilt ein zweiseitiges 97,5-%-Perzentilintervall über
99.999 Ziehungen ganzer Starts in aufsteigender Reihenfolge mit
NumPy `default_rng(20261230)`. Eine Untergrenze über null stützt
einen Vorteil, über fünf Prozentpunkten einen praktisch wichtigen
Vorteil. Keine Nachziehung.

## Weitere Messungen

Wir berichten den Anteil vollständig gleichartiger Sechsergruppen,
die Zahl akzeptierter Tausche, vier richtige Kombinationen pro
Ansicht sowie die Wirkung einer stark verspäteten Bewegungskopie.
Zusätzliche Varianten verwenden zufällige legale Tausche,
Wiedereinsetzen derselben Kontakte, ausbleibende Aktivität,
48 festgelegte Rauschbilder, nur die drei Ansichten von `i`,
inkonsistente Lampenfolgen, vorgegebene Bündel sowie ein oder vier
Hauptteile. Beschreibende Intervalle haben 95 % Abdeckung.
Ein Erfolg selbst nach einer einzigen Bewegungsart würde dafür
sprechen, dass schon die Synchronität einer Gruppe die Umordnung
ermöglicht. Das ließe offen, ob die Bildidentität eine Rolle spielt.

~~~sh
export OPENBLAS_NUM_THREADS=1
python3 -B -m sensory_organization.formation_confirmation /tmp/formed.json.gz \
  --binary target/release/examples/sensory_organization --folder /tmp/nerva-formed \
  --jobs 6 --estimates /tmp/formed-estimates.json.gz
~~~

[rule]: https://github.com/SirGator/NERVA_Modell/blob/95d78c0c1961717c96debf8f058447dfeac83f0a/research/examples/sensory_organization/forecast/formation.rs
