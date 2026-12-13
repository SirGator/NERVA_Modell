# Zweite Rollenfolge ohne Lösungshinweis

Die [Diagnose mit vier Angeboten](OFFERS.md) verwendet die
Prüflösungen. Sie spricht auf beiden Datensätzen für eine
zweite Rollenfolge. Hier prüfen wir nachträglich eine Entscheidung
mit den vorhandenen Gewichten. Die Ergebnisse sind explorativ.

Die Absicht der bisherigen Anwendung wird festgehalten. Für
diese Absicht vergleichen wir die beiden besten Rollenfolgen.
Die erste hat einen nichtnegativen Vorsprung in der Pfadsumme
aus Wort- und Übergangswerten. Jede Folge wird zusätzlich vom
bereits trainierten Rückleser bewertet. Gemessen wird das Potenzial
der festgehaltenen Absicht minus das höchste Potenzial einer
beliebigen anderen Absicht. Steigt dieser Abstand von der ersten
zur zweiten Rollenfolge, kann die Rückleitung den Vorschlag ändern.

Beide Differenzen werden wie bei der Absicht behandelt, inklusive
Rundung, Begrenzung, Schwellen und NERVA-Zelle. Drei Darstellungen
werden geprüft, der Text mit typisierten Lücken, mit einheitlichen
Lücken und die reine Rollenfolge. Für jede Darstellung und den
stummen Weg gilt die Auswahl auf Entwicklung wie im Hauptplan.
Bei gleicher Trefferzahl und Wechselzahl gilt die Reihenfolge
stumm, typisiert, einheitlich, reine Rollen. Bei Enthaltung der
Absicht bleibt die erste Folge erhalten. Bei einem Wechsel endet
die Verarbeitung nach der neuen Rollenwahl.

Erst die Einstellungen sichern, anschließend die Antworten auf
dem bekannten Test ohne Zielmarkierungen sichern und erst dann
zählen. Für jeden Weg die Zahl der vollständigen Aufträge, Gewinne,
Verluste, Mikro-F1 und das gepaarte Intervall gegenüber der bisherigen
Anwendung aufzeichnen. Zusätzlich die Obergrenze für den Fall,
dass bei festgehaltener Absicht immer die bessere Folge gewählt würde.
Das bisherige Standardwerkzeug bleibt während der Prüfung unverändert.
