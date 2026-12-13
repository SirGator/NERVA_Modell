# H275 · Eine optisch gelernte Grenze verändert drei Entscheidungen

[Plan](H275.md) · [Lernregel](https://github.com/SirGator/NERVA_Modell/blob/991253d585fab1bc401b8cca7d1c3f854ee4484f/research/intrinsic/sensory_tolerance.py) · [Beobachter](tolerance_build.py) · [Nachlauf](https://github.com/SirGator/NERVA_Modell/blob/7978ee0f51f726573d2f9d35a07b9003ef8d0433/research/intrinsic/tolerance_control.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/1f49b70fc26e27d7bc5223f4ab08809638e8aa4f/research/validation/CheckSensoryTolerance.lean)

**Auf den archivierten Bildern von H273 hielt die neue Regel
vier p-Vorschläge zurück. In drei Fällen wechselte die erste
Antwort dadurch zum gesuchten Buchstaben.** Ob anschließend
weitere Tasten folgen, prüft [H276](H276-results.md) im Gast.

## Was aus Bildern gelernt wurde

Für jede Zelle der älteren Vorhersagebahn beobachten wir bei
einem Rohimpuls die Anzahl aktiver Muster ohne erregenden
Kontakt zu dieser Zelle. Erkennt die visuelle Wirkungsschaltung
im nächsten Bild den passenden Effekt, wird diese Anzahl lokal
berücksichtigt. Nach zwei solchen Beobachtungen bestimmt der
zweitgrößte bestätigte Wert die Grenze. Gleichheit genügt zur
Weiterleitung. Die Regel hat weder die richtige Lösung noch die
Tastenwahl als Eingabe. Die optischen Kontakte wurden bereits
in früheren Versuchen erworben.

Die 216 aufeinanderfolgenden Bilder aus [H220](H220-results.md)
ergaben 141 Rohimpulse und 59 optische Bestätigungen. Auch an
den Schnitten entsprach die optische Antwort den früheren
Messungen. Die Wiederherstellung nach Bild 108, gezählt ab eins,
lieferte ab da bei jedem Schritt denselben Zustand. Die offene
Spur und das letzte Bild blieben beim Neustart erhalten.

| Vorhersage | Bestätigungen | Alle aktiven Muster | Nur vertraute Muster |
|---|---:|---:|---:|
| l | 9 | 761 | 4 |
| s | 9 | 761 | 6 |
| Enter | 17 | 761 | 4 |
| p, w, d jeweils | 8 | 764 | 7 |

Die übrigen 23 Zellen blieben ohne Grenze. Das Lernen geschah
in einer eigenen Auswertung der alten Bilder. Die neue Regel
wurde nach Kenntnis der Fehler aus [H274](H274-results.md)
entworfen. Die ermittelten Werte stehen als feste Parameter im
jeweiligen Versuchsprogramm. Während der Gastprüfung erwerben
sie keine weiteren Erfahrungen.

## Eingriff bei gleichem Ausgangszustand

Wir führten drei vollständige Varianten des Beobachters mit
demselben Ausgangszustand und den Bildern von [H273](H273-results.md)
aus. Jede Rechnung endet spätestens mit der ersten abweichenden
physischen Wahl. Ohne Grenze stimmten alle 272 neuronalen
Fenster und alle 16 gespeicherten Endzustände mit H273 überein.
Die Kontrollgrenze für vertraute Muster griff in keinem der
272 Fenster. Bei den vier „symbol“-Fragen betrug der Abstand
dort 3 bei einer Grenze von 7.

Bei Berücksichtigung aller aktiven Muster betrug der Abstand
1 592 bei einer Grenze von 764. Nur der p-Beitrag dieser einen
Bahn entfiel. Die anderen Bahnen blieben angeschlossen. In den
Durchgängen 8, 10 und 11 änderte sich die Wahl von p auf y, y
und x. In 9 gewann x bereits zuvor. Für diese Variante liegen
251 vergleichbare Fenster vor. Die neue Schaltung wirkt auch
ohne konkurrierenden Vorschlag. Das hat Folgen für die Erhaltung
bereits erfolgreicher Befehle in [H279](H279-results.md).

## Was die Grenze nicht leisten kann

Lean zeigt unter anderem, dass nach zwei Bestätigungen mindestens
in Höhe des betrachteten Werts der entsprechende Vorschlag auch
bei beliebiger Fortsetzung zugelassen bleibt. Entscheidend ist
das gemeinsame Auftreten von Impuls und Folgeeffekt. Richtigkeit
ist keine Voraussetzung. Die Nachrechnung [H278](H278-results.md)
zeigt, wie bereits zwei sichtbare eigene Fehler eine Sperre
dauerhaft aufheben können. Eine uneingeschränkte Übernahme dieser
Regel in die allgemeine Bibliothek ist damit nicht begründet.

Die [sechs Tests](test_sensory_tolerance.py) decken unter anderem
die zeitliche Zuordnung, die zweite Bestätigung und den Erhalt
konkurrierender Beiträge ab. Die Herkunft der Programme und
die vollständige Ableitung der Grenzen wurden separat geprüft.

| Lokale Datei | SHA-256 |
|---|---|
| limits.json | `2be600d59463a801c1a36c4570dd67f51f09c15f44401cbdda39efb22f4ba73b` |
| study.json | `854cda5ffeac417cdb9cfe0157c16b75f34261fc241a696a9493889f9108a592` |
| control.json | `2fb04dd10c0631de7dbc00cbe3a1e83a80b9ca5533bbf128faee2d9f9b17f5ac` |
