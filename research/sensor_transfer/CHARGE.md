# Explorative Zusatzrechnung zur Dämpfung

Nach den beiden nativen Reihen zeigt sich eine offene Frage. In
`carry` ist die nominelle Gewichtsmasse je Quelle gleich. Durch
unterschiedliche Entfernungen und Plastizität sind die bei den
Empfängern tatsächlich eintreffenden Beträge aber verschieden.

Als Zusatzrechnung vor ihrer Auswertung legen wir fest, die beiden
`carry`-Layouts unabhängig zu rekonstruieren und die anfänglichen
Gewichte aller 3.840 neuen Rezeptorplätze für jedes direkt aktivierte
Quellmuster ohne Entfernungseffekt zu summieren. Der Betrag eines
Kontakts wird in Einheiten von 2⁻²⁹ dargestellt. Die erregenden und
hemmenden Summen müssen je Bild über alle 240 Empfänger jeweils exakt
zwischen lokal und permutiert übereinstimmen. Jedes Ziel mit
vorzeichenbehafteter Summe mindestens eins bildet ein Bit des Codes.

Annahmen sind ein ruhender Anfang, Schwelle eins, ein einziger
simultaner Ankunftszeitpunkt, feste Gewichte, kein weiterer Eingang
und keine Rückkopplung. Diese zusätzliche Rechnung gehört zum
reduzierten Modell. Sie ersetzt keinen Versuch mit der vollständigen
Rust-Dynamik. Dieselben vollständigen und unvollständigen Reize werden
extern mit derselben strikten Jaccard-Regel bewertet. Ein Vorteil in
diesem Modell würde zeigen, dass dafür dort kein Unterschied der
Gesamtdosen benötigt wird.
