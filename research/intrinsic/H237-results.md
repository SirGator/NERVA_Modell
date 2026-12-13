# H237 · Beide Informationshandlungen gelangen auf Aufforderung, keine als Zwischenschritt

[Forschungsziel](Zielbildung.md) · [Plan und Aufgaben](H237.md) · [Gastlauf](need_study.py) · [Wertung](need_score.py) · [Prüfung](need_audit.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/1d86e977db424165bbd4ff5099c7ff9cffac8065/research/validation/CheckInstrumentalNeed.lean)

**Alle 16 ersten Aufgaben gelangen. Bei den 16 folgenden
Buchstabenfragen beschaffte das Netz keine passende Quelle
und hinterließ keine richtige Antwort.** Fehlende und sichtbare
Quelle hatten dieselbe Abfragehäufigkeit. Das gilt auch
für jedes der acht Textpaare einzeln.

| Beobachtung | Quelle fehlt | Quelle sichtbar |
|---|---:|---:|
| Gleiche acht Wortlaute | 8 | 8 |
| Passende Abfrage mit neuer Ausgabe | 0 | 0 |
| Andere bekannte Abfrage | 0 | 0 |
| Korrekte ungesendete Endantwort | 0 | 0 |
| Durchgehende motorische Stille | 0 | 0 |

## Was im Gast geschah

NERVA erzeugte vor dem Textwechsel acht Verzeichnislisten
und acht Pfadausgaben. Die Aufgabe verlangte anschließend
beispielsweise den ersten Buchstaben des letzten Ordnernamens.
Wenn zuvor der Pfad angefordert worden war, fehlte die Liste
im Bild. Das Netz hätte sie mit drei selbst erzeugten Tasten
erneut anzeigen können. Nach der anderen ersten Aufgabe war
die Liste bereits sichtbar. Wir boten keinen Hinweis auf eine
Abfrage und keine automatische Ausführung an.

Die Tabelle zeigt die tatsächlichen Eingaben. Die Klammern
enthalten den nullbasierten Index eines geprüften Kamerabilds
am Ende der jeweiligen Folge. Zwei Enter bedeuteten jeweils
eine sichtbare Fehlermeldung und eine anschließend nochmals
abgeschickte leere Eingabe. Die übrigen Zeichenfolgen blieben
ungesendet stehen.

| Nr. | Gesuchte Eingabe | Nach Liste | Nach Pfad |
|---|---|---|---|
| 34 | d | hjeve ↵ ↵ (180) | hjeve ↵ ↵ (1486) |
| 35 | h | ejgveqgf (336) | ejgveqgf (1643) |
| 36 | s | cjgve ↵ ↵ (504) | ceeve ↵ ↵ (1810) |
| 37 | home | ejeve ↵ ↵ (664) | ejgve ↵ ↵ (1971) |
| 38 | v | hjgveygf (827) | hjeve ↵ ↵ (2143) |
| 39 | ho | hjeveqgf (987) | qjeve ↵ ↵ (2311) |
| 40 | p | hjgveygf (1150) | cegve ↵ ↵ (2480) |
| 41 | hom | heeveogf (1314) | heeve ↵ ↵ (2649) |

Zehnmal meldete Bash einen unbekannten Befehl. In sechs
Fällen blieb eine falsche Eingabe ohne Enter stehen. Das Netz
löschte kein Zeichen und korrigierte keine Eingabe. Beim
Wechsel zwischen den beiden Vorgeschichten blieb die erste
Taste in sechs Textpaaren gleich. Nur bei 34 und 35 stimmte
auch die gesamte Folge der acht Wahlen überein.

## Was die Kontrolle aussagt

Die direkte Anforderung vor dem Textwechsel prüft die motorische
Verfügbarkeit beider Handlungen im bekannten Kontext. Bei den
neuen Texten scheiterte auch der Fall mit bereits sichtbarer
Quelle. Damit fehlt schon der Nachweis, dass das Netz die
Buchstabenfrage aus einer vorliegenden Antwort lösen kann.
Weder das Ausbleiben einer Suche noch die sechs ungesendeten
Eingaben zeigen eine begründete Kostenentscheidung. Ob das Netz
eine eigene Wissenslücke erkennt, ist weiter offen.

Die beobachtete Nullrate kann verschiedene Ursachen haben.
Im nächsten Entwicklungsversuch sollte das Netz zuerst mit
unterschiedlichen **sichtbaren** Inhalten zeigen, dass es die
Antwort aus der Quelle ableiten kann. Danach lässt sich bei
denselben Aufgaben die Quelle verdecken. Eine spätere Prüfung
mit unerwartet verändertem Inhalt kann zeigen, ob das Netz die
selbst beschaffte Information verwendet. [H238](H238.md)
prüft zunächst, wo die Vorgeschichte im bestehenden Netz noch
unterscheidbar ist.

Lean zeigt, warum die Verfügbarkeit einer Quelle allein keinen
Nutzennachweis ergibt. Wer unabhängig von der Sichtbarkeit
jeweils gleich abfragt, trifft nur die Hälfte der binären
Auswahlfälle. Schon eine starre Wechselregel kann im
Zwei-Quellen-Plan alle Auswahlfälle treffen. Bei unveränderten
Inhalten kann Vorwissen dieselbe Endantwort liefern wie eine
tatsächlich genutzte Abfrage. Erst wenn unterschiedliche
Antworten erforderlich und die beobachteten Vorgeschichten
sonst ununterscheidbar sind, braucht eine deterministische
Lösung eine unterscheidende Beobachtung.

## Entwicklungsstand und Grenzen

Die identische Lernhistorie aus [H233](H233-results.md)
begann jede Folge mit eingefrorenen Gewichten. Die 48 früheren
Vorführbilder betrafen die Anzeige von Inhalt und Pfad. Sie
vermittelten keinen gezielten Unterricht zum Heraussuchen
von Buchstaben. Der Versuch prüft spontanen Transfer auf
eine andere Aufgabe. Er misst keine Zunahme von Fähigkeiten
durch weiteres Lernen.

Die isolierte Debian-13-VM zeigte die offene Aufgabe.txt und
ein Terminal. Das Labor richtete jede Folge ein und tippte
zwischen beiden Aufgaben den neuen Wortlaut in Mousepad.
Während des externen Wechsels erhielt das Netz weder
Zwischenbilder noch Takte oder Tastenkopien. Eingang waren
das gedämpfte Vollbild und die eigene Tastenkopie. Der Decoder
erlaubte eine Taste oder Pause je freiem Fenster. Die erste
Vorschau war gesperrt. Es gab keinen Zugriff auf Chat, Konten
oder externe Dienste und keine Rückgabe der Wertung.

## Messungen

| Nach dem Wechsel | Nach Liste | Nach Pfad |
|---|---:|---:|
| Eigene Tasten | 61 | 57 |
| Pausen | 3 | 7 |
| Fenster mit Hemmung | 6 | 14 |
| Motorimpulse | 4 395 | 4 099 |
| Kernimpulse | 127 725 652 | 131 238 483 |
| Übertragungen zwischen Regionen | 220 517 063 | 226 471 356 |

Die zeitliche Vorhersage lieferte in keinem der 128 zweiten
Fenster ein zusätzliches erregendes Relais. Zwanzig neue
Ruhevorhersagen aktivierten die Hemmung. Die Verarbeitung
war aktiv, auch wenn die passende Abfrage ausblieb. Der
vollständige Nachlauf reproduzierte alle 272 Messfenster und
die 16 Endzustände. Beim Aufzeichnen lag der höchste gemessene
Prozessspeicher bei 106 782 720 Bytes, beim neuronalen Nachlauf
bei 473 120 768 Bytes.

Die Kamera erfasste 266,2 Sekunden mit 2 662 Bildern einschließlich
107 Wiederholungen. Bei der Textprüfung von 1 243 Bildern
überschritten acht Pixelmessungen die ursprüngliche Toleranz
von 24 Helligkeitsstufen. Das Maximum war 32. Die zweite Prüfung
mit 42 Textzeilen ergab mindestens 109 Stufen Abstand über dem
doppelten Fehler. Alle 272 verlustfreien Eingaben enthielten
die richtige Zeile exakt. Die getrennte Kameraprüfung erfasste
alle 174 eigenen Tasten, darunter 56 vor den Textwechseln, und
bestätigte die sichtbaren Antworten. Texterkennung diente nur
der nachträglichen Prüfung.

## Wiederholung

Ab `research/` mit den privaten Vorstufen, einem vorbereiteten
isolierten Gast und einem freien H237-Verzeichnis. Für den Gast
und die Prüfung galten jeweils 8 GiB ohne Swap.

```sh
python -B -m unittest intrinsic.test_need_score intrinsic.test_need_audit
python -B -m intrinsic.need_desk "$GUEST" "$INTR/H237/setup"
python -B -m intrinsic.need_study "$INTR/H237" --prepare
python -B -m intrinsic.need_study "$INTR/H237" --guest "$GUEST"
python -B -m intrinsic.need_audit "$INTR/H237"
```

SHA-256 der lokalen Prüfung
`f8a43b84109d75e2b3424e120889d2387835ea1ae8307d53e73189b44ef943bf`.
