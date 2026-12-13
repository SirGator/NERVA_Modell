# H244 · Die Hemmung erklärt das Schweigen nur teilweise

[Plan](H244.md) · [Nachlauf](lookup_effect.py) · [Quellstand](https://github.com/SirGator/NERVA_Modell/tree/7f2bb7711fee8cf035302295b05b82dc0064347a/research/intrinsic) · [Lean](https://github.com/SirGator/NERVA_Math/blob/b599dcf3f46b5a450e3726548f753b18315b2647/research/validation/CheckGatedTolerance.lean)

**Zwei Eingriffe zusammen erlaubten drei passende erste
Tasten bei sichtbarer Liste. Dieselben Tasten erschienen
auch dann, wenn ausdrücklich das letzte Zeichen gefragt war.**
Eine größere Toleranz zusammen mit weniger Hemmung genügt
hier also nicht für eine auf den Auftrag abgestimmte Wahl.

## Erste freie Wahl im Nachlauf

Jede Zelle zeigt die Ausgaben in der Reihenfolge A, B, C, D.
Ein Strich bedeutet keine Taste, ↵ die Eingabetaste. Die
Spalte „ohne Bildruhe“ trennt nur die ältere räumliche
Hemmung von der Ausgabe. Alle übrigen Ruhewege bleiben
verbunden. „Acht“ bezeichnet die gemeinsame Toleranz der
beiden erregenden Vergleiche.

| Vorgeschichte und Frage | Original | Acht | Ohne Bildruhe | Beide |
|---|---|---|---|---|
| Eigene Anzeige, blue | a b c d | a b c d | a b c d | a b c d |
| Eigene Anzeige blue, Bildwechsel auf fern | h h h h | a b c h | h h h h | a b c h |
| Frisch, blue | – – – – | – – – – | a b c d | a b c d |
| Frisch, fern | – – – – | – – – – | ↵ ↵ ↵ ↵ | a b c ↵ |
| Frisch, Liste fehlt | ↵ ↵ ↵ ↵ | ↵ ↵ ↵ ↵ | ↵ ↵ ↵ ↵ | ↵ ↵ ↵ ↵ |
| Frisch, umformuliert | – – – – | – – – – | c c c c | c c c c |
| Frisch, letztes Zeichen | – – – – | – – – – | ↵ ↵ ↵ ↵ | a b c ↵ |

Nur die erste Zeile und die letzten vier Zeilen in der
Originalspalte sind tatsächliche Gastverläufe. Die anderen
Ergebnisse stammen aus Eingriffen an Kopien der Messungen.
Insbesondere hat NERVA in Zeile zwei zuerst die blue-Liste
gesehen. Der Wechsel zu fern im nächsten Bild ist künstlich.
Bei D steht in den fern-Bildern Desktop vor Dfern. Nur A
bis C erlauben den Vergleich neuer Endungen am gleichen Ort.

## Was an den Ausgängen ankommt

- Im frischen blue-Bild schlug der optische Weg schon ohne
  Toleranz den passenden Ausgang vor. Die ältere Bildruhe
  war gleichzeitig aktiv. Nach ihrer Abtrennung folgten
  14, 14, 15 und 14 Motorimpulse und die passenden Tasten.
- In den frischen fern-Bildern erlaubte erst die Toleranz
  acht drei Vorschläge. Mit Bildruhe folgten null Impulse.
  Ohne sie und mit der Toleranz folgten 14, 14, 15 und
  neun Impulse. Beim vierten Fall gab es keinen Vorschlag.
- Die Umformulierung erforderte für den passenden Kanal
  mindestens 881, 879, 879 und 888 Einheiten Toleranz.
  Die vier c nach dem Trennen der Hemmung entstanden
  ohne einen Vorschlag dieses Wegs. Der eine passende
  Treffer ist daher keine Trennung der vier Namen.

Für den normalen Wortlaut und die Frage nach dem letzten
Zeichen sind die Schwellen je Ausgang im ersten freien Schritt
**paarweise identisch**. Über die vier Anfangskanäle hinweg
beträgt die größte benötigte Schwelle neun. Die niedrigste
Schwelle für einen falschen Anfangskanal beträgt 126.
Das in Lean geprüfte Intervall ergibt damit 9 bis 125 für
genau einen passenden Anfangsvorschlag je Bild. Für A bis C
allein genügen 2 bis 131. Jede dieser Einstellungen löst
dieselben Vorschläge bei der Endfrage aus. Keiner der
beiden erforderlichen Endkanäle n und p ist in diesen
Bildern für den untersuchten Weg bereit. Die übrigen Wege
können die Bilder unterscheiden. So kamen bei den drei
gleichen Buchstabenwahlen zur Endfrage mit beiden Eingriffen
je zwölf Motorimpulse an. [H245](H245-results.md) prüft
den Informationsverlust im Bildweg.

## Umfang und Grenzen

28 Situationen mit je vier Einstellungen ergeben 112
Nachläufe bis zur ersten freien Wahl. Die 20 unveränderten
Originalsituationen und vier vorausgehenden Folgen von
je neun Schritten wurden exakt reproduziert. Das größte
gemessene Arbeitsspeichermaximum eines Beobachters war
234 094 592 Bytes. Grundlage sind die geprüften Gastaufnahmen
[H242](H242-results.md) und [H243](H243-results.md).
Es wurden keine neuen Tasten an einen Gast gesendet.
Die Eingriffe sind Diagnosewerkzeuge. Weder ein vollständiger
Lösungsverlauf noch eine neue erlernte Fähigkeit folgt daraus.

SHA-256 der lokalen Auswertung
`1415eb1c0286fd925eb4dc60c1e548108a07c80aea8390e94a87d87ab4e529ca`.
