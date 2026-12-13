# M2 · Mehrere eigene Ausgaben nach einer Korrektur

## Festlegung vor dem ersten Modelllauf

Kann ein Netz aus einzelnen beobachteten Übergängen richtige mehrteilige
Antworten erzeugen, die so nie vorgeführt wurden? Was geschieht nach einer
Änderung einer alten Zuordnung? Dies ist eine neue, eng umrissene
Diagnose für den synaptischen Speicher.

Das Vorbild für mehrere Abrufe aus derselben Eingabe ist die
[MQAR-Arbeit von Arora et al., ICLR 2024](https://proceedings.iclr.cc/paper_files/paper/2024/hash/448fc91f669c15d10364ee01d512cc10-Abstract-Conference.html).
Die Kontrolle der Folgen geänderter Fakten ist durch
[MQuAKE von Zhong et al., EMNLP 2023](https://aclanthology.org/2023.emnlp-main.971/)
motiviert. Wir verwenden eigene Aufgaben. Ergebnisse sind nicht direkt
mit den veröffentlichten Benchmarkwerten vergleichbar.

### Eingabe

Acht vorab festgelegte Startwerte 71031 bis 71038. Pro Startwert
entstehen zwei zufällige Permutationen der zwölf Zustände A bis L,
eine für jedes der beiden Operationszeichen 0 und 1. Jede der 24
Zuordnungen wird einmal gezeigt. Danach folgen entweder zwei identische
Bestätigungen oder zwei Änderungen, die zwei Ziele einer Operation
vertauschen. Bis auf die beiden Zielbuchstaben bleibt die Eingabe gleich.

Acht Anfragen je Eingabe, je zwei mit 1, 2, 4 und 8 Schritten. Eine
Anfrage pro Länge hat in den zwei Bedingungen verschiedene Antworten.
Bei der anderen bleiben alle Schritte unverändert. Die Antwort muss alle
nacheinander erreichten Zustände als Buchstabenfolge enthalten. Es gibt
weder eine Korrektur zwischen den Schritten noch eine Rückmeldung aus
einer vorigen Anfrage. Hauptwert sind vollständig richtige Folgen.
Zusätzlich werden pro Position richtige Buchstaben, Änderungen zwischen
den Bedingungen und das Verhalten auf den unveränderten Folgen geprüft.
Ein Ausfall oder eine fehlende Antwort zählt als Fehler.

### Vergleich

* Das NERVA-Modell erhält strukturierte Zeichen. Die Schnittstelle
  kennt die Syntax, die Rollen von Zustand und Operation und die
  Rückführung der eigenen Wahl als neuen Zustand. Ein Paar gleichzeitiger
  Eingänge aktiviert eine Koinzidenzzelle. Die Ausgangswerte werden aus
  der gelernten Verschaltung berechnet. Die konkreten Zuordnungen sind
  anfangs unbekannt. Die Anzahl der Ausgabeschritte folgt aus der
  Eingabelänge.
* Kontrollen verwenden dasselbe Verfahren mit additiver Speicherung,
  mit gesperrtem Lernen, ohne Koinzidenz oder ohne Rückführung. Eine
  gewöhnliche Tabelle dient der unabhängigen Berechnung der Lösungen.
  Der Test ist mit einer Tabelle algorithmisch vollständig lösbar.
* Qwen2.5-Coder 7B erhält die gleichen Zeilen und eine englische
  Aufgabenbeschreibung als Text. Ein lokaler Durchgang je Eingabe,
  Temperatur null, keine Werkzeuge, keine vorgegebenen Antwortoptionen.
  Gewertet werden sowohl das geforderte Format als auch separat die
  erkennbaren Buchstabenfolgen bei zusätzlichen Erklärungen.
  Modellkennung, Prüfsummen, Zeiten und Rohantworten werden lokal gesichert.

Die Verfahren haben unterschiedliche Vorkenntnisse und Eingabeschichten.
Der Vergleich gilt für dieses Protokoll und dieses lokal quantisierte
Modell. Er erlaubt keine Rangliste allgemeiner Sprachmodelle. Ein zeitlich
auseinanderliegender Abruf mit zwei Operationen, ein unbekannter
Befehlssatz und das Lernen einer eigenen Aufgabensyntax bleiben eigene
Fragen.

## Zusätzliche Kontrolle nach der direkten Textausgabe

Nach dem ersten Vergleich erhält dasselbe Qwen-Modell eine äußere
Schrittsteuerung. Sie zerlegt die acht Anfragen in einzelne Schritte,
zeigt die unveränderten 26 Regeln und fragt in einer Runde nur die
aktuell nötigen einzelnen Übergänge ab. Die Rückgabe ist auf ein
JSON-Feld pro aktiver Anfrage mit je einem Buchstaben A bis L beschränkt.
Jeder gewählte Buchstabe wird als aktueller Zustand zurückgeführt.
Die Steuerung liest keine Sollantwort. Sie löst weder Konflikte in den
Regeln auf noch wiederholt sie fehlerhafte Ausgaben. Damit entfallen
Teile der Anforderungen an die Ausgabeform und das Zwischengedächtnis.
Der zusätzliche Rechenaufwand wird gesondert ausgewiesen.

## Ergebnisse vom 12. Dezember 2026

Jede Längenspalte umfasst 32 Folgen. Die letzten zwei Spalten betrachten
nur die zweite Bedingung, jeweils 32 Anfragen. „Geändert“ und „gleich“
beziehen sich auf die vollständige Sollfolge. Die 32 geänderten
Folgen sind gezielt ausgewählt. Die 128 Antworten stammen aus nur acht
Paaren und sind keine unabhängigen Stichproben.

| Verfahren | Folgen /128 | Zeichen /480 | 1 | 2 | 4 | 8 | geändert | gleich |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Delta und Rückführung | 128 | 480 | 32 | 32 | 32 | 32 | 32 | 32 |
| Rückwärtssuche in den Regeln | 128 | 480 | 32 | 32 | 32 | 32 | 32 | 32 |
| Addition | 96 | 403 | 24 | 24 | 24 | 24 | 0 | 32 |
| Ohne Lernen | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Ohne Koinzidenz | 36 | 132 | 24 | 7 | 3 | 2 | 9 | 8 |
| Ohne Rückführung | 38 | 168 | 32 | 4 | 0 | 2 | 8 | 10 |
| Qwen direkt, beide Auswerter | 18 | 55 | 17 | 1 | 0 | 0 | 4 | 3 |
| Qwen mit Schrittsteuerung | 91 | 372 | 28 | 22 | 23 | 18 | 18 | 23 |

Die Schrittsteuerung erreicht in beiden Bedingungen gleichzeitig
16/32 geänderte und 22/32 unveränderte Folgen. Bei allen 128 Aufrufen
war das Antwortformat gültig. Für das lokale Qwen2.5-Coder 7B
(Q4_K_M, 7,6 Milliarden Parameter laut lokalem Manifest, Digest beginnend
mit `dae161e27b0e`, Ollama 0.40.21) stieg die Zahl generierter Modelltoken
von 306 auf 2204 und die Summe der vom Server gemeldeten Laufzeiten
von 102,38 auf 463,91 Sekunden. Konsistente Einstellungen für beide
Messungen sind vier CPU-Threads, Temperatur 0, Seed 71, höchstens 240
Ausgabetoken und 2048 Kontexttoken. Die Laufzeiten unter paralleler
Last dienen der Dokumentation des Aufwands. Ein Geschwindigkeitsvergleich
der Architekturen erfordert eine eigene Messung.

Die unabhängige Neuberechnung aller NERVA-Potenziale mit 64-Bit-Werten
ergab bei diesen Daten durchweg Abweichung null. Bei der Addition
erzeugen widersprüchliche Ziele einen Gleichstand. Die Delta-Regel
beseitigt das alte Ziel. Dafür genügt hier eine Zelle pro möglicher
Bindung. Der Lean-Satz `Research.FastMemory.feedback_exact` erklärt
dieses Ergebnis auch für beliebig viele Änderungen unter den genannten
Annahmen. Für das Lernen freier Texte fehlt in diesem Aufbau sowohl
eine selbst gelernte Eingabestruktur als auch eine Entscheidung über
das Ende einer Antwort.

### Reproduktion

Vom Ordner `NERVA_Modell/research` aus, nach dem Bau gemäß
[Anleitung](README.md). `MODEL` ist der Pfad zur Binärdatei, `RUN` ein
neuer privater Ordner. Der direkte und der schrittweise Vergleich
verwenden lokal vorhandene Modellgewichte. Keine Netzwerkabfrage
an externe Anbieter. Nur selbst erzeugte Zeichenfolgen gelangen
in die lokale Modellanfrage.

```bash
umask 077
RUN=$(mktemp -d)
mkdir "$RUN/direct" "$RUN/steps"
python3 -B -m fast_memory.local_reference "$RUN/direct"
python3 -B -m fast_memory.evaluate "$MODEL" "$RUN/direct" > "$RUN/paths.json"
python3 -B -m fast_memory.step_reference "$RUN/steps" "$RUN/direct"
python3 -B -m fast_memory.step_summary "$RUN/steps" "$RUN/direct" > "$RUN/steps.json"
```

Die beiden Auswertungen funktionieren auch mit den archivierten Antworten,
ohne Ollama zu starten. `step_summary` rekonstruiert jede Anfrage aus
den vorherigen Antworten. Die für den lokalen Server erzeugten
Arbeitsverzeichnisse enthalten private Schlüssel und bleiben lokal.
