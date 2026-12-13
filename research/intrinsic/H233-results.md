# H233 · Ein Byte für die lokale Bestätigung eines Nachfolgers

[Plan](H233.md) · [NERVA](https://github.com/SirGator/NERVA/blob/b4f8fff1225ca80003b0cdf8163cae77b7f1d20e/src/learning/successor_contact.rs) · [Vergleich](contact_library.py) · [Adaptertests](test_contact_library.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/388b53d593e9959c15d088eb33eb68680f3c7260/research/validation/CheckSuccessorContact.lean)

**Der neue Bibliothekskontakt reproduzierte das Lernen an
48 Bildern, alle 136 Beobachtungen aus [H231](H231-results.md)
und alle acht Endzustände exakt.** Die Laufzeiten wurden getrennt
erfasst. Für diese Implementierungsprüfung verwendeten wir die
aufgezeichneten Sensorbilder und eigene Tastenkopien. Sie fügt
der ursprünglichen Stichprobe keine neuen Aufgaben hinzu.

## Schnittstelle

`nerva::learning::SuccessorContact` speichert die Evidenz für
ein gerichtetes Paar lokaler Ereignisse. Sein Anfangswert ist
null. Beim Lernen erhält `update` zwei Wahrheitswerte. War
die Quelle zuvor aktiv und ist das Ziel jetzt aktiv, steigt
der Zähler bis höchstens zwei. Der Rückgabewert meldet genau
die Schritte mit Änderung. Beim Abruf liest der Aufrufer
`confirmed()` ohne Lernschritt. Eine Einzelbestätigung bleibt
auch bei zwischenzeitlich anderen Ereignissen gespeichert.
Die Bestätigung eines falschen Paares ist ebenso dauerhaft
wie die eines erwünschten Paares.

Die Bibliothek hat keine Kenntnis von Tasten, Bildschirmorten
oder Vorgaben eines Versuchs. Die Modellanwendung bestimmt
die Beobachtungszeitpunkte, hält die vorherige Aktivität
einmal je Quelle und verbindet die bestätigten Kontakte mit
der nachgelagerten Erregung oder Hemmung. Die feldbezogene
[Sensorerinnerung](H229-results.md) arbeitet daneben weiter.
In dieser Fassung benötigt das Raster aus 29 × 30 Kontakten
870 Bytes für die Zähler. Hinzu kommen Quellenbits und die
Speicher der übrigen Schaltung. Die Größe der vollständigen
Speicherdatei lässt sich daraus nicht ableiten.

## Prüfung und Grenzen

- Lean beweist die Übereinstimmung der Zustände und geordneten
  Änderungsmeldungen für jeden Präfix. Bei einem Neustart
  genügt das Byte allein nur für den Kontakt. Für das nächste
  Paar muss auch die letzte Quellaktivität vorliegen.
  Gegenbeispiele zeigen den Verlust einer Bestätigung bei
  fehlender Vorgeschichte und die Sättigung durch zwei zufällige
  Koinzidenzen. Der Beweis betrifft ein Modell der Regel.
- Die Rust-Tests prüfen die Größe, alle zwölf lokalen Übergänge,
  Unterbrechungen, getrennte Kontakte und mit `checkpoint`
  alle 256 Eingabewerte. Nur 0, 1 und 2 sind gültig. Insgesamt
  bestanden 358 Tests in der Grundeinstellung und 430 mit
  Entwicklung, Diagnostik, Visualisierung und Speicherunterstützung
  einschließlich Dokumentationsbeispielen. Die Mengen überlappen.
  Der Übersetzungstest aller Funktionen umfasste auch CUDA.
  Der Nachlauf verwendete die CPU.
- Die tatsächlichen Bibliotheksquellen beider Stände wurden
  mit Git verglichen. 21 native Beobachtertests und zwei
  Adaptertests bestanden. Nach erneutem Unterricht direkt und
  mit Neustart nach Bild 22 war der gespeicherte Kurszustand
  bytegleich zu H231. Alle 57 unterschiedlichen Sensorbilder
  gingen in ihrer ursprünglichen zeitlichen Folge einschließlich
  Wiederholungen in den Nachlauf ein. Jede Entscheidung und
  jeder gespeicherte Endzustand stimmte überein. Der gemessene
  maximale Prozessspeicher betrug 156 348 416 Bytes beim Lernen
  und 335 937 536 Bytes bei der Prüfung.

## Wiederholung

Ab `research/` mit den privaten H231-Archiven und ihren Vorstufen,
dem angegebenen Bibliotheksstand und beiden Git-Revisionen
vor Ort. Ein freies Ausgabeverzeichnis und eine Prozessgruppe
mit 8 GiB ohne Swap verwenden.

```sh
python -B -m unittest intrinsic.test_contact_library
python -B -m intrinsic.contact_library "$INTR/H231" "$INTR/setup-H233"
```

SHA-256 der lokalen Auswertung
`bb067a5834d9bafe7ad9948d2cfe9a8e7c7b0a2e0adf0fb57701270e6cf3f136`.
