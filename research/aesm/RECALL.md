# LR-0077 · Zusatzdiagnose nach den ersten synthetischen Ergebnissen

In den beiden Hauptserien wurden für die feste Schaltung mit STDP
acht bzw. sechs gemeinsame robuste Sitzungen beobachtet. Die dortige
Wiederholung von A galt der vollständig adaptiven Schaltung. Eine
Kontrolle des spezifischen B-Erwerbs und eine Trennung von geänderten
Gewichten und fortgesetztem Zustand fehlen noch für den festen Arm.
Diese Zusatzdiagnose soll genau diese beiden Fragen klären.

Vor der Zusatzmessung werden zwölf frische Netzstarts 2101–2112
mit vier frischen Quellen 181–184 gekreuzt. N=256, gemischte Kontakte,
Nachschub 29 und der vollständige Ablauf aus dem [Plan](PLAN.md)
bleiben gleich. Mit fester Kontaktstruktur und festen Laufzeiten
vergleichen wir STDP nach A und B, STDP nach zweimal A und einen
vollständig eingefrorenen Arm. In jedem Arm wird derselbe Trainingslauf
zweimal durchgeführt. Eine Ausführung verwendet normale Diagnosekopien.
Die zweite baut für **jede** Probe eine neue Schaltung aus den
aktuellen Gewichten und derselben Ausgangsgeometrie auf. Membranen,
Lernspuren, Restaktivität, Warteschlangen und Ressourcen beginnen dabei
im Ausgangszustand. Der lebende Lernzweig läuft in beiden Varianten
ununterbrochen weiter. Alle Lernfenster und Endgraphen müssen
übereinstimmen.

Unser Zielkriterium ist mindestens je eine robuste A- und B-Zelle
an denselben Kennungen im fortlaufenden Netz und im Neuaufbau.
Gezählt wird die Schnittmenge je Richtung. Der Sitzungsanteil im
STDP-Arm mit B muss beide Kontrollen um mindestens zehn Prozentpunkte
übertreffen, mit jeweils positiver unterer Intervallgrenze. Gekreuzte
gepaarte 95%-Bootstrapintervalle wie im Hauptversuch. Zusätzlich wird
geprüft, ob die Anzahl solcher B-Zellen alleine gegenüber zweimal A
steigt. Auch eine robuste Antwort auf die zweite Richtung könnte
ohne Training dieser Richtung entstehen. Die Diagnose belegt keine
gelernten semantischen Ziele und wird getrennt vom ursprünglichen
Hauptkriterium berichtet.
