# Erreichbarkeit und Übertragung vor dem ersten Bild

Der [erste Versuch](README.md) wählte die zwei ersten geeigneten Kanten. Kleine IDs liegen oft am Rand des Gewebes. Bei 40 % der Bildabfragen erhielt der richtige Ausgang keine neue Synapse. Wir variieren die anfängliche Portbindung unabhängig von allen Bildern, Symbolbelegungen und gemessenen Antworten. Danach bleibt sie unveränderlich.

Zwei anatomische Kriterien erzeugen vier Varianten einschließlich der bestehenden Referenz.

* **Nachbarschaft**. Für jeden möglichen Empfänger zählen wir die noch fehlenden lokalen Kontakte aus erregenden Kernzellen mit direktem Netzhauteingang. Der Inhalt und die Position der zugehörigen Bildpunkte bleiben unberücksichtigt. Wir ordnen Portpaare nach der kleineren der beiden Zahlen, dann nach ihrer Summe, jeweils absteigend. Bei Gleichstand entscheidet die kleinere Kanten-ID.
* **Übertragung**. Zulässig sind nur vorhandene Kanten mit Gewicht ab 0,25. Das entspricht dem Geburtsgewicht der neuen Kontakte. So sollte der mehrfach gehörte Reiz auch die getrennte Ausgangszelle erreichen können. Ohne Nachbarschaftskriterium gilt weiter die ID-Reihenfolge.

Die [übrigen Bedingungen](protocol.md) einschließlich Wiederholungszahlen und aller fünf Kontrollen bleiben gleich. Ausgangsgrößen sind richtige Umkehrungen und Stille. Wir vergleichen die vier Varianten auf den bisherigen zehn Entwicklungsgraphen. Die Variante mit den meisten richtigen Umkehrungen am Ausgang, dann bei Gleichstand mit weniger stummen Ausgängen, bei weiterem Gleichstand in Reihenfolge Referenz, Nachbarschaft, Übertragung, beides, geht zusammen mit der Referenz auf die zehn neuen Graphen 15011 bis 15020. Dort gelten dieselben Kriterien wie zuvor, zusätzlich mindestens 20 Prozentpunkte Vorsprung vor der Referenz am Ausgang für einen nützlichen Fortschritt der Platzierung. Dies ist ein Test auf Abhängigkeit von der anfänglichen Anatomie. Die Portbindung ist nicht gelernt.
