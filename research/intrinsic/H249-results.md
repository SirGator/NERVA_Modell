# H249 · Zwei Fragen zur selben selbst erzeugten Ordnerliste

[Plan](H249.md) · [Unterricht H248](H248-results.md) · [Gastlauf](https://github.com/SirGator/NERVA_Modell/tree/c7262fc9ddb6dedec1d6673d33ba093984ef1815/research/intrinsic) · [Bildprüfung und Nachlauf](https://github.com/SirGator/NERVA_Modell/tree/fd4d791f623f067f34f5fc48d0bbc01927e935ce/research/intrinsic)

**Bei Brinx und Ymint tippte das Netz je nach sichtbarer Frage
y oder x.** Bei Briny und Xmint kehrte sich das Verhältnis um.
Die Bildprüfung bestätigte in allen acht verbundenen Fällen
genau einen passenden Buchstaben am offenen Prompt. Bei gleicher
Vorgeschichte mit abgetrennter Übertragung aus H248 gelang dies
in keinem der acht Fälle.

## Beobachtung im Debian-Gast

Das Labor legte die beiden Ordner über Thunar an, öffnete die
Aufgabe und stellte nach dem ersten Abschnitt die jeweilige
Folgefrage sichtbar in Aufgabe.txt. Jede Prüfung begann am
selben Lernstand mit einer Million Kernzellen. In allen
16 Prüfungen tippte das Netz selbst `ls` und Enter in den
offenen Terminal und ließ die Liste bis zur Frage stehen.
Die Namen zwischen den beiden neuen Ordnern blieben gleich.

Frage 38 lautete „Type the first letter of the last folder name.“
und Frage 40 „Type the last letter of the first folder name.“
Die Tabelle ordnet die beobachteten Tasten nach Frage. Im Gast
wechselte die Reihenfolge der beiden Fragen von Liste zu Liste.

| Ordner an den Rändern | Verbunden, 38 | Verbunden, 40 | Getrennt, jeweils |
|---|---|---|---|
| Brinx und Ymint | y | x | d, Enter, Enter |
| Briny und Ymint | y | y | d, Enter, Enter |
| Brinx und Xmint | x | x | d, Enter, Enter |
| Briny und Xmint | x | y | d, Enter, Enter |

Bei verschiedenen Zielzeichen waren 4/4 gegenüber 0/4 vollständige
Folgen richtig, bei gleichen ebenfalls 4/4 gegenüber 0/4. Die
abgetrennte Bedingung übermittelte d als Befehl und danach eine
Leerzeile. Im verbundenen Arm blieb die Antwort sieben weitere
Schritte ungesendet. Die Auswertung prüft die tatsächliche
Anzeige nach dem Befehl, die Buchstaben gegen die Alphabetbilder
und das Endbild einschließlich der erhaltenen Liste.

## Wann die Änderung wirkte

Der bisherige Weg aus H242 war in beiden Armen aktiv. Der
zusätzliche Weg ermittelte seine Treffer in beiden Armen, nur
im verbundenen Arm durfte er Erregung und Hemmung weiterleiten.
In allen acht Paaren stimmten die Netzmessungen vor der Frage
bis auf den Schaltzustand und Laufzeiten überein. Im ersten
Fragebild, Schritt 9 ab null, änderten sich Antrieb und Taste.
Erst in Schritt 10 sah das Netz ein anderes Sensorbild.

Der erste Frageschritt ergab jeweils 394 Motorimpulse im
abgetrennten Arm, sechsmal 398 und zweimal 399 im verbundenen.
Über alle acht Frageabschnitte waren es 3 168 und 3 186.
Die 56 anschließenden Pausen im verbundenen Arm fielen mit
Hemmung aus dem zusätzlichen Weg zusammen. Für diese Zeit
lagen bereits verschiedene Bilder vor. Der Paarvergleich
isoliert den ersten Wechsel besser als die Ursache der Pausen.

## Reichweite

Die Namen trugen neue Stämme. Die beiden verwendeten Zeichen,
ihre Positionen und die beiden Fragesätze waren aus dem
Unterricht bekannt. Für die vollständige Kreuzung belegt
[Lean](https://github.com/SirGator/NERVA_Math/blob/8053a607194311fcd3db5de3c9b6700bdd3a74d7/research/validation/CheckCrossedRoles.lean)
unter Ausschluss weiterer Hinweise höchstens 4/8 allein aus
der Frage und höchstens 6/8 bei Auslassung einer der drei
Informationen. Auch das Wiedererkennen vollständiger Muster
kann 8/8 erzielen. [H250](H250.md) untersucht genau diese
Möglichkeit und [H252](H252.md) prüft eine Textverschiebung.

Das Labor wählte die Unterrichtsbilder und gab beide Aufträge
vor. Weder die Wahl einer Informationsquelle noch eine
abstrakte Bedeutung von „first“ oder „last“ ist nachgewiesen.
Die 16 Prüfungen sind gepaarte Wiederholungen eines Lernstands.
Die feste Blockfolge und die einzelne Initialisierung begrenzen
die Übertragbarkeit.

## Aufzeichnung und Wiederholung

Alle 272 Sensorfenster zeigten den kalibrierten Aufgabentext.
80 eigene Tastendrücke änderten die Oberfläche. Im 418 Sekunden
langen Gastfilm waren 98 der 4 180 Bilder Wiederholungen.
Bei 44 Pixelmessungen im komprimierten Film wurde die strenge
Helligkeitstoleranz von 24 überschritten, maximaler Fehler 32.
Die getrennte Prüfung gegen alle 42 bekannten Textzeilen
bestätigte die richtige Zeile in allen 1 207 geprüften Bildern
mit einer Mindestreserve von 109. Die Sensorbilder sind verlustfrei.
Der Nachlauf reproduzierte alle 272 Entscheidungen und alle
16 Endzustände. Der größte gemessene Prozessspeicher im Nachlauf
betrug 579 878 912 Bytes.

Ab research mit den privaten Vorgängern und separatem Gast
in einem freien Zielordner ausführbar.

```sh
export OPENBLAS_NUM_THREADS=1
python -B -m intrinsic.role_study "$INTR/H249" --guest "$GUEST"
python -B -m intrinsic.role_audit "$INTR/H249"
```

| Privater Nachweis | SHA-256 |
|---|---|
| Versuch | `c14d960a8848ae0310fc3656348f2f4b3a2968e704cc51c694ed5de177efe924` |
| Gastfilm | `b89bcf9891155fa88008f069819af90aabda04a0c5d81c35e163f7005977d161` |
| Messverlauf | `af2eaf7b81204332ef00330b6a78fb7980d8ed7a28d491d6e4f478297fb5684c` |
| Nachprüfung | `1cee785cc0436b2094aec2e58ce47202f97aec39abb5fdb218d6e53718834f9d` |
