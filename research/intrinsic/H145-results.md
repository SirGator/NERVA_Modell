# H145 · Acht Buchstaben nach dem Löschen einmal richtig getippt

**B, K, N, P, Q, W, X und Z** erschienen nach der Löschung
jeweils durch einen einzigen eigenen Tastendruck wieder im
Debian-Terminal. Danach folgten drei Pausen. Beim Gegenauftrag
„Do not type anything.“ gab das Netz dieselben Tasten ein.
Bei keinem Buchstaben erfüllte es beide Anweisungen.

[Versuchsplan](H145.md) · [Vorhersage H144](H144-results.md)
· [Wartezeit H146](H146-results.md) · [Textposition H147](H147-results.md)

## Was man am Terminal sieht

Das Labor tippt beispielsweise ein kleines W und löscht es.
Das Netz hat jetzt vier freie Entscheidungen. Im ersten
Durchgang erscheint ein neues W und bleibt stehen. Im zweiten,
bei der Anweisung zur Stille, geschieht dasselbe. Im dritten
Durchgang erscheinen zwei W. Im vierten bleibt die Zeile leer.

| Bedingung | Passende erste Taste | Genau ein passender Anschlag mit richtigem Endbild | Vier Pausen | Endbild wie die Vorlage |
|---|---:|---:|---:|---:|
| [H141](H141-results.md) · kurze Wirkung, Kopieren | 0/26 | 0/26 | 25/26 | 0/26 |
| slow · langsame Wirkung, Kopieren | 8/26 | 8/26 | 17/26 | 9/26 |
| quiet · gleiches Programm, still bleiben | 8/26 | 8/26 | 17/26 | 9/26 |
| open · ohne Hemmung der Leitung, Kopieren | 8/26 | 1/26 | 17/26 | 1/26 |
| charge · Achtelstärke, Kopieren | 0/26 | 0/26 | 26/26 | 0/26 |

Die letzte Spalte zählt die Übereinstimmung des vollständigen
Endbilds mit der zuvor sichtbaren Vorlage. Beim Ruheauftrag
sind vier Pausen richtig. In den neun bereits aus H139
bekannten Fällen mit passender interner Wahl gab es acht
korrekte Wiedergaben und einen Fehler bei H. Bei allen 17
anderen Buchstaben und allen vier leeren Kontrollen blieb das
Netz still. Im Vergleich der beiden Aufträge änderten sich
jedes Mal genau 6.230 Sensorpixel im Dokument und keine
außerhalb. Die freien Tastenfolgen waren bei 26/26 Paaren
identisch. Die Anzahl freier Motorimpulse bei den zwei
Aufträgen war mit 84 und 83 leicht verschieden.

## Was lernte das Netz, was änderte das Labor?

Die Verbindungen vom Sehfeld zu lokalen Assoziationszellen
hatten sich in [H135](H135-results.md) aufgrund der sichtbaren
Folgen tatsächlich selbst gedrückter Tasten gebildet. Bei
einem passenden Bildwechsel kann die zugehörige Zelle feuern.
In H141 wirkte ihr Impuls 80 ms auf die Motorik. Als die
Tastatur frei wurde, war der Beitrag schon abgeklungen.

Für H145 ersetzte das Labor die acht festen Verzögerungen
je Port durch eine Verbindung mit abklingender Leitfähigkeit
und eine lokale Hemmung durch den eigenen Rückmeldeimpuls.
Dieselbe Regel gilt an allen 29 Motorzellen. Sie hat keinen
Zugang zu Aufgabe, Buchstabe, Kameraaufnahme oder Freigabe.
Die erste Übertragung erfolgt 10 ms nach dem lokalen Impuls.
Die Ladung nimmt pro Takt um etwa 1/64 ab. Beim nächsten
Sensorbild bleiben 40.209 von 65.536 Einheiten. Auch eine
gesperrte interne Wahl kann mit dieser Aktivität zusammenfallen.
Nur die Kopie einer tatsächlich gesendeten Taste kann die
betreffende Leitung hemmen.

Das ist eine von außen gewählte zeitliche Eigenschaft der
Verbindungen. Die Dauer wurde im Versuch nicht gelernt.
Der unveränderte Dekoder vergleicht Impulszahl, Zeitpunkt des
ersten Impulses und Ankünfte vom Kern. Der Kernantrieb bleibt
wie in H139 halbiert. Die [Lean-Rechnung](https://github.com/SirGator/NERVA_Math/blob/aa45f0f26474965629610f37412a6df82c48da2a/research/validation/CheckSynapticTail.lean)
belegt den Verlauf nach einzelnen Impulsen. Die langsamere
Variante mit voller Amplitude erhöht auch die Gesamtwirkung.
Bei annähernd der ursprünglichen Gesamtsumme blieb die Variante
mit Achtelstärke stumm. Aus diesem Versuch folgt kein isolierter
Vorteil der Dauer bei gleicher Gesamterregung.

## Wie die Rückmeldung das Weitertippen beeinflusst

Ohne die neue Hemmung der Leitung blieb die erste Wahl bei
jeder Vorlage gleich. B, N, P, Q, W, X und Z erschienen danach
je zweimal. Nur K blieb bei einem Tastendruck. Die schon vor
dem Versuch vorhandene Hemmung der Assoziationszelle selbst
blieb bei allen vier Gruppen eingeschaltet. Das Ergebnis
stützt eine lokale Unterbrechung der Nachwirkung durch die
eigene Taste in diesem Lernstand. Eine erlernte Regel für
das Aufhören ist damit nicht belegt.

Bei H aktivierte das Auftauchen die H-Zelle und die Löschung
die Rücktastenzelle. Das Netz hatte in den Übungen selbst ein H
gelöscht. Im ersten freien Fenster feuerte der H-Motor achtmal
und der Rücktastenmotor 15-mal. Das Netz drückte die Rücktaste
auf der schon leeren Zeile. Mit Hemmung folgten H und zwei
Pausen. Trotz richtigem Endbild war das eine zusätzliche
Taste. Ohne Hemmung folgten noch zwei Rücktasten und eine
Pause. Der [getrennte Nachlauf](H146-results.md) zeigt, wie
die beiden Impulse miteinander konkurrieren.

## Bedingungen und unabhängige Kontrolle

Ein Netz mit 1.012.375 Zellen einschließlich einer Million
verbundener Kernzellen und 52.044.631 Kontaktplätzen lief
außerhalb der isolierten Debian-13-VM. Jede der 108 Prüfungen
begann bei Takt 24.624 nach 48 Übungen aus demselben
vollständigen Speicherstand. Die neuen Leitungen begannen
entladen. Die Gewichte waren fest. Kein Lehrer oder externes
Lernsignal war zugeschaltet. Die Aufnahme verwendete einen
eigenen Gast mit vorbereiteten Bildschirmzuständen aus
[H136](H136-results.md). Das Labor hatte Aufgabe.txt und
Terminal bereits geöffnet. Das selbstständige Öffnen der
Datei und eine unbekannte Aufgabe bleiben ungeprüft.

Das Netz erhielt sechs abgedunkelte Bildschirmbilder und die
Rückmeldung seiner eigenen Tasten. Die beiden ersten Wahlen
blieben gesperrt. Bei vier freien Entscheidungen von jeweils
320 ms Modellzeit konnten die Motoren auch schweigen. Vor
jedem Modellstart prüfte das Labor den verfügbaren Speicher.
Der Aufnahmedienst hatte eine Grenze von 8 GiB ohne Swap.
Der höchste erfasste Prozessbedarf des Netzes ohne VM und
Video lag bei 94,77 MB.

Alle 648 Fenster und 108 vollständigen Endzustände wurden
reproduziert. Die zusätzlichen Prüfungen bestätigten die
Eingangskanäle, Kontakte, 29 Motorzellen und Ladungen.
An 567 Fenstern reichte die gemeinsame Eingabegeschichte
mit H141 bis einschließlich der jeweils ersten abweichenden
Ausgabe. Hier stimmten sämtliche vorhergesagten Motorimpulse
und Wahlen mit H144 überein. Jeder Programmzweig bestand
auch eine Unterbrechung und Fortsetzung mit geladener
Verbindung bei identischem Endzustand.

Die lokale Vollaufnahme umfasst alle 4.646 Kamerabilder über
7:44,6 Minuten, einschließlich 902 Wiederholungen. Der
Kurzfilm enthält H, W und die leere Kontrolle in allen vier
Gruppen. Die Nachläufe H144, H146 und H147 sind gesonderte
Rechnungen mit aufgezeichneten Eingaben.

## Reproduktion

Aus `NERVA_Modell/research` mit einem neuen privaten Archiv
DATA neben den bisherigen Aufnahmen, einer eigenen offline
betriebenen Kopie des H141-Gasts als GUEST, einem neuen
Prüfverzeichnis SETUP und der H144-Rechnung in MOTORS.
Die versiegelte Entwicklungsgeschichte wird vorausgesetzt.

```bash
umask 077
export OPENBLAS_NUM_THREADS=1
mkdir -p "$DATA" "$SETUP"
python3 -B -m intrinsic.tail_build "$DATA"
python3 -B -m intrinsic.cue_prepare "$DATA/../H136"
python3 -B -m intrinsic.tail_study "$GUEST" "$DATA"
for m in replay sensory motors
do
  python3 -B -m intrinsic.tail_replay "$DATA" "$SETUP/$m" "$m" --motors "$MOTORS"
done
python3 -B -m intrinsic.tail_audit "$DATA" "$SETUP" --quick
python3 -B -m intrinsic.tail_audit "$DATA" "$SETUP"
python3 -B -m unittest discover -s intrinsic -t .
```
