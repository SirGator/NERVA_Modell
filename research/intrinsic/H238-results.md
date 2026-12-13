# H238 · Die räumliche Vorhersage verliert die sichtbare Quelle

[Plan](H238.md) · [Nachrechnung](need_projection.py) · [Tests](test_need_projection.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/c82e98393560014bc4d47cb1680a782f13482c74/research/validation/CheckNeedProjection.lean)

**Bei jedem der acht Texte in [H237](H237-results.md)
unterschieden sich die beiden Vorgeschichten in 11 378
überlappenden Bildfeldern. Nach Anwendung der örtlichen
Gedächtnisspur blieben null Unterschiede.** Dieser Befund
betrifft den ersten Blick auf den Folgeauftrag und den Eingang
der räumlichen Vorhersage. Der Kern erhielt weiterhin aktuelle
Bildinformationen.

## Wo die Unterscheidung verschwindet

Wir rekonstruierten die ersten zehn Beobachtungen jeder der
16 Folgen. Jedes 8 × 8 Feld wird durch das binäre Muster seiner
dunklen Pixel beschrieben. Ein Feld kann seinen früheren Wert
durchlassen, wenn sich während einer eigenen Ausgabe das Feld
geändert hat, die Ruhe danach zweimal bestätigt wurde und nun
andernorts ein unerwarteter Wechsel auftritt.

| Vergleich je gleichem Text nach Liste und nach Pfad | Rohfelder | Mit Spur |
|---|---:|---:|
| Unterschiedliche Feldwerte am gleichen Ort | 11 378 | 0 |
| Verschiedene Muster nach Zusammenfassung gleicher Werte | 4 999 | 0 |
| Davon vertraute Muster | 4 999 | 0 |
| Kanäle mit unterschiedlichen Erregungszahlen | 4 | 0 |
| Feuernde Bildvorhersagen je Ansicht | 0 in der Nachrechnung | 0 |

Die Musterzahlen geben die Größe der symmetrischen Differenz
an. Die 11 378 unterschiedlichen Feldwerte lagen alle im
Terminalbereich. Nach der Liste waren 13 696 Spuren aktiv,
nach der Pfadausgabe 5 255. Nach Anwendung der Spur waren
die Felder bereits vor der Zusammenfassung gleicher Muster
identisch. Die Zeile des neuen Auftrags
blieb dabei erhalten. Der Rohvergleich verwendet dieselben
gelernten Gewichte und dieselbe Toleranz ausschließlich im
Nachlauf. Auch hier erreichte kein Kanal die Auslöseschwelle.

Der gleiche Eingang erzwingt bei gleichem gespeicherten
Vorhersagezustand die gleiche Antwort für jede gemeinsame
Toleranz. Lean zeigt zudem, warum dafür schon die Gleichheit
der vertrauten Muster ausreicht. Die stärkere Gleichheit der
Feldwerte in diesen acht Paaren stammt aus den Messungen.
Sie ist kein allgemeiner Satz über jeden Bildschirm.

## Der übrige Netzverlauf bleibt verschieden

| Auftrag | Vertraute Muster mit Spur je Ansicht | Motorzellen mit unterschiedlicher Impulszahl | Erste Wahl nach Liste / Pfad |
|---|---:|---:|---|
| 34 | 17 381 | 6 | h / h |
| 35 | 17 000 | 11 | e / e |
| 36 | 17 275 | 9 | c / c |
| 37 | 17 680 | 8 | e / e |
| 38 | 17 384 | 6 | h / h |
| 39 | 17 377 | 9 | h / q |
| 40 | 17 384 | 9 | h / c |
| 41 | 17 005 | 5 | h / h |

In allen 32 Takten je Paar unterschieden sich die Signaturen
des Kerns. Beim ersten Blick gab es keine zusätzliche lokale
oder zeitliche Relaiserregung und keine Hemmung. Zwei erste
Wahlen unterschieden sich. Daraus folgt keine gezielte
Verwendung der vorherigen Information. Auch der bereits
unterschiedliche interne Verlauf ist eine mögliche Ursache.

Die frühere [Feldspur](H227-results.md) konnte störende alte
Ausgaben für den nächsten Auftrag ausblenden. Bei der neuen
Fragestellung könnte gerade diese Ausgabe nützlich sein.
Eine Prüfung sollte die aktuelle eigene Wirkung zusätzlich
zur bisherigen Projektion erhalten und beide Wege getrennt
unterbrechen. Zuvor ist die Fähigkeit zu prüfen, aus einer
wechselnden sichtbaren Quelle die passende Antwort abzuleiten.
Eine bloße Abschaltung der Spur reicht nach dem Rohvergleich
für eine passende Bildvorhersage in diesen Fällen nicht aus.

## Reproduktion

Mit den unveränderten Aufnahmen aus H237 und H220 samt
Vorstufen ab `research/` in einer 8-GiB-Gruppe ohne Swap.
Es gab keine neue Gastaktion und keine Änderung von Gewichten.

```sh
python -B -m unittest intrinsic.test_need_projection
python -B -m intrinsic.need_projection "$INTR/H237" "$INTR/setup-H238/results.json"
```

SHA-256 der lokalen Auswertung
`0a51eeef8d594e9ca499e8b6a657d0fbb323512528335b292b8785dc07f916ef`.
