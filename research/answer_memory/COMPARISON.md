# Vergleichsprotokoll nach dem Start des Lernens

Vor den ersten Antworten auf den Prüfdaten. Die 188 natürlichen
Prüffragen mit ihrem vorgegebenen kurzen Beleg gehen vollständig
und einzeln an das lokale Qwen2.5-Coder 7B. Dazu je 48 aus 200
beim Verbinden bekannter und ungewohnter Frageformen mit zwei
Belegen. Wir sortieren die Fallkennungen nach SHA-256 über
`11717:` gefolgt von der Kennung. Vergleichsmodell und Schreiber
erhalten dieselbe geordnete Liste von Fragen und Belegen. Die
Bitte um einen einzigen deutschen Satz, genaues Beibehalten
beider Werte und Verzicht auf zusätzliche Angaben erhält nur
das lokale generative Vergleichsmodell. Die Reihenfolge der
Wörter wird darin nicht vorgegeben. Ein unvollständig ausgegebener
Text zählt als leer. Der Wortlaut bleibt unverändert.

Für die Sichtprüfung wählen wir 32 der 188 natürlichen Fälle
nach derselben Sortierung. Pro Frage verstecken wir die Herkunft
der zwei Antworten durch eine von der Kennung abhängige
Reihenfolge. Die Beurteilung prüft getrennt verständliche
Satzbildung und inhaltliche Passung zur Frage mit dem vorgelegten
Beleg. Unklare Fälle erhalten einen eigenen Vermerk. Diese Prüfung
ist eine qualitative Durchsicht durch den ausführenden Agenten.
Sie ist kein unabhängiges menschliches Urteil.

Bei den 1 190 deutschen XQuAD-Fragen mit selbst gefundenem
Textausschnitt prüfen wir zusätzlich die ersten 24 nach derselben
Sortierung. Dabei unterscheiden wir, ob der Beleg dem Original
entspricht und ob die Ausgabe die gelieferte Information
zutreffend einordnet. Alle direkten Eingriffe in die Zellspuren
und alle Prüfantworten werden festgehalten, bevor wir die
Referenzsätze mit den Ausgaben zusammenführen.
