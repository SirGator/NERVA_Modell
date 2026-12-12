# E6d · Reihenfolge bei gleicher Neuronenzahl

Festlegung vor der gerichteten Vergleichsreihe. In der zusätzlichen
[Kontrolle von E6c](E6.md) erzeugte das Vertauschen der ersten zwei
Tasten jedes Mal dieselbe dritte Antwort. Der Satz `swapped` in
`CheckContextScale.lean` erklärt, warum zusätzliche Zellen derselben
Bauart die Reihenfolge mit ihren abschließenden Impulsen nicht abbilden
können. Unterschiedliche Eingangsstärken liefern eine prüfbare Alternative.

Wir verwenden dieselben zufälligen Dreiergruppen. Ausschließlich
die erste gezogene Leitung jeder Zusatzzelle behält das Gewicht 0,92.
Die beiden anderen erhalten 0,84. Ohne Kenntnis der Übung, der
Portbelegung oder des gewünschten Ergebnisses. Der Grund für diese
Wahl ist die Membrangleichung. Bei einem Restfaktor von rund 0,135
erreicht schwach vor stark etwa 1,033, stark vor schwach etwa 0,964.
Die Schwelle beträgt 1. Bei verschiedenen Eingängen ist ein zweiter
starker Eingang an derselben Zelle ausgeschlossen.

* Offline-Kontrolle auf den beiden schon ausgewerteten Materialien
  7621 und 7623. Die VM liefert keine neuen Bilder. Übung mit denselben
  208 früheren Einzelerfahrungen und den 320 aufgezeichneten Handlungen,
  lokale Wachstumsregel wie zuvor, Motorzeitkonstante 300 µs. Breiten
  256, 1.024, 4.096 und 16.384, Startwerte 91 bis 93. Die feste
  Skalierung 256 geteilt durch Breite aus E6c bleibt gleich. Der
  Vergleich umfasst für jede Konfiguration auch die alte symmetrische
  Schaltung aus denselben Startwerten. Kein neuer Test an unabhängigen
  Aufgaben. Bedingt durch die geringere Gewichtssumme kann auch der
  gesamte motorische Antrieb sinken.
* Wir vergleichen die eingefrorene Fortsetzung der acht Übungspaare
  bei normaler und vertauschter Reihenfolge anhand der einzelnen
  Impulse und gewählten Motoranschlüsse. Getrennt nach 600 µs und
  1.200 µs. Bei 600 µs dürfen im veränderten Netz die aktiven Mengen
  der zwei Richtungen keine Zelle teilen. Zwei leere Mengen zählen
  als ununterscheidbar. Bei 1.200 µs erwarten wir keine Impulse der
  Zusatzzellen. Für vertauschte Eingaben gibt es keine Zielvorgabe.
* Zusätzlich werten wir je Netz den vollständigen E6c-Test mit
  eigener motorischer Rückkopplung aus. Wir erwarten, dass die
  größte gerichtete Schaltung beide E6c-Kriterien für Gabelungen
  und vollständige Verläufe in jedem Block erreicht, bei 600 µs
  jedes der acht Paare durch seine Zusatzimpulse von seiner Umkehrung
  trennt und seltener dieselbe Taste bei Umkehrung wählt als die
  symmetrische Schaltung. Zusätzlich prüfen wir die Blockade der
  Zusatzprojektion gegen E6c und die früheren Einzelzeichen.
* Bei einem Treffer wäre die Reihenfolge durch die Architektur
  unterscheidbar. Richtige und falsche Bedeutung einer vertauschten
  Folge wurden weder erklärt noch geübt. Damit bleibt die Anwendung
  einer abstrakten Ordnungsregel offen.
