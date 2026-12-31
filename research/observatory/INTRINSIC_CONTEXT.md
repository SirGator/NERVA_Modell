# Welche biologischen Befunde helfen beim nächsten Vergleich?

Die Modellmessungen liefern eigene, prüfbare Erklärungen für die
[ausbleibende Erholung](INTRINSIC_REVIVAL.md) und die
[Gewichtsdrift bei verschobenen Signalen](INTRINSIC_ALIGNMENT.md).
Offen ist, wie viel der lokalen Evidenz für eine Fähigkeit relevant
ist. Die folgenden Arbeiten grenzen dazu mögliche Gegenproben ein.
Die biologischen und die simulierten Größen sind nicht gleichgesetzt.

## Wann ist ein Kontakt stumm?

In [Paarableitungen an hippocampalen CA3-Zellen](https://www.sciencedirect.com/science/article/pii/S0896627301002446)
konnten die Autoren an zuvor stummen Verbindungen eine NMDA-vermittelte
Antwort messen. Beim Auftreten einer AMPA-vermittelten Antwort blieben
die untersuchten Eigenschaften der NMDA-Antwort stabil. Eine
[andere Untersuchung im Rattenhippocampus](https://pubmed.ncbi.nlm.nih.gov/15145072/)
beschreibt auch Änderungen der präsynaptischen Freisetzung als Erklärung
für einen Teil der Beobachtungen. „Stumm“ hängt somit von der beobachteten
Größe und den experimentellen Bedingungen ab.

In Sensory unterscheiden wir vier Stufen. Die Quelle feuert, eine Ankunft
wird zugestellt, der empfangene Betrag ist positiv und die Zielantwort
ändert sich. Bei einem Gewicht null kann das zweite Ereignis im Simulator
noch stattfinden. Daher ist es für Ecount als lokales Signal verfügbar.
Ob seine Ankunft zusätzliche Information für eine Aufgabe enthält,
bleibt eine eigene Frage.

**Prüfung.** Bei identischem Kontakt die vorhandene Kurzzeitfreisetzung
variieren und bei gleichem Eingangszug drei Größen gegeneinander prüfen.
Das sind die Zahl der Ankünfte, die freigesetzte Stärke vor dem
Langzeitgewicht und die tatsächlich übertragene Amplitude. Bei gleicher
Ankunftsfolge sollte die erste Variante unmittelbar unempfindlich gegen
Ressourcenverbrauch sein. Veränderungen der Zielspannung im geschlossenen
Netz können später trotzdem auf die Evidenz zurückwirken.

## Wann steht ein Eingang in zeitlichem Bezug zur Zielzelle?

[Clopath und Gerstner](https://www.frontiersin.org/journals/synaptic-neuroscience/articles/10.3389/fnsyn.2010.00025/full)
kombinieren in ihrem Rechenmodell eine präsynaptische Spur mit
momentanen und gefilterten Spannungen. Das liefert einen Grund, in
NERVA den Zeitpunkt der Spannungsmessung getrennt von der Zeitkonstante
der synaptischen Spur zu testen. Im großen Vergleich summiert Ecount
die Eingänge über 50 ms. Eine Entladung kann das Potenzial bis zur
Abtastung schon zurückgesetzt haben.

**Prüfung.** Die gleiche lokale Eingangsspur mit Spannung unmittelbar
vor der Integration, nach der Integration vor dem Reset und am Fensterende
kombinieren. Ein Vergleich bei gleicher Lernstärke pro Modellsekunde und
gleichem Eingangszug trennt die Folgen des Messzeitpunkts von einem
häufigeren Gewichtsschritt. Die [Sensory-Messung am ersten Bild](INTRINSIC_THRESHOLD.md)
liefert die dafür benötigten Strom- und Schwellenwerte.

## Welche Rolle spielt der Zeitpunkt der Modulation?

Eine [Arbeit zum Pilzkörper von Drosophila](https://pubmed.ncbi.nlm.nih.gov/31230716/)
verknüpft die Reihenfolge von Ereignissen mit verschiedenen
Rezeptorwegen und gegensinnigen synaptischen Änderungen. Eine
[zweite Arbeit zu den Eingängen des Pilzkörpers](https://pubmed.ncbi.nlm.nih.gov/36265490/)
untersucht die zeitabhängige Plastizität bereits an einer früheren
Verarbeitungsstufe. Daraus folgen keine Rezeptornamen oder festen
Zeitkonstanten für Sensory.

**Prüfung.** In F ist der vorhandene Rezeptorfaktor positiv. Bei
festgehaltener Evidenz kann er die Richtung des einzelnen Schritts
nicht umkehren. Ein zeitlich variabler Faktor kann aber positive und
negative Evidenz unterschiedlich gewichten. Zusätzlich zum Vergleich
mit konstantem Faktor pro Zielzelle die gemessene Freigabefolge gegen
ihre zeitliche Verschiebung prüfen. Dabei den Verlauf der Evidenz
festhalten. Eine funktionale Wirkung anschließend auf getrennten
lernenden Kopien überprüfen. Die Auswertung liefert kein Lernsignal.

## Was bedeutet niedrige Aktivität unter Hemmung?

Im [Netzwerkmodell von Vogels und Kollegen](https://pubmed.ncbi.nlm.nih.gov/22075724/)
kann lernende Hemmung die spontane Aktivität so verändern, dass zuvor
gespeicherte Muster erst nach einem Reiz wieder erkennbar werden.
Damit lohnt es sich, die [stille Motorik in Sensory](ATTENUATION.md)
zugleich mit dem Erhalt reizspezifischer Antworten zu messen.

**Prüfung.** Aus demselben gespeicherten Zustand erregende und hemmende
Kontakte getrennt blockieren. Hintergrundantwort, Antwort auf bekannten
Reiz und Antwort auf unbekannten Reiz vergleichen. Eine hilfreiche
Hemmung sollte den Hintergrund unterdrücken und die Trennbarkeit
erhalten. Fällt beides zusammen, muss die Gegenprobe zeigen, ob eine
gezielte Enthemmung die Trennbarkeit wiederherstellt. Die Zahl neuer
Entladungen allein bewertet den Nutzen der Unterdrückung nicht.
