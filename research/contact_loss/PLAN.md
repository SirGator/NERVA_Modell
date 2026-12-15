# Kontaktausfälle · ergänzender Pilot zu LR-0083

Ein fehlender äußerer Impuls und eine nicht übertragende Synapse sind
verschiedene Eingriffe. Im LR-0080-Aufbau mit 256 Zellen und 64 Kontakten
pro Ziel lassen wir alle äußeren Pulse unverändert. Ein getrennt
initialisierter Zufallsstrom deaktiviert pro Ziel acht der 64 Kontakte.
Zwei Behandlungen teilen dieselbe erste Sperrmenge. Im dauerhaften Arm
bleibt sie während Erwerb und Prüfungen bestehen. Im wechselnden Arm
wird sie für jedes fortgesetzte 32-ms-Fenster neu gezogen. Die Proben
verwenden dieselbe Maske wie der folgende Lernschritt, einschließlich
aller Auslassungs- und Pfadkontrollen vom gleichen Zustand. Am Schluss
gibt es noch eine neue Maske. Es handelt sich um fensterweisen
Übertragungsausfall. Unterwegs befindliche Signale dürfen an der
Sperrgrenze keine Rolle spielen. Das Experiment bricht andernfalls ab.

Drei Netzstarts 83061–63 × zwei Belegungen 8361–62, danach 83071–73
× 8371–72. Alle Arme mit denselben Graphen, Reizen und Pulszeiten.
Referenz ohne Ausfälle, dauerhaft, wechselnd, wechselnd mit
eingefrorenen Gewichten, wechselnd mit ausgeglichener Permutation.
Alle Vergleichsarme bleiben auf der gleichen Reizladung und beim
Paarabstand 2 ms. Keine Aktivitäts- oder Gewichtsnormierung.

Diagnostik, keine Optimierung. Primär strict_prior punktgenau pro
Sitzung wie LR-0083. Prüfen, ob mindestens die Hälfte der im
Referenzarm erfolgreichen Zuordnungen in beiden Serien bei beiden
Ausfällen erhalten bleibt und die Raten dort über den Lernkontrollen
liegen. Report getrennt für gewonnene und verlorene Identitäten,
Erhalt und vollständige Kette mit vollem Hinweis. Unsicherheit
explorativ über gepaarte 3×2-Starts, 4000 Ziehungen mit Seed 8309.
Eine Wiederholung der Originalausgabe pro Referenz ist Voraussetzung.
Die kleine Stichprobe begründet keine allgemeine Ausfalltoleranz.
