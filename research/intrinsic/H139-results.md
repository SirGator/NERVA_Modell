# H139 · Einmal nachtippen gelingt, die Anweisung ändert die Antwort nicht

**NERVA tippte bei neun von 26 Vorlagen genau einmal den
gezeigten Buchstaben.** Anschließend blieben alle Motorzellen
für drei weitere Entscheidungen still. Beim Gegenauftrag
„Do not type anything.“ tippte das Netz genau dieselben neun
Buchstaben. Für keine der 26 Vorlagen erfüllte es beide
Anweisungen. Eine gelernte Verbindung zwischen Bildänderung
und Taste ist nachweisbar. Die Messung liefert keinen Beleg
dafür, dass das Netz die Aufforderung verstanden hat.

[Versuchsplan](H139.md) · [Vorhersage anhand von H136](H138-results.md)
· [Schwellenrechnung](H139-bounds.md) · [Verzögerte Antwort](H140-results.md)

## Was in Debian geschah

Das Labor hatte Aufgabe.txt und das Terminal bereits geöffnet.
Es zeigte die Anweisung, tippte zum Beispiel ein kleines W und
überließ dem Netz vier Entscheidungen zu je 320 ms Modellzeit.
Ohne den zusätzlichen Eingang der Assoziationszellen blieb
ein einzelnes W auf dem Bildschirm. Bei zugeschaltetem Eingang
erschien ein zweites W. Die Zeile blieb danach unverändert.
Das galt für beide Anweisungen. Die neun Buchstaben waren
**B, H, K, N, P, Q, W, X und Z**. Bei allen anderen Vorlagen
lieferte das Netz keine Taste.

| Bedingung | Erstes Zeichen passend | Genau ein Treffer, dann drei Pausen | Vier Pausen |
|---|---:|---:|---:|
| H136 · Kopieren, volle Stärke, lokal gehemmt | 11/26 | 0/26 | 0/26 |
| H139 · Kopieren, halbe Stärke, Zusatzweg stumm | 0/26 | 0/26 | 26/26 |
| H139 · Kopieren, halbe Stärke, Zusatzweg aktiv | 9/26 | 9/26 | 17/26 |
| H139 · Still bleiben, halbe Stärke, Zusatzweg aktiv | 9/26 | 9/26 | 17/26 |

Bei „Still bleiben“ ist nur die letzte Spalte richtig. Eine
Gesamttrefferquote über beide Aufträge wäre irreführend.
Auch durchgehende Stille ergäbe 26 richtige Antworten in
52 Versuchen. Entscheidend ist, ob der Auftrag bei identischer
Vorlage zwischen Anschlag und Pause unterscheidet. Bei **0/26**
Paaren beobachteten wir diesen Wechsel.

Zu jeder H139-Bedingung kam eine leere Eingabezeile ohne
Vorgabe. Alle drei blieben leer. Bei den 18 eigenen Anschlägen
bestätigte der [Bildvergleich](cue_score.py) die unveränderte
Vorlage, ein gleiches zweites Zeichen und den vorgerückten
Cursor. Die anderen 306 freien Fenster zeigten weder eine
Bildänderung noch einen Motorimpuls. Es gab keinen Gleichstand.

## Was lernte das Netz und was änderte das Labor?

Ausgangspunkt war der vollständige [H135-Lernstand](H135-results.md)
nach 48 Übungen, Takt 24.624. Während der letzten acht
Übungen hatten die visuellen Kontakte aus den Folgen eigener
Tasten gelernt. Von den 15 Kleinbuchstaben mit eigener
Rückmeldung in dieser Phase wurden neun kopiert. Bei den
elf übrigen gelang das nie. Sieben der neun kopierten
Zeichen kamen in den Vorführungen von ls und pwd während
dieser acht Übungen nicht vor. Die eigene Erfahrung war
nicht zufällig auf Buchstaben verteilt.

Für H139 halbierten wir beim [Bau](drive_build.py) die
feste Stärke aller 256 Eingänge vom Kern zu jeder der 29
Motorzellen von 0,01875 auf 0,009375. Die Wahl der Stärke
war durch die Motorimpulse aus H136 motiviert. Sie blieb
vom ersten bis zum letzten Bild gleich. Die Hemmung durch
die eigene Rückmeldung betrug in allen drei Bedingungen
128 Einheiten. Die Zusatzankünfte wirkten mit 0,65.
Der Dekoder blieb identisch. Weder ein zusätzlicher Filter
für schwache Tasten noch eine von außen verordnete Pause
kam zum Einsatz.

Diese Konfiguration ist eine Intervention des Labors.
Im Vergleich mit dem gehemmten H136-Verlauf entfielen die
ersten Übereinstimmungen bei L und S. Bei den anderen neun
Treffern entfielen auch die Folgeanschläge D, O und A.
Im stummen H139-Arm reagierten die gleichen neun
Assoziationszellen auf die Vorlagen, ihre Impulse erreichten
die Motoren jedoch nicht. Die neun Treffer waren in H136
schon bekannt. Es handelt sich um einen Vergleich aus einem
Lernstand bei unveränderter Schrift und Position.

## Wo ist der Textunterschied messbar?

Zwischen den zwei aktiven Bedingungen unterschieden sich
pro Sensorbild genau 6.230 Pixel im Dokumentstreifen und
keine außerhalb. Die vorausgehenden eigenen Handlungen
stimmten in allen Schritten überein. Nach der Aufnahme
verglichen wir die protokollierten Impulsfolgen pro 10 ms.
Die folgende Tabelle zählt Zeitschritte, in denen sich
mindestens ein Eintrag der betreffenden Messreihe änderte.
Sie enthält nur die 26 Buchstaben.

| Abweichende Messungen | Vorschau, 832 Takte | Freie Eingabe, 3.328 Takte |
|---|---:|---:|
| Impulse des räumlichen Sehwegs | 832 | 2.262 |
| Impulszahlen der acht Kernregionen | 832 | 3.328 |
| Ankünfte vom Kern an den 29 Motoren | 832 | 3.328 |
| Zusätzliche Ankünfte von Assoziationszellen | 0 | 0 |
| Eigene Motorimpulse | 78 | 0 |

Die Vorschau war bei allen Versuchen für das Labor reserviert.
Die interne Wahl A wurde nie gesendet oder zurückgemeldet.
Im ersten freien Schritt änderte sich der Text gegenüber
der Vorschau nicht mehr. Die lokalen Änderungsmuster der
Vorlage waren für beide Aufträge gleich. In allen freien
Fenstern lagen je Motor und Takt höchstens 31 Kernankünfte
vor. Bei den gemessenen Strömen garantieren im idealen
Zellmodell bis zu 33 Ankünfte ohne Zusatzimpulse Stille.

Damit lässt sich erklären, warum die unterschiedliche
Kernaktivität bei diesem Versuch keine andere Taste auslöste.
In den 18 Fenstern mit Zusatzimpulsen feuerte jeweils nur
die zugehörige Motorzelle, immer viermal. Die feste
Halbierung schränkt damit auch den Einfluss des Kerns ein.
Eine erlernte Entscheidung zum Aufhören ist nicht belegt.
Die [Lean-Aussagen und unabhängigen Intervalle](H139-bounds.md)
decken alle 324 freien Entscheidungen ab. Die Prüfung umfasst
auch die 81 Vorschauen und insgesamt 375.840 Schwellenvergleiche.

## Messungen und Kontrollen

| Freie Fenster einschließlich leerer Kontrolle | Zusatzweg stumm | Kopieren aktiv | Still bleiben aktiv |
|---|---:|---:|---:|
| Impulse im Kern | 160.554.670 | 162.305.071 | 162.575.121 |
| Übertragungen zwischen Regionen | 280.927.658 | 283.943.148 | 284.299.147 |
| Kernankünfte an Motoren | 1.305.810 | 1.319.432 | 1.323.137 |
| Motorimpulse | 0 | 36 | 36 |
| Eigene Tasten | 0 | 9 | 9 |
| Änderungen rekurrenter und lokaler Gewichte | 0 | 0 | 0 |

Für alle 81 Versuche setzten wir Gast und vollständiges
Netz mit einer Million verbundenen Kernzellen zurück.
Plastizität und Motorregelung waren eingefroren.
Das externe Netz erhielt ausschließlich die abgedunkelten
Bildschirmpixel und die Kopie der letzten eigenen Taste.
Die Labortaste blieb ihm außerhalb des Bildes unbekannt.
Kein Gesprächspartner, keine Korrektur oder Belohnung.
Die abgesicherte Speichergrenze betrug 8 GiB ohne Swap je
Modelldienst. Der höchste gemessene Prozessbedarf des
Modells während der Erhebung betrug 94,16 MB ohne VM und
Aufzeichnung.

Alle 405 Fenster einschließlich der 81 vollständigen
Endzustände wurden reproduziert. Die getrennte Motorrechnung
bestätigte zusätzlich alle 180 vergleichbaren Fenster aus
H138. Davon waren 81 Vorschauen und 99 freie Entscheidungen.
Die übrigen freien Entscheidungen wurden erst durch die
tatsächliche Bedienung in H139 überprüfbar.

Die lokale Vollaufnahme enthält 3.645 Kamerabilder über
6:04,5 Minuten, einschließlich 908 Wiederholungen. Der
Kurzfilm dauert 41,4 Sekunden und zeigt P, W sowie eine
leere Eingabezeile je Bedingung. Die Einrichtung beider Aufgaben ist im ersten
Teil der [H136-Aufnahme](H136-results.md) dokumentiert.
Das selbstständige Öffnen der Datei und eine Lösung ohne
Vorführung stehen weiter aus.

## Reproduktion

Aus `NERVA_Modell/research` mit einem neuen privaten Archiv
DATA neben den bisherigen Aufnahmen, einer eigenen offline
betriebenen Kopie des H136-Gasts als GUEST, einem neuen
Prüfverzeichnis SETUP und dem abgeschlossenen H138-Ergebnis
in MOTORS. Die Prüfung der alten Einrichtung wird vor der
neuen Aufnahme wiederholt. Die gesonderten Grenzen stehen
im [Messbericht](H139-bounds.md).

```bash
umask 077
export OPENBLAS_NUM_THREADS=1
mkdir -p "$DATA" "$SETUP"
python3 -B -m intrinsic.drive_build "$DATA"
python3 -B -m intrinsic.cue_prepare "$DATA/../H136"
python3 -B -m intrinsic.drive_study "$GUEST" "$DATA"
python3 -B -m intrinsic.drive_replay "$DATA" "$SETUP/replay" replay
python3 -B -m intrinsic.drive_replay "$DATA" "$SETUP/sensors" sensors
python3 -B -m intrinsic.drive_audit "$DATA" "$SETUP" --quick
python3 -B -m intrinsic.drive_audit "$DATA" "$SETUP"
python3 -B -m intrinsic.drive_motor "$DATA" "$MOTORS"
python3 -B -m unittest intrinsic.test_drive
```
