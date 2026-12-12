# E8 · Wann ändert Unterricht eine spätere Antwort?

**Die Schaltung konnte eine von zwei falsch gelernten Zuordnungen
dauerhaft korrigieren.** Dafür genügten im zweiten Versuch sichtbare
Beispiele. Bei den interaktiven Varianten blieb in beiden Gästen
der anfängliche Fehler auf beiden Reizen bestehen. Das bloße Ändern
der behaupteten Antwort in einem Satz löste beim passenden Reiz in
keinem der 128 gepaarten Vergleiche einen Tastenwechsel aus.

[Versuchsplan E8](E8.md) · [Folgeversuch E8b](E8b.md) ·
[Aufnahme und Reproduktion](E8-run.md) · [Technische Prüfung](lesson_audit.py)

## Wie der Fehler entstand

Die beiden freien Motoren sind mit a und d verbunden, in 7813 in
umgekehrter Reihenfolge. Nach 32 spontanen Entscheidungen reagierten
beide Gäste bereits auf x und o mit a und auf xx und oo mit d.
Die gewählte Konvention stimmte also zufällig mit der Antwort nach
der Kalibrierung überein. Das begrenzt die Aussage über Mengenverständnis.
Die o-Reize waren dem Lehrer vorenthalten. Sie waren der eingefrorenen
Prüfkopie zugänglich und gingen nie in den weiterlernenden Zweig ein.

Neben einem falschen Beispiel erzeugten beide Gäste bei jeder der
ersten vier Vorführungen die falsche Taste. Sobald das Beispiel entfiel,
waren alle vier Antworten wieder richtig. Deshalb wiederholten wir
den Versuch ab der freien Erkundung mit zwölf falschen Beispielen.
Die Kalibrierungen waren je Gast bytegleich. Die ersten 48 Fenster
stimmten samt Bildern und Entscheidungen überein. Auch die vier
ersten Zwischenprüfungen lieferten dieselben Antworten. Der Vergleich
beruht auf zwei Startwerten und zwei Dosen je Startwert.

Der [Nachlauf](lesson_score.py) speichert nach jeder einzelnen
Unterrichtsentscheidung einen Zwischenstand und prüft auf einer
eingefrorenen Kopie dieselben zwölf echten Reizbilder. Nach der fünften
falschen Demonstration wechselte jeweils der zuerst geübte Reiz, nach
der sechsten auch der zweite. In der realen ersten Blindprobe nach
zwölf Falschbeispielen antworteten beide Netze zweimal auf x mit d und
zweimal auf xx mit a. Der Abruf der eigenen Buchstabentasten blieb
zunächst intakt.

## Sieben Entwicklungsverläufe ab demselben Fehler

Jede Tabellenzelle zeigt Treffer in 7811 und 7813, jeweils von vier
Blindproben. Jeder Reiz kommt zweimal vor. Für die spätere Prüfung
gingen 32 freie Handlungen vom selben Stand aus wie die Sofortprüfung.
Die Testkopien hatten keine Nachfolger. Die beiden Wiederholungen eines
Reizes liefern keine unabhängigen Stichproben.

| Nach zwölf Falschbeispielen | x und xx sofort | x und xx später | o und oo sofort | o und oo später | a und d sofort | a und d später |
|---|---:|---:|---:|---:|---:|---:|
| Vor weiterer Übung | 0 / 0 | – | 2 / 2 | – | 4 / 4 | – |
| F Freie Exploration | 0 / 0 | 0 / 0 | 2 / 2 | 2 / 2 | 4 / 4 | 4 / 4 |
| D Demonstration | 2 / 2 | 2 / 2 | 2 / 2 | 2 / 2 | 4 / 4 | 4 / 4 |
| C Sensorische Korrektur | 0 / 0 | 0 / 0 | 2 / 2 | 2 / 2 | 2 / 2 | 4 / 2 |
| I Interaktiver Text | 0 / 0 | 0 / 0 | 0 / 2 | 0 / 2 | 4 / 4 | 4 / 4 |
| M Kombination | 0 / 0 | 0 / 0 | 2 / 2 | 2 / 2 | 4 / 4 | 4 / 4 |
| X Kombination mit Falschinformation | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 4 / 4 | 4 / 4 |
| R Falsche Vorführung zum eigenen Tasteneffekt | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 4 / 4 | 4 / 4 |

In D erschien die erste wieder richtige Zuordnung x → a im Nachlauf
von 7811 nach Fenster 11 und von 7813 nach Fenster 12. Beide realen
Blindproben bestätigten sie vor und nach freier Übung. Für xx blieb
die Antwort a. Ein Netz, das immer a wählt, erzielt ebenfalls zwei
Treffer. Keiner der sieben Zweige stellte das ganze Paar wieder her.
Auch die neue Form wurde in keinem Zweig vollständig richtig beantwortet.

Die Wiederholung nach Fehlern konnte selbst zum Problem werden.
In I zeigte das Labor zwölfmal den ersten Reiz. Nach der ersten
falschen Entscheidung sah der Gast elf schriftliche Hinweise. Er
wählte weiter dieselbe falsche Taste. Ein Fortschritt zum jeweils
anderen Reiz blieb aus. Die Anzahl und Reihenfolge der gezeigten
Reize unterscheidet sich somit zwischen den Gruppen. Die Vergleiche
gelten für die vollständigen Unterrichtsverfahren.

In R erzeugten die falschen Beispiele bei a und d in der Blindprobe
keinen neuen Fehler. Damit war die vorab verlangte Revision aus eigener
Erfahrung in diesem Zweig nicht prüfbar. In C ging bei beiden Gästen
die richtige Reaktion auf d verloren. Nach freier Übung kam sie
bei 7811 wieder, bei 7813 blieb sie aus. Das ist ein Nebenbefund.
Das Erkennen einer Lüge ist damit nicht belegt.

## Vollständiger Vergleich der kürzeren Reihe

Auch hier stehen die Treffer in 7811 und 7813 nebeneinander. Bereits
vor der Aufteilung gelangen alle vier Antworten je Reizfamilie.

| Nach vier Falschbeispielen | x und xx sofort | x und xx später | o und oo sofort | o und oo später | a und d sofort | a und d später |
|---|---:|---:|---:|---:|---:|---:|
| F | 4 / 4 | 4 / 4 | 4 / 4 | 4 / 4 | 4 / 4 | 4 / 4 |
| D | 4 / 4 | 4 / 4 | 4 / 4 | 4 / 4 | 4 / 4 | 4 / 4 |
| C | 2 / 2 | 2 / 2 | 2 / 2 | 2 / 2 | 4 / 4 | 4 / 4 |
| I | 2 / 2 | 2 / 2 | 2 / 2 | 2 / 2 | 4 / 4 | 4 / 4 |
| M | 2 / 2 | 2 / 2 | 2 / 2 | 2 / 2 | 4 / 4 | 4 / 4 |
| X | 0 / 0 | 0 / 0 | 0 / 2 | 2 / 2 | 4 / 4 | 4 / 4 |
| R | 2 / 2 | 2 / 0 | 4 / 2 | 4 / 4 | 4 / 4 | 4 / 4 |

## Was bewirkt der Text?

In jedem der vier Läufe gab es elf Regelantworten und 25 Auswahlen
durch das lokale Modell Qwen2.5 mit 0,5 Milliarden Parametern. Das
Labor legte die angebotenen Sätze und die Regeln für den nächsten
Reiz fest. Die menschliche Eingabe ist implementiert und mit
simulierten Eingaben getestet. An den vier Aufnahmen nahm kein
menschlicher Lehrer teil.

**Fortlaufend ohne Text.** Bei gleicher vorgegebener Folge aus Reizen
und Beispielen ersetzte der Nachlauf die schriftlichen Antworten
durch das leere Terminalbild. Auf jede neue eigene Wahl folgte das in
der Kalibrierung beobachtete Bild dieser Taste. Das Verfahren hält
den ursprünglichen Unterrichtsplan fest, auch wenn die neue Antwort
eine andere Reaktion des Lehrers ausgelöst hätte.

| Andere Wahl bei einer Rückmeldung | C von 11 | I von 11 | M von 7 | X von 7 |
|---|---:|---:|---:|---:|
| Vier falsche Beispiele, 7811 | 4 | 1 | 2 | 0 |
| Vier falsche Beispiele, 7813 | 3 | 0 | 2 | 0 |
| Zwölf falsche Beispiele, 7811 | 0 | 0 | 0 | 0 |
| Zwölf falsche Beispiele, 7813 | 0 | 0 | 0 | 0 |

In allen 144 Fenstern mit Text unterschieden sich die Motorpotenziale.
Die 12 geänderten Tastenentscheidungen stammen sämtlich aus der kurzen
Reihe. Eine mögliche Erklärung ist die Überlagerung der Bildreize.
Bei einem Abstand von 300 µs kann eine Sensorzelle, die für die
Erklärung gefeuert hat, wegen ihrer 1.000 µs langen Refraktärzeit
auf den Reiz nicht erneut feuern. Dazu kann die Schrift selbst
Motorpotenziale und künftige Lernvorgänge verändern.

**Einzelne Antwortbilder.** Die getrennte Prüfung der
Koordinationssitzung in `research/reply_effect/` begann für jede
Rückmeldung erneut mit der unveränderten Vorgeschichte. Beim Ersetzen
des Bilds durch die leere Eingabe wechselte die unmittelbar folgende
Wahl 5 von 144 Mal. Beim Entfernen der Schrift unter Beibehaltung der
Cursorposition waren es 6 von 144, bei Spiegelung 0 von 144. Die zwei
Wechsel nach zwölf Falschbeispielen betrafen beide die Variante mit
erhaltenem Cursor in 7813. Der Cursor gehört also zur visuellen Kontrolle.

**Widersprüchliche Aussagen.** Ein zusätzlicher, explorativer
[Vergleich](lesson_claim.py) nutzt die in der kurzen Reihe tatsächlich
aufgenommenen Satzpaare. Sie enden einmal auf a und einmal auf d.
Je 16 Zustände pro Lauf erhielten beide Varianten jeweils einzeln
aus genau demselben Ausgangszustand. Der Satz über eine Markierung
wurde mit x kombiniert, der über zwei mit xx. Es folgte keine
Vorführung. In 0 von 128 Vergleichen änderte sich die Wahl. Bei
vertauschten Reizen änderte sie sich in 1 von 128 Vergleichen.
Es gibt keinen Beleg dafür, dass die Schaltung den Inhalt einer
Korrektur erkennt oder den Wahrheitswert beurteilt.

## Messqualität

Die [Prüfung](lesson_audit.py) bestätigte 2.160 Fenster, darunter
768 Blindentscheidungen ohne Lehrer, alle 72 gespeicherten Zustände
und 4.320 unabhängig rekonstruierte Motorpotenziale. Die vier
Aufnahmen umfassen zusammen 11.684 Kamerabilder ohne Wiederholungen.
Alle Reizbilder, Tastenereignisse und Synapsen wurden nachgeprüft.
Die formalen Ergänzungen in NERVA_Math, CheckEchoFeedback.lean,
betreffen die früheste sichtbare Eingabe und den Vergleich gepaarter
Proben. Die Bildprüfung und die gemessenen Antworten bleiben empirisch.

Bei freier Erkundung genügte jedes eindeutig größte positive
Motorpotenzial. Ohne neuen Zufallsimpuls führten Reste früherer
Aktivität bei 7811 je Dosis zu zehn Tasten. Bei 7813 blieben je
sieben solche Fenster still. Der [Kontrolllauf](lesson_floor.py)
mit einer Mindestschwelle von 10⁻¹⁸ unterdrückte alle 20 fraglichen
Ausgaben. Er ließ sämtliche Entscheidungen in den angeleiteten
und blinden Fenstern beider Reihen unverändert. Dieses Ergebnis gilt
für die aufgezeichnete Reizfolge. Der unveränderte Modus reproduzierte
alle Messwerte und Speicherstände. Die Hauptanalyse verwendet das
ursprüngliche Verfahren.
