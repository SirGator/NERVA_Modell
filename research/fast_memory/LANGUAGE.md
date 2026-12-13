# M3 · Text ohne Aufgabenparser

## Plan vor dem ersten Lauf

Erhält ein längerer Kontext mehr oder weniger Gewicht, wenn er sich
beim Training wiederholt als hilfreich oder irreführend erweist? Verbessert
diese lokale Anpassung die Vorhersage des nächsten Bytes gegenüber
derselben Verschaltung mit fester Interpolation?

Die [Arbeit von Chen und Goodman](https://aclanthology.org/P96-1041/)
motiviert den Vergleich gegen geglättete n-Gramme. Die feste Referenz
verwendet [interpoliertes Witten-Bell](https://aclanthology.org/W06-16.pdf#page=600)
mit Faktor eins. Wir untersuchen einen gelernten Faktor pro Klasse
ähnlich häufig beobachteter Kontexte. Das ist zunächst ein Sprachmodell
für kurze Ausschnitte. Wortbedeutungen oder Gesprächsziele bekommt es
weder vorgegeben noch separat als Lernziele.

### Daten und Auswertung

* Öffentliche [tinyshakespeare-Datei von Karpathy](https://github.com/karpathy/char-rnn/blob/master/data/tinyshakespeare/input.txt),
  Git-Blob `7dcb3a2d4cc3b48b6283dd46870bfeb78f88aac9`, SHA-256
  `86c4e6aa9db7c042ec79f339dcb96d42b0075e16b8fc2e86bf0ca57e2dc565ed`.
  Unveränderte 1 115 394 Bytes. Erste 1 003 854 Bytes zum einmaligen
  Lernen in Originalreihenfolge. Letzte 111 540 Bytes zur Auswertung.
  Keine Vermischung über die Grenze. Anfang jedes Teils mit leerer
  Vorgeschichte. Fester Ausgaberaum für alle 256 Bytes.
* Die Gewichte bleiben im Test unverändert. Erst nach der Vorhersage
  wird das echte Byte als Teil des nächsten Kontextes sichtbar.
  Hauptwert ist der mittlere negative Logarithmus der Wahrscheinlichkeit
  des tatsächlichen Bytes zur Basis 2. Kleinere Werte sind besser.
  Außerdem Anteil des richtigen ersten Vorschlags und gepaarte Differenz
  in zehn aufeinanderfolgenden gleich langen Textabschnitten.
  Die Abschnitte sind keine unabhängigen Dokumente.
* Die Stufen verwenden die letzten 0 bis 10 Bytes. Vergleiche mit
  maximal 0, 1, 4 und 10 Bytes bei fester Interpolation. Als Kontrolle
  der Reihenfolge zusätzlich derselbe gelernte Speicher mit umgedrehter
  Reihenfolge der bis zu zehn vergangenen Bytes. Hauptvergleich ist
  die gelernte gegen die feste Mischung bei voller Länge.
* Für die gesamte Teststrecke dient die sparse algebraische Auswertung.
  Für jeden 500. Testschritt ab dem ersten prüfen wir alle 256 Ausgänge
  zusätzlich in der NERVA-Simulation. Zulässige absolute Abweichung
  je Ausgang höchstens 0,00001. Bei der freien Fortsetzung stammen
  alle Entscheidungen aus der Simulation. Der Zufallsgenerator sieht
  die Potenziale, keine Referenzzeichen.
* Je vier Fortsetzungen der festen Anfänge `I `, `The `, `What `
  und `My ` mit Startwerten 741 bis 744. Abbruch beim ersten selbst
  gewählten Zeilenende, sonst nach 160 weiteren Bytes. Erfassung
  der Längen und der längsten wörtlichen Trainingsübereinstimmung.
  Diese Stichprobe dient der Fehleranalyse. Sie misst keinen Dialogerfolg.

### Mechanismus

Eine Stufe hält für jeden schon gesehenen Kontext die Häufigkeiten
der folgenden Bytes. Eine neue Beobachtung bewegt die Verteilung mit
Schrittweite 1/(n+1) in Richtung der beobachteten Einheitsverteilung.
Gespeichert werden die äquivalenten ganzzahligen Zähler. Die erste
Verteilung ist gleichförmig. Stufen ohne Beobachtungen werden übersprungen.

Bei n Beobachtungen und t verschiedenen Fortsetzungen erhält die
empirische Verteilung f den Anteil g = n/(n+t·exp(b)). Dem kürzeren
Kontext mit Verteilung q bleibt der Rest. Die Vorhersage dieser Stufe
ist p = g·f + (1−g)·q. Der feste Vergleich hat b = 0. Die lernende
Variante beginnt ebenfalls bei null. Sie verwendet für jedes Tripel
aus Tiefe, abgerundetem log₂(n) und abgerundetem log₂(t) einen
eigenen Parameter. Vor dem Aufnehmen des nächsten Bytes y ist der
lokale Gradient des negativen natürlichen Logarithmus
g·(1−g)·(f(y)−q(y))/p(y). Jede Stufe lernt aus ihrem eigenen Fehler.
Mit Gradient h wird die Summe H der bisherigen Quadrate um h² erhöht
und b um 0,25·h/√(1+H) vermindert. Begrenzung auf [−6,6].
Es gibt keinen rückwärts gerichteten Gradienten durch den Kontextbaum.
Die Parameterwahl ist eine Arbeitshypothese.

Die Erkennung der letzten Bytes, die Zähler, die Einstellung der
Synapsen und das Ziehen des nächsten Bytes liegen im Versuchsprogramm.
Ein gleichzeitig eintreffender Impuls je aktiver Stufe trägt ihren
Anteil über die Synapsen aller 256 Ausgangsneuronen bei.
Die Summe der Anteile ergibt die Verteilung. Für neue Texte ist keine
vorgegebene Zustandsmaschine aus M2 erforderlich.

## Ergebnisse

| Verfahren | Bit pro Byte | Richtige erste Vorschläge | Anteil |
|---|---:|---:|---:|
| Ohne Kontext | 4,8292 | 16 617 | 14,90 % |
| Ein Byte, feste Mischung | 3,5862 | 30 097 | 26,98 % |
| Vier Bytes, feste Mischung | 2,4076 | 58 783 | 52,70 % |
| Zehn Bytes, feste Mischung | 3,0377 | 59 902 | 53,71 % |
| Zehn Bytes, gelernte Mischung | **2,2988** | **61 946** | **55,54 %** |
| Gelernte Mischung mit umgedrehter Vorgeschichte | 11,7568 | 7 100 | 6,37 % |

Längere Kontexte helfen hier nicht automatisch. Die feste Mischung mit
zehn Bytes gewinnt gegenüber vier Bytes bei der ersten Wahl, verliert
jedoch beim logarithmischen Fehler. Eine selbstsichere Fehlvorhersage
wiegt dort besonders schwer. Die gelernte Mischung verringert den
Fehler gegenüber der festen Zehner-Mischung in allen zehn Abschnitten.
Der starke Einbruch bei umgekehrter Vorgeschichte zeigt, wie stark
die Vorhersage von der richtigen Zeichenfolge abhängt.

Die unabhängige Python-Auswertung verarbeitet die Kontextlängen
nacheinander mit separaten Wörterbüchern. Sie bestätigt die sechs
Verlustwerte bis auf weniger als 10⁻⁹ Bit pro Byte. Die größte
Abweichung der gelernten Parameter ist kleiner als 7·10⁻¹⁴.
Bei 224 überprüften Testpositionen beträgt die größte Differenz
zwischen den unabhängig berechneten Wahrscheinlichkeiten und den
gemessenen NERVA-Potenzialen 6,46·10⁻⁸. Die übrigen Testpositionen
sind algebraische Auswertungen.

Alle 16 Fortsetzungen endeten vor dem Limit durch eine selbst
gewählte neue Zeile. Insgesamt wurden dabei 577 Bytes einschließlich
der Zeilenumbrüche durch die Simulation gezogen. Die Fortsetzungen
ohne Anfang und Umbruch enthalten im Median 37,5 Bytes. Die jeweils
längste wörtliche Übereinstimmung mit dem Training lag im Median
bei 12,5 Bytes. Drei vollständige Fortsetzungen mit 4, 9 und 14 Bytes
standen bereits so im Training. Die übrigen sind keine vollständigen
Kopien. Neue Zusammensetzungen können grammatisch falsch sein.

Die erste festgelegte Probe mit dem Beginn „I “ und Startwert 741 ergibt

> I spake wisdom being old goes the hath

Der Text enthält plausible Wortfolgen und verliert den Satzbau.
Der Versuch zeigt eine begrenzte Vorhersageleistung auf diesem
Korpus. Er beantwortet keine Fragen zum Inhalt.
[Vergleich mit Transformer und Speichergrenze](COMPARISON.md) ·
[Index und Zeilenausgabe](INDEX.md)

## Reproduktion

Nach dem [Bau](README.md) aus `NERVA_Modell/research`. `MODEL` ist der
absolute Pfad zur Binärdatei. Die öffentliche Datei bleibt lokal.
Die Gegenrechnung braucht Python ab 3.11 und keinen Modellserver.

```bash
set -eu
umask 077
RUN=$(mktemp -d)
curl -fLsS 'https://raw.githubusercontent.com/karpathy/char-rnn/master/data/tinyshakespeare/input.txt' -o "$RUN/input.txt"
(
  cd "$RUN"
  printf '%s  input.txt\n' 86c4e6aa9db7c042ec79f339dcb96d42b0075e16b8fc2e86bf0ca57e2dc565ed | sha256sum -c -
  head -c 1003854 input.txt > train.txt
  tail -c 111540 input.txt > test.txt
)
"$MODEL" language-test "$RUN/train.txt" "$RUN/test.txt" > "$RUN/report.json"
python3 -B -m fast_memory.text_audit "$RUN" > "$RUN/audit.json"
```

Der [Lean-Nachweis](https://github.com/SirGator/NERVA_Math) steht im
lokalen Modul `Research.Model.FastMemory`. `count_update` verbindet
Häufigkeiten mit Fehlerkorrektur, `smoothed_distribution` zeigt
Positivität und Normierung, `local_gain` beschreibt die Richtung einer
einzelnen Änderung und `allocation_exact` die Äquivalenz der Rechenwege.
Die Optimierung über die gesamte Folge ist empirisch ausgewertet.
