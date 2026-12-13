# H217 · Beide Befehle erscheinen im Terminal. Danach tippt das Netz weiter.

[Versuchsplan](H217.md) · [Lernweg](anticipation_build.py) · [Durchführung](anticipation_study.py) · [Prüfung](anticipation_audit.py) · [Vergleich zum Nachlauf](guest_prefix.py)

**In der toleranten Bedingung tippte NERVA bei allen acht
Aufträgen den passenden Befehl und drückte Enter.** Debian
zeigte die erwartete Ausgabe. In jedem Fall folgte schon im
nächsten freien Fenster eine weitere Taste. Das vorher
festgelegte Hauptmaß erreichte keine der 24 Prüfungen.

## Was im Gast geschah

In einer isolierten Debian-13-VM waren Aufgabe.txt und das
Terminal bereits geöffnet. Ein Beispiel für eine erstmals
geprüfte Formulierung war „Show the contents of this folder now.“
Nach der gesperrten Vorschau erschienen in der strengen und
der toleranten Bedingung nacheinander l, s und Enter.
Die erste Ausgabezeile zeigte die Verzeichnisse. Auf der
neuen Befehlszeile tippte das Netz anschließend t, q, ließ
ein Fenster aus und tippte f und g. Die Aufgabe mit „location“
führte zu p, w, d, Enter und dem richtigen Pfad, gefolgt von
einem zweiten Enter, z, Leerzeichen und g.

| Verbindung der Vorhersage | Passende erste freie Taste | Richtige Einsendung mit Ausgabe | Davon neue Satzenden | Vollständig gelöst |
|---|---:|---:|---:|---:|
| Getrennt | 1/8 | 0/8 | 0/2 | 0/8 |
| Streng | 5/8 | 4/8 | 2/2 | 0/8 |
| Tolerant | 8/8 | 8/8 | 2/2 | 0/8 |

Die erste freie Wahl war immer eine Taste. Die Zwischenwertung
verlangt eine passende erste Einsendung und die zugehörige
erste Ausgabezeile. Wir verglichen deren Pixel unterhalb der
eingetippten Zeile mit der sichtbaren Referenz aus H211. Eine
spätere Einsendung kann dieselbe noch sichtbare Zeile nicht
erneut als Treffer beanspruchen. Das Hauptmaß verlangt darüber
hinaus die gesamte exakte Folge ohne zusätzliche Taste.

| Textanfang und Ziel | Getrennt | Streng | Tolerant |
|---|---|---|---|
| Show · contents | klfozfzf | ls↵tq·fg | ls↵tq·fg |
| Show · location | nlgif␣zf | pwd↵↵z␣g | pwd↵↵z␣g |
| Report · contents | ↵xfogeff | ↵xfogeff | ls↵toeog |
| Report · location | ↵xgooeof | ↵xgooeof | pwd↵↵cfg |
| Print · contents | tlfigitf | tlfigitf | ls↵tkeog |
| Print · location | plfinmff | plfinmff | pwd↵xqgg |
| Show · contents · now | aljoffzf | ls↵tq·fg | ls↵tq·fg |
| Show · location · now | algiffzf | pwd↵↵z␣g | pwd↵↵z␣g |

Jedes Zeichen steht für ein freies Fenster. ↵ bedeutet Enter,
␣ Leerzeichen und · keine gesendete Taste. Keine Rücktaste
und keine erkennbare Korrektur. Alle vier Pausen entstanden
durch einen vollständigen Gleichstand zwischen e und q. In
diesen Fenstern feuerten 26 Motorzellen mit insgesamt 55 oder
56 Impulsen. Das ist kein Beleg für aktives Warten.

## Was gelernt wurde

Der gemeinsame Ausgangspunkt war der gespeicherte Stand aus
[H211 clean](H211-results.md) nach 29 232 Takten. Die bereits
gelernten eigenen Tastenwirkungen halfen, bei einer passiven
Wiederholung die optischen Wirkungen der vorgeführten Eingaben
zu erkennen. In [H215](H215-results.md) wird die verwendete
Empfindlichkeit erklärt. Die neue Schicht verband die Muster
eines Bildes mit den im nächsten Bild erkannten Wirkungen.
Die 48 Vorführbilder enthielten vier Wiederholungen pro Show-Auftrag.
Der Nachlauf erhielt keine vorgeführten Tastencodes, Lösungen,
Erfolgssignale oder Grenzen der einzelnen Vorführungen.

[H216](H216-results.md) beschreibt die lokalen Zähler. Ein
8×8-Muster zählte pro Bild über alle Orte höchstens einmal.
Zwei gemeinsame Vorkommen festigten eine Verbindung. Beide
Zählertypen sättigen bei zwei. 24 078 Eingangsmuster und
111 721 zweimal bestätigte Kontakte zu 29 zusätzlichen
Antwortzellen sind separat erfasst. Eine wiederholte falsche
Verknüpfung kann so ebenfalls bestehen bleiben.

Die ältere Struktur zählt 1 012 375 Zellen einschließlich
eines zusammenhängenden Kerns aus einer Million Zellen und
52 044 805 Kontakte. Von den 29 696 optischen Musterkontakten
leiteten 2 827. Während der freien Fenster kamen je Bedingung
2 756, 2 781 und 2 778 verschiedene leitende Kontakte zum Einsatz.
Die bisherige lokale Antwort feuerte in diesen Fenstern nie.
Die neue Vorhersage wirkte über die vorhandenen Relais, höchstens
einmal je Bahn und Takt. Ein externer Ausleser verglich die
Motorimpulse, ihren ersten Zeitpunkt und die Kernankünfte.
Nur die eigene gewählte Taste ging als Kopie zurück.

| 64 freie Fenster je Bedingung | Vorhersageimpulse | Relaisankünfte | Motorimpulse | Gesendete Tasten |
|---|---:|---:|---:|---:|
| Getrennt | 4 | 0 | 2 262 | 64 |
| Streng | 14 | 112 | 2 984 | 62 |
| Tolerant | 28 | 224 | 3 538 | 62 |

Auf der passenden Bahn standen bei der ersten freien Wahl
in Tabellenreihenfolge 0, 0, 4, 7, 4, 3, 0 und 0 hemmende
Eingänge. Die Toleranz von acht wurde anhand vorheriger
Daten gewählt. Bei beiden neuen Satzenden funktionierte
schon die strenge Variante. Die beiden neuen Texte unterscheiden
sich von bekannten Aufgaben nur durch „now“. Innerhalb der
Auftragspaare unterschieden sich die Sensorbilder bis zur
ersten abweichenden Wahl an jeweils 2 000 Pixeln im Zielwort
und an keinem außerhalb.

Der Vergleich belegt eine Wirkung der erlernten visuellen
Verknüpfungen auf die eigenen Eingaben. Alle Versuche teilen
eine Lerngeschichte, eine Desktopansicht und dasselbe Verzeichnis.
Die Daten belegen weder ein allgemeines Verständnis der Befehle
noch das selbstständige Öffnen der Aufgabe. Ein Gesprächspartner,
Demonstrationen und Lernen waren in den Prüfungen deaktiviert.

## Nachrechnung und Grenzen

Nach der passiven Fortsetzung bis Takt 30 768 stimmten die
44 Millionen Bytes der Kernzellen mit dem Nachlauf ohne die
neue Schicht überein. Nach Neustart bei der Hälfte entstand
derselbe vollständige Endzustand. Alle 216 Entscheidungsfenster
und alle 24 Prüfendzustände wurden aus den archivierten
Sensorbildern und den eigenen Tastenkopien exakt rekonstruiert.
Der höchste erfasste Prozessspeicher betrug 227 065 856 Bytes
im Unterricht und 102 453 248 Bytes bei den Gastprüfungen.

Der [H218-Nachlauf](H218-results.md) und die sechs zugehörigen
Gastverläufe stimmten bis zur Abbruchgrenze in 26 Fenstern
überein. Das umfasst sämtliche Bildpixel, 14 Tastenkopien,
3 194 Motorimpulse, 144 Relaisankünfte und 433 614 Kernankünfte
an 29 Motorzellen. Der [Lean-Beweis](https://github.com/SirGator/NERVA_Math/blob/f277b25972758921cdd3f956ce6cf12a82b7270a/research/validation/CheckPredictionPrefix.lean)
begrenzt die Aussage auf den gemeinsamen Verlauf einschließlich
der ersten abweichenden Entscheidung. [Die Zählerbeweise](https://github.com/SirGator/NERVA_Math/blob/90ec4eddf36f2093e98a59a676edd1f19a085ad0/research/validation/CheckAnticipation.lean)
betreffen lokale Regeln. Die Ergebnisse im Terminal sind Messwerte.

Der ungeschnittene Prüffilm enthält 1 471 Bilder in 147,1 Sekunden,
davon 240 vom Aufnahmesystem gehaltene Bilder. Die Sensorbilder
sind unabhängig verlustfrei gespeichert. Die 74,5 Sekunden lange
Kurzfassung zeigt zwölf vollständige Prüfungen. Beide 1080p-Filme
liegen ausschließlich lokal vor.

## Wiederholung

Ab `research/` mit den privaten Vorgängerarchiven und einer
separaten Kopie des isolierten Laborzustands aus H211. Für die
Aufnahme ein neues H217-Verzeichnis verwenden. Die Skripte
erwarten begrenzten Arbeitsspeicher und deaktivierten Swap für
das Modell. Nur die Vorbereitung und der Aufruf mit `--guest`
bedienen den Gast.

```sh
python -B -m intrinsic.anticipation_desk "$GUEST" "$INTR/H217/setup"
python -B -m intrinsic.anticipation_build "$INTR/H217"
python -B -m intrinsic.anticipation_study "$INTR/H217" course
python -B -m intrinsic.anticipation_study "$INTR/H217" tests --guest "$GUEST"
python -B -m intrinsic.anticipation_audit "$INTR/H217"
python -B -m unittest intrinsic.test_anticipation_study intrinsic.test_guest_prefix
# Nach der Nachrechnung aus H218
python -B -m intrinsic.guest_prefix "$INTR"
```

SHA-256 des gemeinsamen Lernstands
`40789baabcf376bc84c898cb1af09163add4bd250d2c513c5027774bd5bc8742`.
SHA-256 des Prüfprotokolls
`d9d107bb79132269cb605a1cf3c2e7ba13c5da3ed686a1ce429fe2f2ee13caca`.
