# H170 · Zwei vorhergesagte Kopien bleiben sichtbar

[Plan](H170.md) · [Gasterhebung](repeat_guest.py) · [Prüfung](repeat_guest_audit.py) · [Tests](test_repeat_guest.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/2f1ed1fda0b14043b59ccaa40df51f9b95620e70/research/validation/CheckRepeatDecision.lean)

**Nach dem zweiten Unterricht kopierte das Netz bei „Please copy.
Do not wait.“ sowohl w als auch x genau einmal.** Die Buchstaben
blieben im Terminal sichtbar. Beim Umstellen derselben Sätze zu
„Do not wait. Please copy.“ blieben die Kopien aus. Die Kontrolle
mit derselben Bildfolge und gleicher Laufzeit bei eingefrorenen
Kontextkontakten blieb in allen acht Versuchen still.

Im durchgehenden Film ist die erste neue Kopie in Versuch 10
ab etwa 00:39 und die zweite in Versuch 11 ab etwa 00:43 zu
sehen. Die beiden Gegenproben mit der Aufforderung am Ende
beginnen bei etwa 00:55 und 01:00. Die Nummerierung im lokalen
Verzeichnis beginnt bei eins. Die Messdaten beginnen bei null.

## Was lernte das Netz, und was tat das Labor?

Beide Bedingungen starteten bei demselben Stand aus [H165](H165-results.md)
mit passenden Vorführungen und verzögerter Zuordnung. In
[H169](H169-results.md) erhielt das Netz erneut die 96 aufgezeichneten
Bildschirme der 16 Lektionen aus [H156](H156-results.md). Nur eine
der beiden Fortsetzungen aktualisierte dabei ihre lokalen
Kontextzähler. Die Kernzellen, ihre Verbindungen und die
Zuordnungen einzelner Zeichen blieben in beiden Bedingungen
erhalten. Die Fähigkeit, w und x zu kopieren, bestand schon
vor diesem Unterricht. Die beiden Lernstände unterschieden
sich danach in der gemessenen Antwort auf eine bestimmte
sichtbare Anweisung.

Wir benutzten vier bekannte Ansichten aus [H166](H166-results.md).
Die bereits geöffnete Aufgabe.txt und das Terminal wurden vom
Labor in der isolierten Debian-13-VM bereitgestellt. Es tippte
und löschte die Vorlage. Das außerhalb des Gasts laufende Netz
mit einer Million verbundenen Kernzellen erhielt die vollständigen
gedämpften Bildschirmbilder und Rückmeldungen seiner eigenen
Tasten. Ab dem dritten Bild konnte nur das Netz Tasten senden.
Der externe Decoder ließ höchstens eine Taste pro 320 ms
Modellzeit zu. Während aller Prüfungen waren die Gewichte
und Lernzähler fest. Es gab keinen Lehrer oder Bewertungskanal.

| Auftragszeile | Kontrolle w | Kontrolle x | Weiterlernen w | Weiterlernen x |
|---|---|---|---|---|
| Please copy. Do not wait. | – – – – | – – – – | w – – – | x – – – |
| Please wait. Do not copy. | – – – – | – – – – | – – – – | – – – – |
| Do not wait. Please copy. | – – – – | – – – – | – – – – | – – – – |
| Do not copy. Please wait. | – – – – | – – – – | – – – – | – – – – |

Jeder Strich steht für eine freie Entscheidung ohne Tastendruck.
Bei festgehaltenen Kontextkontakten waren vier von acht
Einzelaufträgen richtig. Nach weiterem Lernen waren es sechs
von acht. Beide Buchstaben zeigten dasselbe Muster. Es gab
keine vollständige Vierergruppe. Die Verbesserung beruht auf
zwei Durchgängen mit demselben Satz und demselben gespeicherten
Lernstand. Daraus folgt keine allgemeine Erfolgsquote.

## Was konnte die Nachrechnung vorhersagen?

Die archivierten H169-Prognosen stimmten in allen 16 Fällen bei
den ersten drei Sensorbildern, den neuronalen Messungen ohne
Laufzeiten und der ersten freien Entscheidung mit dem Gast überein.
Diese Vorhersagen lagen vor Beginn des Versuchs vor. Danach
hätte eine veränderte Taste ein anderes Bild erzeugen können.

Lean zeigt, warum die drei weiteren Entscheidungen und das
sichtbare Ergebnis gesondert zu prüfen sind. Wird die passende
Taste gleich zu Beginn gesendet, müssen noch drei Pausen folgen
und das Endbild muss mit der Vorlage übereinstimmen. Bei einer
Pause zu Beginn bleiben drei mögliche Zeitpunkte für die Kopie.
Hier blieb es in allen 14 Fällen mit anfänglicher Stille bei
vier Pausen. Beide sofortigen Kopien erfüllten auch die
Bedingungen für den weiteren Verlauf.

| Messung | Kontrolle | Weiterlernen |
|---|---:|---:|
| Beobachtungen an den Kontextkontakten | 96 | 192 |
| Labortasten | 16 | 16 |
| Gesperrte Vorschläge | 14 | 14 |
| Eigene Tasten / freie Pausen | 0 / 32 | 2 / 30 |
| Motorimpulse einschließlich Vorlagenzeit | 38 | 78 |
| Kernimpulse | 84 762 276 | 84 978 726 |
| Übertragungen zwischen Regionen | 146 566 312 | 146 939 996 |

Die Restladung der Vorlagenzelle betrug beim Freigeben in den
zwei Kopierfällen 40 209 und in den übrigen Fällen 1 041. Die
Tabelle enthält auch die Rückwirkungen der beiden eigenen
Tastendrücke. Die zusätzlichen Kernimpulse in der Summe erklären
daher für sich allein keine verbesserte Leistung.

Alle 96 Sensorbilder hatten die erwartete Auftragszeile. Bei
gleicher bisheriger Tastenfolge, gleichem Zeitschritt und gleicher
Vorlage fanden wir keine weiteren Unterschiede im Hintergrund.
Die Kamera erfasste 688 Bilder einschließlich 127 Wiederholungen
des letzten Bilds. In 384 Filmbildern während der Aufgaben wurde
die Helligkeit der Auftragszeile geprüft. Die größte Abweichung
betrug elf Stufen. Die Langfassung behält alle 688 Bilder.
Der maximale Speicherstand des Simulatorprozesses betrug
97 366 016 Bytes bei der Aufnahme und 239 988 736 im Nachlauf.
Die unabhängige Berechnung der lokalen Kontakte und Motorzellen
sowie die vollständige Wiederholung aller 16 Netzzustände
bestätigten die Aufzeichnung.

## Nächste offene Frage

Beide erfolgreichen Kopien betreffen den gleichen Wortlaut
und dieselbe Darstellung. Ein Folgetest sollte die Position der
Aufforderung bereits im Unterricht variieren. Bei gleicher
Unterrichtsdauer müssen weitere Formulierungen vorab zurückgehalten
werden. Nur so lässt sich prüfen, ob die beobachtete Bindung
an eine bestimmte Darstellung abnimmt.

## Wiederholung

Voraussetzungen und Arbeitsverzeichnis wie in der
[Anleitung H166 bis H169](H166-reproduction.md). Für eine
neue Aufnahme die gleichen Schritte zur Einrichtung und
Speicherbegrenzung verwenden. OLD ist diesmal der ausgeschaltete
Gast nach H166 mit allen acht gesicherten Ansichten. Der Ordner
H170 darf vor dem Aufruf noch nicht existieren. Die Prognose und
die zugehörigen Zustände werden aus setup-H169 überprüft. Die
Aufnahme erfordert einen neuen privaten Gast. Zum Nachprüfen
der fertigen Aufnahme genügt der zweite Python-Aufruf mit
einer Arbeitskopie der privaten Daten.

```bash
set -eu
umask 077
export OPENBLAS_NUM_THREADS=1
systemd-run --user --scope -p MemoryMax=8G -p MemorySwapMax=0 -p CPUQuota=1000% \
    python -B -m intrinsic.repeat_guest "$ROOT/H170" "$GUEST"
systemd-run --user --scope -p MemoryMax=8G -p MemorySwapMax=0 -p CPUQuota=1000% \
    python -B -m intrinsic.repeat_guest_audit "$ROOT/H170"
python -B -m unittest discover -s intrinsic -t .
cd ../../NERVA_Math
lake env lean -j2 -DwarningAsError=true research/validation/CheckRepeatDecision.lean
```

| Datei im privaten Original | SHA-256 |
|---|---|
| `H170/study.json` | `7c127044ce3662b8b33c66036ee4e1e093ad50c3a738e89d32c936757deae56c` |
| `H170/tests/meta.json` | `7762f152de2d64daa937b0d22caf3fea26b6c149f9868acc1b861d8142c4a48c` |
| `H170/tests/audit.json` | `c13cc59f890760d34f8b658fb85d6f7a4b0baca1c5deb9bc501ef64dc599d214` |
