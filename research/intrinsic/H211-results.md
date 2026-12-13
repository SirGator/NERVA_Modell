# H211 · Was bleibt, wenn man leere Rückmeldungen übergeht?

[Versuchsplan](H211.md) · [Gastversuch](evidence_study.py) · [Prüfung](evidence_audit.py) · [Kontaktverlauf](gated_contacts.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/d578fb5454ba87a89155dd7367da723c6dcd0660/research/validation/CheckEvidenceGate.lean)

**Alle 21 anfangs erkannten Buchstabenmuster blieben trotz
äußerer Rücktasten erhalten. Zwei kamen hinzu. Für die drei
fehlenden Buchstaben verschwand jede eigene Eingabe vor dem
nächsten Sensorbild. Keine der 24 Terminalaufgaben gelang.**

## Was das Netz sehen konnte

Wir wiederholten [H209](H209-results.md) in der isolierten Debian-13-VM.
Aufgabe.txt und Terminal waren vorab geöffnet. Das Labor zeigte
Beispiele für Verzeichnisinhalt und Ort und stellte den leeren
Prompt wieder her. Pro Übung folgten zehn eigene Entscheidungen
und ein letzter Blick. Im gestörten Verlauf drückte das Labor
nach Wahl 1, 4, 7 und 10 unabhängig von der Antwort die Rücktaste.
Die äußeren Tasten und das nur für die Kamera erfasste Zwischenbild
waren für das Netz nicht als eigene Signale verfügbar.

Das Netz außerhalb der VM erhielt das gedämpfte Bildschirmbild
und Kopien eigener ausgeführter Tasten. Es gab keinen Punktwert,
keine Bestrafung und keinen Gesprächspartner. Bei einer Kopie
ohne lokale Änderungsmerkmale blieb diesmal der Kontaktzustand
der betreffenden Musterzelle erhalten. Die Hemmung der eigenen
Taste, die übrigen Lernprozesse und die Motorik liefen weiter.
Alle Verläufe starteten beim gleichen H203-Zustand nach acht
früheren Übungen. Der Aufbau umfasste 1 012 375 Zellen mit
einer Million verbundenen Kernzellen und 52 044 805 Kontakten.

## Die vorhergesagte andere Wahl

Im ungestörten Verlauf stimmten alle 136 Beobachtungen,
Vorschläge und Ausgaben mit der [Vorhersage](H210-results.md)
überein. Beide Lernzustände und die zwölf vollständigen Prüfungen
ab diesen Zuständen stimmten mit H209 überein.

In erase stimmten die ersten 65 Eingabefenster einschließlich
der Eigenkopien überein. Die ersten 64 änderten keine gesendete
Ausgabe gegenüber H209. In der Vorführung bei Index 188
(02:05,4 im Vollfilm) wechselte bereits der unterdrückte
Vorschlag von r zu l. Bei Index 200 (02:12,3) sendete NERVA
wie vorhergesagt ein Leerzeichen statt l. Bei 201 (02:12,7)
unterschieden sich die Bilder. Ab dort stammen die Ergebnisse
aus dem neuen Verlauf im Gast. [H212](H212-results.md) prüft
die Rolle der Motorzelle für l zwischen beiden Wahlen.

## Erhalten und neu lernen

Die unabhängige Probe prüft für jedes der 26 H136-Muster, ob
genau die zugehörige lokale Zelle auf den visuellen Wechsel
antwortet. Es geht um die Auswirkung eines einzelnen Anschlags
in diesem Terminal. Die Probe ändert das Netz nicht.

| Verlauf | Nach vier Übungen | Nach acht Übungen | Fehlende Buchstaben am Ende |
|---|---:|---:|---|
| H209 und H211 ohne Störung | 25 | 26 | keine |
| H209 mit Störung | 22 | 21 | g, j, k, q, s |
| H211 mit Störung | 22 | 23 | j, k, q |
| H209-Regel auf H211-Bildern und Eigenkopien mit Störung | 21 | 20 | b, j, k, l, q, x |
| H211 mit unmittelbarem Bild beim lokalen Lernen | 26 | 26 | keine |

Die letzten beiden Zeilen sind Nachrechnungen bei festgehaltenen
Handlungen. Für die letzte wurde bei der Aktualisierung die eigene
Wirkung vor der Labortaste verwendet. In der VM lagen nur die
späteren Bilder vor. Der Unterschied 23 zu 20 vergleicht Regeln
bei derselben Erfahrung. Der Vergleich 23 zu 21 vergleicht zwei
reale Entwicklungen mit zunehmend verschiedenen Erfahrungen.

Unter den 32 Rücktasten folgten sechs auf eine Pause, drei auf
Enter und eine auf eine eigene Rücktaste. Die übrigen 22
machten eine sichtbare Buchstabeneingabe vollständig rückgängig.
Bei 16 davon war das Zeichen direkt vorher erkennbar. Keines
ging verloren. In H209 waren es vier Verluste bei zwölf solchen
Gelegenheiten. Die Anzahlen bezeichnen wiederholte Ereignisse
im selben Verlauf. Sie sind keine unabhängigen Stichproben.

Die Zuordnungen für r und d entstanden bei 184 und 232.
Für j, k und q leitete am Anfang und Ende kein Kontakt.
Die fünf Gelegenheiten sind an den folgenden nullbasierten
Indizes der ankommenden Eigenkopie vollständig erfasst.

| Taste | Indizes | Merkmale vor der Störung je Eingabe | Beim Netz angekommen |
|---|---|---:|---:|
| j | 203 | 89 | 0 |
| k | 186, 251 | 93 | 0 |
| q | 169, 220 | 104 | 0 |

**Grenze des Schutzes.** Bei 237 (02:35,4) folgte eine Labortaste
auf eine eigene Rücktaste. Die unmittelbare Wirkung hatte 76
Merkmale, das spätere Bild 125. Die Aktualisierung lief weiter.
125 Gewichte stiegen, 27 sanken, 41 Kontakte begannen zu leiten,
27 verstummten. Der Schutz erkennt eine leere Eingabe.
Bei einer nichtleeren Eingabe kann er den eigenen Beitrag
und den fremden Beitrag nicht trennen. Dieser Fall betraf die
Rücktaste. Einen entsprechenden Verlust bei einem Buchstaben
haben wir hier nicht beobachtet.

## Messungen über acht weitere Übungen

| Messung | Ohne Störung | Mit Störung |
|---|---:|---:|
| Eigene Tasten / Pausen | 59 / 21 | 53 / 27 |
| Verschiedene bei Leitung genutzte Kontakte von 29 696 | 2 863 | 2 583 |
| Nutzungen einschließlich Wiederholungen | 186 896 | 123 775 |
| Davon verschiedene Kontakte mit Leitung am Ende | 2 816 | 2 542 |
| Alle am Ende leitenden Kontakte | 2 827 | 2 555 |
| Lokale Gewichte erhöht / gesenkt | 2 898 / 110 | 1 659 / 158 |
| Leitung an / aus | 514 / 60 | 236 / 54 |
| Kernimpulse | 237 167 150 | 232 984 416 |
| Übertragungen zwischen Regionen | 409 713 245 | 402 511 358 |
| Motorimpulse | 5 708 | 5 648 |
| Rekurrente Gewichte erhöht / gesenkt | 288 124 683 / 273 075 140 | 281 573 138 / 266 025 425 |

## Was NERVA im Terminal tat

Je Zustand begannen sechs Aufträge neu am eingefrorenen Netz.
Die Formulierungen Show, Report und Print für Inhalt und Ort
waren dieselben wie in H209. In dieser Prüfung gab es weder
Demonstrationen noch Störungen. Die erste freie Wahl war in
allen 24 Fällen zugleich die erste gesendete Taste.

| Zustand | Erste Tasten für die sechs Fragen in Reihenfolge | Enter gesamt | Wiederholung nach eigener Taste | Vollständig |
|---|---|---:|---:|---:|
| clean 4 | Enter, u, u, u, Enter, Enter | 22 | 9/90 | 0/6 |
| clean 8 | i, h, u, m, s, c | 0 | 14/89 | 0/6 |
| erase 4 | u, u, u, u, u, Enter | 12 | 9/90 | 0/6 |
| erase 8 | a, e, h, a, c, c | 0 | 10/90 | 0/6 |

Keine erste Taste passte. Keine der 34 mit Enter abgeschickten
Zeilen ergab das geforderte sichtbare Resultat. Nach acht
weiteren Übungen drückte das Netz in beiden Gruppen kein einziges
Mal Enter. Alle zwölf Paare von Fragen nach Inhalt oder Ort
ergaben irgendwann verschiedene Wahlen. Bis zur ersten anderen
Ausgabe lagen sämtliche 2 000 verschiedenen Sensorpixel im
Aufgabenwort. Die Reaktion auf die Schrift liefert keinen
Beleg für ein Verständnis des Auftrags. Hier wurde auch kein
absichtliches Warten verlangt.

## Kontrolle und Wiederholung

Der Nachlauf bestätigte alle 272 Lernfenster und 408 Prüffenster
mit 28 Endzuständen. Die beiden Aufnahmephasen umfassten
1 787 und 2 226 Bilder bei 10 Hz. Davon hielten 195 und 190
das vorherige Kamerabild. Der Vollfilm dauert 401,3 Sekunden,
die Kurzfassung 80,8 Sekunden.
Die gesondert berechneten Alternativen gingen weder in die
Bildfolge noch in den Lernverlauf ein.

Ab `research/` mit den lokalen Archiven und freiem Ausgabepfad
für die Kontaktprüfung.

```sh
python -B -m unittest intrinsic.test_evidence_audit intrinsic.test_gated_contacts
python -B -m intrinsic.evidence_audit "$INTR/H211" train
python -B -m intrinsic.evidence_audit "$INTR/H211" tests
python -B -m intrinsic.gated_contacts "$INTR/H211" "$INTR/check-H211/contacts.json"
```

SHA-256 der Kontaktprüfung
`32dccccf794f6619aa7eda91a52afe6a146d8865c7800f8862afb7c3f92ea0e5`.
