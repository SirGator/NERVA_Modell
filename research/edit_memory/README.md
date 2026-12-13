# Eine Antwort lehren und später korrigieren

NERVA kann eine deutsche Frage mit einer Antwort verbinden, das
Paar lokal speichern und bei einer späteren Frage wiederverwenden.
Eine ausdrückliche Korrektur gilt sofort. Bei einer unsicheren
Beobachtung schätzt das Programm, ob sich die Antwort geändert
haben könnte. Andere Fragen behalten ihre eigenen Zustände.

[Messungen und Grenzen](RESULTS.md) · [Aufbau und Wiederholung](REPRODUCE.md)
· [Erster Versuchsplan](PLAN.md) · [Quellenleser](../context_memory/README.md)

## Ausprobieren

In der vorbereiteten lokalen Arbeitsumgebung im gemeinsamen
Projektordner genügt der folgende Aufruf. Er zeigt ein Beispiel
ohne dauerhafte Einträge.

```bash
Messungen/Lernspeicher/lernen.sh
```

Die zweite lokale Variante `Messungen/Lernspeicher/lernen-rls.sh`
verwendet dieselbe Speicherdatei und dieselben Befehle. Sie
verwendet die [rekursiv gelernten Gewichte](ONLINE.md) für
die Auswahl ähnlicher Fragen. In der [Anwendungsprüfung](RESULTS.md)
erkannte sie im vorsichtigen Modus 214 statt 157 Umformulierungen.
Die erste Variante lässt sich unverändert als Vergleich verwenden.
Die Option `--regel` steuert in beiden Programmen nur den Umgang
mit widersprechenden Meldungen.

Auf einem anderen Rechner erzeugt die [Anleitung](REPRODUCE.md)
die Modelle und die Umgebungsvariablen für `edit_memory/demo.sh`.
Das Beispiel unten legt eine private Datei an und ruft das
Programm für jeden Schritt neu auf.

```bash
lernen="$PWD/Messungen/Lernspeicher/lernen.sh"
ordner="$(mktemp -d)"
db="$ordner/wissen.sqlite"
frage='Wann öffnet das Lesecafé in Lindenau?'
"$lernen" --speicher "$db" --lehren "$frage" 'Um 9 Uhr.' --regel mittel
"$lernen" --speicher "$db" --frage 'Wann macht das Lesecafé in Lindenau auf?'
"$lernen" --speicher "$db" --beobachten "$frage" 'Um 10 Uhr.'
"$lernen" --speicher "$db" --lehren "$frage" 'Ab Montag um 10 Uhr.'
"$lernen" --speicher "$db" --frage "$frage"
```

Die Umformulierung ergibt „Um 9 Uhr.“ mit Verweis auf die gelernte
Frage. Eine einzelne widersprechende Meldung genügt in diesem Fall
noch nicht zum Wechsel. Die anschließende ausdrückliche Korrektur
ersetzt die alte Antwort. Nach dem Neustart kommt „Ab Montag um
10 Uhr.“ zurück.

### Verbindliche Auskunft oder unsichere Meldung

* `--lehren` setzt die Antwort und startet die Bewertung späterer
  Beobachtungen neu. Die Regel bleibt erhalten, wenn keine neue
  angegeben wird.
* `--beobachten` nimmt eine potenziell fehlerhafte Auskunft zur
  gleichen Frage auf. Bei einer neuen Frage dient die erste
  Mitteilung als bestätigter Anfang. Zwei unterschiedliche
  Antworttexte können konkurrieren. Bei einem dritten Text beginnt
  der Vergleich mit der bisher bevorzugten Antwort neu.
* Die Regel gilt pro Frage. `--regel einfach` ist die Voreinstellung.
  Eine Bank mit 20 Hypothesen bewertet, wie oft sich die Wahrheit
  ändert und wie häufig die Meldungen irren. `--regel mittel`
  kombiniert drei Banken mit unterschiedlichen Geschwindigkeiten
  zu gleichen Anteilen. `--regel adaptiv` lernt die Anteile aus den
  Meldungen. Im [Vergleich](RESULTS.md) traf der feste Mittelwert
  die verborgene Antwort etwas öfter als die adaptive Gewichtung.
* Nur Eingaben mit `--lehren` oder `--beobachten` verändern eine
  Zuordnung. Abfragen und gefundene Texte werden nicht automatisch
  zu neuen Lehreinträgen. Die Berechnung verwendet die Reihenfolge
  der Meldungen, keine Uhrzeiten oder Fristen.

Die Frageadresse entsteht durch Unicode-Normalisierung (NFC),
Vereinheitlichung der Leerzeichen und `casefold`. Deshalb fallen
beispielsweise „Maße“ und „Masse“ zusammen. Satzzeichen bleiben
relevant. Zum Schreiben die ursprüngliche Frage wiederverwenden.
Eine anders formulierte Lehre legt gegebenenfalls einen **zweiten**
Eintrag an. Die Suche nach ähnlichen Fragen findet nur beim Lesen
statt. Bei den Antworttexten werden Leerzeichen an den Rändern
entfernt, sonst zählt der genaue Wortlaut.

### Wie weit darf eine Erinnerung gelten?

| Aufruf | Verhalten ohne Textquelle |
|---|---|
| `--modus exakt` | Nur gleiche normalisierte Adressen zulassen |
| `--modus vorsichtig` | Zusätzlich sehr ähnliche Fragen mit Prüfung von Zahlen und seltenen Wörtern zulassen. Dies ist der Standard. |
| `--modus weit` | Mehr Umformulierungen erkennen. Das erhöht die Zahl falscher Antworten auf thematisch ähnliche Folgefragen. |

Ein gewöhnlicher Abruf kann eine gelernte, eine ähnliche oder keine
Antwort ergeben. Bei ähnlichen Fragen wird die zugrunde liegende
Adresse angezeigt. Die Sperre für Zahlen und Namen ist eine
[Heuristik](IDENTITY.md). Für vertrauliche oder genau zu trennende
Zuordnungen eignen sich separate Dateien und der exakte Modus.

### Mit eigenen Texten

```bash
printf '%s\n' 'Die Sternwarte in Wiesenbrück wurde im Jahr 1987 eröffnet.' >"$ordner/sterne.txt"
"$lernen" --speicher "$db" --quelle "$ordner/sterne.txt" --direkt \
    --frage 'In welchem Jahr wurde die Sternwarte in Wiesenbrück eröffnet?' \
    --frage 'Wann macht das Lesecafé in Lindenau auf?'
```

Eine exakt gelernte Frage hat Vorrang. Bei anderer Formulierung
wird die [Textquelle](../document_memory/README.md) gelesen. Eine
ähnliche Erinnerung steht als **getrennter Hinweis** daneben.
Die Belegprüfung des ersten Lesers ist beim neuen Programm
standardmäßig aktiv. Sie kann auch richtige Textstellen zurückhalten.
`--immer-zitieren` erlaubt bei schwachen Belegen einen Textausschnitt.
Bei einer Frage zum Lesecafé lieferte dieser Modus aus einem fremden
Sternwartentext die Jahreszahl 1987. Die Belegprüfung hielt sie
zurück. Auch mit Prüfung können Fehler auftreten. Bei sicher
beantwortbaren Absätzen hielt der Filter 61 von 629 zuvor exakten
Antworten zurück. Für solche Texte ist `--immer-zitieren` sinnvoll.

`--quelle` kann wiederholt werden und akzeptiert UTF-8-Dateien oder
Ordner. `--direkt` liest genau eine Datei ohne Abschnittssuche.
Der Quellenleser akzeptiert Fragen bis 60 Unterworteinheiten.
Für das Speichern gelten höchstens 1 024 normalisierte Zeichen und
126 Unterworteinheiten je Frage sowie 8 192 Zeichen je Antwort.

### Mehrere Eingaben in einem Prozess

```bash
"$lernen" --speicher "$db" --strom --json <<'EOT'
{"frage":"An welchem Gleis fährt der Nachtzug ab?","lehren":"Gleis 5.","regel":"adaptiv"}
{"frage":"An welchem Gleis fährt der Nachtzug ab?","beobachten":"Gleis 8."}
{"frage":"An welchem Gleis fährt der Nachtzug ab?"}
EOT
```

Ohne `--strom` oder einzelne Befehle ist jede Eingabezeile eine Frage.
`--json` liefert je Zeile die Felder `question`, `answer` und `source`.
`answer` kann `null` sein. Eine Fundstelle steht unter `document`,
eine ähnliche Zuordnung unter `memory`. Beim Speichern zeigen
`changed`, `accepted`, `reset` und `rule` die Wirkung der Meldung.

## Was hier lernt

[Die Schaltung für die Adresswahl](../examples/edit_read.rs)
lernt auf Beispielen, welche Ähnlichkeiten und konkurrierenden
Fragen für eine Übernahme sprechen. [Die zweite Schaltung](../examples/edit_trace.rs)
integriert vorzeichenbehaftete Beiträge konkurrierender zeitlicher
Hypothesen über ein NERVA-Membranpotenzial. Ein getrennter
Ganzzahlvergleich prüft die Integration. Die Wahrscheinlichkeiten
berechnet Rust. Der langsame [Quellenleser](../context_memory/README.md)
und der vortrainierte [MiniLM-Encoder](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2)
bleiben beim lokalen Lernen unverändert. Die SQLite-Datei speichert
Fragen, Antworttexte, Vektoren und Zustände. Der Prototyp ist ein
hybrides Forschungssystem außerhalb des 100-Millionen-Netzes.

Schreibvorgänge sind einzeln transaktional. Bei einem Fehler in
einer späteren Eingabezeile bleiben vorherige Einträge bestehen.
Prüfsummen erkennen versehentliche Änderungen. Die lokalen Daten
sind unverschlüsselt. Die Datei ist an die Version der Schaltung,
die Adressbildung und den Encoder gebunden. Nur eigene, vertrauenswürdige
Dateien verwenden. Vor einem Modellwechsel eine Kopie aufbewahren.
