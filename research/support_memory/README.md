# Belegleser für Sachtexte und Rezensionen

NERVA kann aus einem englischen Absatz eine Antwort herauslesen und
sie bei schwacher Grundlage zurückhalten. Der Versuch trennt drei
Fähigkeiten. Den passenden Speicher wählen, eine Textstelle finden
und entscheiden, ob sie gezeigt werden soll.

**Was der zweite Speicher bringt.** Beim Weiterlernen auf Rezensionen
fällt die Zahl richtiger erster Antworten auf Sachfragen von 2.389
auf 1.239. Behält man die alten Gewichte und lässt eine gelernte
Auswahl entscheiden, bleiben alle 2.389 bisherigen Treffer erhalten.
Auf Rezensionen steigt die Zahl von 19 auf 406. Diese Zählung betrifft
lösbare Fragen vor jeder Enthaltung. Die [Ergebnisse](RESULTS.md)
enthalten die tatsächlich ausgegebenen Antworten, die Kosten der
Auswahl und den Vergleich mit Qwen.

## Ausprobieren

Nach der [Einrichtung](REPRODUCE.md) in `NERVA_Modell/research`
mit denselben Umgebungsvariablen ausführen.

```bash
"$PYTHON" -B -m support_memory.ask \
  --absatz 'I stayed here for two nights. The room was clean and quiet. The staff were extremely friendly. Breakfast was expensive.' \
  --frage 'How was the room?' --frage 'How was the staff?' \
  --frage 'How was the breakfast?' --frage 'How was the pool?'
```

```text
How was the room? → The room was clean and quiet
How was the staff? → The staff were extremely friendly
How was the breakfast? → Breakfast was expensive
How was the pool? → Keine Antwort freigegeben.
```

* `--datei` liest einen Absatz aus einer UTF-8-Datei.
  `--liste` nimmt eine JSON-Liste mit je `text` und `question`.
  Erlaubt sind 1 bis 512 Fragen. Pro Absatz höchstens 1.024,
  pro Frage höchstens 64 Wörter einschließlich Satzzeichen.
* `--erklaeren` zeigt Lesertyp, Wertdifferenz und Position im
  Ausgangstext. Auch zurückgehaltene Vorschläge werden sichtbar.
  `--json` trennt `candidate` und `answer`. Nur `answer` ist für die
  Anzeige gedacht. Bei Enthaltung ist es `null`.
* Die Voreinstellung gibt nur bei positiver Differenz aus. Sie
  funktioniert je Frage unabhängig. `--anzahl K` erzwingt die K
  höchsten Werte der gesamten Liste, `--immer` alle Antworten.
  Diese beiden Versuchsmodi können unbelegte Ausgaben erzwingen.

**Bekannter Fehler.** Im Museumsbeispiel der [Tests](test_study.py)
wird die Gründerin Mira Chen auch auf die Frage nach dem Entwurf
genannt. Die verantwortliche Person steht nicht im Text. Eine
positive Differenz ist weder ein Beweis noch eine Wahrscheinlichkeit.

## Aufbau

1. [regions.py](regions.py) lädt die alten Gewichte, setzt das Lernen
   auf Rezensionen fort und behält beide Zustände. Ein weiterer
   Leser lernt als Kontrolle von null an. Der Schalter lernt die
   Herkunft an gleich vielen Beispielen beider Textsorten. Beim
   Abruf sieht er Frage und Textmerkmale.
2. [joint.py](joint.py) verwendet für Sachtexte die
   [zweite Wahl](../revision_memory/README.md), für Rezensionen die
   erste Wahl des weitertrainierten Lesers. Jeder Weg hat einen
   eigenen Prüfer. Die Ausgaben stammen aus dem Absatz.
3. [support.rs](../examples/fast_memory/support.rs) lernt zwei
   Werte an aktiven Kontakten. Ein richtiger Vorschlag lehrt
   (1, 0), eine Frage ohne Lösung (0, 1) und ein verfehlter Vorschlag
   bei vorhandener Lösung (0, 0). [release.py](release.py) vergleicht
   die Differenz. Der [Spezialist](specialist.py) lernt anhand von
   Antworten auf jeweils ausgelassenen Rezensionen.

Das ist ein überwachter CPU-Versuch mit vorgegebenen Merkmalen,
zusätzlichen Gewichten und NERVA-Impulsen. Die Aufteilung wurde
vorgegeben. Weder ein Sprachmodell noch externe Dienste werden zum
Beantworten benötigt. Freies Schreiben, selbsttätige Entstehung der
Arbeitsteilung und Übertragung auf den H100-Lauf sind offen.

[Vorabplan](PLAN.md) · [Speicherwahl](REGIONS.md) ·
[Datenkorrektur](AUDIT.md) · [Kopplung](JOINT.md) ·
[Zusatzvergleich](CONTROL.md) · [Lehre aus Fehlern](FEEDBACK.md)
