# H259 · Zwei Nachbarpixel trennen die Pause von der erneuten Taste

[Plan](H259.md) · [Berechnung und Tests](https://github.com/SirGator/NERVA_Modell/tree/b891f1bd70e422ba857fc9c0c13c5bcf8b9ab500/research/intrinsic) · [Lean zum zusätzlichen Kontext](https://github.com/SirGator/NERVA_Math/blob/1c47e19190d1956ce4cdbaeb041e1d4d3e8fbdd8/research/validation/CheckContactContext.lean)

**Auf den 30 Bildern nach einer passenden ersten Taste blieb mit
zwei zusätzlichen Bildpunkten links und rechts jeder wechselnden
Stelle allein der Ruhekontakt aktiv.** Das gilt für beide
untersuchten Einteilungen. Bei drei zusätzlichen Punkten
beiderseits fand der Vergleich überhaupt keine Vorlage mehr.
Die konkrete Wirkung auf Motorimpulse und Tastendrücke ist offen.

## Grundlage

Die Untersuchung entstand nach den im Gast beobachteten Fehlern
[H257](H257-results.md). Sie ist eine nachträgliche Rechnung
ohne Änderung des Beobachters. Wir untersuchten 470 Eingaben
aus vier Aufzeichnungen, darunter 75 verschiedene Sensorbilder.
Das Netz war jeweils beim H248-Lernstand gestartet. Die
Vorgeschichte, die tatsächlich sichtbare erste Frage und das Bild
unmittelbar nach einer richtigen ersten Taste wurden getrennt
ausgewertet. Die Zuordnung der zusätzlichen Nachbarstellen
verwendet die ganze gespeicherte Binäransicht.

| Quelle | Fenster vor der Frage | Erste Fragebilder | Direkt nach passender erster Taste |
|---|---:|---:|---:|
| [H249 verbunden](H249-results.md) | 72 | 8 | 8 |
| [H252 gültige Wiederholung](H252-results.md) | 72 | 8 | 4 |
| [H255](H255-results.md) | 144 | 16 | 12 |
| [H257](H257-results.md) | 108 | 12 | 6 |
| Insgesamt | 396 | 44 | 30 |

Die 44 Fragen enthalten 36 verschiedene Eingaben, die 30
Folgebilder 26. Kein Vergleich erzeugte auf einem der 396
früheren Bilder einen Vorschlag. Bei drei Gruppen ohne
Erweiterung stimmten alle Vorlagen und Versätze auf den
verwendeten H255- und H257-Bildern mit dem Gastprotokoll überein.

## Alle abweichenden Ergebnisse

Drei Gruppen entstehen bei einer Mindestlücke von 128 Pixeln.
Vier Gruppen entstehen bei 32 Pixeln. Dann dürfen sich das
Namensende und die Eingabezeile unabhängig voneinander bewegen.
Die Breite zählt Pixel je angegebener Seite. Die vier mittleren
Spalten betreffen die 44 Fragen. „Mehrere“ zählt verschiedene
Ausgänge, auch wenn einer davon richtig ist. Bei den 30
Folgebildern nennen wir die Zahl ausschließlicher Ruhevorschläge.

| Gruppen | Seite und Breite | Nur richtig | Mehrere | Nur falsch | Kein Treffer | Nur Ruhe danach |
|---:|---|---:|---:|---:|---:|---:|
| 3 | Ohne, links 1, rechts 1–2, beidseits 1 | 34 | 0 | 2 | 8 | 24 |
| 3 | Links 2–12, beidseits 2 | 34 | 0 | 2 | 8 | 30 |
| 4 | Ohne, links 1, rechts 1–2, beidseits 1 | 38 | 2 | 0 | 4 | 0 |
| 4 | Links 2–3, beidseits 2 | 38 | 2 | 0 | 4 | 30 |
| 4 | Links 4 | 38 | 1 | 1 | 4 | 30 |
| 4 | Links 5–12 | 34 | 0 | 2 | 8 | 30 |
| Beide | Links 13–16, rechts 3–16, beidseits 3–16 | 0 | 0 | 0 | 44 | 0 |

Ohne Zusatzstellen waren bei vier Gruppen alle 30 Folgebilder
mehrdeutig und bei drei Gruppen sechs. Bei den größten Breiten
fehlten auch alle Ruhevorlagen. Das Verschwinden einer Konkurrenz
ist deshalb nur zusammen mit dem Erhalt des passenden Ausgangs
aussagekräftig.

## Welcher zusätzliche Bildpunkt etwas ändert

Am Beispiel Brinxx und Ymint in H257, Durchgang 0, bleibt
in Fenster 10 am ursprünglichen Ort der Ruhekontakt 11 erhalten.
Der Konkurrent 10 findet bei vier Gruppen die Eingabezeile
zehn Pixel weiter rechts. Zwei zusätzlich nach links
einbezogene Pixel pro Stelle schließen ihn aus. In dieser
äußersten Spalte unterscheiden sich zwei Werte, der erste bei
x = 379 und y = 327 in der Vorlage. Drei Stellen nach rechts
erreichen in der Gruppe des letzten Ordners die Koordinate
x = 652, y = 316. Dort widerspricht ein Wert den Vorlagen 10
und 11. Die Koordinaten beginnen bei null. Diese Einzelprüfung
verwendet die ursprünglichen Binärbilder.

Die vier beweglichen Gruppen mit beidseits zwei Punkten liefern
in H257 bei zehn der zwölf ersten Fragen allein das Sollzeichen.
Bei der Endfrage zu Brinxy und Brinyx erscheinen x und y
gemeinsam. Das System könnte an beiden Stellen dasselbe lokale
Muster wiederfinden. Welches das Ende ist, bleibt ungeklärt.
Die vier ungelösten Fragen ohne Vorschlag stammen aus H255
mit 66 Pixeln Verschiebung. Die übrigen 28 ersten Fragen der
älteren und kürzeren Listen haben einen eindeutigen richtigen
Vorschlag. Die vier Gruppen sind eine andere Aufteilung als
im Gast. Die Verbesserung von 34 auf 38 ist der Gruppentrennung
zuzuordnen. Die zusätzlichen zwei Pixel beseitigen dagegen
die Konkurrenz in den Folgebildern.

## Beweisgrenze und Kontrolle

Lean zeigt bei fester Teilung, dass die neuen zulässigen Lagen
genau der Schnittmenge der bisherigen Lagen mit denen der
Zusatzstellen entsprechen. Zusätzliche Stellen können einen
Treffer verhindern. Sie können bei unveränderter Gruppierung
keine fehlende Vorlage hinzufügen. Pro Gruppe muss für eine
beidseitige Erweiterung dieselbe Lage beide Seiten erfüllen.
Ein fester Leser identischer Zustände kann zwei verschiedene
geforderte Ausgänge eines Paares nicht gleichzeitig liefern.

Die Rechnung prüfte alle 102 Kombinationen aus Teilung, Richtung
und Breite. Vier Tests einschließlich eines erschöpfenden
Vergleichs der Versätze bei kleinen Zufallsbildern bestanden.
Eine zweite Rechnung erzeugte die vollständigen erweiterten
Stellenmengen explizit und verglich sie ohne die Abkürzung
über die maximale passende Breite je Versatz. Auf 75 verschiedenen Bildern stimmten
alle 600 Vorlagenmengen überein. Das umfasst beide Teilungen
bei beidseitiger Breite zwei und drei sowie bei einseitiger
Breite zwei links und rechts.

Die Auswahl erfolgte auf bekannten Bildern. Vor einer Aussage
über Verbesserungen sind neue Gastversuche mit ungeübten
Zeichenumgebungen, Positionswechseln und vollständiger
Tastenprüfung erforderlich.

Ab research mit den privaten Archiven und freiem Ziel H259.

```sh
python -B -m unittest intrinsic.test_contact_context
OPENBLAS_NUM_THREADS=1 python -B -m intrinsic.contact_context "$INTR"
```

Der lokale Nachweis H259/results.json hat SHA-256
`36ac3c39f3005350a592fe7d3a99404ee1c14ddba08a57b77c549eea334d4d0c`.
