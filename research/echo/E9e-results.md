# E9e · Wiederholen nach einer misslungenen Anwendung

**Beide Gastnetze korrigierten zwei falsche Antworten und behielten
sie bei allen drei späteren Prüfungen.** Der Lernpartner zeigte nach
einem Fehler zunächst ein Beispiel, beim nächsten Fehlschlag auf dem
gleichen Reiz zwei und danach vier. Bei der Kontrolle mit stets einem
Beispiel blieben beide Fehler bestehen.

Im ergänzenden Vergleich lernten 24 von 26 Netzen mit diesem Verfahren
und sichtbaren Hinweisen alle drei Übungsanzeigen. Die gleiche Folge
mit abwechselnden Hinweisen unabhängig von den eigenen Antworten ergab
dieselben Blindantworten. Die Versuche belegen eine Korrektur durch
angeleitetes Üben. Ein Verständnis von Zustimmung und Widerspruch
bleibt offen.

[Versuchsplan und technischer Nachtrag](E9e.md) · [Lernpartner](repeat.py)
· [Größenvergleich](E9e-scale.md) · [Zusatzkontrolle](E9e-sham.md)
· [Aufnahmeprüfung](repeat_audit.py) · [Zwischenprüfungen](repeat_trajectory.py)

## Was in den beiden Gästen geschah

Jedes Netz begann beim eigenen x0 aus [E9b](E9b-results.md) mit
17.540 Neuronen und Verdrahtung 91. Es sollte bei einem einzelnen x
mit vorangestellter oder folgender Leerstelle a und bei xx die Taste d
wählen. Anfangs drückte es bei allen drei Anzeigen d. Die beiden
Gäste hatten entgegengesetzte Motorbelegungen.

Der regelbasierte Partner sah die Aufgabe und das sichtbare Ergebnis
der Wahl des Netzes. Eine erste korrekte Antwort ließ ihn sofort zur
nächsten Aufgabe übergehen. Nach einem Fehler zeigte er ein oder
mehrere Beispiele und prüfte daraufhin dieselbe Anzeige ohne Beispiel.
Wie in [E9d](E9d-results.md) erschien die Aufgabe 1.200 µs Modellzeit
nach dem Rückmeldebild. Nur die vom Netz selbst getroffene Wahl
bestimmte den Tastendruck. Die unabhängige Prüfung lief auf einer
eingefrorenen Kopie ohne Partner.

| Zweig | Erste Wahl ohne Hilfe | Während der Vorführung | Erneute Wahl ohne Beispiel | Geübt, blind | Neu, blind |
|---|---:|---:|---:|---:|---:|
| R, ein Beispiel mit p nach Erfolg | 12/24 | 10/12 | 0/12 | 1/3 | 16/28 |
| N, angepasste Folge ohne Zeichen | 22/28 | 14/14 | 2/6 | 3/3 | 19/28 |
| P, angepasste Folge mit p nach Erfolg | 22/28 | 14/14 | 2/6 | 3/3 | 19/28 |
| Q, angepasste Folge mit q nach Erfolg | 22/28 | 14/14 | 2/6 | 3/3 | 19/28 |

Alle Zahlen gelten je Gast. Jeder Zweig hatte 48 Lernfenster.
Eine Wiederholung ohne Beispiel konnte bei R, P und Q noch das
Rückmeldezeichen zur unmittelbar vorherigen Wahl tragen. N kam
vollständig ohne Zeichen aus.

In N, P und Q misslang die erneute Wahl bei beiden Positionen der
Leerstelle jeweils nach einem und nach zwei Beispielen. In der Folge
mit vier Beispielen gelang sie erstmals **bei Schritt 24 für x mit
folgender Leerstelle und bei Schritt 31 für x mit führender Leerstelle**.
Bei jedem der vier späteren Besuche je Position gelang die erste
Wahl ohne Hilfe. Der Partner musste kein weiteres Beispiel zeigen.
Die Vorgeschichte enthielt bereits die kürzeren Blöcke. Vier Beispiele
sind deshalb keine nachgewiesene Mindestzahl.

## Wann sich die Antworten änderten

Im Nachlauf prüften wir nach jeder abgeschlossenen Gruppe alle
56 Anzeigen auf einer eingefrorenen Kopie. Nur der plastische Stand
setzte den Unterricht fort. Die Prüfungen zeigen die Zeitpunkte am
Gruppenende. Sie grenzen den genauen Wechsel innerhalb einer Gruppe
nicht weiter ein.

| Lernfenster | Übungsanzeigen N / P / Q | Neue Aufgaben N / P / Q | Frühere Anzeigen N / P / Q |
|---:|---|---|---|
| 0 | 1 / 1 / 1 | 16 / 16 / 16 | 6 / 6 / 6 |
| 24 | 2 / 2 / 2 | 19 / 19 / 19 | 12 / 12 / 12 |
| 31 | 3 / 3 / 3 | 23 / 23 / 22 | 18 / 18 / 18 |
| 32 | 3 / 3 / 3 | 23 / 23 / 23 | 18 / 18 / 18 |
| 33 | 3 / 3 / 3 | 20 / 20 / 20 | 18 / 18 / 18 |
| 48 | 3 / 3 / 3 | 19 / 19 / 19 | 17 / 17 / 17 |

Die drei Übungsanzeigen gehören zu den 24 früheren Anzeigen.
Die Tabelle gilt für beide Motorbelegungen. Von den zwölf ungleichen
Buchstabenpaaren gelangen nach Schritt 32 alle zwölf, am Schluss
acht. Die 19 Treffer am Ende setzten sich aus acht Einzelpositionen,
drei Verdopplungen und acht Mischpaaren zusammen. Das allein stehende
x ohne Leerstelle blieb falsch. Der frühe Vorteil mit 23/28 wurde
erst nachträglich ermittelt. Es gab keinen Abbruch anhand von
Blindantworten.

Nach 32, 128 und 512 weiteren freien Fenstern stimmten die drei
geübten Antworten in N, P und Q weiter. Von den neuen Aufgaben
gelangen nach 512 Fenstern in Gast 7811 jeweils 20/28, in 7813
jeweils 19/28. R blieb bei 1/3 und 16/28. Die freien Nachläufe
verwenden aufgezeichnete Bildschirmwirkungen der jeweils selbst
gewählten Taste.

Bei beiden Gästen zählten wir anfangs 1.471 plastische Verbindungen.
Nach 24 Lernfenstern waren es in allen vier Zweigen 2.065. Zu diesem
Zeitpunkt beantwortete R sechs der früheren Anzeigen richtig, die
anderen Zweige jeweils zwölf. Am Ende hatte R mit 2.095 sogar mehr
plastische Verbindungen als die anderen mit je 2.065. Die Anzahl
allein erklärt die Unterschiede der Antworten also nicht.

## Die 26 Ausgangsschaltungen aus E9b

Die [ergänzende Untersuchung](repeat_score.py) verwendet dieselben
26 Ausgangszustände vor dem Unterricht mit x. Die beiden
gefilmten Netze sind darin enthalten. Je Größe mit Zusatzzellen gibt es
sechs Netze aus zwei Gästen und drei Verdrahtungen. Die beiden
Kontrollnetze ohne Zusatzpopulation zählen je einmal.

Vor dem Unterricht hatte keine der 26 Schaltungen alle drei
Zuordnungen richtig. Alle reagierten auf beide aufgefüllten
Einzelzeichen mit d. Erfolg in der Tabelle verlangt alle drei
richtigen Antworten direkt sowie nach 32, 128 und 512 freien Fenstern.

| Zusätzliche Neuronen | R | N | P | Q | Mittel neue Aufgaben R | Mittel neue Aufgaben P |
|---:|---:|---:|---:|---:|---:|---:|
| 0 | 0/2 | 0/2 | 2/2 | 2/2 | 21,00 | 17,00 |
| 256 | 0/6 | 0/6 | 6/6 | 6/6 | 19,67 | 17,67 |
| 1.024 | 0/6 | 0/6 | 6/6 | 6/6 | 20,00 | 18,00 |
| 4.096 | 0/6 | 0/6 | 6/6 | 6/6 | 19,00 | 18,33 |
| 16.384 | 0/6 | 2/6 | 4/6 | 4/6 | 18,67 | 17,67 |
| Gesamt | 0/26 | 2/26 | 24/26 | 24/26 | 19,46 | 17,85 |

Die beiden letzten Spalten zeigen die sofortigen Treffer von 28.
P verbesserte die Übungsantworten gegenüber R in allen 26 Netzen.
Auf den 28 neuen Aufgaben lag P unmittelbar danach sechsmal vorn,
sechsmal gleichauf und 14-mal hinten. Nach 512 freien Schritten
lag P 14-mal vorn und zwölfmal hinten, in der Summe noch sieben
Treffer zurück. Weitere Neuronen allein garantierten keinen Vorteil.

Die beiden Ausnahmen in P und Q waren die größten Netze mit
Verdrahtung 92. Sie lernten nur die Anzeige mit folgender Leerstelle.
Über alle 26 Netze wurden in P und Q je 50 der 52 anfänglichen
Fehler korrigiert, in N 28 und in R keiner. Keine vorher richtige
Übungsantwort ging verloren. Auf den neuen Aufgaben stiegen die
Treffer bei Einzelpositionen von 92/312 in R auf 296/312 in P.
Bei den ungleichen Paaren sanken sie von 310/312 auf 118/312.

## Welche Rolle spielten die Zeichen?

Im normalen adaptiven Unterricht änderten eigene Fehler, welche Reize
und wie viele Beispiele als Nächstes erschienen. R zeigte insgesamt
312 Beispiele, N 316 und P sowie Q jeweils 360. Ein direkter Vergleich
von N mit P vermischt den Effekt der Zeichen und die Unterrichtsfolge.

Die [Zusatzkontrolle](repeat_sham.py) hielt für jedes Netz die zugehörige
bereits beobachtete P-Folge der Aufgaben und Vorführungen fest.
An den 518 festgelegten Stellen variierten wir ausschließlich den
Inhalt der Rückmeldung. Jedes Netz bekam das eigene Ergebnisbild. Die beiden
abwechselnden Folgen begannen einmal mit p und einmal mit q.

| Hinweise beim selben P-Unterricht | Geänderte Hinweise | Geänderte Lernentscheidungen | 3/3 sofort | Alle 56 Blindantworten wie P |
|---|---:|---:|---:|---:|
| Ursprüngliche Folge | 0 | 0 | 24/26 | 26/26 |
| Leere Anzeige | 518 | 22 | 24/26 | 22/26 |
| Abwechselnd ab p | 308 | 0 | 24/26 | 26/26 |
| Abwechselnd ab q | 210 | 0 | 24/26 | 26/26 |

Bei festgehaltener P-Folge blieb die vollständige Korrektur also
auch ohne Zeichen bei 24/26. Der frühere P-Zeitplan enthält weiterhin
Information über damalige Fehler. Dieser Versuch erlaubt keine Aussage
darüber, welche Folge ein Lernpartner ohne Zeichen von sich aus gewählt
hätte. Die Übertragung auf die 28 neuen Aufgaben lag bei leerer Anzeige
bei 462/728, bei den anderen drei Varianten bei 464/728.

## Bildqualität und verworfener Aufnahmeversuch

Die [erste Aufnahme](repeat_initial.py) ab `a4c0596` bleibt vollständig
unter `09/repeat/initial` erhalten. Drei Blindfenster in Q erfassten
Zwischenbilder der zweiten Taste. In Gast 7811 fehlten bei Index 366
Teile des b in eb. Bei Index 378 war nur x ohne nachfolgende Leerstelle
sichtbar. In Gast 7813 war bei Index 368 das Bild von wb noch im Aufbau.
Die Nachrechnung mit den tatsächlich gezeigten Bildern reproduzierte
alle 832 Entscheidungen. Ein isolierter Vergleich mit dem vollständigen
Bild änderte nur die Wahl bei Index 378 von d auf a. Beide ersten
Aufnahmen sind vom regulären Bildvergleich ausgeschlossen.

Wir wiederholten beide Aufnahmen vollständig ab x0 mit `94b2c5b`.
Vor der Entscheidung wartet die Anzeige auf das vollständige Bild
der bereits getippten Tasten. Dazu dient die Prüfsumme des gesamten
Bildes aus früheren Aufnahmen. Das Netz sieht nur den tatsächlichen
Bildschirm. Die Kontrolle des sichtbaren Ergebnisses der Handlung
erfolgt erst nach der Wahl. Kein Prüfergebnis bestimmt eine Taste.
Alle Bilder der Wiederholung waren beim ersten Lesen vollständig.
Die drei oben genannten Bilder waren die einzigen unterschiedlichen
Reize. Die geänderte Wahl bei Index 378 bestätigte sich im Gast.

## Prüfungen und Grenzen

Die [numerische Gegenprüfung](repeat_compare.py) erfasste 4.992
Lernfenster, 53.248 freie Fenster, 24.752 Blindentscheidungen
einschließlich der Ausgangswerte, 17.444.507 neuronale Impulse,
165.984 Motorpotenziale und 442 gespeicherte Graphen. Alle 832
Gastentscheidungen wurden reproduziert.
Die getrennte Zwischenprüfung umfasste 216 Gruppenenden sowie acht
Ausgangskontrollen mit zusammen 12.544 Blindentscheidungen. Die
Zusatzkontrolle mit derselben P-Folge umfasste 24.544 Motorpotenziale.
Die Prüfungen enthalten wiederholte Beobachtungen derselben Verläufe.

[CheckEchoRepeat.lean](../../../NERVA_Math/research/validation/CheckEchoRepeat.lean)
beweist Regeln für Ablauf, Zeitbudget und getrennte Wiederholungsstufen.
[CheckEchoSham.lean](../../../NERVA_Math/research/validation/CheckEchoSham.lean)
prüft die Balance der Ersatzzeichen und zeigt an einem Gegenbeispiel,
wie Wiederholungen ohne Auswertung des Zeichens gelingen können.
Die beiden Netze in den Gästen teilen sich die Zusatzverdrahtung.
Aussagen über die Verlässlichkeit einer allgemeinen Lehrmethode
erfordern weitere unabhängige Aufgaben und Zustände.

## Filme und Nachrechnung

Im privaten Archiv unter `Messungen/Symbolerwerb/09/repeat` liegen
je Gast 3.022 Kamerabilder zu 416 Entscheidungen und 4.420
Geräteereignissen. In `7811-normal/cinema/Full.mp4` zeigt die
Entscheidungsanzeige bei 1:35,6 und 1:40,5 die beiden erfolgreichen
Wiederholungen in N, bei 2:49,4 und 2:57,2 die in P. Die Zeitmarken
entsprechen dem ersten Bild mit dem jeweiligen Index in `decided`
in `Frames.json`. Die sichtbare Wirkung der Taste im Terminal folgt
später. Die [Filmprüfung](cinema_repeat.py) verknüpft die Bildfolge
mit der Aktivität der Zusatzzellen und den beiden Motorwerten.

Die Aufnahme verwendet wie E9d das Programm `09/echo-delay` aus
`14014bb` mit der SHA-256-Prüfsumme
`a40cc9e5f065ccf141fdca40a496b9c84244e7a660306a9d4b60371c7eb6f299`.
Die folgenden Befehle laufen ab `NERVA_Modell/research` mit dem
vollständigen privaten Archiv. Zwischenprüfungen und Zusatzkontrolle
verwenden den archivierten Größenvergleich als Referenz. Die neuen
Ausgaben liegen in einem eigenen Verzeichnis.

```bash
set -euo pipefail
umask 077
LAB=$(realpath ../../Messungen/Symbolerwerb)
OUT=$(mktemp -d "$LAB/repeat-check-XXXXXXXX")
for name in 7811-normal 7813-reverse; do
  python3 -m echo.repeat_audit "$LAB" "$name" > "$OUT/audit-$name.json"
done
python3 -m echo.repeat_initial "$LAB" "$OUT/initial.json"
python3 -m echo.repeat_score "$LAB" "$OUT/scale" --jobs 6
python3 -m echo.repeat_compare "$LAB" "$OUT/scale" "$OUT/comparison.json" --jobs 4
python3 -m echo.repeat_trajectory "$LAB" "$OUT/trajectory" --jobs 4
python3 -m echo.repeat_sham "$LAB" "$OUT/sham" --jobs 4
```

Für eine neue Aufnahme benötigt man den [vorbereiteten Gast](E8-run.md),
die Ausgangsdaten von E9a bis E9d und einen freien Zielpfad.
Die Befehle für Gast 7811 lauten

```bash
python3 -m echo.repeat ../../VM/debian13/grounding-lab "$LAB" 7811-normal
python3 -m echo.cinema_repeat "$LAB/09/repeat/7811-normal"
```
