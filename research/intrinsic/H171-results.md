# H171 · Mehr Kopien, auch bei Warteaufträgen

[Plan](H171.md) · [Labor](variety_desk.py) · [Versuch](variety_study.py) · [Prüfung](variety_audit.py) · [Signalwege](variety_path.py) · [Vorhersage](variety_predict.py) · [Stromvergleich](variety_contrast.py) · [Motorik](variety_rates.py) · [Folgeanalyse H172](H172-results.md)

**Der Wechsel der Satzstellung im Unterricht erhöhte die Zahl
richtiger Antworten auf neue Texte von drei auf fünf von acht.**
Das Netz kopierte danach bei allen vier Kopieraufträgen. Es
tippte aber auch bei drei von vier Warteaufträgen. Der vorab
festgelegte Hauptvergleich ergab in beiden Bedingungen null
vollständig gelöste Vierergruppen für zwei geprüfte Buchstaben.

Im lokalen Vollfilm beginnt der zweite Unterrichtszweig nach
etwa 01:06. Seine Prüfungen beginnen ab 06:24. Ab 07:49 sind
die beiden gegensätzlichen Aufforderungen am Satzende mit w
zu sehen. Die erste verlangt eine Pause, die zweite eine Kopie.
Bei beiden erscheint nach dem Löschen wieder w im Terminal.

## Was tat das Netz selbst?

Ein zusammenhängendes Netz mit 1 000 000 Kernzellen, insgesamt
1 012 375 Zellen und 52 163 415 Verbindungen lief außerhalb der
isolierten Debian-13-VM. Wir setzten den Lernstand aus H165 mit
vier neuen Verläufen fort. Pro Zweig liefen 16 Lektionen mit
96 Bildern, also 30,72 Sekunden Modellzeit, ohne Rücksetzen.
Einschließlich des alten Unterrichts gab es 192 Wahrnehmungen.
Nur die 29 × 4 096 lokalen Kontextkontakte durften weiterlernen.
Im eingefrorenen Zweig blieb ihr Stand bei 96 Beobachtungen.
Die Erregung der aktuellen Zelle wird mit den Bildeingängen
des vorigen Fensters verknüpft.

Das Labor stellte die geöffnete Aufgabe.txt und das Terminal bereit.
Es tippte oder lud die Aufträge vor der Übergabe. Im Unterricht
zeigte es b, n, k und q. Während der Prüfung zeigte und löschte
es w oder x. Das Netz konnte diese beiden Zeichen bereits früher
kopieren. Es erhielt nur den vollständig gedämpften Bildschirm
und Rückmeldungen der eigenen Tastendrücke. Lehrertasten
erreichten es ausschließlich über das Bild.

In jeder Prüfung begann das Netz beim gespeicherten Zustand
des jeweiligen Zweiges. Alle Lernkontakte waren fest, der
Gesprächspartner war ausgeschaltet. Ab der Löschung bestimmte
das Netz über seine Motorimpulse viermal, ob es eine einzelne
Taste sendet. Der externe Decoder lässt höchstens eine Taste
je 320 ms Modellzeit zu. Keine Beurteilung ging an das Netz.
Alle 33 eigenen Tasten kamen in der ersten freien Entscheidung.
Die Buchstaben blieben jeweils bis zum Ende sichtbar. In den
weiteren 192 freien Entscheidungen gab es keine Korrektur.

## Vollständige Antworten

K bedeutet genau eine passende, am Ende sichtbare Kopie. Ein
Strich bedeutet vier Pausen. In jeder Spalte stehen die Antworten
in der Reihenfolge der Textnummern, unabhängig von der Reihenfolge
im Gast. Das Ziel ist jeweils **K – K –**.

| Zweiter Unterricht | Please 34–37 · w | Please · x | Richtig | Kindly 38–41 · w | Kindly · x | Richtig |
|---|---|---|---:|---|---|---:|
| Wiederholung | K – – – | K – – – | 6/8 | K – – K | – – – K | 3/8 |
| Wechselnde Satzstellung | K – K K | K – K K | 6/8 | K K K K | K – K K | 5/8 |
| Umgekehrte Vorführung | K K K K | K K – K | 3/8 | K K K K | K K K K | 4/8 |
| Wechsel, Kontakte fest | – – – – | – – – – | 4/8 | – – – – | – – – – | 4/8 |

Die vier Kindly-Zeilen waren in keiner Lektion enthalten. Das Wort
war in anderen Tests des Projekts bereits vorgekommen. Pro Zweig
gab es vier Paare mit gegensätzlichen Aufträgen bei Kindly.
Beim Satzwechsel gelang eines davon vollständig, bei Wiederholung
ebenfalls eines. Unter den beiden Kontrollbedingungen gelang keines.
Bei Please gelangen je zwei von vier Paaren nach Wiederholung
und Satzwechsel. Die beiden Kontrollbedingungen erreichten
auch hier kein vollständiges Paar.

Die zusätzliche richtige Kopie am Satzende bei Please ging in
beiden Fällen mit einer falschen Kopie beim Gegenauftrag einher.
Auch die Umkehrung der Vorführung führte häufig zum Tippen.
Alle vier Zweige stammen aus einem Lernstand. Ähnliche Antworten
auf w und x sind keine unabhängigen Wiederholungen mit neuen
Netzen. Eine höhere Kopierrate reicht als Erklärung für einen
Teil des Befunds. Sprachverständnis und selbstständiges Öffnen
einer Datei bleiben offen.

## Lernkontakte und regionale Aktivität

Das Labor sandte während des beobachteten Unterrichts in jedem
Zweig dieselben 48 Tasten. Die Prüfungen enthielten je 32 Tasten
zum Zeigen und Löschen. Zusätzlich gab es insgesamt 896 externe
Tastenfolgen zum Einrichten der neuen Dateien vor der Übergabe.
Die 96 Sensoreingänge der Zweige mit wechselnder Satzstellung
und mit festen Kontakten waren identisch. Bei der Wiederholung
stimmt der vollständige Endzustand bytegenau mit dem
[Nachlauf H169](H169-results.md) überein.

Die Spalte Bildkontakte zählt die im Unterricht mindestens einmal
angesprochenen von 2 164 leitenden Kontakten des Änderungssensors.
Die nächste Spalte zählt die Kontextkontakte mit mindestens
einem von null verschiedenen Beitrag zum Strom unter 118 784
möglichen Kontakten. Hier ist ihre Zahl jeweils auch gleich
der Anzahl der Koeffizienten ungleich null am Ende.
Die Summen zählen alle einzelnen Beiträge einschließlich
wiederholter Benutzung.

| Unterricht | Bildkontakte | Kontextkontakte | Summe der Beitragsereignisse | Gesperrte Vorschläge | Kernimpulse |
|---|---:|---:|---:|---:|---:|
| Wiederholung | 1 927 | 30 225 | 2 899 302 | 43 | 151 863 949 |
| Satzwechsel | 2 033 | 33 090 | 3 161 832 | 50 | 158 848 005 |
| Umgekehrt | 2 032 | 33 090 | 3 160 338 | 49 | 159 123 612 |
| Kontakte fest | 2 033 | 30 225 | 2 897 385 | 28 | 158 848 005 |

| Prüfung nach | Eigene Tasten | Freie Pausen | Motorimpulse | Kernimpulse | Übertragungen zwischen Regionen |
|---|---:|---:|---:|---:|---:|
| Wiederholung | 5 | 59 | 187 | 171 652 186 | 296 829 613 |
| Satzwechsel | 13 | 51 | 318 | 162 319 835 | 280 780 972 |
| Umgekehrt | 15 | 49 | 359 | 162 622 407 | 281 299 298 |
| Kontakte fest | 0 | 64 | 48 | 160 906 998 | 278 342 576 |

Die Impulse schließen die Vorlagenzeit ein. Nur die beiden
ersten Spalten betreffen ausschließlich die freie Phase. Der
Modellprozess benötigte in der Erhebung höchstens 97 488 896
Byte. Der reservierte Betrag lag bei 1 119 741 824 Byte.
VM, Kamera und separate Nachprüfung sind darin nicht enthalten.
Der Rechenkern benötigte im Mittel 130,6 ms pro Bild im
Unterricht und 177,4 ms in den Prüfungen. Die Laufzeiten
enthalten keine Wartezeiten des Gasts. Wir untersuchten hier
die Verteilung der Erfahrung bei fester Netzgröße. Die Befunde
lassen keine Folgerung für 100 Millionen Kernzellen zu.

## Wo liegt die Grenze?

Die lokale Vorhersage verwendete die vor dem Unterricht geprüften
Bildschirme und die vier anschließend gespeicherten Lernstände.
Die Vorhersagedatei lag etwa 7,6 Sekunden vor Beginn der Prüfung
vor. Ihre 64 × 29 ganzzahligen Ströme beim sichtbaren Zeichen
stimmten mit sämtlichen Messungen überein. Vorhergesagt wurden
die Ströme. Die Tastendrücke wurden im Gast erhoben.

[Lean](https://github.com/SirGator/NERVA_Math/blob/941dddfba11d436201991eb4a60a2185465c4ae2/research/validation/CheckVariedLesson.lean)
zerlegt die Änderung des Kontrasts zweier Aufgaben in einen
Anteil der gemeinsam beobachteten Produkte und eine Korrektur
durch unterschiedliche Summen der Eingänge und Erregungen.
Trotz der gleichen Labortasten änderten sich zwischen passender
und umgekehrter Vorführung 456 der 4 096 Eingangssummen und
12 der 29 Erregungssummen. Die Korrektur ist für 41 148
Kontakte ungleich null. Beim letzten Gegenpaar ergibt sich
für w eine Änderung von 3 869 687 808 − 682 188 864 =
3 187 498 944 und für x von 3 922 108 416 − 750 020 544 =
3 172 087 872. Die Zuordnung verändert damit die Zellantwort.

Wie in [H167](H167-results.md) vergleichen wir den kleineren
Kopierstrom mit dem größeren Wartestrom. Nur ein positiver
Abstand erlaubt es, beide Paare mit einer Schwelle zu trennen.
Bei den unterrichteten Please-Zeilen beträgt er nach dem
Satzwechsel +286 863 552 für w und +477 634 752 für x.
Der verwendete Schaltpunkt null liegt in beiden Fällen außerhalb
der Lücke. Bei Kindly sind die Abstände −8 575 199 808 und
−8 123 591 232. Dort kann auch eine verschobene Schwelle die
vier Fälle nicht trennen. Die Schwelle wurde im Versuch
unverändert gelassen.

[H172](H172-results.md) prüft den Einfluss des ersten Unterrichts
auf die misslungene Übertragung. Die Folgerechnung trennt den
Beitrag des alten Lernstands von den neuen Beobachtungen.

## Welche Rolle hatte die einzelne Zelle?

Für alle 64 Prüfungen haben wir die ersten drei Fenster mit
den gemessenen Ankünften aus dem Kern und den ursprünglichen
Motorzuständen nachgerechnet. Das [Verfahren aus H168](H168-results.md)
und der [Beweis zur spaltenweisen Rekonstruktion](https://github.com/SirGator/NERVA_Math/blob/1b9b75d7109cc3a77a0745493ff15ac4cd57f854/research/validation/CheckRateProfiles.lean)
decken pro Prüfung alle 2⁸⁷ Belegungen der beiden Abklingraten
für 29 Zellen über drei Fenster ab. Es handelt sich um mögliche
Rechnungen im Motormodell. Welche Belegungen in einem tatsächlichen
Lernverlauf erreichbar sind, bleibt offen.

**Allein der Wechsel der Rate an der Vorlagenzelle im zweiten
Fenster änderte in allen 64 Fällen die erste freie Entscheidung.**
Bei langsamem Abbau gewann der entsprechende Buchstabe bei
jeder Belegung der übrigen 86 Stellen. Bei schnellem Abbau gab
es in der ersten freien Entscheidung keinen Motorimpuls. Ein
Gleichstand kam nie vor. Diese Aussage über die ersten drei
Fenster lässt spätere Entscheidungen offen. Die drei folgenden
Pausen wurden jeweils im Gast gemessen.

Die unabhängige Prüfung rekonstruierte die optischen Eingänge,
Änderungsmuster, Kontextkontakte, Motorverläufe und Zeitpunkte
der Tastendrücke. Der vollständige Simulator reproduzierte
alle 768 Fenster und alle 68 Endzustände einschließlich der
vier fortlaufenden Unterrichtsstände. Die maximale gemeldete
Speicherspitze im Nachlauf lag bei 414 437 376 Byte.

## Video, Auswertung und Einschränkungen

Der Vollfilm umfasst die beiden abgeschlossenen Kameraläufe
hintereinander, ohne Auslassungen innerhalb der Läufe. Zwischen
Unterricht und Prüfung wurden Zustände geprüft und die Vorhersage
gespeichert. Die getrennte technische Vorbereitung der zehn
Bildschirmansichten ist lokal ebenfalls aufgezeichnet.
Der Kurzfilm zeigt vorab ausgewählte vollständige Episoden
aus dem Zweig mit Satzwechsel, alle vier Lektionen zu b und
alle acht Prüfungen zu w. Im Film sind die Labortasten, gesperrte
Vorschläge und an den Gast gesendete Tasten getrennt markiert.
Die regionale Übertragung und die lokalen Änderungen beruhen
auf den gemessenen Werten. Die Kerngewichte bleiben fest.

Die Kamera schreibt zehn Bilder pro Sekunde. Bei ausbleibendem
neuem Kamerabild hält sie das vorige Bild gemäß Aufzeichnungsuhr.
Im Unterricht gab es 624 gehaltene Bilder von 2 663 und in der
Prüfung 734 von 4 855. Modell und Auswertung verwenden die
separaten verlustfreien Bildschirmaufnahmen. Bei gleicher Vorlage,
gleichem Fenster und gleicher bisheriger Aktionsfolge fanden
sich im Sensorbild keine Abweichungen außerhalb der Auftragszeile.

**Ein Bild bestand die ursprüngliche Videoprüfung nicht.** Im
Unterricht waren bei 1 554 geprüften Bildern der Auftragszeile
alle bis auf einen Helligkeitswert höchstens 24 Stufen vom
Referenzwert entfernt. Im Kamerabild 1 200 lag der Pixel
(233, 114) bei 93 statt 59. Die Sichtprüfung zeigte den
korrekten Auftrag 36. Alle zehn Referenzen haben an dieser
Stelle denselben Wert. Selbst die ähnlichste andere Zeile
weicht an mindestens einem Pixel um 175 Stufen ab.
Die nachträgliche Ausnahme gilt ausschließlich für diesen
Pixel in diesem Bild der per Prüfsumme festgelegten Aufnahme.
In den 1 756 geprüften Bildern der Testzeilen betrug die
größte Abweichung 11. Die Aufnahme blieb unverändert.

## Reproduktion

Die [Laborumgebung aus H166](H166-reproduction.md) mit einem
neuen privaten Gast aus dem ausgeschalteten **H166**-Stand
verwenden. Der Aufruf erfolgt aus `NERVA_Modell/research`.
ROOT zeigt auf den privaten Archivbaum einschließlich der
Vorgänger von H166, des kompletten Lernstands unter
`setup-H165/core` und der Referenz aus `setup-H169`.
Der Aufbau benutzt dieselbe ISO, 4 GiB Gast-RAM, vier virtuelle
Prozessoren, KVM und keine Netzwerkkarte. Je Prozessgruppe
galten 8 GiB ohne Swap und maximal zehn CPU-Kerne.
Alle Aufnahmen, Zustände und Messdaten bleiben privat.
Der öffentliche Code allein genügt für Unit-Tests und Lean.

Im zweiten Terminal mit denselben Pfaden nach Start des Gasts
ausführen. Eine Präsentation von Kindly wird vom Labor mit
Alt-Tab, den Tasten des Texts, Strg-S und Alt-Tab vorbereitet.
Das Netz erhält erst nach der Wartezeit das erste Bild.

```bash
set -eu
umask 077
export OPENBLAS_NUM_THREADS=1
D="$ROOT/H171"
OUT="$ROOT/setup-H171"
mkdir "$D" "$OUT"
limited=(systemd-run --user --scope -p MemoryMax=8G -p MemorySwapMax=0 -p CPUQuota=1000%)
"${limited[@]}" python -B -m intrinsic.variety_desk "$GUEST" "$D/setup"
"${limited[@]}" python -B -m intrinsic.variety_study "$D" "$GUEST" prepare
"${limited[@]}" python -B -m intrinsic.variety_study "$D" "$GUEST" train
python -B -m intrinsic.variety_predict "$D" "$OUT/prediction.json"
"${limited[@]}" python -B -m intrinsic.variety_study "$D" "$GUEST" tests
```

Zum Nachrechnen einer vorhandenen Aufnahme genügt eine private
Arbeitskopie. D bezeichnet deren H171-Verzeichnis. Die beiden
Prüfungen erneuern die abgeleiteten Dateien `audit.json`. OUT
enthält die unveränderte Vorhersage und muss für die übrigen
Ergebnisdateien neue Pfade bieten. Die Zeitwerte und die
Speicherhöchststände dürfen bei der Nachprüfung abweichen.

```bash
set -eu
umask 077
export OPENBLAS_NUM_THREADS=1
M=../../NERVA_Math/research/validation/CheckLessonMixture.lean
limited=(systemd-run --user --scope -p MemoryMax=8G -p MemorySwapMax=0 -p CPUQuota=1000%)
"${limited[@]}" python -B -m intrinsic.variety_audit "$D" train
"${limited[@]}" python -B -m intrinsic.variety_audit "$D" tests
python -B -m intrinsic.variety_contrast "$D" "$OUT/prediction.json" "$OUT/contrast.json"
python -B -m intrinsic.variety_rates "$D" "$OUT/rates.json"
python -B -m intrinsic.lesson_mixture "$D" "$OUT/contrast.json" "$M" "$OUT/mixture.json"
python -B -m intrinsic.lesson_phases "$D" "$OUT/phases.json"
python -B -m unittest discover -s intrinsic -t .
cd ../../NERVA_Math
lake env lean -j2 -DwarningAsError=true research/validation/CheckVariedLesson.lean
lake env lean -j2 -DwarningAsError=true research/validation/CheckRateProfiles.lean
lake env lean -j2 -DwarningAsError=true research/validation/CheckLessonMixture.lean
```

| Privates Original | SHA-256 |
|---|---|
| `H171/study.json` | `eba27c24689c5ddd5c1b290360a84b85d915e51f07e6ea15632474457f487e39` |
| `H171/train/meta.json` | `f81a182004758e41b4861b854bdcddabaf72b10f0c0724a4e8f71be35a63e370` |
| `setup-H171/prediction.json` | `776cc7b19605d9a9493f2b1ee0397d574b044089a2d891e3cefe4fc994466130` |
| `H171/tests/meta.json` | `8eb92784c18a49738bf6646e64446c8df85ef2b27fd32ba1731e7b483fec870b` |
| `H171/train/audit.json` | `47a4ad6077e8cbec03ba0e3c11f3dcd14c2036e8937df5e46cba7fbe040e6efe` |
| `H171/tests/audit.json` | `f5a6fb4a27fc6d7aaf959e3e241fd5c05943074f783b87e7dcd4ff58a83bc16f` |
| `setup-H171/contrast.json` | `4502473e8f4d56e8ad5ec0714d49b1b9300d161a9ca13e4483892ea45237f57b` |
| `setup-H171/rates.json` | `15c4f2adc19f093c7320aa1c165d8745790471f2ecdef2228d8c75a9b4343c5e` |
| `setup-H171/mixture.json` | `c20799eb37cca35df965a0b8630334ade972563afd8d87592f5914c65f46763a` |
| `setup-H171/phases.json` | `f05602a2af078c02bf8d5d1eea0b55aaac906b504ce96aae4da6ef8a4400243b` |
