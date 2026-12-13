# M4 · Lesen, Korrigieren und Abrufen

## Festlegung vor dem ersten Modelllauf

[Weston et al.](https://arxiv.org/abs/1502.05698) beschreiben die
[bAbI-Aufgaben](https://github.com/facebookarchive/bAbI-tasks)
als synthetische Teilprüfungen zum Textverständnis. Wir untersuchen
die ersten drei englischen Aufgaben aus v1.2 mit je 1 000 Trainings-
und 1 000 Testfragen. Geprüft werden aktuelle und frühere Zustände.
Die Trainingsvokabeln und Satzlängen wurden vor dem Entwurf angesehen.
Die Testdateien werden erst nach dem Lernen ausgewertet. Das Archiv
aus dem [öffentlichen Spiegel](https://s3.amazonaws.com/text-datasets/babi_tasks_1-20_v1-2.tar.gz)
hat SHA-256 `84f5296ab9a1ad0dc9464e08c491d65cd08830fca3acae9ab86f75e0fb81573c`.

Die drei Trainingsmengen werden gemeinsam genutzt. Für die
Variablenplätze zählen alle Antwortwörter und die Wörter, die an
derselben Stelle in gleich langen Fragen variieren. Dadurch ergeben
sich 13 Bezeichnungen und 21 Aussagemuster. Die für den Versuch
vorgegebene Struktur besteht aus Aussagen mit zwei und Fragen
mit einem oder zwei variablen Wörtern. Die übrigen Wörter müssen
zum erlernten Muster passen. Nummern von Sätzen, Hinweise auf
relevante Aussagen und Aufgabenkennungen gelangen nicht an den Leser.

Für jedes Aussagemuster wird eine von fünf Operationen ausgewählt.
Die erste Variable kann auf die zweite verweisen oder den gerade
erreichbaren Endwert der zweiten übernehmen. Beides ist auch in
Gegenrichtung möglich. Die fünfte Möglichkeit ist, nichts zu schreiben.
Die Speichersteuerung hält bei Änderungen auch den unmittelbaren
Vorgänger eines erreichten Werts fest. Eine Frage darf entweder
einen Verweis auflösen oder einen Vorgänger lesen. Die Richtung und
Auswahl wird je Fragemuster aus den Trainingsantworten ermittelt.
Die Suche beginnt mit jeder der fünf einheitlichen Belegungen und
optimiert ein Aussagemuster nach dem anderen, höchstens vier Runden.
Es zählt nur eine strikte Zunahme der richtigen Trainingsantworten.
Bei Gleichstand bleibt die frühere Lösung. Jede Geschichte startet
mit leerem Speicher. Vorige Fragen enthalten keine Rückmeldungen.

Die Suche verwendet die diskrete Tabellenentsprechung aus M2.
Im Haupttest werden die Speicherzugriffe mit NERVA gemessen.
Vergleich mit der unabhängigen Tabellenrechnung, Abruf nur eines
Schritts, fehlender zeitlicher Spur und nur einer einheitlichen
Schreiboperation. Unbekannte oder mehrdeutige Fragen zählen als
Fehler. Prüfgröße ist die Zahl vollständig richtiger Antwortwörter
je Aufgabe. Zweite Kontrolle mit neuen künstlichen Namen für alle
Variablen bei denselben Geschichten. Das prüft die Trennung von
Satzmuster und Wortidentität. Eine solche Umbenennung liefert
keine zusätzliche unabhängige Stichprobe.

Der Operationsvorrat und die Suche sind Teil der Versuchssteuerung.
Die erlernte Bedeutung von Verben ist damit auf diese Operationen
beschränkt. Es gibt keine freie Beantwortung beliebiger Fragen.

## Ergebnisse

Alle fünf anfänglichen Belegungen führten nach höchstens drei
Suchrunden zu 3 000 richtigen Trainingsantworten. Zwischen den
Durchgängen ändern sich weder die angebotenen Operationen noch die
Aufgaben. Die Ausgabe je Frage ist ein einzelnes Wort aus der
bisherigen Geschichte. Insgesamt wurden 600 Testgeschichten mit
je fünf Fragen ausgewertet.

| Test mit je 1 000 Fragen | NERVA | Tabelle | Ein Schritt | Ohne Zeitspur | Einheitliche Schreibregel |
|---|---:|---:|---:|---:|---:|
| Ein relevanter Satz | 1 000 | 1 000 | 1 000 | 1 000 | 1 000 |
| Zwei relevante Sätze | 1 000 | 1 000 | 676 | 1 000 | 0 |
| Drei relevante Sätze | 1 000 | 1 000 | 0 | 0 | 0 |

Die Kontrollrechnungen verwenden die in Python unabhängig
implementierte Tabelle. Bei einem Schritt wird jeder Verweis
höchstens einmal verfolgt, auch beim Aktualisieren der Zeitspur.
Ohne Zeitspur bleibt die gewählte Frageoperation unverändert.
Eine einheitliche Schreibregel schreibt für jede Aussage die zweite
Variable unter der ersten. Die Programme können dieselben Zuordnungen
mit einer Tabelle speichern. Die Treffer begründen keinen
Leistungsvorteil des neuronalen Speichers gegenüber dieser Tabelle.

Die Suche lernt unter anderem, dass ein aufgenommener Gegenstand dem
Träger weiter folgen soll. Beim Ablegen wird dessen derzeitiger Ort
kopiert. Das Ergebnis lässt sich so an einem neuen Beispiel prüfen.
Nila nimmt am ersten Ort einen Kompass mit, legt ihn am zweiten Ort ab
und geht allein weiter. Der Leser gibt für den Kompass `quay`, für
seinen vorigen Ort `cabin` und für Nila `station` aus. Die Wörter sind
als neue Variablen zulässig. Unbekannte Satzmuster werden in der Demo
zurückgewiesen. Der Speicher hat Platz für 16 verschiedene Bezeichnungen
pro Geschichte. Ein Kreis aus Verweisen liefert keine Antwort.

### Wie viel war vorher bekannt?

* Der Auswerter ersetzt die Variablen durch künstliche Namen. Alle
  Zahlenfolgen für den Leser bleiben identisch. Für beide Varianten
  wird dieselbe Ausführung verwendet und mit der jeweiligen Wortliste
  unabhängig dekodiert. Das ist eine Kontrolle der Vorverarbeitung.
* Eine nachträgliche Überlappungsprüfung vergleicht alle Aussagen vor
  einer Frage und die Frage selbst mit den Trainingsbeispielen.
  Vorige Fragen und Antworten gehen nicht in den Schlüssel ein.
  Zwei der 3 000 Testfälle kamen wortgleich im Training vor.
  Werden Variablen nach Reihenfolge ihrer ersten Nennung durchnummeriert,
  sind 848, 999 und 1 000 Fälle der jeweiligen Testmenge weiterhin
  unbekannt. Alle 2 847 wurden richtig beantwortet. Nach Entfernen
  von Wiederholungen untereinander bleiben 2 821 verschiedene neue
  Folgen. Diese Fälle verwenden weiterhin die erlernten Satzmuster.
* Beim ersten Einlesen wurde ein Leerzeichen nach dem Fragezeichen
  vor dem Tabulator nicht berücksichtigt. Die Formatprüfung stoppte
  vor der Suche. Nach Korrektur der Satzgrenze lernte der erste
  Durchlauf die Regeln. Eine zusätzliche Ausführung entfernte die
  dauerhafte Hilfskopie zuvor gelesener Werte. Die Werte werden vor
  jedem Schreibvorgang neu aus der NERVA-Schaltung gelesen. Sämtliche
  Antworten blieben gleich.

## Selbst ausprobieren

Aus `NERVA_Modell/research` nach dem [Bau](README.md) mit `MODEL` als
absolutem Pfad. Der erste Aufruf erzeugt die Satzmuster und die
Operationen. Die fertige Datei ist an die Prüfsumme der Binärdatei
gebunden. Nach einer Änderung des Programms wird neu gelernt.

```bash
set -eu
umask 077
READ=$(mktemp -d)
curl -fLsS 'https://s3.amazonaws.com/text-datasets/babi_tasks_1-20_v1-2.tar.gz' -o "$READ/corpus.tar.gz"
python3 -B -m fast_memory.reading "$READ/corpus.tar.gz" "$MODEL" > "$READ/train.json"
python3 -B -m fast_memory.reader "$MODEL" "$READ/train.json" --demo
python3 -B -m fast_memory.reader "$MODEL" "$READ/train.json" <<'STORY'
Lio moved to the port.
Lio grabbed the shell.
Lio went to the hill.
Lio dropped the shell.
Lio journeyed to the farm.
Where is the shell?
Where was the shell before the hill?
Where is Lio?
STORY
```

Der zweite Aufruf mit eigener Geschichte ergibt `hill`, `port` und
`farm`. Eine Aussage oder Frage pro Zeile. Die zulässigen Muster
stehen im Feld `grammar` der erzeugten Trainingsdatei. Pro Aufruf
beginnt eine neue Geschichte.

```bash
python3 -B -m fast_memory.reading "$READ/corpus.tar.gz" "$MODEL" --frozen "$READ/train.json" > "$READ/report.json"
python3 -B -m fast_memory.reading_audit "$READ/corpus.tar.gz" "$READ/report.json"
```

Die Messung betrifft die ersten drei Aufgaben gemeinsam. Die
Ergebnisse sind wegen des gemeinsamen Trainings, der eingeschränkten
Satzformen und der vorgegebenen Speicheroperationen nicht direkt mit
einzeln trainierten universellen Sprachmodellen vergleichbar.
