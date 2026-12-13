# Welchen Fragen darf eine Erinnerung zugeordnet werden?

Zusatzvergleich nach den ersten deutschen Versuchen. Das lokal
vorhandene [Qwen2.5-Coder 7B Instruct](https://huggingface.co/Qwen/Qwen2.5-Coder-7B-Instruct)
soll bei gegebenem Kandidaten entscheiden, ob die neue Frage
denselben Sachverhalt erfragt. Für beide Verfahren kommt dieselbe
einzige Kandidatenadresse aus dem gemischten Rangwert unter den
9 551 **beantwortbaren** Einträgen des Hauptversuchs. Jede Seite
kann nur übernehmen oder ablehnen. Der kleine Leser verwendet
zusätzlich die Stärke konkurrierender Fragen aus der Suche.
Qwen erhält die beiden Fragen im Wortlaut der normalisierten
Adressen, ohne Antworttext, Abstandswerte oder richtige Zuordnung.
Die Generierung bleibt lokal. Die [strukturierte Ausgabe](https://docs.ollama.com/capabilities/structured-outputs)
erlaubt ein einziges boolesches Feld. Feste Anweisung auf Deutsch,
Temperatur null, Startwert 71, CPU, höchstens 24 Ausgabeeinheiten.

Aus allen Einträgen mit abweichender Formulierung werden die ersten
64 nach SHA-256 der normalisierten Lernfrage mit vorangestelltem
`9501-` gewählt. Pro mehrfacher `loc`-Frage bleibt nur der erste.
Drei Fälle je Eintrag, sortiert nach dem Hash der Eingabe mit
vorangestelltem `9502-`. Auch Fälle, in denen die Suche die
falsche Adresse liefert, werden geprüft. Die binäre Entscheidung
kann solche Fehler nur noch zurückhalten. Hauptvergleich mit
der gelernten normalen Schwelle aus dem ersten Versuch nach dessen
Gesamtwert. Zusätzlich vorsichtige und immer aktive Variante.
Gepaarte 95-Prozent-Intervalle aus 2 000 Ziehungen der 64 Gruppen,
Startwert 9503. Das Ergebnis gilt für diese Anweisung, dieses
lokale Modell und die gestellte Teilaufgabe.
