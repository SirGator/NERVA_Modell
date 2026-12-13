# Zusatzversuch zur Konkurrenz zweier Quellen

Nach der Auswertung der Quellenwahl für GermanDPR und XQuAD,
vor jeder Messung mit konkurrierenden MLQA-Absätzen. Die
absolute Schwelle hielt bei XQuAD 1 096 von 1 190 Antworten
zurück. Lässt sich die Wahl einer Quelle von einer generellen
Verschiebung aller Antworten zur selben Frage entkoppeln?

Verglichen werden zwei Verfahren mit genau denselben eingefrorenen
Bewertungen des gekoppelten Lesers. A bezeichnet den höchsten
Quellenwert und B den zweithöchsten. Protokoll eins vergleicht A
mit der [bisherigen Schwelle](SELECTIVE.md), Protokoll zwei
vergleicht A − B mit der gleichartig ermittelten Schwelle für
den Abstand auf denselben 753 Dreiergruppen. Bei Gleichstand
mit der Schwelle wird keine Antwort zugelassen. Höchstens fünf
Prozent der Kalibrierungsfälle dürfen zugelassen werden.

Die neue Prüfung verwendet alle 4 517 deutschen MLQA-Testfragen.
Je Frage wählen wir mit derselben BM25-Formel wie bei XQuAD
drei andere Absätze aus der gesamten Menge unterschiedlicher
deutscher MLQA-Testabsätze. Ein Durchgang ergänzt die vorgesehene
Quelle, der zweite entfernt sie. Vorhandene Einzelantworten auf
der richtigen Quelle bleiben unverändert. Wir berichten je Regel

* den Anteil zugelassener richtiger Quellen an allen 4 517 Fragen,
* die Antwortquote bei entfernter Quelle,
* die Zahl exakter Zitate mit richtiger Quelle,
* die Zahl neu ausgelöster Antworten nach Entfernen einer Quelle,
* die Differenzen der ersten beiden Anteile mit den im [Plan](PLAN.md)
  vorgesehenen paarweisen Ziehungen ganzer Artikel.

Ein Vorteil in der ersten Kennzahl zusammen mit einer höheren
Antwortquote auf Ablenkungen wäre ein Zielkonflikt. In diesem Fall
übernehmen wir die neue Regel nicht als Standard. Die Gegenproben
auf XQuAD und GermanDPR sind explorativ. Ein verbleibender Absatz
kann eine Antwort enthalten. Der Test entfernt die bezeichnete
Quelle und kann keine semantische Unbeantwortbarkeit zusichern.

Für die reine Quellenwahl sind Texte und Fragen die einzigen
Eingaben. Auch die neue Regel erhält weder Referenzantwort noch
Kennzeichnung der Quelle. Beide Verfahren sind algebraische
Entscheidungen über die gemessenen NERVA-Werte. Wir prüfen, was
eine konkurrierende Hemmung funktional ändert. Anatomische
Ähnlichkeit oder eine gelernte Handlungssteuerung folgt daraus
nicht.
