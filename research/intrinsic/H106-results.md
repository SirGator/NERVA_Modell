# H106 · Was tippen 100 Millionen Kernzellen im Terminal?

[Vorabplan](H106.md) · [Labor und Bau](terminal_scale.py) ·
[Unabhängige Prüfung](scale_audit.py) · [Übung mit Vorführung](H105-results.md) ·
[Passive Motorprüfung](H107-results.md) · [Verschaltung](H103-results.md)

**0 von 14 Aufträgen gelöst.** In sechs der sieben Größen änderte sich
die Tastenfolge mit der sichtbaren Anweisung. Bei 100 Millionen
Kernzellen tippte das Netz zuerst B, H, A und Rücktaste. Bei der
zweiten Aufgabe tippte es B, Rücktaste, Leerzeichen und B. Es gab
keinen abgeschickten Befehl und keinen Nachweis gezielter Korrektur.

## Gleicher Auftrag, sieben Netzgrößen

Das Labor stellte im isolierten Debian-13-Gast zwei bereits geöffnete
Aufgaben in `~/Desktop/Aufgabe.txt` und ein aktives Terminal bereit.
„Display the entries here.“ fragt nach dem Inhalt des Ordners,
„Display the location here.“ nach dessen Pfad. Die Sätze wurden bei
der Einrichtung von H105 über die Tastatur geschrieben. Keine
Vorführung, kein Gesprächspartner und keine semantische Übergabe.
Das Modell läuft auf dem Host und sieht die volle Ansicht über
16 × 16 Helligkeiten. Es empfängt eine Kopie der letzten tatsächlich
ausgeführten eigenen Taste. Der externe Decoder gibt höchstens eine
von 29 physischen Tasten pro Fenster aus.

Je Größe ein zusammenhängendes Netz mit acht Regionen, vier
rekurrenten Quellen pro Kernzelle, einem visuellen Kontakt pro
Kernzelle und laufender lokaler Paarplastizität. Es handelt sich
um **sieben getrennte Größenvergleiche**. Die beiden Aufgaben einer
Größe beginnen jeweils beim gleichen Endzustand aus der ersten
Musterraum-Erkundung H103 mit Seed 71, einschließlich der letzten
eigenen Handlung. Die weiteren 27 Motor- und Kopiezellenpaare kommen
beim Laden hinzu. Die vorhandenen Zustände bleiben erhalten.

Die beiden mittleren Spalten zeigen die wirklich gesendeten Tasten.
␣ steht für Leerzeichen, ↵ für Eingabe und ⌫ für Rücktaste. Die
letzten Spalten zählen ab eins. Stille wäre eine eigene Wahl.

| Kernzellen | Inhalt | Pfad | Erster verschiedener Motorimpuls im Takt | Erste verschiedene Wahl im Fenster |
|---:|---|---|---:|---:|
| 100 000 | y p p j | p k p j | 10 | 1 |
| 1 Mio. | e z r j | e z x e | 10 | 3 |
| 5 Mio. | ␣ ␣ ␣ ↵ | ␣ ␣ ␣ ↵ | 10 | – |
| 10 Mio. | a z s z | a z s k | 9 | 4 |
| 25 Mio. | ␣ l l l | ␣ l i l | 9 | 3 |
| 50 Mio. | e f q f | e f q o | 10 | 4 |
| 100 Mio. | b h a ⌫ | b ⌫ ␣ b | 9 | 2 |

In allen sieben Paaren unterschieden sich die visuellen Impulszahlen,
die regionalen Impulszahlen und die Motorankünfte erstmals in Takt 9.
Bis einschließlich des Fensters mit der ersten verschiedenen Wahl
stimmten **alle übrigen Sensorpixel außerhalb der Aufgabenzeile** und
die Eigenkopien überein. Nach diesem Zeitpunkt beeinflussen die eigenen
Eingaben den Verlauf. Schon fünf Millionen Zellen zeigen, wie trotz
abweichender Motorimpulse dieselbe Tastenfolge entstehen kann.

Die Sichtprüfung der beiden abgeschickten Zeilen bei fünf Millionen
Zellen bestätigt eine neue leere Eingabeaufforderung ohne Verzeichnis-
oder Pfadausgabe. In zwölf Versuchen wurde keine Eingabe abgeschickt.
Nur beim Pfad mit 100 000 Zellen passte der erste Buchstabe.
Eine unabhängige Zufallspermutation der 29 Tastennamen pro gesamter
Folge liefert zusammen 1/285012 erwartete exakte Treffer. Das ist
eine nachträgliche Referenz bei fester Länge und Wiederholungsstruktur.
Sie bewertet weder Rückwirkungen anderer Tasten noch Lernerfolg.

## Was 100 Millionen hier kosten

Die 100 Millionen sind Kernzellen. Dazu kommen 256 Sensorzellen, 29
Motoren und 29 Kopiezellen. Das größte Netz besitzt 500 011 136
Kontakte. Von den 400 Millionen rekurrenten Kontakten sind 320
Millionen erregend und plastisch. Es gibt keine strukturelle Erweiterung
während des Laufs. Alle Zellen teilen sich eine zusammenhängende
rekurrente Verschaltung. Eine Tastenentscheidung dauert im Netz 320 ms,
also 32 Takte zu 10 ms. Je Größe werden insgesamt 2,56 Sekunden
Modellzeit in zwei Fortsetzungen gemessen.

| Kernzellen | RSS-Spitze MB | Größte Datei MB | Mittlere Kernzeit pro Entscheidung s |
|---:|---:|---:|---:|
| 100 000 | 67,72 | 4,78 | 0,041 |
| 1 Mio. | 67,72 | 44,38 | 0,206 |
| 5 Mio. | 240,35 | 220,38 | 0,859 |
| 10 Mio. | 470,48 | 440,38 | 1,472 |
| 25 Mio. | 1 159,92 | 1 100,38 | 3,049 |
| 50 Mio. | 2 309,19 | 2 200,38 | 5,691 |
| 100 Mio. | 4 608,38 | 4 400,38 | 12,869 |

Dezimale MB. Die Spitze ist der höchste vom Betriebssystem beim
Prozessende gemeldete Wert. Kleine Prozesse können eine gemeinsame
Untergrenze durch den Startprozess haben. Dateicache, Kamera und
separate Debian-VM sind keine Bestandteile des Zellbudgets. Die
Vorprüfung rechnet mit 44 Byte pro Kernzelle einschließlich vier
Gewichten und lokaler Zeitspuren sowie zwei Bytes Impulspuffer.
Bei 100 Millionen sind das 4,6 GB. Die Reserve für den Prozess betrug
einschließlich Sicherheitsmarge 5 673 741 824 Byte. Vor den beiden
Starts waren 33,81 und 33,29 GB verfügbar. Aufnahme und Wiedergabe
hatten jeweils eine eigene Grenze von 8 GiB ohne Swap im Dienst.

Für alle acht Entscheidungen des großen Paars zusammen brauchte
der Kern 102,95 Sekunden. Das entspricht etwa dem 40,2-Fachen der
Modellzeit, ohne VM, Laden und Sichern. Ein H103-Start brauchte
3,60 bzw. 4,11 Sekunden, die H106-Speicherung 4,14 bzw. 4,37 Sekunden.
Die Messung betrifft die CPU mit acht Regionsthreads unter
konkurrierender Last. Ein einzelner Durchlauf ist kein isolierter
Hardwarebenchmark. Frühere [GPU-Teilmessungen](gpu/README.md)
sind getrennte Kontrollen. Hier lief kein vollständiger CUDA-Kern.

Über beide großen Fortsetzungen zusammen gab es 2 456 481 241
Kernimpulse, 9 883 906 380 rekurrente Übertragungen, davon
4 268 057 019 über Regionsgrenzen hinweg. Die lokale Regel zählte
4 370 182 985 Zunahmen und 4 124 251 813 Abnahmen. Wiederholte Änderungen
derselben Verbindung zählen mehrfach. Bis zum Ende hatten einschließlich
der Vorerfahrung 99 927 521 bzw. 99 927 506 verschiedene Kernzellen
mindestens einmal gefeuert. Häufige Gewichtsänderungen allein sagen
nichts über die erworbene Fähigkeit aus.

## Grenzen und Wiederholung

[Lean](https://github.com/SirGator/NERVA_Math/blob/20d9a6c074732fab02382ac1c949d996218dee70/research/validation/CheckTerminalScale.lean)
beweist 32 verschiedene erregende Quellen je Region und Taste und
die Trennung von allen Empfängern der Eigenkopie. Bei 100 000 Zellen
hätte die bisherige Auswahl die Zelle 196 doppelt belegt. Daher gilt
nur dort ein abweichender Abstand innerhalb der Regionen.

Die H105-Referenz über 96 Fenster lieferte gleiche Messungen,
Tasten und Speicherinhalte bis auf Formatkennung und Prüfsumme.
Der anschließende Lade- und Speicherdurchgang erhielt alle Bytes.
Die unabhängige H106-Wiedergabe reproduzierte sämtliche 56 Entscheidungen,
1 792 Takte und 14 gespeicherten Zustände bytegenau. Rechenzeiten sind
bei der Signalprüfung ausgenommen. 2 911 Videobilder in 291,1 Sekunden,
davon 187 dokumentierte Kamerawiederholungen. Der Kurzfilm zeigt
beide 100-Millionen-Versuche vollständig.

Es gibt pro Größe nur einen Startwert. Die Eigenkopien, die Vorerfahrung
und die Zuordnung zu visuellen Quellen können zwischen den Größen
abweichen. Vier Entscheidungen lassen für `pwd` samt Eingabe nur einen
fehlerfreien Versuch zu. Die Daten liefern keinen Hinweis auf eine
Intelligenzschwelle. Sie können einen späteren Übergang bei längerer
Entwicklung oder anderer Vernetzung auch nicht ausschließen.

Aus `NERVA_Modell/research`, mit lokalen H103- und geprüften H105-
Archiven, dem originalen H105-Gast und neuem Geschwisterordner U.
Die Variablen bezeichnen absolute Pfade. Das Modell wird offline
in einer temporären Kopie gebaut.

```bash
umask 077
python3 -B -m intrinsic.terminal_scale "$U"
limited_terminal_study() {
  systemd-run --user --quiet --collect --wait --pipe --same-dir \
    -p MemoryMax=8G -p MemorySwapMax=0 -p LimitAS=8G -p UMask=0077 \
    -p Environment=OPENBLAS_NUM_THREADS=1 --setenv=PATH="$PATH" "$@"
}
limited_terminal_study python3 -B -m intrinsic.terminal_scale "$U" --guest "$GUEST"
limited_terminal_study python3 -B -m intrinsic.scale_audit "$U"
```
