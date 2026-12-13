# H243 · Eine fehlende Liste wurde nicht selbst beschafft

[Versuchsplan](H243.md) · [Ablauf](lookup_study.py) · [Bildauswertung](lookup_score.py) · [Prüfung](lookup_audit.py)

**Keine der 16 Einzelfragen gelang.** Die acht erfolgreichen
Folgen aus [H242](H242-results.md) übertrugen sich unter den
neuen Bedingungen nicht. In H242 verlangte der erste Auftrag
die Anzeige der Liste ausdrücklich. Hier stand in der bereits
geöffneten Aufgabe.txt nur eine Frage. Die Endung der neu
angelegten Ordner war unbekannt. Das Netz erhielt in allen
16 Fällen denselben gespeicherten Zustand aus H242 und nach
der gesperrten Vorschau jeweils acht freie Schritte.

| Bedingung | Erstes sichtbares Ziel, je A bis D | Freie Tasten je Lauf | Vollständig gelöst |
|---|---|---|---:|
| Anfang, Liste liegt vor | a b c d | keine | 0/4 |
| Anfang, Liste fehlt | erst nach Abruf feststellbar | einmal Enter | 0/4 |
| Anfang, andere Formulierung | a b c d | keine | 0/4 |
| Letztes Zeichen, Liste liegt vor | n n n p | keine | 0/4 |

## Die Reihenfolge wich von der Planung ab

Ich hatte angenommen, dass auch Dfern ganz vorne steht.
Die erste Kontrolle brach an der Sortierung ab. In allen
drei sichtbaren D-Durchgängen steht Desktop vor Dfern.
Das bestätigt auch der Film in den Bildern 877, 2539 und
3383, gezählt ab null. Für die Bedingung ohne Liste lässt
sich diese Reihenfolge nur aus den Vergleichsläufen ableiten.
Das erste Zeichen bleibt d. Im letzten Versuch verlangt die
sichtbare Frage p, während der Plan n erwartete.

Der korrigierte Prüfer verlangt genau eine Einfügung und
vergleicht alle acht ursprünglichen Einträge in ihrer
vollständigen Reihenfolge. Er speichert die geplanten und
die aus der Anordnung folgenden Zielzeichen getrennt. Das
ändert keinen Treffer. **Bei A bis C gelangen 0/12**, bei
der abweichenden Anordnung 0/4. Die D-Gruppe kann keinen
gleichartigen Übertrag auf eine neue Endung am ersten Ort
belegen. Aufnahme, Plan und Netz blieben unverändert.

## Was die neuronalen Messungen zeigen

- Bei sichtbarer Liste war die Hemmung in allen 108 Schritten
  einschließlich Vorschau aktiv. Kein Motorimpuls erreichte
  die Ausgabe. Die zwölf sichtbaren Listen hatte das Labor
  über 36 gekennzeichnete Tastendrücke erzeugt. Diese
  Handlungen lagen vor der Übergabe.
- Ohne Liste entstand in jeder gesperrten Vorschau bei 273
  Motorimpulsen eine Wahl von w, die nicht gesendet wurde.
  In der ersten freien Entscheidung führten elf Motorimpulse
  zur Eingabetaste. Es folgte eine neue leere Eingabezeile,
  anschließend sieben Schritte ohne Motorimpuls. Es gab
  weder einen eigenen Aufruf der Liste noch eine Korrektur.
- In allen sechs Paarvergleichen der vier fehlenden Listen
  blieben die Sensoren, Tastenkopien und protokollierten
  Netzantworten über neun Schritte gleich. Keine der
  tatsächlich erreichten Ansichten verriet den Namen.
- Bei gleicher sichtbarer Liste änderte die Umformulierung
  11 104 Sensorpixel, der Wechsel von „first“ zu „last“
  9 107. Alle Unterschiede lagen in der Aufgabenzeile.
  Bei beiden Vergleichen änderten sich weder Relais noch
  Hemmungen noch gesendete Tasten. Das sagt nichts über
  die Gleichheit sämtlicher interner Zustände aus.

[Lean zur Einzelfrage](https://github.com/SirGator/NERVA_Math/blob/003e5eb6bc0857df6ac2e37fb26de5e01fea151f/research/validation/CheckSingleLookup.lean)
begrenzt eine blinde Antwort bei identischer Vorgeschichte
auf höchstens einen der vier verschiedenen Anfangsbuchstaben.
Die Aussage über vier gleiche Endzeichen dort gilt nur für
den Plan. [Lean zur tatsächlichen Reihenfolge](https://github.com/SirGator/NERVA_Math/blob/9828689c034ce37b0c56918afaae41680c2698b4/research/validation/CheckListingOrder.lean)
zeigt für die aufgezeichnete Anordnung höchstens 3/4 bei
konstanter Endantwort und höchstens 4/8 bei gleicher Antwort
je Ordner über beide Zielpositionen. Beide Grenzen sind
erreichbar. Sie messen keine Fähigkeit des Netzes.

[H244](H244.md) prüft getrennt die Vorgeschichte und die
Hemmung. [H245](H245.md) untersucht, welche Bildunterschiede
die Auslese im Vorhersageweg verliert.

## Nachvollziehbarkeit

[Quellstand der Nachprüfung](https://github.com/SirGator/NERVA_Modell/tree/74265491f33c09b8dd0e8acb76f7d4aba096a16d/research/intrinsic).
Alle 144 Fenster und 16 Endzustände wurden exakt reproduziert.
Die ununterbrochene Aufnahme umfasst 3 396 Bilder in 339,6 s,
davon 125 Wiederholungen. Die Prüfung umfasst die 144
Aufgabenbilder, die Vor- und Nachansichten der Aktionen und
590 Kameravergleiche mit höchstens neun Helligkeitsstufen
Abweichung. Film und Messdaten bleiben lokal.

| Datei | SHA-256 |
|---|---|
| Versuch | `042dceefd1bb7c231b34b7ee402ca82dd9cedcd36b425628dd129f9fbf281347` |
| Messverlauf | `fb54be01f8bed68b411801dc101763a87fb1d1fe588fd60d3411faa8ab1ea32c` |
| Gastfilm | `fcae3f5128503cd9e1b65aec3c47d7a3beb19d4d07d61e6948294fe9e36802f4` |
| Prüfung | `486314b6291a6ae94758ffee89de102d7562c708d9cab6a95179781c804cdcdc` |
