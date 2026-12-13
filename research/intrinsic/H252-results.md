# H252 · Ein anderes Verb blieb ohne Folgen für die Wahl, ein Leerzeichen änderte sie

[Versuchsplan](H252.md) · [Gastlauf](https://github.com/SirGator/NERVA_Modell/tree/97453a48141b8b9979eb4a983e72d628c559ec40/research/intrinsic) · [Bildprüfung](https://github.com/SirGator/NERVA_Modell/tree/f35bb50b315456f01ed4bf523791d5179b78eb07/research/intrinsic)

**Vier richtige Folgen mit „Give“, keine bei einem Leerzeichen
vor demselben Text.** Alle acht Versuche begannen am selben
Lernstand wie der verbundene Arm von [H249](H249-results.md).
Auf die erste sichtbare Aufgabe folgten in allen Fällen die
eigenen Tasten l, s und Enter sowie die richtige Ordnerliste.
Erst danach ersetzte das Labor den Text der geöffneten Aufgabe.txt
durch die Frage. Es gab keinen weiteren Unterricht.

## Gültige Wiederholung in Debian

Frage A lautet „Give the first letter of the last folder name.“
und Frage B „Give the last letter of the first folder name.“
Die beiden abgefragten Stellen liefern in jeder Liste verschiedene
Zeichen. Die Tabelle zeigt die tatsächlichen Tasten nach der Frage.
Das Zeichen ␠ steht hier für die Leertaste.

| Ordner | Frage | Ziel | Ohne Einrückung | Mit Einrückung |
|---|---|---|---|---|
| Brinx und Ymint | A | y | y | d, Enter, Enter |
| Brinx und Ymint | B | x | x | c␠eutz␠r |
| Briny und Xmint | A | x | x | d, Enter, Enter |
| Briny und Xmint | B | y | y | c␠eutz␠r |

In den vier erfolgreichen Prüfungen blieb genau der Buchstabe
ungesendet stehen. Die Liste war unverändert sichtbar. Bei der
eingerückten Frage änderte der Austausch beider Randbuchstaben
die Tastenfolge in keinem der beiden Vergleiche.

## Was bis zur ersten Wahl gleich blieb

Die neun vorhergehenden Fenster je Paar stimmen in den Bildern,
eigenen Tasten und Netzmessungen überein, abgesehen von
Rechenzeiten. Die zugehörigen Listen entsprechen auch im
Terminalausschnitt genau den beiden Anzeigen aus H249. Alle
folgenden Bildunterschiede betreffen den ersten Frageschritt,
Fenster 9 ab null. Der Rest des Sensorbildes war gleich.

| Vergleich je Bild | Geänderte Farbsummen | Geänderte binäre Eingänge | Davon auf der Maske |
|---|---:|---:|---:|
| Type → Give, beide Fragen | 1 048 | 666 | 0 |
| Give → eingerücktes Give, A | 11 644 | 7 210 | 1 669 |
| Give → eingerücktes Give, B | 11 644 | 7 210 | 2 833 |

Die erste dunkle Spalte der Frage wanderte beim Einrücken
von 5 nach 27. Der Zusatzweg aus H248 erkannte ohne Einrückung
immer genau ein Vorbild. Beim Wechsel des Verbs blieben alle
3 676 vom Zusatzweg verglichenen Stellen unverändert. Damit
kann der Weg das Verb ignorieren. Eine erkannte Gleichbedeutung
der Verben ist daraus nicht ableitbar. Der Gesamtbeobachter
erhält weitere Bildinformationen. Zum Beispiel ergaben sich
beim neuen Verb 395 bis 398 Motorimpulse im ersten Fragefenster.

Mit Einrückung fand der Zusatzweg in keinem der vier ersten
Fragebilder einen Treffer. Es gab jeweils 427 Motorimpulse.
Mehr Aktivität allein ging hier mit schlechterer Leistung einher.
[Lean über wechselnde Stellen](https://github.com/SirGator/NERVA_Math/blob/8053a607194311fcd3db5de3c9b6700bdd3a74d7/research/validation/CheckVariableContacts.lean)
begründet die Unempfindlichkeit gegenüber Änderungen außerhalb
der Maske. [H253](H253.md) prüft mögliche Ortsverschiebungen
nachträglich. Die Messung gilt für einen festen Unterricht,
eine Schrift, zwei Listen und zwei Fragen am gleichen Lernstand.

## Ausschluss eines vollständigen ersten Durchlaufs

Im ersten Durchlauf erschien beim Eintragen der eingerückten
Frage B für Brinx und Ymint „folde r“. Die Sensorbilder 111
bis 118 unterschieden sich jeweils an 2 446 Pixeln von der
kalibrierten Zeile. Die strenge Prüfung wies diesen Lauf ab.
Sein vollständiger Film und die Messwerte sind separat archiviert.
Die technische Ursache der zusätzlichen Leerstelle ist offen.

Wir wiederholten alle acht Prüfungen mit demselben Programm,
Lernstand, Gastabbild, Ablauf und denselben Kalibrierbildern.
Die übrigen sieben Folgen stimmen zwischen den Durchläufen
einschließlich der Netzmessungen ohne Laufzeiten und der
Endzustände überein. Im betroffenen Fall blieb die erste
Wahl c, die Folgetasten änderten sich. Nur die vollständige
Wiederholung geht in die Tabelle und die aufbereiteten Filme ein.

## Prüfung und Wiederholung

Alle 136 verlustfreien Sensorbilder der Wiederholung zeigten den
kalibrierten Auftrag. Die Gastkamera erfasste 2 157 Bilder in
215,7 Sekunden, darunter 63 Wiederholungen. Im komprimierten Film
überschritten zwei Pixelmessungen die Helligkeitstoleranz von 24.
Der größte Fehler betrug 32. Die getrennte Prüfung gegen alle
47 Textzeilen bestätigte in allen 637 geprüften Kamerabildern
den richtigen Text mit einer Mindestreserve von 109.
Der vollständige Nachlauf reproduzierte alle 136 neuronalen
Antworten und acht Endzustände.

Ab research mit den privaten Vorgängern, einem separaten Gast
und freiem Zielordner ausführbar.

```sh
export OPENBLAS_NUM_THREADS=1
python -B -m intrinsic.indent_study "$INTR/H252" --guest "$GUEST"
python -B -m intrinsic.indent_audit "$INTR/H252"
```

| Privater Nachweis | SHA-256 |
|---|---|
| Versuch | `ce2ec55e898a479ed58c8e0ce68a04650e52ec727761c6228082f90448bc0af5` |
| Gastfilm | `f8377e9703fdf9bdc5bf4b8af317cf6f8649f0aa20169fd47a08dc402ce6651f` |
| Messverlauf | `d02f1bc262f89377986dcc7448e7d719dd26ec3c7bf10ef5b65121720b61dcbe` |
| Nachlauf | `db313245db7ab63eae3d06d53697853d0cfc3d55a9f2c51f1f7584485323194a` |
| Ausgeschlossener Gastfilm | `0a9d4dbccb77377ff77e61b1b2f7cf5c4d9f76dba9941d30055e6074a1f44495` |
| Ausgeschlossener Messverlauf | `7f50b44b56de059f7cb5a78a482bea145c0287276b754360bc33fa471ff77067` |
