# H182 · Woher kommt der Unterschied zwischen p und z?

[Messung](panel_drive.py) · [Tests](test_panel_drive.py) · [Gastversuch H176](H176-results.md) · [Lean zur Differenz](https://github.com/SirGator/NERVA_Math/blob/4f06ffeef35437a22636602a80df53841c09ecdd/research/validation/CheckPanelDrive.lean) · [Lean zur Mehrheit](https://github.com/SirGator/NERVA_Math/blob/4f06ffeef35437a22636602a80df53841c09ecdd/research/validation/CheckPanelMajority.lean)

**Den größten Unterschied zwischen den beiden Zellen verursachten
die Bilder, auf denen im Unterricht ein Buchstabe erschien.**
Keines dieser Beispiele zeigte p oder z. Dennoch hatten die
beiden Zellen verschieden viele leitende Kontakte zu den Mustern
von b, n, k und q.

Die vier Verläufe aus H176 beginnen jeweils mit denselben 192
Beobachtungen aus H156 und H171. Wir verwenden ab dem ersten Bild
wie bei der Fortsetzung in H165 den vorigen Bildeingang. Dazu
kommen je 96 Bilder aus zwei Blöcken mit den Menüs Applications
(A) und Apps (B). Sämtliche gespeicherten Kontextzähler wurden
an den Zwischenständen und an allen vier Endpunkten reproduziert.
Die Rechnung verwendet die zwölf H176-Vorschaubilder und gibt
keine neuen Tasten an den Gast.

## Welches Fenster trägt wie viel bei?

Für den Bildkanal j sei Xⱼ die Summe seiner n verzögerten
Eingänge xₜⱼ. Für ein Abfragebild q setzen wir

    Fₜ(q) = Σⱼ (n xₜⱼ − Xⱼ) sign(n qⱼ − Xⱼ).

Dann ist der Unterschied der lokalen Ströme während der Vorlage
exakt Σₜ (zₚₜ − z𝓏ₜ) Fₜ(q). z zählt die bei der jeweiligen Zelle
leitenden Kontakte unter den momentan aktiven Änderungsmustern.
Lean beweist die Zerlegung und die Vorzeichenerhaltung bei einer
über alle Fenster gleichen positiv affinen Umrechnung von z.
Die numerische Prüfung vergleicht die Zerlegung mit der direkten
Kontaktrechnung für alle 29 Zellen.

| Sichtbares Ereignis | Anzahl je Verlauf | Verschiedene aktive Muster | Beitrag zum Unterschied p minus z |
|---|---:|---:|---:|
| Wechsel am Lektionsbeginn | 35 oder 36 | 216 bis 416 | +17 311 668 bis +24 122 848 |
| Zeichen erscheint | 72 | 81 bis 107 | +65 225 376 bis +96 199 920 |
| Zeichen verschwindet | 72 | 81 bis 107 | 0 |
| Keine Änderung über der Schwelle | 108 oder 109 | 0 | 0 |

Jede Grenze bezieht sich auf den summierten Beitrag der jeweiligen
Ereignisart für ein ganzes Bild und einen Verlauf. Beim Löschen
hatten beide Zellen immer 50 aktive Kontakte. Gleiche Beiträge
verschwinden in der Differenz, können aber beide Ströme verschieben.

## Welche örtlich verfügbare Information hilft?

Bei jeder nichtleeren Änderung hatten dieselben 15 von 29 Zellen
mindestens einen aktiven Kontakt. Der bloße Test auf Anwesenheit
liefert für diese Zellen also dieselbe Folge. Bei allen 96 Abfragen
ergab sich damit schnelles Abklingen. Anders verhielt sich die
strikte Mehrheit. Sie verlangt mehr leitende als nichtleitende
Kontakte unter den aktiven Mustern. Die Zahl a dieser Muster
steht der Zelle schon für die Hemmung zur Verfügung. Die
Musterimpulse und der Eingang für die Kontextstatistik sind zwei
verschiedene Größen.

| Erregung für die Statistik | AA /24 | AB /24 | BB /24 | BA /24 | Zusammen /96 |
|---|---:|---:|---:|---:|---:|
| Original z | 14 | 12 | 14 | 12 | 52 |
| Anwesenheit, z > 0 | 12 | 12 | 12 | 12 | 48 |
| Strikte Mehrheit, 2z > a | 18 | 18 | 18 | 16 | 70 |
| Irgendeine Musterzelle feuert | 12 | 12 | 12 | 12 | 48 |
| Positiver Teil von 32z − 15a | 12 | 12 | 12 | 12 | 48 |

Wir zählen hier passende **Stromvorzeichen**. Bei Kopieraufträgen
zählt ein nichtnegativer Strom, bei Warteaufträgen ein negativer.
Die Kontrolle mit beliebiger feuernder Zelle fasst die ganze
Musterpopulation extern zusammen und dient nur der Nachrechnung.
Zusätzlich untersuchten wir explorativ die Stärke der Mehrheit
ohne Sättigung, mit und ohne Rundung der halben Musterzahl, sowie
das Produkt aus z und beliebigem Feuern. Auch bei diesen drei
Rechnungen ergab sich durchweg langsames Abklingen für p und z.

Unter der strikten Mehrheit waren die Erregungsfolgen für p und z
identisch. Die 70 passenden Raten entsprechen 35 von 48 verschiedenen
Verlauf-Bild-Kombinationen, jeweils zweimal gezählt. Aufgeteilt
nach Menü waren es 16/32 bei Applications, 24/32 bei Apps und
30/32 bei Programs. Nur bei Programs gab es vollständig passende
Gruppen, zusammen sechs von 24. Die Auswahl der Mehrheit für den
[neuen Gastversuch](H183.md) erfolgte nach Kenntnis dieser Zahlen.

## Warum das Löschen wichtig bleibt

Beim Erscheinen von b, n, k und q erreichten beide Zellen immer
die Mehrheit. Beim Löschen genügten die 50 Treffer lediglich für
n und k mit 81 beziehungsweise 93 aktiven Mustern. Für b und q
waren es 107 und 104 Muster. Die breite Änderung zwischen Lektionen
erreichte bei beiden Zellen nie die Mehrheit.

Wir ziehen in einer getrennten Kontrollrechnung jeweils nur die
Erregungsbeiträge bestimmter Löschungen ab. Alle Bildeingänge
und die Zahl der Beobachtungen bleiben gleich. Ohne die 24
n-Löschungen pro Verlauf wurden alle 96 Raten schnell. Ohne die
zwölf k-Löschungen wurden alle langsam. Ohne beide blieben sie
langsam, wie bei der Kontrolle mit irgendeiner feuernden Zelle.
Das Weglassen der b- oder q-Beiträge hatte keine Wirkung.

Der Vorteil hängt also empfindlich von den verwendeten Lehrzeichen
und ihren Bildern ab. Er belegt weder eine allgemeine Erkennung
des Löschens noch ein Verständnis der beiden Anweisungen.

## Nachrechnung

D bezeichnet das private Verzeichnis mit den geprüften Archiven.
OUT ist ein neuer Dateipfad außerhalb dieser Archive.

```bash
export OPENBLAS_NUM_THREADS=1
python -B -m intrinsic.panel_drive "$D" "$OUT"
python -B -m unittest intrinsic.test_panel_drive
```

SHA-256 der lokalen Rechnung
`be12ccceaec7ea04b1cd6bf329b3514389d030a586d584b9a5611e1b36fc30f9`.
