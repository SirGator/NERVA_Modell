# E9c · Rückmeldezeichen verändern die Reaktion auf ein Beispiel

**Im dritten Versuch ohne Vorführung änderte der Tausch von p und q
keine der 32 Entscheidungen mit zugewiesener Bedeutung.** Nach einer
richtigen Antwort wiederholten die Schaltungen die Taste in 16 von
16 Fällen. Nach einer falschen Antwort wechselten sie in keinem der
16 Fälle. Beide Schaltungen drückten jedes Mal d.

Der unmittelbar vorausgehende Versuch zeigt eine andere Wirkung.
Ein sichtbares Zeichen konnte die Reaktion auf eine korrekte
Vorführung abschwächen. Dabei wurden zugleich andere Bildsensoren
beansprucht. Es gibt hier keinen Nachweis dafür, dass ein Netz die
Bedeutung von Zustimmung oder Widerspruch gelernt hat.

[Versuchsplan](E9c.md) · [Lernpartner](marker.py) ·
[Gastprüfung](marker_audit.py) · [Einzelvergleiche](marker_score.py) ·
[Gegenprüfung](marker_compare.py) · [Motorpotenziale](marker_voltage.py) ·
[Film](cinema_marker.py)

## Vier Verläufe ab demselben Fehler

Für diesen Versuch wählten wir gezielt die beiden Netze aus
[E9b](E9b-results.md), die nach 24 korrekten Beispielen im Zweig x0
noch auf x mit d reagierten. Sie besaßen je 17.540 Neuronen, denselben
Startwert 91 für die zusätzliche Verdrahtung und entgegengesetzte
Motorbelegungen. Der Unterricht begann in jedem Zweig beim unveränderten
x0 des jeweiligen Gasts. Dieser Zustand beantwortete bereits 55 der
56 Prüfungen mit d und nur das eigene a mit a.

Der regelbasierte Lernpartner beobachtete die tatsächlich getippte
Antwort im Terminal. Jede der acht Gruppen begann mit einer Wahl
ohne Rückmeldung. Nach einer Fehlwahl führte der Partner beim zweiten
Versuch das richtige Beispiel vor. Im dritten entfiel die Vorführung.
Auf Einzelzeichen mit einer Leerstelle sollte a folgen, auf xx ein d.
Die Versuche liefen während des Lernens. Die separate Blindprüfung
erhielt weder Hilfe noch einen Lernpartner.

| Zweig | Zeichen nach Treffer / Fehler | Erste Wahl | Zweite Wahl | Dritte Wahl | Gelernte Verbindungen am Ende |
|---|---|---:|---:|---:|---:|
| N | keine | 4/8 | 8/8 | 4/8 | 2.065 |
| P | p / q | 4/8 | 4/8 | 4/8 | 1.946 |
| Q | q / p | 4/8 | 4/8 | 4/8 | 1.948 |
| S | vorab festgelegte Folge | 4/8 | 4/8 | 4/8 | 1.950 |

Alle Werte gelten je Gast. Jeder Zweig begann mit 1.471 gelernten
Verbindungen und erhielt vier korrekte Vorführungen. In N folgte
jedes Mal a. Beim dritten Versuch kehrten beide Netze zu d zurück.
In P, Q und S fiel jede der 24 Entscheidungen auf d. Alle drei Zweige
sahen je acht p und acht q. Es gab keine ausgebliebene Antwort.
Die unterschiedliche Zahl der Verbindungen reicht hier nicht aus,
um in der Blindprüfung unterschiedliche Antworten hervorzurufen.

## Einzelne Zeichen bei identischer Vorgeschichte

Wir rechneten jeden zweiten und dritten Versuch mit dem ursprünglichen
Vorzustand, Reiz und gegebenenfalls Beispiel nach. Als erstes Bild
dienten die aufgezeichneten Vollbilder für p, q oder die leere Eingabe.
Die eigene Wahl bestimmte in jeder Variante das Folgebild. Die beiden
geänderten Kopien endeten dort. Nur die Originalfolge führte zum
nächsten Vergleich. Die erneute Unterbrechung an jeder Wahl lieferte
dieselben Motorwerte, Tasten und abschließenden Speicherstände wie im Gast.

* **Hauptvergleich** im dritten Versuch von P und Q. In jedem der
  beiden Zweige standen acht richtige und acht falsche Vorantworten
  aus beiden Gästen zur Verfügung. Beim Vertauschen der Bedeutung
  gab es je 0/16 hilfreiche und 0/16 schädliche Änderungen. Das
  Weglassen des Zeichens änderte ebenfalls keine dieser Entscheidungen.
* **Mit Vorführung** im zweiten Versuch. Das Weglassen eines einzelnen
  Zeichens ermöglichte in P, Q und S jeweils 4 von 8 zuvor verfehlten
  Vorführungen. In beiden Gästen betraf das in P die Zeilen 81 und 87,
  in Q die Zeilen 161 und 167 und in S die Zeilen 241 und 247.
  Nach weiterer Erfahrung reichte das Weglassen allein nicht mehr.
  Die durchgehend zeichenlose Folge N hatte eine andere Vorgeschichte.
* **Alle Einzelvergleiche** einschließlich N und S. Beim Austausch von p
  gegen q änderten sich 128 von 128 Paaren analoger Motorwerte, aber
  0 von 128 Tasten. Bei N wechselte das Netz durch Hinzufügen eines
  beliebigen der beiden Zeichen in allen acht Vorführungen von a zu d.
  Bereits beim ersten Auftreten eines Zeichens führten p und q zur
  gleichen Fehlwahl. Die 128 Vergleiche teilen sich Vorgeschichten.

[CheckEchoMarker.lean](../../../NERVA_Math/research/validation/CheckEchoMarker.lean)
prüft den Unterrichtsplan und die Grenzen der Auswertung. In S kann
eine feste Zuordnung allein anhand des aktuellen Zeichens höchstens
vier von acht Aufgaben pro Schritt lösen. Auch ein Tastenwechsel nach
einem Zeichentausch ließe sich durch eine feste Vorliebe erklären.
Die Aussagen in Lean betreffen die Vergleichslogik. Das beobachtete
Verhalten stammt aus den Aufnahmen und ihren Nachrechnungen.

## Weshalb das Beispiel am Motor weniger bewirkte

Das erste Rückmeldebild erreicht das Netz bei 0 µs, der Reiz bei
300 µs und die Vorführung bei 600 µs. Die Wahl fällt bei 620 µs
Modellzeit. Je 80 Bildsensoren reagieren auf das Bild von p und von q,
davon 59 auf beide. Ein bereits ausgelöster Sensor kann innerhalb
dieser 1.000 µs langen Refraktärzeit keinen weiteren Impuls liefern.

| Früheres Bild | Sensoren bei Beispiel nach x mit folgender Leerstelle | Zusatzimpulse | Sensoren bei Beispiel nach x mit führender Leerstelle | Zusatzimpulse |
|---|---:|---:|---:|---:|
| leer | 70 | 174 | 70 | 167 |
| p | 24 | 21 | 26 | 22 |
| q | 17 | 9 | 20 | 14 |

Das Beispiel sprach in jeder Zeile 80 Sensoren an. Beim ersten
Beispiel mit q hatten 63 von ihnen bereits auf frühere Bilder
reagiert. Ohne Zeichen waren es zehn. Die Zahl der Zusatzimpulse
sank entsprechend. Die frühen Impulse tragen selbst zur Wahl bei.

Für das erste Beispiel in Gast 7811 lässt sich die Differenz der
Motorpotenziale für d und a nach dem Zeitpunkt der Impulse aufteilen.
Positive Beiträge begünstigen d. Alle drei Zeilen beginnen bei
derselben Vorgeschichte. Die Einzelbeiträge sind gerundet.

| Zweig und Bild | Zeichen | Reiz | Vorführung | Differenz bei der Wahl | Taste |
|---|---:|---:|---:|---:|---|
| N leer | 0,00 | +19,84 | −20,13 | −0,29 | a |
| P q | +2,46 | +14,89 | −1,76 | +15,59 | d |
| Q p | +3,21 | +15,55 | −3,60 | +15,17 | d |

Im Gast 7813 waren die Differenzen −0,28, +15,59 und +15,17.
Die Rechnung summiert die tatsächlich eingetroffenen Impulse mit
den zuvor gelernten Gewichten und dem jeweiligen Spannungsabfall.
Der größte Rundungsunterschied zum einzelnen Motorwert blieb unter
0,000021. Kein Impuls und kein Gewicht wurden dafür geändert. Die
Aufteilung isoliert keine eigenständige Ursache. Zeichen, Reiz und
Vorführung beeinflussen durch überlappende Bildbereiche, welche
Zellen noch feuern können.

## Erhalt und Übertragung

Die acht Blindprüfungen ohne Partner im Gast ergaben exakt dieselben
56 Antworten wie x0. Auch nach 32, 128 und 512 freien Fenstern im
Nachlauf blieben diese Antworten gleich. Die 16 Treffer unter den
28 neuen Aufgaben entfielen auf sämtliche vier Verdopplungen und
zwölf Mischpaare. Alle zwölf Einzelpositionen misslangen. Damit
erklärt die konstante Wahl d das Ergebnis auf den neuen Aufgaben
vollständig. Von den früheren Anzeigen gelangen 6/24 und von den
eigenen Tasteneffekten 2/2. Zwei Leerzeichenproben blieben unbewertet.

Die Auswahl eines besonders fehleranfälligen Zustands, die gemeinsame
Verdrahtung und das kurze Zeitintervall begrenzen die Aussage. Für
eine weitere Prüfung bietet sich an, das sichtbare Zeichen räumlich
oder zeitlich vom nächsten Beispiel zu trennen. Ein robuster Nachweis
würde auch wechselnde Vorantworten und eine Anpassung an die umgekehrte
Bedeutung der Zeichen erfordern.

## Prüfung und Wiederholung

Die beiden Aufzeichnungen enthalten 192 Lernentscheidungen und 448
Blindentscheidungen. Die Prüfung reproduzierte alle 1.280 Motorwerte
und die gespeicherten Zustände. In beiden Gästen feuerten je 1.911
Zusatzzellen mindestens einmal. Pro Gast zählten wir
156.172 Zusatzimpulse, davon 82.300 bis zur jeweiligen Wahl.
Die Kamera erfasste 2.249 und 2.251 Bilder. Alle 96 Zeichen wurden
zwischen Eingabe und Löschung im Gastvideo und in beiden Filmschnitten
geprüft. Die privaten Filme zeigen die Gastversuche. Die nachträglichen
Einzelvergleiche und freien Intervalle verwenden archivierte Vollbilder.

Die Gegenprüfung umfasste alle 128 Vorzustände mit jeweils drei
Bildvarianten, die 64 Gruppenanfänge, 4.096 freie
Fenster und 1.792 Blindfenster einschließlich der unmittelbaren Tests.
Sie rekonstruierte die Motorwerte aus den Gewichten und Impulszeiten.
Alle 12.672 Einzelwerte stimmten bitgenau. Die Prüfung umfasst außerdem
2.727.496 Impulse und 34 gespeicherte Graphen. Diese Zahlen enthalten
die wiederholten Gastentscheidungen.

Aufnahme ab `7345fa0` mit der unveränderten Binärdatei aus E9b.
Ab `NERVA_Modell/research` mit dem privaten Archiv und frischen
Ausgabepfaden lassen sich die Prüfungen wiederholen.

```bash
set -euo pipefail
umask 077
LAB=$(realpath ../../Messungen/Symbolerwerb)
OUT=$(mktemp -d "$LAB/marker-check-XXXXXXXX")
for name in 7811-normal 7813-reverse; do
  python3 -m echo.marker_audit "$LAB" "$name" > "$OUT/audit-$name.json"
done
python3 -m echo.marker_voltage "$LAB/09" > "$OUT/voltage.json"
python3 -m echo.marker_compare "$LAB/09" "$OUT/comparison.json"
cmp "$LAB/09/marker/comparison.json" "$OUT/comparison.json"
python3 -m echo.marker_score "$LAB" "$OUT/results"
for name in 7811-normal 7813-reverse; do
  cmp "$LAB/09/marker/results/$name/results.json" "$OUT/results/$name/results.json"
done
```

Für eine neue Aufnahme ab dem archivierten E9b-Zustand wird ein
[vorbereiteter Gast](E8-run.md) benötigt. Der Zielordner für
den jeweiligen Gast unter `09/marker` muss frei sein.

```bash
python3 -m echo.marker ../../VM/debian13/grounding-lab "$LAB" 7811-normal
python3 -m echo.cinema_marker "$LAB/09/marker/7811-normal"
```
