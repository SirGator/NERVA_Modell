# LR-0079 · Phase 8 · Vorabfestlegung des Zusatzversuchs

Diese kleine Referenzprüfung folgt dem Aktivitätsbefund aus
[Fixed Vision](../fixed_vision/LOAD.md). Sie ist explorativ und
verwendet dieselben sechs Debian-Paare und dieselben sechs Projektionen
bei festem Faktor 3. Neue Graphen, keine neuen Bilder.

S und C haben immer je 64 Zellen. Zwischen ihnen teilen sich die
bevorzugten I- und T-Populationen ein Gesamtbudget H. Am konstruierten
Anker H = 96 gilt I = 64 und T = 32. Die Familie
T = 32 · (I / 64)^α mit α ∈ {0, 0,5, 1, 1,5} prognostiziert die
Aufteilung bei H = 128 (Zwischenwert) und 192 (größerer Wert).
Ganzzahlige Lösung durch kleinsten absoluten Residualbetrag,
bei Gleichstand kleineres T. Alle Vorhersagen werden vor der
Simulationsreihe gespeichert. Keine Nachschätzung. Kontrollwerte
T = 16, 32, 48, 64 sowie T = H/2, sofern nicht schon abgedeckt.
Alle Kriterien auf derselben endlichen Menge auswerten. Keinerlei
Rückführung eines Kriteriums, Exponenten oder Ergebnisses in das Gewebe.

Räumliche Initialisierung mit fester Ausdehnung und zufälligen Orten.
Je Zelle acht Eingänge bei zwei freien Kontakten. Vorzugsverschaltung
wie im Arm relay von Fixed Vision, keine zusätzlichen Rückwege.
Innerhalb jeder Größe gleiche Anzahl Zellen und Kontakte. Die Ursprünge
der freien Kontakte dürfen mit der Massenzuordnung wechseln. Alle
Gewichte bleiben eingefroren. Anstatt Lern- oder Erhaltseffekte zu
schätzen, prüfen wir Empfang, Überlastung und Funktion vom identischen
Ruhezustand aus. Physikalische Eingangsdaten ausschließlich die aus
dem Rust-Hauptversuch nachgerechneten 3×-Stromvektoren der Basis,
Verschiebung und Doppelkonkurrenz. Zeit und äußeres Trennkriterium
wie dort. Netzstarts 79011 bis 79016 mit gesondertem Graphenstrom,
gekreuzt mit den Paaren 81 bis 86.

Eine Referenz besteht den Empfangstest bei aktiver Basisreaktion von
T und C auf jeweils mindestens 36/72 Reize und höchstens 7/72
gesättigten Reaktionen je Gruppe unter Doppelkonkurrenz. Aktiv meint
mindestens einen Spike, Sättigung mindestens 90 % rekrutierte Zellen.
Für die funktionale Eignung zusätzlich mindestens 18/36 beidseitig
trennbare Basispaarungen in C und mindestens 4/36 bei Übertragung auf
Doppelkonkurrenz. Eine Kandidatenfunktion muss die jeweilige Bedingung
am Anker und an beiden Vorhersagepunkten erfüllen. Die feste Schwelle
ist ein Pilotkriterium. Übertragbarkeit, eindeutige Exponenten,
biologische Allometrie und ausreichende Lernleistung bleiben offen.
