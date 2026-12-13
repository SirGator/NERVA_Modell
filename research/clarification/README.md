# Wann lohnt es sich, nachzufragen?

NERVA kann bei einer unsicheren deutschen Anfrage um eine
zweite Formulierung bitten. Bei Bedarf kann jemand zwei
verschiedene Bedeutungen für denselben ersten Satz bestätigen.
Dann fragt das Werkzeug auch bei hoher Aktivität eines
einzelnen Ausgangs nach. Es unterscheidet 60 Absichten.
Es führt keine Handlung aus.

[Messungen und Grenzen](RESULTS.md) · [Wiederholung](REPRODUCE.md) ·
[Versuchsplan](PLAN.md) · [Vertauschte Hinweise](ALIGNMENT.md) ·
[Kontext](CONTEXT.md) · [Speichergröße](CAPACITY.md)

## Lokal ausprobieren

Im Projektordner mit den privaten Messungen ist der folgende
Aufruf vorbereitet. Für andere Rechner beschreibt die
[Anleitung](REPRODUCE.md) den Aufbau aus den Quellen.

```bash
frage=./Messungen/Lernspeicher/klaeren.sh
"$frage" --dialog "Morgen bitte"
"$frage" "Stell bitte den Wecker für morgen früh um sieben Uhr"
"$frage" --liste
```

Ohne Speicherangabe bleibt die Abfrage flüchtig. Bei
`--dialog` wird höchstens ein weiterer Text eingelesen.
`--hinweis` liefert diese Äußerung direkt, auch wenn keine Frage
nötig gewesen wäre. Ein Hinweis, der zu wenig zur ersten Anfrage
passt, lässt die endgültige Wahl offen. Die mögliche Bedeutung
des Hinweises allein wird getrennt ausgegeben.

### Zwei verschiedene Bedeutungen desselben Satzes lernen

```bash
privat="$(mktemp -d)"
"$frage" --speicher "$privat" "Morgen bitte" \
    --hinweis "Wecke mich morgen um sieben" --lernen alarm_set
"$frage" --speicher "$privat" "Morgen bitte" \
    --hinweis "Wie wird das Wetter morgen in Berlin?" --lernen weather_query
"$frage" --speicher "$privat" "Morgen bitte"
"$frage" --speicher "$privat" "Morgen bitte" --hinweis "Wecke mich morgen um sieben"
"$frage" --speicher "$privat" "Morgen bitte" --hinweis "Spiele bitte Radio" --json
```

Die dritte Abfrage nennt die beiden Möglichkeiten. Die vierte
erinnert sich an den Wecker. Die fünfte lässt die Auswahl offen.
In der maschinenlesbaren Antwort ist nur `code` die getroffene
Wahl. `null` bedeutet offen. `first` und `hint_alone` sind
getrennte Einschätzungen. `requested` zeigt, ob das System nach
der ersten Äußerung nachgefragt hätte.

Nur `--lernen` schreibt in einen privaten Ordner. Jedes neue
Paar verbraucht einen der 256 Plätze. Eine erneute Bestätigung
verstärkt den Eintrag. Ein anderes Ziel ersetzt ihn. Bei voller
Belegung wird ein selten bestätigter, bei Gleichstand älterer
Eintrag verdrängt. Eine einzelne gelernte Anfrage ohne Hinweis
verwendet einen eigenen Platz. Zwei verschiedene bestätigte
Bedeutungen mit Hinweis haben beim Nachfragen Vorrang.

Das Werkzeug speichert gehashte Wortadressen mit Rolle und
Position, keine vollständigen Sätze. Die Adressen können erraten
werden. Sie sind keine Verschlüsselung. Der Ordner gehört
allein dem aktuellen Benutzer und sollte ausschließlich diesem
Werkzeug dienen. Ein Speicher der älteren Anwendung `absicht.sh`
hat eine andere Bindung und wird abgewiesen.

## Architektur und Evidenz

* Der [deutsche Leser](../allocation/README.md) erzeugt 60
  Ausgangspotenziale. Seine allgemeinen Gewichte bleiben fest.
  Vor der zweiten Eingabe entscheidet die auf Entwicklungsdaten
  ausgewählte Regel. Ein kleiner Abstand der beiden höchsten
  Potenziale löst die Rückfrage aus. Zwei zusätzliche gelernte
  Schätzungen von Fehlerrisiko und Änderungsnutzen werden im
  Versuch separat geprüft.
* Die [Rückfragezellen](../examples/fast_memory/clarification.rs)
  lernen aus dem Vergleich früher und später Entscheidungen mit
  ausdrücklich mitgeteilten Kategorien. Die
  [Wortverbindungen](../examples/fast_memory/alignment.rs)
  lernen nur aus gemeinsam auftretenden Wörtern. Beide Schaltungen
  benutzen Neuronen und Synapsen des Kerns im eigenen Ablauf
  des Rust-Beispiels. Das Werkzeug nutzt für die Prüfung neuer
  Hinweise den in der Entwicklung ausgewählten Kosinus der
  Ausgangspotenziale.
* Für bestätigte Bedeutungen ruft die
  [schnelle Schaltung](../examples/fast_memory/slots.rs) die
  vollständige Verbindung ab. Die [Dialogsteuerung](context.py)
  liest aus bestätigten Verbindungen mögliche Zielklassen eines
  Anfangstextes. Bei mehreren Klassen und neuem Hinweis muss
  dessen erster Platz unter allen 60 Klassen eine davon sein und
  genügend Abstand zum zweiten Platz haben.
* Die Form der Frage, die zwei Rollen, die Leserichtung, die
  Kandidatenauswahl und das Zusammenführen der Signale sind
  vorgegeben. Die Anwendung hat weder eine frei generierende
  Sprachausgabe noch einen selbstständig entstandenen Mechanismus
  für Metakognition. Sie ist ein eigener Versuch neben dem
  kompakten Großmodell.
