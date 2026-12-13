# H220 · Eine gelernte Hemmung verhindert die zusätzlichen Tasten

[Plan](H220.md) · [Netz](quiet_build.py) · [Versuch](quiet_study.py) · [Kontrolle](quiet_audit.py) · [Lean zum Eingriff](https://github.com/SirGator/NERVA_Math/blob/cffd851b3b6ec9edb37739f223802cd494ae622e/research/validation/CheckQuietIntervention.lean)

**Mit der regulären Verbindung gelangen alle acht bekannten
Terminalaufträge in Debian 13.** Das Netz drückte l, s, Enter
oder p, w, d, Enter. Die passende Ausgabe blieb jeweils bis
zum Ende der Prüfung ohne weitere Taste stehen. Ohne diesen
zusätzlichen Strom tippte das Netz in allen acht Fällen weiter.
Eine zeitverschobene Lernspur unterdrückte meist schon die
erste benötigte Taste.

## Vergleich ab demselben gespeicherten Zustand

| Verbindung | Richtige erste freie Wahl | Passende erste Einsendung und Ausgabe | Vollständig gelöst | Pausen in 64 freien Fenstern |
|---|---:|---:|---:|---:|
| Abgetrennt | 8/8 | 8/8 | 0/8 | 2 |
| Zeitversetzt gelernt | 0/8 | 1/8 | 1/8 | 61 |
| Regulär gelernt | 8/8 | 8/8 | 8/8 | 36 |

Die Sollfolgen und die Vergleichsbilder der ersten Ausgabezeile
gehören zur Auswertung. NERVA erhielt ausschließlich abgeschwächte
Bildpixel und die Kopie der eigenen ausgeführten Taste. Das Labor
stellte die bereits offene Aufgabe.txt und das Terminal bereit.
Nach einem gesperrten Vorschaufenster gab es acht freie Wahlen
ohne Vorführung, Sprachmodell, weitere Gewichtsänderungen oder
Stoppregel bei Enter. Der externe Ausleser blieb unverändert.

Alle Texte, das Verzeichnis und die Anordnung der Fenster waren
aus [H217](H217-results.md) bekannt. Bewertet wurden vier
Textpaare zu Verzeichnisinhalt und Arbeitsverzeichnis. Auch
die beiden Formulierungen mit „now“ waren bereits bekannt.
Die acht Aufgaben sind Varianten zweier Tätigkeiten aus einer
einzigen Lerngeschichte. Aus ihnen lässt sich keine Erfolgsquote
für unbekannte Aufgaben ableiten.

## Woher die Hemmung kam

Beim wiederholten Ansehen der 48 früheren Vorführbilder von
H211 lernten zwei zusätzliche Zellen an denselben visuellen
Mustern wie die Vorhersage in H217. Blieb die lokale
Änderungsmenge leer, bestätigte die reguläre Zelle die
Muster aus dem unmittelbar vorigen Bild. Die Kontrollzelle
verwendete das vorvorige Bild. Die Zähler kannten weder
Tasten noch die Grenzen der Vorführungen. Der Unterricht
enthielt keinen Marker für richtige Handlungen oder Pausen.

Von 24 078 vertrauten Mustern hatten bei der regulären Zelle
23 634 und bei der Kontrollzelle 22 818 zweimal eine solche
Bestätigung erhalten. Eine Zelle feuerte bei mindestens einem
vertrauten Muster, wenn alle vertrauten Muster im Bild bestätigt
waren. Die Wirkung war technisch vorgegeben. Ein Impuls der
angeschlossenen Zelle fügte in allen 32 Takten eines Fensters
je Motorzelle einen Beitrag von −0,65 hinzu. Welche Bilder ihn
auslösten, ergab sich aus den Lernspuren.

Ein hemmender Eingang ist keine externe Strafe. Er ändert
den Strom einer Zelle während der Handlungsauswahl. Weder
Erfolg noch Misserfolg steuerten die Plastizität. Das Netz
erhielt auch keinen externen Befehl, nach Enter stillzuhalten.
Im zeitversetzten Vergleich kamen l und Enter trotz aktiver
Hemmung durch. Dort gelang allein „Report the contents of
this folder.“ mit einer Pause vor l und einer weiteren vor Enter.
In den übrigen sieben Prüfungen blieb die Tastatur vollständig
stumm. Das zeigt, wie leicht dieselbe Hemmung auch benötigte
Handlungen verhindern kann.

## Was die neuronalen Messungen zeigen

| 64 freie Fenster | Fenster mit Hemmung | Motorimpulse | Relaisankünfte | Kernimpulse | Genutzte leitende Musterkontakte |
|---|---:|---:|---:|---:|---:|
| Abgetrennt | 0 | 3 538 | 224 | 113 395 142 | 2 778 |
| Zeitversetzt | 63 | 18 | 488 | 98 458 693 | 2 320 |
| Regulär | 36 | 725 | 224 | 108 379 446 | 2 688 |

Die letzte Spalte zählt verschiedene während der freien
Fenster beanspruchte Kontakte aus den 2 827 leitenden der
29 696 optischen Musterkontakte. Der alte Netzteil umfasst
1 012 375 Zellen einschließlich des zusammenhängenden Kerns
mit einer Million Zellen und 52 044 805 Kontakte. Die 29
Vorhersagezellen mit 111 721 gefestigten Kontakten und die
beiden zusätzlichen Zellen mit ihren oben angegebenen Zählern
sind separat erfasst. In den Prüfungen blieb die Plastizität aus.

In allen acht Vergleichen zwischen abgetrennter und regulärer
Bahn waren die Bilder und eigenen Tastenkopien bis zur ersten
abweichenden Wahl identisch. Die Hemmung setzte erstmals beim
Anblick der Ausgabe ein. Die Motorik bekam in jedem Takt die
gleichen Eingänge aus Kern und Relais. Ohne Hemmung entstanden
im ersten Fenster nach Enter zwischen 121 und 299 Motorimpulse
und jeweils eine weitere Taste. Mit Hemmung entstanden null
Impulse. Damit ist für dieses erste Fenster eine **kausale
Unterdrückung einer verfügbaren Taste** belegt.

In den weiteren Fenstern hatten sich die Verläufe bereits
getrennt. Die 36 Pausen sind keine 36 unabhängigen Nachweise.
Beim zeitversetzten Vergleich setzte die Hemmung bereits in
der Vorschau ein. Dort lässt sich der Effekt früherer Hemmung
auf den Motorzustand nicht von der gleichzeitigen Hemmung
in der ersten freien Wahl trennen. [H221](H221.md) prüft
deshalb die Erreichbarkeit ab identischen Endzuständen.

[Die Lean-Untersuchung zur Ruhe](https://github.com/SirGator/NERVA_Math/blob/e18ded50f8b5b2007740653a67582398302a9a8f/research/validation/CheckSensoryQuiet.lean)
zeigt eine Schwäche der Zähler. Ein zweimal bestätigter
Einzelkontakt bleibt auch bei späteren Gegenbeispielen bestehen.
[H219](H219-results.md) fand auch Antworten bei unpassenden
Eingaben. Ob NERVA ein Ergebnis versteht oder absichtlich
wartet, bleibt offen.

## Technische Kontrolle

Die passive Wiederholung begann bei Takt 29 232 und endete
bei 30 768. Der vollständige Zustand war nach einem Neustart
in der Mitte bytegleich. Die älteren Zustandsfelder und alle
44 Millionen Kernbytes stimmten mit H217 überein. Alle 72
Fenster der abgetrennten Kontrolle reproduzierten die
tolerante H217-Bedingung einschließlich der Gastbilder.
Alle 216 Fenster und 24 Endzustände von H220 ließen sich
aus den Sensorbildern und eigenen Tastenkopien exakt wiederholen.
Der höchste erfasste Prozessspeicher betrug 250 232 832 Bytes
im Unterricht und 106 323 968 Bytes während der Gastprüfung.

Der durchgehende Prüffilm dauert 149,9 Sekunden. Die Kamera
lieferte 1 499 Bilder, davon 264 gehaltene. Von 986 geprüften
Bildern überschritt genau ein Pixel im Textbereich die zuvor
verwendete Grenze von 24 Helligkeitsstufen. In Bild 479 ab null
bei (290, 96) betrug die Abweichung 26. Der strenge Test blieb
als fehlgeschlagen vermerkt. Die zusätzliche Prüfung verglich
alle 986 Bilder mit allen 18 hinterlegten Textansichten. Bei
jeder Alternative war die größte Abweichung um mindestens
123 Stufen größer als die doppelte Abweichung zur erwarteten
Ansicht. Alle 216 verlustfreien Eingabebilder zeigten exakt
die vorgesehene Textzeile.

## Wiederholung

Ab `research/` mit den privaten H211- und H217-Archiven, einem
frischen Ziel und einer eigenen Kopie des isolierten
H217-Gastzustands. Speichergrenze 8 GiB ohne Swap je Modellprozess.

```sh
python -B -m unittest intrinsic.test_quiet_build intrinsic.test_quiet_audit
python -B -m intrinsic.quiet_build "$INTR/H220"
python -B -m intrinsic.quiet_study "$INTR/H220" course
python -B -m intrinsic.quiet_study "$INTR/H220" tests --guest "$GUEST"
python -B -m intrinsic.quiet_audit "$INTR/H220"
```

SHA-256 des gemeinsamen Lernstands
`39fd3be24d68dca6e86120884e18dc848f0fa1d04045a0c61ec566626a7b62db`.
SHA-256 des Prüfprotokolls
`4874ce542d30dca06e649e3043513b70eb55f4026c8a8f0d3095b6179e0f43f4`.
