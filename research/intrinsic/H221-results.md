# H221 · Eine andere Ansicht löst die Hemmung

[Plan](H221.md) · [Nachlauf](quiet_release.py) · [Tests](test_quiet_release.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/cffd851b3b6ec9edb37739f223802cd494ae622e/research/validation/CheckQuietIntervention.lean)

**Am Ende aller acht regulären Prüfungen von [H220](H220-results.md)
war weiterhin eine Taste möglich.** Beim unveränderten Ergebnisbild
verhinderte die gelernte Hemmung sie. Mit der Ausgangsansicht der
jeweils anderen Aufgabe endete die Hemmung und das Netz wählte
achtmal den passenden ersten Buchstaben. Der Versuch prüfte
genau eine weitere Entscheidung. Keine davon erreichte den Gast.

## Drei Nachläufe ab jedem gespeicherten Zustand

Am Ende des achten freien Fensters war bei allen acht Aufgaben
der Bildschirm unverändert und die Tastenkopie leer. Wir starteten
bei Takt 31 056 für jeden Zweig erneut mit dem vollständigen
Endzustand der jeweiligen Prüfung. Der erste und zweite Zweig
erhielten dieselben letzten Gastpixel und unterschieden sich
nur in der Weiterleitung der Hemmung im zusätzlichen Fenster.
Der dritte erhielt das archivierte Anfangsbild des jeweils
anderen Auftrags im Textpaar. Es gab keine gesperrte Vorschau.

| Eingabe und Verbindung | Hemmung aktiv | Erregende Relaisankünfte | Motorimpulse | Freie Wahl |
|---|---:|---:|---:|---|
| Ergebnis unverändert, regulär | 8/8 | 0 | 0 | Acht Pausen |
| Ergebnis unverändert, abgetrennt | 0/8 | 0 | 183 | Einmal v, siebenmal f |
| Anderer Auftrag und leeres Terminal, regulär | 0/8 | 64 | 2 394 | Viermal p, viermal l |

Die Eingänge aus dem Kern und die Signale vor der Motorik
stimmten beim unveränderten Bild in den ersten beiden Zweigen
taktweise überein. Das Entfernen des zusätzlichen Stroms machte
in jedem Fall eine Taste möglich. Hier unterdrückte die aktive
Verbindung also eine tatsächlich verfügbare Handlung. Ein
Gleichstand im Ausleser war in keinem dieser Nachläufe die
Ursache der Pause. Ob die unterdrückte Taste erwünscht war,
spielte für die Zellen keine Rolle.

Bei der anderen Ansicht feuerten in jedem Fall alle 29
Motorzellen. Der erste Buchstabe passte zum neuen Ziel.
Zugleich waren das Zielwort ausgetauscht und das vorherige
Ergebnis aus dem Terminal verschwunden. [H222](H222.md)
trennt diese beiden Einflüsse. Eine länger anhaltende
Handlungsfähigkeit, absichtliches Warten oder das Verständnis
der Aufgabe folgen aus diesem Test nicht.

## Wiederholung

Ab `research/` in der auf 8 GiB begrenzten Prozessgruppe ohne
Swap mit den vollständigen privaten H220-Aufnahmen und den
Endzuständen. Für die Ergebnisdatei einen neuen Namen verwenden.

```sh
python -B -m unittest intrinsic.test_quiet_release
python -B -m intrinsic.quiet_release "$INTR/H220" "$INTR/setup-H221/results.json"
```

Der höchste erfasste Prozessspeicher betrug 300 171 264 Bytes.
SHA-256 der Auswertung
`ca5cf453b147207fbc753da36ebe9d8a24446c01fcd84ebf1e63df446bbd90e5`.
