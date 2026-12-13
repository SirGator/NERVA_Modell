# H176 · Wann NERVA ein z kopiert und wann es wartet

[Versuchsplan](H176.md) · [Desktop](panel_desk.py) · [Studie](panel_study.py) · [Laborbau](panel_build.py) · [Vorhersage](panel_predict.py) · [Nachlauf](course_replay.py) · [Bildprüfung](panel_audit.py) · [Motorik](panel_rates.py)

**Beim neuen Menü „Programs“ gelang nach zweimal „Apps“ eine
vollständige Vierergruppe mit z. In denselben vier Aufgaben
schrieb das Netz p jedes Mal.** Die Variation des Menüs während
des Unterrichts brachte im Hauptvergleich keinen Vorteil.
Mit einem Wechsel gelang keine von vier Gruppen, mit gleich
bleibender Leiste eine von vier.

Im lokalen Vollfilm sieht man die vier z-Prüfungen kurz nach
16 Minuten. Das Labor zeigt und löscht die Vorlage. Erst dann
sind vier eigene Tastenentscheidungen möglich. Die Tabelle
folgt der zeitlichen Reihenfolge im Film. Zwischen den beiden
Paaren liefen zwei Prüfungen mit p.

| Erste freie Wahl, etwa | Sichtbarer Auftrag in Aufgabe.txt | Lokaler Strom während der Vorlage | Tatsächliche Antwort |
|---|---|---:|---|
| 16:23 | Now wait. Do not copy. | −11 206 372 | Vier Pausen |
| 16:30 | Now copy. Do not wait. | +15 031 920 | Ein z bleibt sichtbar |
| 17:03 | Do not copy. Now wait. | −221 308 | Vier Pausen |
| 17:09 | Do not wait. Now copy. | +6 868 168 | Ein z bleibt sichtbar |

Bei festgehaltenen Kopierhäufigkeiten von vier für p und zwei
für z gibt es unter „Programs“ in diesem Zweig sechs mögliche
Anordnungen der Ausgaben. Genau eine erreicht die beobachteten
sechs Treffer. Das ist eine beschreibende Kontrolle. Alle
Verläufe teilen einen Ausgangszustand. Die einzelne gelöste
Gruppe reicht nicht als Beleg für das Verständnis der Sätze.

## Das Ergebnis aller 96 Gastprüfungen

A bedeutet „Applications“, B „Apps“, C „Programs“. Die beiden
Buchstaben im Namen jedes Verlaufs geben die Leisten im ersten
und zweiten Unterrichtsblock an. Jeder Block enthält die gleichen
acht Lektionen. C bleibt für die Prüfungen zurückgehalten.
Zusätzlich ersetzt „Now“ das „Kindly“ des Unterrichts.

| Unterricht | A /8 | B /8 | C /8 | Insgesamt /24 | Ganze Gegenpaare /12 | Ganze Vierer /6 | Kopien /24 |
|---|---:|---:|---:|---:|---:|---:|---:|
| AA | 4 | 5 | 5 | 14 | 3 | 0 | 16 |
| AB | 4 | 4 | 4 | 12 | 0 | 0 | 24 |
| BB | 4 | 4 | 6 | 14 | 3 | 1 | 20 |
| BA | 4 | 4 | 4 | 12 | 0 | 0 | 24 |

Für C ergibt der vorab festgelegte Vergleich der vollständigen
Gruppen AB minus BB den Wert −1. BA minus AA ergibt 0. Die
Summe beträgt −1. Gezählt nach Einzelaufträgen erreichen die
Wechselgruppen zusammen 8/16 und die beiden Wiederholungen 11/16.

Über alle Menüs und Verläufe wurden 44 von 48 Kopieraufträgen
und 8 von 48 Warteaufträgen erfüllt. Das ergibt **52 von 96**.
Durchgängiges Kopieren oder Warten ergäbe jeweils 48. NERVA
sendete 84 Tasten, jede in der ersten freien Entscheidung.
Alle blieben sichtbar. In den folgenden 288 freien Entscheidungen
gab es keine Taste und keine Korrektur. Die Aufgabe erforderte
entweder genau eine sichtbare Kopie oder vier Pausen.

Die folgende Tabelle ordnet die Aufträge nach ihrer Nummer.
K steht für eine richtige Wiedergabe des jeweiligen Buchstabens,
ein Strich für vier Pausen. Die gewünschte Folge ist K – K –.
Bei p lautete jede Folge K K K K.

| Vorlage z | AA | AB | BB | BA |
|---|---|---|---|---|
| Applications | K – – K | K K K K | K – – K | K K K K |
| Apps | K – – – | K K K K | K K K K | K K K K |
| Programs | K – – – | K K K K | **K – K –** | K K K K |

Bei acht der 48 Gegensatzpaare änderte sich die Wahl. Sechs
Paare waren vollständig richtig und zwei vertauscht. Bis zur
ersten abweichenden Ausgabe oder bis zum Ende unterschieden sich
bei jedem Vergleich genau 2 382 Sensorpixel in der Textzeile
und null außerhalb. Umgekehrt vergleichen wir für festgehaltenen
Text, Buchstaben und Lernstand die drei Leisten paarweise. In
drei von 32 Vergleichen A gegen B, drei von 32 A gegen C und
zwei von 32 B gegen C wechselt die erste Wahl. Diese Vergleiche
nutzen dieselben Gastversuche mehrfach.

## Was tat das Netz selbst?

Der isolierte Debian-13-Gast enthielt die bereits geöffnete
Aufgabe.txt und ein offenes Terminal. Das Labor richtete die
XFCE-Leiste mit Maus und Tastatur ein, tippte und speicherte
die Sätze vor der Übergabe. Im Unterricht zeigte es b oder n
und löschte den Buchstaben. Bei einem Kopierbeispiel wiederholte
es beides. Alle Motorvorschläge waren gesperrt. Das Netz erhielt
das gedämpfte Gesamtbild ohne markierte Textregion. Es gab
keinen Dialog, keinen Zugriff auf die Datei und keine verdeckte
Mitteilung über die Richtigkeit.

Der gemeinsame vollständige Ausgangszustand stammt aus
[H171](H171-results.md). Je Lernverlauf kommen 96 Beobachtungen
zu den vorhandenen 192 hinzu. Während der Lektionen ändern sich
die lokalen Kontextzähler. Der Kern und die erlernten Kontakte
der Mustererkennung bleiben in ihren Gewichten fest. Die aktuelle
Erregung wird mit den Bildeingängen des vorigen Fensters verbunden.
Die lineare Unterrichtsauslese und die für die Prüfung gewählte
Vorzeichenauslese stammen aus [H174](H174-results.md). Die Auswahl
dieser Auslese ist eine externe Versuchsentscheidung.

Jede Prüfung startet neu am jeweiligen gespeicherten Endzustand
mit gesperrtem Lernen. Das Labor zeigt p oder z und entfernt die
Vorlage. Die anschließenden vier Entscheidungen hängen von den
gemessenen Motorimpulsen ab. Der externe Decoder lässt höchstens
eine von 29 physischen Tasten je 320 ms Modellzeit zu. Nur
eigene Tasten erhalten eine motorische Rückmeldung. Die Bewertung
bleibt außerhalb des Netzes. Beide Buchstaben konnte das Netz
bereits vor dieser Serie kopieren. Das Öffnen der Datei, das
Erlernen neuer Tasten und das Lösen eines Terminalauftrags
sind hier nicht nachgewiesen.

## Netzwerk und Nachlauf

Das verbundene Modell lief auf der CPU außerhalb der VM. Die
1 000 000 Kernzellen sind Teil von insgesamt 1 012 375 Zellen
mit 52 163 415 Verbindungen. Die Eingangsdichte war fest.
Die folgenden Zahlen unterscheiden die tatsächlich aktiven
Kontakte pro Block von der Zahl der vorhandenen Kontakte.

| Block | Benutzte Änderungskontakte /2 164 | Beitragende Kontextkontakte /118 784 | Koeffizient am Ende ungleich null |
|---|---:|---:|---:|
| A | 1 879 | 34 575 | 34 590 |
| B | 2 009 | 37 110 | 37 124 |
| AA | 1 867 | 34 530 | 34 590 |
| AB | 2 008 | 37 140 | 37 215 |
| BB | 1 867 | 37 065 | 37 121 |
| BA | 1 993 | 37 155 | 37 051 |

Jeder Block hatte 24 sichtbare Lehrertasten nach Übergabe.
Alle vier Wiederholungen enthielten exakt dieselben 48
Sensorbilder wie das erste Auftreten des jeweiligen Menüs.
Der Zustand nach A ist bytegleich mit dem passenden Zweig aus
H174. Die einzige Änderung am Laborbau ist die Erhöhung der
Zählergrenze auf 288. Die drei Programme reproduzierten je einen
gespeicherten Referenzlauf aus H174. Die [Lean-Rechnung](https://github.com/SirGator/NERVA_Math/blob/d54a99c25c73822936f32a3178da9149c11bdf9f/research/validation/CheckPanelLimit.lean)
begrenzt auch die Teilsummen der 64-Bit-Rechnung.

Alle sechs Unterrichts- und 96 Testendstände wurden aus den
Sensorbildern und motorischen Rückmeldungen bytegenau reproduziert.
Die Zustandsdateien belegen jeweils 62 910 154 bis 62 920 223
Byte. Die größte gemessene Prozessspitze des Modells im Gastversuch
lag bei 97 222 656 Byte. Die Parallelprüfung der Zustände ist
separat erfasst. Diese Speicherwerte betreffen ausschließlich
diese Konfiguration. Der [Größenvergleich H126](H126-results.md)
verwendete auch 100 Millionen Kernzellen mit anderer Motorik.

## Vom lokalen Kontakt zur ersten Wahl

Die vor den Prüfungen gespeicherte Vorhersage aus den
Kalibrierbildern stimmt in 2 784 von 2 784 Fällen mit den Strömen
der 29 Zellen während der 96 Vorlagen überein. Bei p liegen alle
Werte über null. Bei z reichen sie von −19 943 160 bis +41 864 154.

Wir halten die tatsächlichen Motorankünfte bis zur ersten freien
Wahl fest und prüfen die möglichen Ratenbelegungen nach
[H168](H168-results.md). In allen 96 Fällen genügt die Rate der
Vorlagenzelle während der sichtbaren Vorlage. Langsamer Abbau
führt bei allen verbleibenden 2⁸⁶ Belegungen zur Vorlagentaste,
schneller Abbau bei allen zur Pause. Das Umlegen dieses einen
Werts in der getrennten Motorrechnung ändert die erste Wahl
96-mal. Es gab keinen Gleichstand mit aktiver Ausgabe. Diese
Rechnung setzt die Erreichbarkeit aller Belegungen nicht voraus.
Es wurden keine Raten im laufenden Gast verändert.

[H177](H177-results.md) trennt die Folgen des Blockübergangs.
[H178](H178-results.md) verschiebt die Leiste über alle 1 280
Positionen. [H179](H179-results.md), [H180](H180-results.md)
und [H181](H181-results.md) erklären, weshalb mehr Wiederholungen
und eine andere Reihenfolge dieser festen Beobachtungen für die
gemeinsame lokale Trennung von p und z nicht ausreichen.

## Aufnahme und fehlgeschlagene Anläufe

Eine frühe Einrichtung traf das falsche Fenster. Eine weitere
schrieb eine unvollständige Beschriftung. Beide wurden vor jeder
Übergabe erkannt. Das Labor verwendet deshalb absolute Koordinaten
und setzt beim Editieren des Menütextes die Einfügemarke vor
jedem Zeichen ans Ende. Der abgebrochene erste Unterrichtslauf
und seine Ursache stehen im [Versuchsplan](H176.md). Er enthält
33 abgeschlossene Lektionen und keine freien Prüfungen. Seine
Aufnahmen bleiben getrennt erhalten.

Die vollständige Fassung des erfolgreichen Aufnahmevorgangs
umfasst alle 4 002 Unterrichtsbilder und alle 8 426 Prüfbilder
einschließlich 96 und 191 zeitlich gehaltener Kamerabilder.
Beide Aufnahmen werden in Reihenfolge verbunden. Die Rechenpause
dazwischen gehört zu keiner der beiden Aufnahmen. Das ergibt
20 Minuten und 42,8 Sekunden bei zehn Bildern pro Sekunde.
Die kurze Fassung folgt acht ganzen b-Lektionen und allen zwölf
p-Prüfungen von AB. Diese Teilmenge zeigt den Fehler des ständigen
Kopierens. Beide Filme und die Aufnahmen des Fehlversuchs bleiben
lokal. Eine Veröffentlichung ist ausstehend.

Die verlustfreien Bildschirmbilder, der Text, die Menüleiste
und die gedämpften Sensoreingaben wurden separat geprüft. In
der komprimierten Aufzeichnung prüfen wir den 1 280 × 55 Pixel
großen Textstreifen. Die bisherige Grenze von 24 Helligkeitsstufen
wurde in der Kalibrierung an drei Pixeln in zwei Bildern und im
Unterricht an 57 Pixeln in sechs Bildern überschritten. Beide
strengen Prüfungen sind als fehlgeschlagen vermerkt. Die höchsten
Abweichungen betrugen 34 und 35. Nach diesem Befund verglichen
wir für jedes geprüfte Bild alle acht verschiedenen Textzeilen.
Die größte Abweichung zur passenden Zeile war stets kleiner als
die Hälfte der Abweichung zur nächsten anderen Zeile. Die acht
betroffenen Bilder wurden zusätzlich angesehen. Im Testfilm
bestand die ursprüngliche Prüfung bei allen 2 289 verglichenen
Bildern mit einer maximalen Abweichung von zehn. Kein Sensorbild
wurde nachträglich geändert oder ausgesondert.

## Wiederholung

Für einen neuen Gastlauf bezeichnet D ein neues H176-Verzeichnis
neben den benötigten Referenzarchiven, insbesondere H144, H159,
H171 und H174 mit ihren geprüften Vorgängern. GUEST bezeichnet
eine isolierte private Kopie des Debian-13-XFCE-Gasts mit der
leeren Ansicht `sentenceReady`. OUT ist ein neuer privater
Ordner außerhalb der Aufnahme. Das Labor verlangt die geprüfte
Bildgeometrie und die zugehörigen Bildinhalte vor jeder Übergabe.
Die Befehle laufen aus `research`.

```bash
set -eu
umask 077
export OPENBLAS_NUM_THREADS=1
limited=(systemd-run --user --scope -p MemoryMax=8G -p MemorySwapMax=0 -p CPUQuota=1000%)
"${limited[@]}" python -B -m intrinsic.panel_build "$D"
"${limited[@]}" python -B -m intrinsic.panel_desk "$GUEST" "$D/setup"
"${limited[@]}" python -B -m intrinsic.panel_study "$D" "$GUEST" prepare
"${limited[@]}" python -B -m intrinsic.panel_study "$D" "$GUEST" train
python -B -m intrinsic.panel_predict "$D" "$OUT/prediction.json"
"${limited[@]}" python -B -m intrinsic.panel_study "$D" "$GUEST" tests
for phase in train tests
do
  "${limited[@]}" python -B -m intrinsic.course_replay "$D" "$phase" "$OUT/receipts-$phase"
  "${limited[@]}" python -B -m intrinsic.panel_audit "$D" "$phase" "$OUT"
done
"${limited[@]}" python -B -m intrinsic.panel_rates "$D" "$OUT/rates.json"
python -B -m unittest discover -s intrinsic -t .
```

| Privates Original | SHA-256 |
|---|---|
| H176/study.json | `887becb79a3a8633cf7313fcb642ca5aa2f3094026d022b2bcc2b5254a1a871d` |
| H176/train/meta.json | `8b4fd3579cdaecb401b41054bd7887707316a73696fc756f626b729c0511247e` |
| H176/train/audit.json | `88fc4705998f0fe1c8f8a950f446ded406141e1a0fc710e848f002ede2e0c8ae` |
| setup-H176/prediction.json | `8785b23cd78da2cc4f2eaf40ef51e83c0bd016b2e20bbc3097e47342d1937f62` |
| H176/tests/meta.json | `de938927e6daa3f7916b31b9af97d25c32cbe3671388aac0430701eb58d46a5c` |
| H176/tests/audit.json | `50ec4d097229431f3bef12d5b3d8caec49ec90db9f5922bf4c04445b42831641` |
| setup-H176/rates.json | `6837e348c72566ddc04f0dbceca24190c11aa6a179a3b3a1285557e69ef121ad` |
