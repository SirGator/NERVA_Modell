# Welche alten Eingänge erhalten bleiben

Auf 20 neuen Sensory-Graphen erreicht die [gemeinsame lokale Regel](https://github.com/SirGator/NERVA/blob/a86dd0b/src/development/local_pairing.rs)
**496 vollständig richtige Bilder von 960**. Bleiben die Gewichte
unverändert, sind es 381. Bei gleichmäßiger Abschwächung mit
identischer Gewichtssumme pro Empfänger und Vorzeichen sind es 450.
Die Regel erreicht die [beiden Vergleichskriterien](retention-protocol.md).
Das separate Qualitätsziel von 672 Bildern bleibt offen.

## Lernbedingung

Wie in der [Kontaktstudie](local.md) entstehen 32 neue Kontakte pro
Port, mit unverändertem Anfangsgewicht. Zusätzlich beobachten wir bei
jedem bisherigen Eingang zu einem Port, ob die Aktivität seiner Quelle
eine spätere Antwortänderung oder gleichzeitige Aktivität beim Symbol
erklären kann. Für erregende Quellen zählt positive, für hemmende
negative Korrelation. Der stärkere passende Zusammenhang bestimmt,
welcher Anteil des alten Gewichts erhalten bleibt. Keine Verbindung
wird anhand der Bild- oder Symbolidentität geschützt.

| Eingriff an alten Kontakten | Vollständig / 480 | Keine / 480 | Einzeltreffer / 1.920 |
|---|---:|---:|---:|
| Unverändert | 222 | 8 | 1.506 |
| Alle acht Ports auf null | 269 | 31 | 1.502 |
| Nur Ausgänge, Wurzel | 283 | 6 | 1.614 |
| Nur Ausgänge, linear | 280 | 8 | 1.610 |
| Nur Ausgänge, Quadrat | 271 | 9 | 1.577 |
| Alle, Wurzel | 292 | 7 | 1.618 |
| Alle, linear | 285 | 12 | 1.588 |
| Alle, Quadrat | 288 | 27 | 1.544 |

Die Wurzelvariante an allen acht Ports gewann die Auswahl mit
285 Punkten auf den zehn Entwicklungsgraphen. Der unveränderte
Vergleich reproduziert die 1.920 Entwicklungsantworten der zentrierten
Kontaktregel.

## Bestätigung auf neuen Graphen

| Bedingung | Vollständig / 960 | Keine / 960 | Einzelne Treffer / 3.840 |
|---|---:|---:|---:|
| Alte Gewichte unverändert | 381 | 17 | 2.869 |
| Gleichmäßig reduziert | 450 | 40 | 2.904 |
| Alle alten Eingänge der Ports auf null | 406 | 69 | 2.727 |
| Lokal erhalten | 496 | 28 | 3.037 |
| Ohne neue Kontakte | 0 | 956 | 4 |
| Neue Quellen zufällig | 0 | 809 | 182 |
| Unabhängige Benennung | 0 | 311 | 804 |
| Neue Erregung blockiert | 0 | 956 | 4 |
| Neue Hemmung blockiert | 495 | 24 | 3.058 |

Je Vergleich steigt die Punktzahl auf 15/20 Graphen. Der Gesamtgewinn
gegenüber unveränderten Gewichten ist 104, gegenüber gleichmäßiger
Abschwächung 58. Mit alter und neuer Hemmung sind 780 von 803
einzelnen Fehlern Verwechslungen überlappender Bildhälften.
Die neuen hemmenden Kontakte bringen hier genau ein zusätzliches
vollständig richtiges Bild und kosten 21 einzelne Treffer. Die
frühere Verbesserung durch ihre Anwesenheit lässt sich nach dieser
Konsolidierung nicht als verlässlicher Vorteil feststellen.

An den Ausgängen blieb bei alten erregenden Signalen aus anderen
Ports im Mittel eine Gewichtssumme von 0,263 pro Ausgang von
ursprünglich 0,286 erhalten. Bei anderen erregenden Eingängen
waren es 0,161 von 0,728, bei den hemmenden 0,037 von 0,186.
Die ursprünglichen Anatomien enthielten bereits gezielt gewählte
starke Verbindungen zwischen den Ports. Wir prüfen die Abschwächung
nach einer einzelnen Aufgabe. Der Erhalt zuvor gefestigter anderer
Fähigkeiten ist damit offen.

## Prüfung und Kosten

```sh
python3 -B research/token_ports/retention.py
python3 -B research/token_ports/retention.py --run /tmp/new-retention --jobs 5
```

Der Prüfer rekonstruiert aus [den Tabellen](retention) die lokalen
Gewichtsfaktoren und die jeweiligen Kontrollsummen pro Ziel und
Vorzeichen. Die Prozessläufe auf der CPU dauerten summiert 52,97 s
und 127,41 s bei maximal 17.548 und 35.448 KiB RSS je Prozess.
