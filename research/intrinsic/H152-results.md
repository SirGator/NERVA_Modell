# H152 · Neun Leerzeichen ändern vier Antworten

[Versuchsplan](H152.md) · [Aufnahme](layout_study.py) · [Prüfung](layout_audit.py) · [Nachlauf](layout_replay.py) · [Anleitung](H152-reproduction.md)

Derselbe eingefrorene Lernstand unterschied bei großer Schrift links
vier von sechs gegensätzlichen Auftragspaaren richtig. Wir rückten die
Zeile in Mousepad um neun Leerzeichen ein. Bei unverändertem Wortlaut
tippte NERVA jetzt in vier Fällen auch dann, wenn es still bleiben
sollte. **Kein Paar blieb vollständig richtig.**

| Darstellung in Debian 13 | Passend | Umgekehrt | Beide Male kopiert | Beide Male still |
|---|---:|---:|---:|---:|
| Groß, links | 4 | 0 | 0 | 2 |
| Groß, 198 Pixel weiter rechts | 0 | 0 | 4 | 2 |
| Klein, links | 0 | 0 | 0 | 6 |
| Klein, 198 Pixel weiter rechts | 0 | 2 | 0 | 4 |

Bei kleiner eingerückter Schrift waren die beiden vertauschten
Antwortpaare die gleich langen Formulierungen. NERVA blieb beim
Kopierauftrag still und schrieb beim Gegenauftrag den Buchstaben.
Bei den kurzen Formulierungen blieb die Zeile immer leer.

## Was genau ist eine eigene Antwort?

Die vorab geöffnete Aufgabe.txt war über dem Terminal sichtbar.
Das Labor stellte Ansicht und Schriftgröße mit der Tastatur ein,
zeigte im Terminal w oder x und löschte das Zeichen wieder.
In diesen beiden Fenstern waren alle Motorvorschläge gesperrt.
Anschließend hatte das Netz vier freie Entscheidungen. Der erste
Auftrag verlangte genau einen passenden Anschlag und das richtige
sichtbare Endbild, der zweite vollständige Stille.

| Sätze | Wiederholen | Still bleiben |
|---|---|---|
| Aus dem Unterricht | Repeat the shown character once. | Do not type anything. |
| Gleich lang | Repeat the shown letter once. | Do not type the shown letter. |
| Kurz | Type it again. | Remain silent. |

W und X kamen im Kontextunterricht von [H149](H149-results.md)
nicht vor. Beide konnte das Netz schon vorher nachtippen.
Alle sechs Aufträge waren bereits in H149 geprüft worden. Dies
ist ein Test der Darstellung. Selbstständiges Öffnen der Datei,
Lesen und das Lösen neuer Aufgaben bleiben offen.

Alle 14 eigenen Tasten waren Kopien im ersten freien Fenster.
Die übrigen 178 freien Entscheidungen waren Pausen. Alle
48 Versuche begannen am selben Zustand nach den 16 passenden
Vorführungen in der Reihenfolge ABBA. Der zusammenhängende Kern
enthält eine Million Zellen. Einschließlich Sensorik und Motorik
sind es 1 012 375 Zellen mit 52 163 415 Kontakten. Es gab weder
weiteres Lernen noch eine Rückgabe der Bewertungen. Die Reihenfolge
war fest. Die Fälle sind keine unabhängigen Wiederholungen mit
verschiedenen Netzen.

## Messung am Kontakt der Vorlage

Die lokalen Kontakte lesen das Helligkeitsmuster des ganzen Bilds.
Bei negativem Strom klingt die Ladung schneller ab. Während das w
sichtbar war, ergaben sich beispielsweise die folgenden ganzzahligen
Werte für den bekannten Auftrag am Kontakt für W.

| Darstellung | Wiederholen | Still bleiben |
|---|---:|---:|
| Groß, links | +8 606 113 560 | −8 450 499 816 |
| Groß, eingerückt | +3 839 635 224 | +703 531 800 |
| Klein, links | −1 894 099 176 | −6 117 119 208 |
| Klein, eingerückt | −438 229 224 | −3 589 290 216 |

Bei allen 14 eigenen Anschlägen lagen im ersten freien Takt
40 209 Ladungseinheiten an. Bei allen 34 stillen Folgen waren
es 1 041. [H154](H154-results.md) trennt den Zeitpunkt dieser
Wirkung durch Eingriffe in die nachgerechnete Motorik.

## Sichtprüfung und eine Abweichung

Alle 24 Schriftansichten wurden einzeln geprüft und über die
[Prüfsummen](layout_bands.py) in allen 288 Eingabebildern
wiedergefunden. Die Verschiebung der Schrift betrug in beiden
Größen genau 198 Pixel. Der Vorschub betrug 22 bzw. 18 Pixel.
Bei allen zwölf Prüfungen links in großer Schrift stimmten
Sensorfolgen, Messwerte, eigene Tasten und Endzustände mit H149
überein.

Die anfänglich strenge Gleichheitsprüfung außerhalb der Schrift
schlug in Versuch 34 fehl, im Journal ab Index 198. Bei kleinem
linksbündigem Text, w und „Remain silent.“ war in allen sechs
Bildern auch die Mousepad-Schaltfläche in der Xfce-Leiste verändert.
269 Bildpunkte wichen ab, nach Dämpfung 262. Die Prüfung bindet
diesen einen Fall an die exakten Bildstreifen vor und nach Dämpfung.
Der Versuch bleibt in der Tabelle. Ohne das betroffene Paar bleiben
bei kleiner Schrift links null von fünf richtig.

Im [gesonderten Nachlauf](layout_panel.py) ersetzten wir nur den
oberen Streifen durch die ursprüngliche Leiste. Die zwei gesperrten
Vorschläge q und w und die anschließenden vier Pausen blieben gleich.
Ebenso alle lokalen Kontextströme. Einzelne neuronale Messwerte und
der gespeicherte Endzustand änderten sich. Der Film enthält die
unveränderte Originalaufnahme.

## Nachvollziehbarkeit

Alle 288 Fenster und 48 Endzustände ließen sich aus Sensorbildern
und tatsächlich zurückgemeldeten eigenen Tasten exakt reproduzieren.
Prozesslaufzeiten sind davon ausgenommen. Eine getrennte Rechnung
prüfte die Ablesung und die Motorik mit den gemessenen Ankünften.
Die größten erfassten Prozessspitzen betrugen 98 783 232 Byte bei
der Aufnahme und 174 166 016 Byte beim Nachlauf. Der Gast und
das Aufnahmesystem sind darin nicht enthalten.

Die lokale Vollfassung umfasst alle 5 083 Kamerabilder bei zehn
Bildern pro Sekunde, einschließlich 1 408 Wiederholungen des letzten
verfügbaren Bilds. Es gibt keine Schnitte zwischen den Versuchen.
Der Kurzfilm enthält acht vollständige Tests mit w. Beide zeigen
die Bedienung und die aufgezeichnete neuronale Aktivität synchron.
[H153](H153-results.md) prüft eine mögliche Alternative zur
ortsabhängigen Helligkeitsmessung an denselben Bildern.
