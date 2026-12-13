# Nach einer Korrektur weiterlernen

Festlegung am 12. Dezember 2026 vor dem ersten Versuch mit den
Antworten. Die bisherige [Lesefunktion](../context_memory/RESULTS.md)
hat nach dem Training feste Gewichte. Mit einer neuen schnellen
Verbindung soll eine mitgeteilte Antwort sofort abrufbar werden.
Der langsam gelernte Leser bleibt zuständig, wenn diese Verbindung
nicht hinreichend zur Frage passt.

Die Unterscheidung schneller und langsamer Systeme folgt der
[Hypothese komplementärer Lernsysteme](https://pubmed.ncbi.nlm.nih.gov/7624455/).
Die Trennung von Korrektur und Geltungsbereich greift Fragen aus
[SERAC](https://proceedings.mlr.press/v162/mitchell22a.html),
[GRACE](https://arxiv.org/abs/2211.11031) und
[ReMaKE](https://aclanthology.org/2024.acl-long.21/) auf.
Wir untersuchen eine lokale Regel mit einem eigenen Leser, keine
Reproduktion der dort verwendeten großen Modelle.

## Daten und Aufteilung

Die [deutsche Fassung von MzsRE](https://github.com/weixuan-wang123/ReMaKE/blob/f0db8725c75742f8f113d8483f8b791ce6c329e1/data/MzsRE/mzsre_test_duplicate_ende.json)
enthält 743 Einträge. `src` ist die Lernfrage und `alt` der
mitgeteilte Antworttext. Beides sind Versuchsvorgaben. Der Inhalt
kann absichtlich der Wirklichkeit widersprechen. NFC, vereinheitlichter
Leerraum und Unicode-Faltung der Großschreibung bilden die Adresse.
Bei 188 Einträgen ist `rephrase` bereits dieselbe Adresse. Diese
gelten nur als Wiederholungen. Zusammengehörige `loc`-Fragen
bleiben beim [Aufteilen](corpus.py) zusammen. Die Adressen der
vier Fragetypen der drei Teile überschneiden sich nicht.

| Teil | Lehreinträge | Abweichende Umformulierungen |
|---|---:|---:|
| Regel lernen | 128 | 98 |
| Regel festlegen | 64 | 44 |
| Prüfen | 551 | 413 |

In jedem Teil werden alle dortigen Lehreinträge einmal eingespeichert.
Im Hauptversuch kommen danach die ersten 9 000 verschiedenen, formal
lesbaren Einträge einer [weiteren Unterrichtsdatei](https://github.com/weixuan-wang123/ReMaKE/blob/f0db8725c75742f8f113d8483f8b791ce6c329e1/data/zsre_mend_train_de_10000.txt)
hinzu. Sie sind disjunkt zu den Prüffragen. Bei der Auswahl eines
Eintrags stehen nur die Frage und die gelernten Fragen zur Verfügung.
Der gespeicherte Text wird nach der Entscheidung ausgegeben.
Kontrolle ohne die 9 000 zusätzlichen Einträge bei identischer
Freigaberegel.

## Abruf und Ablehnung

Die gelernte Adresse hat beim exakten Wiedersehen Vorrang. Sonst
liefern die acht höchsten Skalarprodukte normierter und auf 1/1024
gerundeter Satzvektoren mögliche Adressen. Derselbe eingefrorene
[MiniLM-Encoder](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2)
wie beim Leser bildet hier Mittelwerte über die Unterworteinheiten
einschließlich der beiden Randzeichen. Die gemeinsame Rangfolge
gewichtet das Skalarprodukt dreifach und die Überlappung von
Zeichentrigrammen einfach. Eine NERVA-Zelle integriert die Beiträge
von Ähnlichkeit, Abstand zu Alternativen, Wortform und Richtung
der Überlappung. Ziel der lokal normierten Korrektur ist +1 für
das richtige Ziel einer Umformulierung und −1 für einen anderen
Eintrag oder eine Kontrollfrage. Die Umformulierungen werden im
Unterricht zweimal gezählt. Identische Eingaben lernen die Regel
nicht. Vier Messpunkte nach 1, 4, 16 und 64 Durchgängen mit
Startwert 9403. Unter den möglichen Freigabeschwellen und
Messpunkten gewinnt der höchste Entwicklungswert. Bei Gleichheit
hat die konservativere Schwelle Vorrang, bei gleicher Güte über
mehrere Durchgänge der frühere Messpunkt.

Der Hauptwert ist das Mittel aus zwei Größen. Die erste ist der
Anteil der **abweichend formulierten** Fragen mit richtigem
Lehreintrag. Die zweite ist das Mittel der Anteile ohne Übernahme
einer gelernten Antwort bei `loc` und bei `portability.New Question`.
Letztere sind thematisch nahe weiterführende Fragen. Die Prüfung
verlangt hier Zurückhaltung mit dem direkt gespeicherten Text,
auch wenn die erwartete Folgeantwort zufällig gleich lautet.
Das ist ein Test der Adresswahl. Er misst die richtige Beantwortung
von Folgefragen nicht. Alle Einträge bleiben in der Wertung.

Hauptvergleich gegen die beste einzelne Schwelle am höchsten
Skalarprodukt, ebenfalls auf Entwicklung gewählt. Weitere Kontrollen
sind exakte Adressen allein, der stets übernommene nächste Nachbar
und eine Schwelle am kombinierten Rangwert. Gepaarte 95-Prozent-
Intervalle aus 2 000 Ziehungen mit Zurücklegen, gruppiert nach
`loc`, Startwert 9404. Zweitgröße ist der exakte ausgegebene Text.
Prüfeingaben und Antwortschlüssel sind getrennt. Eingefrorene
Parameter und Entscheidungen werden vor der Auswertung gehasht.

## Beständigkeit und Änderung

Eine ausdrückliche Korrektur gilt sofort. Bei einer schwächeren
Beobachtung wächst die benötigte Folge widersprechender Beobachtungen
mit der Zahl der Bestätigungen bis zu einer Obergrenze. Nach dem
Wechsel beginnt der neue Eintrag mit Stärke eins. Dritte Antworten
beginnen eine neue Folge. Dieser Anteil wird getrennt geprüft.
Je Adresse werden zwei tatsächlich verschiedene Antworttexte im
kontrollierten Wechsel verwendet. Die verdeckte richtige Seite
wechselt pro Schritt mit Wahrscheinlichkeit 0,02 oder 0,2. Der
beobachtete Text ist unabhängig mit Wahrscheinlichkeit 0, 0,15
oder 0,35 vertauscht. Pro Kombination und Lehreintrag 128 weitere
Beobachtungen nach einem richtigen Beginn. Startwerte 9405 bis
9407 für die drei Datenteile. Verglichen werden sofortige Änderung,
eine feste Mindestfolge und eine mit Bestätigungen ansteigende
Mindestfolge. Längen bzw. Grenzen 1, 2, 3, 4 und 8. Pro Familie
höchste mittlere Richtigkeit auf Entwicklung über die sechs
Bedingungen, bei Gleichstand die kleinere Grenze. Die Abfragen
erfolgen jeweils nach der Beobachtung. Zusätzlich erste Entscheidung
nach wirklichem Wechsel und Erhalt bei unveränderter Lage.
Die Netze sehen die verdeckte Seite und die Fehlerraten nicht.
Dies ist ein experimenteller Störversuch mit künstlichen Abläufen.
