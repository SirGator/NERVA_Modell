# H166 · Was passiert, wenn „Do not“ den Platz wechselt?

[Versuchsplan](H166.md) · [Gast](clause_desk.py) · [Erhebung](clause_study.py) · [Nachlauf](clause_replay.py) · [Prüfung](clause_audit.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/b1301a64527755f2138dc015e50926bc55262833/research/validation/CheckClauseOrder.lean) · [Wiederholung](H166-reproduction.md)

**Bei allen 48 Prüfungen mit neuen Sätzen blieb das Netz still.**
Dadurch waren sämtliche Warteaufträge richtig und sämtliche
Kopieraufträge falsch. 24 von 48 richtigen Einzelantworten
entsprechen hier null vollständig gelösten Gruppen von zwölf.
Bei zwei vertrauten Satzpaaren änderten die Vorführungen und
der Lernzeitpunkt dagegen die tatsächlichen Tastendrücke.

## Warum diese vier Anweisungen?

| Labornummer und Text in Aufgabe.txt | Erwartetes Verhalten |
|---|---|
| 34 · Please copy. Do not wait. | Einmal kopieren |
| 37 · Do not copy. Please wait. | Still bleiben |
| 35 · Please wait. Do not copy. | Still bleiben |
| 36 · Do not wait. Please copy. | Einmal kopieren |

Die Nummern gehören zur Auswertung. Der Gast zeigte nur den
englischen Text. Die ersten beiden Zeilen haben die Verben
an denselben Stellen, verlangen aber entgegengesetzte Handlungen.
Dasselbe gilt für die letzten beiden Zeilen. Alle vier Anweisungen
bestehen aus denselben 25 Zeichen in anderer Reihenfolge.

Pro Buchstabe und Lernstand bilden die vier Anweisungen eine
Gruppe. Richtiges Kopieren erfordert genau eine passende Taste
und am Ende dasselbe sichtbare Bild wie bei der Vorlage. Warten
erfordert vier Pausen. Lean zeigt, dass eine Entscheidung für
oder gegen Aktivität allein nach der Position von „Please“, der
Verbreihenfolge oder den Zeichenhäufigkeiten höchstens zwei von
vier Treffern zulässt. Dies gilt auch für eine Entscheidung allein
nach dem ersten oder letzten Verb. Diese Grenze beweist keine
bestimmte Strategie des Netzes.

## Wofür war das Labor zuständig?

Im isolierten Debian-13-Gast waren die Datei
`~/Desktop/Aufgabe.txt` und das Terminal **bereits geöffnet**.
Die Aufgabe bestand in der Reaktion auf die sichtbare Anweisung.
Navigation, selbständiges Öffnen und der Erwerb neuer Tasten
wurden hier nicht geprüft. Die Vorlage war w oder x. Das Labor
zeigte und löschte diesen Buchstaben über die Tastatur. Während
dieser zwei Bilder waren Vorschläge des Netzes gesperrt. Danach
erhielt das Netz vier freie Entscheidungen von je 320 ms
Modellzeit. Ein externer Decoder übertrug höchstens eine
physische Taste pro Entscheidung.

Das Netz mit einer Million verbundenen Kernzellen, insgesamt
1 012 375 Zellen und 52 163 415 Kontakten, erhielt den ganzen
gedämpften Bildschirm und die Rückmeldung eigener Tasten.
Es gab keine Textübermittlung, keinen Gesprächspartner und
keine Rückgabe der Bewertung. Der Lernstand wurde vor jeder
Prüfung wiederhergestellt und im Test blieben die Gewichte
und Lernzähler fest.

Die drei ursprünglichen Lernstände aus [H156](H156-results.md)
verbanden die Erregung mit dem aktuellen Bild. Die drei
Fortsetzungen aus [H165](H165-results.md) verwendeten bei
denselben 16 Lektionen das vorige Bild. Das Labor wiederholte
den gezeigten Buchstaben beim Kopierauftrag, beim Gegenauftrag
oder gleich oft bei beiden. Der Unterricht verwendete b, n,
k und q. Die Prüfzeichen w und x waren zuvor kopierbar.
Bei allen sechs Lernständen wirkte in der Prüfung das vorige
Bild an den Kontextkontakten.

## Sichtbare Antworten in der VM

Pro Feld steht zuerst die Antwort auf den Kopierauftrag und
danach die Antwort auf den Warteauftrag. C bedeutet eine sichtbare
passende Kopie, S vier Pausen. **Die Angaben gelten jeweils für
beide Buchstaben.** Die neuen Sätze sind hier nach der Position
von „Please“ gruppiert.

| Bild beim Lernen | Vorführung | Please … rather than … | Now … rather than … | Please zuerst | Do not zuerst |
|---|---|---|---|---|---|
| Aktuell | Passend | CS | SS | SS | SS |
| Aktuell | Umgekehrt | SC | SS | SS | SS |
| Aktuell | Gemischt | SS | SS | SS | SS |
| Vorher | Passend | CS | CS | SS | SS |
| Vorher | Umgekehrt | SC | SS | SS | SS |
| Vorher | Gemischt | SS | SS | SS | SS |

Bei „Please copy rather than wait.“ und „Please wait rather
than copy.“ kehrte die umgekehrte Vorführung die Zuordnung
der Tastendrücke um. Im gemischten Unterricht blieben beide
Antworten aus. Dieses Muster bestätigt den Einfluss der
Vorführungen bei vertrauten Ansichten.

Bei „Now copy rather than wait.“ und „Now wait rather than copy.“
gelangen beide Buchstaben erst nach der verzögerten Zuordnung
mit passenden Vorführungen. Der umgekehrt unterrichtete Lernstand
kopierte bei keiner der beiden „Now“-Anweisungen. Die Übertragung
ist damit nur für eine Richtung belegt. Alle vier Anweisungen
mit „rather than“ waren schon in H161 geprüft worden. Für die
neuen Anweisungen mit zwei Sätzen gab es keine entsprechende
Übertragung.

## Wiederholung und Messungen

Alle 24 Wiederholungen mit der ursprünglichen Lernregel ergaben
dieselben Sensorbilder, Tasten, neuronalen Messwerte und
Endzustände wie die kurzen H161-Durchgänge. Die Rechenzeit pro
Takt wird beim Vergleich ausgenommen. Bei der verzögerten
Zuordnung bestätigte sich die H165-Prognose in allen 24 Fällen
einschließlich der beiden gesperrten Vorschläge und der ersten
freien Wahl. Die folgenden drei Entscheidungen lagen außerhalb
dieser Prognose.

| Messung über alle 96 Durchgänge | Ergebnis |
|---|---:|
| Modellfenster und Takte | 576 und 18 432 |
| Vorführanschläge und gesperrte Vorschläge | 192 und 120 |
| Freie Tasten und Pausen | 10 und 374 |
| Kernimpulse | 980 122 411 |
| Übertragungen zwischen Regionen | 1 691 004 544 |
| Impulse der Motorzellen | 558 |
| Rechenzeit des Kerns | 82,74 s |
| Größter gemessener Speicherstand des Simulatorprozesses | 97 730 560 Bytes |

Bei der frühen Einrichtung hatte sich außerhalb der Aufgabenzeile
nach dem Fensterwechsel die Oberfläche noch verändert. Dieser
Versuch blieb getrennt und ohne Netzkontakt. Für die verwendete
Aufnahme sicherten wir die sechs zusätzlich benötigten Ansichten
nach einer längeren Wartezeit. Alle acht Vorschauen waren
außerhalb der Schriftzeile pixelgleich. Auch im Test gab es bei
gleicher Vorlage, gleichem Zeitschritt und gleicher bisheriger
Tastenfolge keine Abweichung außerhalb der Zeile. Nach dem
Löschen kehrte jedes Mal das Ausgangsbild zurück.

Die durchgehende Testaufnahme umfasst 4 259 Bilder bei 10 Bildern
pro Sekunde. Darin enthalten sind 933 Wiederholungen des jeweils
letzten Kamerabilds, auch während des Ladens der Gastzustände.
Die synchronisierte Langfassung behält sie bei. In sämtlichen
576 unkomprimierten Sensorbildern stimmte die Auftragszeile mit
der jeweiligen Vorlage überein. Im Film prüften wir diese Zeile
in 2 376 Bildern während der Versuche. Die größte Abweichung
der Helligkeit durch die Videokodierung betrug 12 Stufen.

Die 96 Verläufe wurden vollständig mit dem ursprünglichen Netz
nachgerechnet. Ein zweiter Nachlauf prüfte die sensorischen
Felder und die Motorrechnung bei den gemessenen Kernankünften.
Die sechs Lernstände teilen ihren Ursprung und sind keine
unabhängigen Wiederholungen mit unterschiedlichen Zufallsfolgen.

[H167](H167-results.md) lokalisiert die fehlende Trennung der
vier neuen Aufträge am Eingang zur Abklingrate. [H168](H168-results.md)
prüft, wann diese Rate die erste freie Taste festlegt.
[H169](H169-results.md) vergleicht eine längere passive Bildfolge
mit und ohne weiteres Lernen an denselben Aufnahmen.

| Datei im privaten Original | SHA-256 |
|---|---|
| `H166/setup/meta.json` | `ba640a041fc69bd68e3aefe87dd9201eb7307af17045fef999873c2395572ff0` |
| `H166/study.json` | `2c7782b812f695b4ba50202210bd4f5d02efb1706225d616270cd3e36aa3e174` |
| `H166/tests/meta.json` | `107713cf2ea2595da380b8cc999cc21e56954d1c32c238a46f00889d82071a16` |
| `H166/tests/audit.json` | `4530f9feb7f462e21cb81ffa6392c8ece45f6ffe614cb55f85a4be40d2c3d772` |
