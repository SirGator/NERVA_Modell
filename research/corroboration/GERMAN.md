# Übertragung der Textprüfung auf deutsche Aussagen

Festgelegt nach der künstlichen Satzprüfung und vor der Auswertung
des englischen Textlesers. Daten sind die 188 natürlichen Fragen
aus 29 Artikeln des [Satzversuchs](../answer_memory/RESULTS.md).
Diese Fälle sind im Projekt bereits bekannt. Die Kontaktstärken
der folgenden Prüfung entstehen ausschließlich aus den 800
englischen Lernpaaren und den zugehörigen menschlichen Urteilen.
Es gibt keine deutsche Feinabstimmung.

Je Referenzsatz aus [GermanRAG](https://huggingface.co/datasets/DiscoResearch/germanrag)
prüfen wir einmal den zugeordneten Absatz und einmal einen Absatz
aus einem anderen Artikel. Für jeden Fall wählen wir in einer
festen zyklischen Verschiebung den ersten fremden Artikel.
Diese leicht unterscheidbaren Kontrollen verlangen keine
Erkennung feiner sachlicher Widersprüche. Es steht fest, welcher
Absatz eingetragen wurde. Ob der Absatz jede Formulierung belegt,
ist keine unabhängig beurteilte Tatsache. Ein abweichender Absatz
kann ebenfalls die Aussage stützen.

Bei mehr als 512 Unterwörtern behalten wir den ganzen Prüfsatz und
das längste passende Fenster des Absatzes um den im früheren Versuch
vorgegebenen Kurzbeleg. Bei fremden Absätzen gilt deren eigener
Kurzbeleg. Das Suchproblem nach der passenden Quelle ist dadurch
vereinfacht. Der mehrsprachige Leser meldet für jedes Paar eine
von drei Beziehungen. Dessen stärkster Kanal und die unveränderten
englischen Kontakte für Stärke und Gegenrichtung bestimmen getrennte
binäre Entscheidungen. Eine neutrale Meldung ist kein Gegenbeweis.
Der Oberflächenkanal mit englischen Negationswörtern entfällt.

Zusätzlich dieselbe Prüfung für die bereits gespeicherten
ungeänderten Ausgaben des Schreibers und von Qwen mit vorgegebenem
Kurzbeleg. Die früheren verdeckten Bewertungen von 32 Paaren
werden nach Titelzuordnung verglichen. Berichtet wird, wie oft
ein vollständiger, passender Satz unter den angenommenen Antworten
ist und wie viele Fehler die Prüfung durchlässt. Diese Einschätzung
war eine Einzelbeurteilung durch den seinerzeit ausführenden Agenten.
Ein korrekter Textbezug ist keine Garantie für Grammatik, richtige
Fragebeantwortung oder die Wahrheit einer Aussage.
