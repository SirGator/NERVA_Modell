# Welches Zeichen kam zuerst?

**Die Zusatzregionen lösen einzelne Fragen zu bekannten Folgen.
Auf völlig neuen Paaren gelang noch kein vollständiger Wechsel.**
Ein gutes Ergebnis auf den bekannten Fällen reicht für diese
Aufgabe also nur bis zur Wiedererkennung geübter Kombinationen.

[Aufgaben](position.py) · [Offene Suche](position_search.py) ·
[Gespeicherte Antworten](results/position.json.gz) · [Unabhängige Auszählung](audit_position.py)

## Drei Bilder, ein motorischer Ausgang

Ein Versuch zeigt zwei Zeichen und eine Frage als drittes Bild.
Für eine der beiden Belegungen fragt das Bild `w` nach dem ersten,
`g` nach dem zweiten Zeichen. Für die andere ist die Bedeutung
vertauscht. Vier motorische Gruppen stehen für `i`, `m`, `c` und `x`.
Ihre Belegung wird je Start ausgewürfelt. Alle drei Bilder gehen als
je 24 Impulse durch dieselben 128 Elektroden. Die Zielgruppe wird
ausschließlich während der Übung angeregt.

Vier der sechs ungeordneten Paare werden in beiden Reihenfolgen mit
beiden Fragen und drei Bildansichten geübt. Zwei Paare bleiben samt
ihren Umkehrungen vollständig zurückgehalten. Bei ihnen tritt jedes
Zeichen gleich oft an jeder Position auf. Über sechs Starts kommt
jede der drei möglichen Aufteilungen zweimal vor.

In der Variante mit vorangestellter Frage sieht NERVA etwa
`w i m`, `g i m`, `w m i` und `g m i`. Ein vollständiger Fall verlangt
alle vier Antworten richtig. Ein Wechsel verlangt zusätzlich alle
vier richtigen Antworten unter der anderen Fragenbelegung.
Eine fehlende oder geteilte Höchstzahl motorischer Spikes ist ein
Fehler. Die Kontrolle mit einer festen Zielposition kann die
Frage ignorieren und zählt daher separat.

## Was leistet das System?

Auf den drei Übungsansichten gibt es je Variante 72 geübte und
36 zurückgehaltene Gruppen. Der Anteil richtiger Einzelantworten
bezieht sich auf jeweils acht Antworten je Gruppe.

| Aufbau und Frage | Geübt, einzeln | Geübt, alle acht | Neues Paar, einzeln | Neues Paar, alle acht |
|---|---:|---:|---:|---:|
| Eine Region, Frage am Ende | 60,42 % | 1/72 | 28,47 % | 0/36 |
| Zwei Hauptregionen und zwei weitere, Frage am Ende | 59,90 % | 2/72 | 20,49 % | 0/36 |
| Eine Region, Frage am Anfang | 59,72 % | 0/72 | 29,86 % | 0/36 |
| Zwei Hauptregionen und zwei weitere, Frage am Anfang | **72,05 %** | **8/72** | 27,78 % | 0/36 |
| Letzte Zeile, nur beim Abruf Frage ans Ende gesetzt | 20,66 % | 0/72 | 19,10 % | 0/36 |

Die ersten beiden Zeilen verwenden die Einstellungen `40-26`.
Mit vorangestellter Frage und Zusatzregionen sind auf geübten
Paaren 39/144 Vierergruppen vollständig richtig. Auf den
zurückgehaltenen Paaren ist es keine von 72. Mit neuen Ansichten
bleiben selbst für die geübten Paare nur 34,72 % Einzelantworten
und kein vollständiger Wechsel. Ohne Lernfreigabe sowie nach
Unterbrechung der Weiterleitung bleiben die motorischen Gruppen
in den entsprechenden Kontrollen stumm.

Die einfachere feste Vorgabe „immer das erste Zeichen“ erreicht bei
den Zusatzregionen auf zurückgehaltenen Paaren 45,14 % richtige
Einzelantworten. „Immer das zweite“ erreicht 32,64 %. Bei diesen
Kontrollen sind die beiden Zuordnungen identisch. Ihre doppelten
Treffer liefern keinen Beleg für die gelernte Bedeutung der Frage.

Die [offene Serie](position_search.py) untersucht 54 Einstellungen,
darunter auch zwei, vier und acht Hemisphären, mehrere Leitungszeiten
und zusätzliche Übungsdurchgänge. Von den 50 Einstellungen mit
wechselnder Frage erreicht keine einen vollständigen Wechsel
auf zurückgehaltenen Paaren. Diese Auswahl eignet sich zur
Weiterentwicklung. Sie liefert keine unabhängige Bestätigung
eines Vorteils der vorangestellten Frage.

## Nachrechnen

648 Simulationen auf sechs Starts von 29700 bis 29705 benötigen
mit vier Prozessen rund 376 s Wandzeit und 1.480 s CPU.
Der zweite Zählweg prüft 624 Kennzahlen auf 11.232 Gruppen
einschließlich der wiederholten Abfragen derselben Netze.

~~~sh
p=sensory_organization/results
python3 -B -m sensory_organization.position_search "$p/position.json.gz" > /tmp/position.jsonl
python3 -B -m sensory_organization.audit_position "$p/position.json.gz" /tmp/position.jsonl
~~~

Für eine eigene Serie den [Versuchsstand][native] kompilieren und
beim Aufruf von `position_search` einen neuen Archivpfad und
`--binary target/release/examples/sensory_organization --folder /tmp/nerva-position --jobs 4`
angeben. Die Vorserie läuft mit Abständen von 1,2 ms, sofern die
Variante den Abstand nicht ausdrücklich ändert.

[native]: https://github.com/SirGator/NERVA_Modell/tree/0358f104bf86b087af62afdffef0d4919e959e03/research/examples/sensory_organization
