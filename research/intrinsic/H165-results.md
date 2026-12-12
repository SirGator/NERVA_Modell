# H165 · Wirkt der Motorzustand aus dem Unterricht nach?

[Plan](H165.md) · [Getrennte Rechnung](passive_motor.py) · [Vollständiges Netz](passive_network.py) · [Tests](test_passive_motor.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/b4780a9bf8581e21061302c5c98479474121ab4b/research/validation/CheckPassiveMotor.lean)

**Der Lernzeitpunkt verändert den Motorzustand nach dem Unterricht.
Die ersten freien Wahlen aus H162 bleiben bei allen fünf Varianten
erhalten.** Die Unterschiede in den gespeicherten Motorzellen
betrafen nur b, k, n und q. Genau diese vier Buchstaben kamen
in den Vorführungen vor. Bei den Prüfzeichen w und x blieben
die Motorzustände innerhalb jeder Gruppe gleich.

## Unterricht ab dem gemeinsamen Anfang

[H162](H162-results.md) verwendete für die Tests den tatsächlich
gespeicherten Motorzustand nach dem Unterricht in [H156](H156-results.md).
Hier starteten alle Rechnungen vor dem Unterricht beim gemeinsamen
H135-Zustand, einschließlich der Rückmeldung der letzten Taste k.
Für jedes der 96 Bilder je Gruppe liefen lokale Zähler und Motorik
gemeinsam weiter. Im Unterricht konnte kein Vorschlag den Gast
verändern. Auch die beiden Varianten mit 95 Aktualisierungen durchliefen
alle 96 Bilder und 3 072 Motortakte. Nur die erste Aktualisierung
der Lernzähler entfiel.

Die ursprüngliche Rechnung reproduzierte in allen 288 Fenstern
die lokalen Ströme, Motorimpulse, Ladungen und Vorschläge sowie
alle drei Motorendzustände. Die folgende Tabelle vergleicht die
anderen Rechnungen mit dieser Referenz. Pro Feld stehen zuerst
die Takte mit einem geänderten Impulsmuster an den 29 Motorzellen,
dann die Fenster mit einem anderen gesperrten Vorschlag.

| Variante | Passend | Umgekehrt | Gemischt |
|---|---:|---:|---:|
| Vorher | 127 / 9 | 166 / 9 | 275 / 15 |
| Wiederholt | 99 / 7 | 161 / 6 | 210 / 14 |
| Aktuell 95 | 15 / 0 | 7 / 0 | 15 / 0 |
| Vorher 95 | 99 / 7 | 161 / 6 | 234 / 14 |

„Vorher“ beginnt mit dem letzten H135-Bild. „Wiederholt“ nimmt
beim ersten Schritt das erste Unterrichtsbild als Vorgänger.
Beide verwenden danach jeweils das vorangehende Bild.
Bei „Aktuell 95“ änderte sich am Ende nur die Motorzelle b.
Bei den drei verzögerten Varianten änderten sich jeweils die
vier genannten Zellen. Die Restladungen stimmten bis auf q bei
„Wiederholt“ im gemischten Zweig mit der Referenz überein.

## Erste Entscheidungen beim Test

Für alle fünf Varianten verglichen wir die hier berechneten
Vorschläge mit den zugehörigen Vorschlägen in H162. In
[H159](H159-results.md) waren es je Variante 120 gesperrte
Vorschläge und 60 erste freie Entscheidungen, in
[H161](H161-results.md) 288 gesperrte und 108 erste freie.
**Keine dieser Ausgaben änderte sich durch das Fortschreiben
der Motorzustände im Unterricht.** Damit bleibt der in H162
beobachtete Gewinn bei „Now“ auch nach dieser Kontrolle bestehen.

Jedes Feld zählt richtige / vertauschte Paare aus zehn in H159
und 18 in H161. Richtig bedeutet, dass die erste freie Wahl
beim Kopierauftrag der Vorlage entsprach und beim Gegenauftrag
eine Pause war. Bei einem vertauschten Paar trat die Kopie
nur beim Gegenauftrag auf. In beiden Archiven kommen dieselben
vertrauten Aufträge vor.

| Archiv | Unterricht | Aktuell | Vorher | Wiederholt | Aktuell 95 | Vorher 95 |
|---|---|---:|---:|---:|---:|---:|
| H159 | Passend | 6 / 0 | 6 / 0 | 6 / 0 | 6 / 0 | 6 / 0 |
| H159 | Umgekehrt | 0 / 4 | 0 / 8 | 0 / 6 | 0 / 4 | 0 / 6 |
| H159 | Gemischt | 0 / 0 | 2 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| H161 | Passend | 12 / 0 | 18 / 0 | 18 / 0 | 12 / 0 | 18 / 0 |
| H161 | Umgekehrt | 0 / 6 | 0 / 12 | 0 / 15 | 0 / 6 | 0 / 15 |
| H161 | Gemischt | 0 / 0 | 6 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |

Die sechs zusätzlich gelungenen Paare im passenden Zweig von H161
betreffen „Now“. Die sechs im gemischten Zweig betreffen „and do not“.
Im gemischten Zweig verschwinden sie ebenso wie die zwei „Kindly“-Paare
aus H159 bereits beim Austausch des ersten Vorgängerbilds. Damit
bleibt die Empfindlichkeit gegenüber der Anfangsbedingung bestehen.

## Kontrolle am zusammenhängenden Netz

Für die Variante „Vorher“ haben wir zusätzlich das vollständige
Netz mit einer Million Kernzellen aus dem gemeinsamen Anfang
laufen lassen. Grundlage ist der geprüfte H159-Quellstand.
Für den Unterricht schalteten wir nur die vorhandene lokale
Aktualisierung ein. Das Netz erhielt die archivierten Sensorbilder
und eigenen Tastenrückmeldungen. Nach jeder Unterrichtsfolge
luden wir den ganzen neuen Zustand in das unveränderte
H159-Prüfprogramm.

Nach je 96 Bildern aller drei Folgen waren die 44 000 000 Bytes
der Kernzellen je Gruppe exakt gleich wie im jeweiligen
H156-Original. Auch die gespeicherte Sensorik und die eigenen
Tastenkopien stimmten überein. Die veränderlichen Kontextzähler,
Motorzellen und Ladungen prüften wir gesondert gegen die lokale
Rechnung. Der volle Lauf bestätigte die archivierten Kernsignale,
die neu berechneten Ströme und die Motorrechnung in insgesamt
864 Fenstern. Davon entfielen 288 auf den Unterricht, 180 auf
H159 und 396 auf H161.

Beim ersten Versuch stoppte der Vergleich nach der ersten
Unterrichtsfolge. Die ältere Leseroutine für H108 erwartete höchstens
16 MiB Kopfgröße. Der H156-Zustand einschließlich Vorgängerbild
benötigte 18 886 027 Bytes im Kopf. Die H165-Prüfung liest
jetzt das H156-Format mit dessen eigener Kennung, einer Grenze
von 32 MiB und exakter Dateilänge. Die erste Datei blieb erhalten.
Der erneute Lauf erzeugte denselben vollständigen Zustand mit
SHA-256 `b19f9708654f1d319933ee4c03cb2e67458f65cfc69f723e0dd503d198b3f7ef`.

## Aussagebereich

Lean zeigt unter den Voraussetzungen eines vollständigen Kernsignals,
eines identischen Anfangs und einer von neuen Vorschlägen unabhängigen
Eingabefolge die Gleichheit von getrennter und gemeinsamer Rechnung.
Das gilt auch bei geänderter Motorregel. Der letzte Schritt darf
die erste freie Wahl sein, einschließlich einer Pause.
Ein Gegenbeispiel zeigt, dass schon die zweite freie Wahl nach
veränderter Rückmeldung anders ausfallen kann.

Es gab keinen neuen Gastlauf. Die privaten Filme aus H156, H159
und H161 zeigen die ursprünglichen Handlungen. Die späteren
Folgen einer geänderten Taste sind offen. Ein neuer Versuch im
Gast sollte mit zurückgehaltenen Texten prüfen, ob bei gleichem
Satzanfang und gleicher Reihenfolge der Verben eine geänderte
Anweisung die Antwort umkehrt. Ebenso bleibt zu untersuchen,
wie sich der veränderte Motoranfang bei einer Prüfung mit den
vier Unterrichtsbuchstaben auswirkt.

## Reproduktion

Voraussetzungen und Arbeitsverzeichnis wie in der
[Anleitung für H161](H161-reproduction.md). Die H162-Ergebnisse
liegen unter `$ROOT/setup-H162/H159.json` und `H161.json`.
Die folgenden Befehle vergleichen die Nachrechnungen mit diesen
privaten Originalen oder richten die Referenzen in einer frischen
Arbeitskopie ein. Für den Vollvergleich wird zusätzlich die
lokale Rust-Umgebung aus H156 benötigt.

```bash
set -eu
umask 077
export OPENBLAS_NUM_THREADS=1
CHECK=$(mktemp -d "$ROOT/check-H165.XXXXXXXX")
mkdir -p "$ROOT/setup-H162"
for h in H159 H161
do
    python -B -m intrinsic.learning_lag "$ROOT/$h" "$CHECK/$h.json"
    if ! test -e "$ROOT/setup-H162/$h.json"
    then
        cp --no-clobber "$CHECK/$h.json" "$ROOT/setup-H162/$h.json"
    fi
    cmp "$CHECK/$h.json" "$ROOT/setup-H162/$h.json"
done
python -B -m unittest discover -s intrinsic -t .
python -B -m intrinsic.passive_motor "$ROOT" "$CHECK/summary.json"
systemd-run --user --scope -p MemoryMax=8G -p MemorySwapMax=0 -p CPUQuota=1000% \
    python -B -m intrinsic.passive_network "$ROOT" "$CHECK/summary.json" "$CHECK/core"
cd ../../NERVA_Math
lake env lean -j2 -DwarningAsError=true research/validation/CheckPassiveMotor.lean
```

Die getrennte Rechnung ergab bei Wiederholung dieselbe Datei.
Der vollständige Prüfbericht enthält auch einen laufabhängigen
Speicherhöchstwert. Bei einer Wiederholung sind vor allem die
Zustandsprüfsummen und Fensterzahlen zu vergleichen.

| Datei im privaten Original | SHA-256 |
|---|---|
| `setup-H165/summary.json` | `ac59b8df5a64c1a775dd9db516f7950e7b2b6bb9e43601c21ddc736384c428ac` |
| `setup-H165/core/summary.json` | `9714ac2113602a29bb896d5705049af55be923918fc65204b3cd76c2698030e7` |
