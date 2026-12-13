# LR-0066 · Aus einem Absatz lesen und rechnen

**Die Wahl je Frage lohnt sich.** Die gelernten Gewichte bestimmen,
welche Textstelle oder welche der vorgegebenen Berechnungen gewinnt.
Die Operationen, die Merkmalsbildung und die Zerlegung des Textes
sind programmiert. Diese Reihe prüft eine beaufsichtigte Hilfsfunktion
für Antworten. Sie liefert keine Evidenz für selbstständig entstandene
Rechenregionen.

[Plan](PLAN.md) · [Zahleneingriffe](PROBE.md) ·
[Zusatzversuch](EXTENSION.md) · [Wiederholung](README.md)

## Hauptversuch

[DROP](https://aclanthology.org/N19-1246/) verlangt neben Textstellen
auch diskrete Operationen. Die [Kontrastfragen](https://aclanthology.org/2020.findings-emnlp.117/)
variieren Fragen an denselben Text. Die Hauptmessung verwendet alle
9.536 Entwicklungsfragen und separat 947 veröffentlichte Varianten.
Bei einer doppelt vergebenen Entwicklungskennung zählt die erste
Antwort für beide Zeilen. Drei Entwicklungsabsätze wurden in einzelnen
Fragezeilen gekürzt. Der offizielle Auswerter und der eigene ergeben
für den neuen Leser die gleichen Gesamtwerte.

| Leser | DROP exakt | DROP F1 | Kontrast exakt | Kontrast F1 |
|---|---:|---:|---:|---:|
| Bisheriger Sachleser | 480 | 7,18 % | 28 | 5,30 % |
| Neuer Textleser | 1.636 | 19,60 % | 160 | 23,53 % |
| Erster passender Weg im Unterricht festgelegt | 3.912 | 43,53 % | 204 | 27,79 % |
| Auswahl zwischen passenden Wegen | **4.508** | **49,76 %** | **204** | **28,04 %** |
| Ohne bloße Konstanten, gleiche Gewichte | 4.281 | 47,38 % | 184 | 25,96 % |

Gegenüber dem neuen Textleser gewinnt die Auswahl auf DROP 3.348
Fragen und verliert 476. Der gepaarte Vorteil beträgt 30,12
Prozentpunkte, Intervall [27,58, 32,52] über 4.000 Ziehungen ganzer
Textgruppen. Gegenüber dem festen Weg liegt der Vorteil bei 6,25
[5,29, 7,28]. Auf Kontrastfragen heben sich dort 65 Gewinne und 65
Verluste auf. Nur 4 von 131 Gruppen mit mehreren Fragevarianten
gelingen vollständig. Bei 4.094 gewählten Rechenwegen sind 2.452
Antworten korrekt. Konstanten gewinnen 1.376 Mal und treffen 493 Mal.

### Was ist allein durch Wahl je Absatz erreichbar?

Für die feststehenden Kandidaten beider Zweige kann die beste
gemeinsame Entscheidung bei Kenntnis der Lösungen auf DROP 3.549
Fragen lösen. Die beste Entscheidung je Frage erreicht 4.660.
347 von 579 Textgruppen enthalten einen Konflikt. Die tatsächliche
Auswahl übertrifft die gemeinsame Grenze um 959 Treffer. Auf der
Kontrastmenge sind es 204 gegenüber 182 und einem erreichbaren
Maximum von 226. Für verbesserte Kandidaten gelten andere Grenzen.

### Wurde der Rechenweg gelernt?

Die Unterrichtsdaten enthalten nach Abzug von 150 Fragen zu
überschneidenden Texten noch 77.259 Fälle. Bei 61.090 erreicht ein
Weg die Lösung, bei 41.115 mehrere, bei 36.113 sogar mehrere
Operationsarten. Drei getrennte Textfaltungen liefern die Vorschläge
für den eigenen Unterricht. Die Auswahl trainiert mit bekannten
Endantworten. Eine solche Mehrdeutigkeit ist auch aus der Forschung
zum [Lernen aus Endantworten](https://aclanthology.org/D19-1284/)
bekannt. Ein Treffer kann auf einem ungeeigneten Weg zustande kommen.

Wir ändern die Zahlen in Textreihenfolge um 1, 3, 9 und 27. In der
kurzen Form nur um 1 und 3. Gezählt wird ein Paar, wenn beide
Antworten stimmen. Die dritte Spalte verwendet den ursprünglichen
kombinierten Leser. Die letzte Spalte entstand erst nach dem Zusatzversuch.

| Aufgabe | Textleser | Kombiniert | Mit Zusatzunterricht |
|---|---:|---:|---:|
| Einzelwert, zwei Orte | 188/192 | 0/192 | 0/192 |
| Einzelwert, vier Orte | 120/192 | 0/192 | 0/192 |
| Summe, zwei Orte | 0/96 | 96/96 | 93/96 |
| Summe, vier Orte | 0/96 | 44/96 | 71/96 |
| Differenz, zwei Orte | 0/96 | 40/96 | 74/96 |
| Differenz, vier Orte | 0/96 | 3/96 | 90/96 |

Ein konkreter Fehler bleibt sichtbar. Im Beispiel aus der Anleitung
liefert der Leser für Bristol und York zutreffend 630, für Bristol
allein jedoch die Differenz 286 statt 172. Die Frageform verändert
die gewählte Operation zu wenig. Das Problem kann selbst dann
entstehen, wenn die richtige Textstelle schon verfügbar ist.

Bei 630 von 768 Paaren bleibt der zurechenbare affine Ausdruck gleich.
Davon haben 183 die richtigen Koeffizienten und den richtigen konstanten
Term. Der [Lean-Bericht](../../../NERVA_Math/research/investigations/LR-0066.md)
begrenzt die Schlussfolgerung auf feste Ausdrücke mit Koeffizienten
aus −1, 0, 1. Die spätere Multiplikation und Division liegen außerhalb
dieses Modells.

## Zusatzversuch und lokale Referenz

Die unabhängige Reihe [SVAMP](https://aclanthology.org/2021.naacl-main.168/)
prüft kurze englische Textaufgaben. Von 3.137 natürlichen Aufgaben
im separaten Unterricht waren 2.442 mit dem angebotenen Repertoire
erreichbar. Dazu kamen 2.400 synthetische Beispiele. Der Schalter
zwischen den beiden Lesern lernt aus der Herkunft der Beispiele. Die
Quellenkennung fehlt beim Abruf. Die Antworten der SVAMP-Prüfung
wurden erst nach der Vorhersage ausgewertet. Absolute Toleranz 0,001.

| Aufgabe | Vorher | Natürlicher Zusatz | Mit synthetischem Zusatz | Qwen2.5-Coder 7B |
|---|---:|---:|---:|---:|
| SVAMP vollständig | 187/1.000 | 294/1.000 | 303/1.000 | offen |
| SVAMP Stichprobe | 16/128 | 38/128 | 42/128 | 84/128 |
| DROP Stichprobe | 86/192 | offen | offen | 89/192 |
| Kontrast Stichprobe | 13/64 | offen | offen | 27/64 |

Auf SVAMP erzielen die jeweiligen Zusatzleser allein dieselbe
Trefferzahl wie mit Schalter. Auf den früheren Aufgaben kostet die
Kopplung 24 DROP- und drei Kontrasttreffer, ohne Gewinne. Deshalb
bleibt der Schalter optional. Die Zusatzaufgaben über Orte waren
zu diesem Zeitpunkt bekannt. Diese Verbesserungen sind explorativ.

Die lokale Referenz erhält dieselben Absätze und Fragen mit einer
kurzen Aufgabenanweisung ohne Beispiele. Auf 64 kontrollierten
Zahlenpaaren trifft sie beide Antworten 57 Mal. Auf der DROP-Stichprobe
beträgt F1 54,65 % gegenüber 47,27 % für den ursprünglichen
kombinierten Leser. Die Stichproben erlauben keinen allgemeinen
Modellvergleich. NERVA hatte gezielten Unterricht für diese Aufgabe,
und die Trainingsdaten der Referenz sind nicht vollständig bekannt.
