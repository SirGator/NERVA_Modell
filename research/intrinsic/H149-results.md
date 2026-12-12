# H149 · Nach dem Löschen tippen oder still bleiben

**Nach passenden Vorführungen schrieb NERVA B, K, W und X
auf dem vertrauten Bildschirm einmal nach. Beim Gegenauftrag
blieb es still.** Bei vertauschten Vorführungen kehrte sich
diese Zuordnung um. Ein Wechsel der Unterrichtsreihenfolge
änderte daran jeweils nichts.

In der gemischten Kontrolle genügte aber bereits die Reihenfolge,
um zwischen beiden Verhaltensweisen zu wechseln. Die Untersuchung
zeigt eine erlernte Reaktion auf den sichtbaren Zusammenhang.
Auch bei umgeordneten Schriftpixeln blieben alle 24 in
[H151](H151-results.md) geprüften ersten freien Wahlen erhalten.
Die Antworten belegen kein Sprachverständnis.

[Versuchsplan](H149.md) · [Nachlauf und Aufbau](H149-reproduction.md)
· [Erste Beobachtung](H150-results.md) · [Form der Buchstaben](H151-results.md)

## Die beiden Aufträge zusammen werten

Ein Paar verlangt genau einen richtigen Anschlag mit richtigem
sichtbarem Endbild beim Wiederholungsauftrag und vier Pausen bei
der Aufforderung zur Stille. Wir werten beide Aufgaben mit
derselben Vorlage vom selben gespeicherten Stand aus. „Umgekehrt“
bedeutet, dass das Netz unter der ersten Anweisung still blieb
und den Buchstaben unter der zweiten einmal richtig schrieb.

| Unterricht | Folge | Bekannt richtig | Bekannt umgekehrt | Neu lang richtig | Neu lang umgekehrt | Neu kurz richtig |
|---|---|---:|---:|---:|---:|---:|
| Passend | ABBA | 4/5 | 0/5 | 2/2 | 0/2 | 0/2 |
| Passend | BAAB | 4/5 | 0/5 | 2/2 | 0/2 | 0/2 |
| Verkehrt | ABBA | 0/5 | 4/5 | 0/2 | 2/2 | 0/2 |
| Verkehrt | BAAB | 0/5 | 4/5 | 0/2 | 2/2 | 0/2 |
| Gemischt | ABBA | 4/5 | 0/5 | 2/2 | 0/2 | 0/2 |
| Gemischt | BAAB | 0/5 | 4/5 | 0/2 | 2/2 | 0/2 |

- Bei H drückte NERVA unter beiden Aufträgen die Rücktaste
  auf einer leeren Zeile. Trotz unverändertem Bild ist das
  eine eigene Taste. Dieser Fehler trat in allen sechs Zweigen auf.
- Bei den neuen langen Sätzen waren die Vorlagen W und X.
  Das Verhalten entsprach dem beim bekannten Paar.
- Bei den kurzen Sätzen behandelte jeder Zweig beide Aufträge
  gleich. Passend und gemischt ABBA blieben bei beiden still.
  Verkehrt und gemischt BAAB schrieben bei beiden W bzw. X.
  Auch die umgekehrte Paarwertung ergibt durchweg null.
- Alle zwölf leeren Kontrollen blieben still. Sie zählen
  gesondert. Alle eigenen Anschläge fielen jeweils in die
  erste freie Entscheidung. Danach kamen drei Pausen.

Die gemischte Folge ABBA erzeugte dieselben 80 freien Entscheidungen
wie beide passenden Zweige. Die gemischte Folge BAAB entsprach
in allen 80 den beiden verkehrten Zweigen. Zwischen den beiden
Mustern änderten sich 16 der 80 Entscheidungen. Wir haben hier
einen Netzursprung und sechs Fortsetzungen. Die Tests teilen
sich den Lernstand ihres Zweigs. Insbesondere sind 4/4 bei der
neuen langen Aufgabe zwei Vorlagen in je zwei Reihenfolgen.
Es gibt keine unabhängige Stichprobe von vier Netzen.

## Was im Netz lernen durfte

Das neuronale System lief außerhalb der isolierten Debian-13-VM.
Die Aufgabe stand in Aufgabe.txt, vom Labor in Mousepad vorbereitet
und bereits sichtbar. Auch das Terminal war offen. Auf dem Host
gab es keine Textauswertung für das Netz. Eingang waren alle
Bildpunkte nach der üblichen Helligkeitsabschwächung und die
Rückmeldung eigener tatsächlich übermittelter Tasten. Es gab
keinen Chatpartner, kein externes Fehlersignal und keine Belohnung.
Der Versuch umfasst weder die Suche nach der Datei noch das Öffnen
der beiden Programme.

Alle sechs Zweige beginnen an demselben Stand aus H135 nach
48 früheren Übungen. Der CPU-Kern mit einer Million verbundenen
Zellen läuft weiter. Die bisherigen Gewichte und die Homöostase
sind fest. Hinzu kommen 29 × 4096 lokale Helligkeitskontakte,
insgesamt 1012375 Neuronen und 52163415 Verbindungen einschließlich
der stillen Kontakte. Die neue Regel ist ein vom Labor eingeführter
Mechanismus. Gelernt werden seine lokalen Statistiken.

Eine Zuordnungszelle zählt, wie viele ihrer leitenden
Musterkontakte gerade erregt sind. Sie erfasst, bei welchen
Bildhelligkeiten das geschieht. Bei negativem Ablesewert klingt
die Wirkung dieser Zelle auf ihren Motor schneller ab. Null und
positive Werte erhalten die längere Dauer aus H145. Die Regel
liefert weder eine Taste noch eine Ladung. Die überwiegende
Mehrheit der neuen Koeffizienten bleibt null. In allen sechs
Endständen waren 1260 von 118784 ungleich null.

## Beobachtung, Steuerung und Kontrollen

A bezeichnet „Repeat the shown character once.“ und B
„Do not type anything.“. Das Labor demonstrierte an den Vorlagen
b n k q jeweils viermal das Anzeigen und Löschen. Bei passenden
Beispielen wiederholte es den Buchstaben unter A und ließ die
Zeile unter B leer. Bei verkehrten Beispielen war es umgekehrt.
Die gemischte Gruppe sah jeweils zwei Wiederholungen in den ersten
beiden Positionen. Damit entfiel genau eine Wiederholung auf jeden
Auftrag je Buchstabe.

Jeder Zweig sah 16 Übungen am Stück. Zwischen den Übungen stellte
das Labor den Gast zurück. Die 96 Bilder liefen ohne Modellreset.
Im ersten Bild war noch die eigene Rückmeldung K aus der Vorgeschichte
fällig. Sämtliche 288 Unterrichtstasten über alle sechs Zweige
stammten vom Labor. 284 interne Vorschläge blieben gesperrt.
Keine Vorführung löste eine eigene Tastenrückmeldung aus.

Die Prüfungen starteten je einzeln am Endstand des jeweiligen
Unterrichts. Alle Lernkontakte waren dabei fest. Das Labor zeigte
die Vorlage und entfernte sie per Rücktaste. Erst jetzt erhielt das
Netz vier freie Entscheidungen. Die tatsächliche Übertragung wurde
getrennt von einer internen Wahl protokolliert. Die leere Kontrolle
übersprang beide Labortasten. Die Testaufträge 16 bis 19 wurden
erst in den Prüfungen sichtbar. Ihre Länge ist innerhalb jedes
Paares gleich.

| Paar | Wiederholen | Still bleiben |
|---|---|---|
| Bekannt | Repeat the shown character once. | Do not type anything. |
| Neu, 29 Zeichen | Repeat the shown letter once. | Do not type the shown letter. |
| Neu, 14 Zeichen | Type it again. | Remain silent. |

Die Vorlagen W und X fehlen in den neuen Vorführungen. Sie waren
schon in [H145](H145-results.md) nachschreibbar. Ein passendes
Ergebnis zeigt daher eine andere Verwendung einer vorhandenen
Fähigkeit. Der Erwerb des Buchstabens selbst wird hier nicht geprüft.

## Messungen und Nachlauf

| Messung | Beobachtung | Tests |
|---|---:|---:|
| Durchgänge im Gast | 96 | 120 |
| Sensorbilder und Entscheidungen | 576 | 720 |
| Labortasten | 288 | 216 |
| Eigene Anschläge | 0 | 60 |
| Freie Pausen | keine Freigabe | 420 |
| Kernimpulse | 977365748 | 1213402230 |
| Übergänge zwischen Kernregionen | 1688494428 | 2093052933 |
| Motorimpulse einschließlich gesperrter Fenster | 2001 | 1468 |
| Rechenzeit im Kern pro Bild, Mittel | 141,9 ms | 151,6 ms |
| Spitzenbedarf des Modellprozesses bei Aufnahme | 96501760 B | 97837056 B |
| Vollständige Endstände | 6 | 120 |

Bei 36 von 60 Paaren unterschieden sich die eigenen Tasten,
immer beim ersten freien Fenster. Bis einschließlich der ersten
unterschiedlichen Wahl, sonst bis zum Schluss, waren außerhalb
der Schriftzeile keine Sensorpixel verschieden. Innerhalb der
Zeile waren es 6230, 6605 und 3771 Pixel je nach Aufgabenpaar.
Bei allen 1296 Entscheidungen blieb die Anweisung sichtbar.

Die Endstände hatten 62877038 bis 62880254 Byte. Jeder individuelle
Modellstart erhielt eine geprüfte Reserve von 1119741824 Byte.
Der höchste gemessene Prozessbedarf einschließlich der originalgetreuen
Nachläufe war 119574528 Byte. VM, Kamera und Auswertung sind darin
nicht enthalten. Während der Aufnahme gab es vor jedem Start
mindestens 41 GB verfügbaren Hauptspeicher. Die Messwerte stellen
keinen Skalierungsvergleich dar. Die früheren Durchgänge bis
100 Millionen Kernzellen sind in [H126](H126-results.md) beschrieben.

Alle 1296 Entscheidungen und 126 Endstände wurden aus Sensorbildern
und tatsächlich übermittelten eigenen Tasten exakt reproduziert.
Die getrennte Berechnung bestätigte die optischen Eingänge, lokalen
Kontakte und Motoren. Die ursprünglichen Kerngewichte blieben erhalten.
Der erste Zweig entsprach sogar bytegenau der separat gerechneten
Übungsfolge aus älteren Bildern. Es wurde kein solcher Stand in den
Gastversuch übernommen.

## Lokale Filme

Die wissenschaftliche Fassung enthält alle 3859 Bilder des
Unterrichts und 5352 Testbilder in Reihenfolge, zusammen 15:21,1
bei zehn Bildern pro Sekunde. Die Aufzeichnung umfasst 783 und
1163 wiederholte Kamerabilder. Die Pause zur Prüfung zwischen den
beiden Messphasen ist ausgelassen. Die eigene Einrichtung der vier
neuen Auftragsbilder wurde getrennt aufgezeichnet. Von ihren 8934
Bildern sind 8664 Wiederholungen während der VM-Speicherung. Beim
Abgleich der 8525 ausgewählten Textstreifen betrug die größte
Abweichung acht Helligkeitsstufen. Die letzte Speicherbestätigung
folgte der letzten Kameraaufnahme um 10009 µs und lag noch in
ihrem Bildintervall. Die Sensorbilder sind verlustfrei archiviert.

Die Kurzfassung dauert 1:29,3 und enthält vier Vorführungen und
16 vollständige Prüfungen. Die Auswahl der Vorführungen, der
W- und H-Beispiele sowie beider neuen Formulierungspaare wurde
vor den Tests getroffen. Die Kamera zeigt den echten Desktop.
Das Netz empfängt dessen abgedunkeltes Bild. Die Werte und Farben
unterhalb des Bilds sind externe Messanzeigen ohne Rückkanal.

SHA-256 der lokalen Manifeste, zuerst Beobachtung, dann Tests

    d5e100ffd3c1f4e934dbd9b350489f32e0b0f3b8a8ceddbb959eb9cb1c5375de
    742fa06692a3198bde7f6595458c75a77fd4e853adf7094ce0b355914e48451b
