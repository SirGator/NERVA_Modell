# NERVA lernt deutsche Absichten und einzelne Ausnahmen

NERVA ordnet eine kurze deutsche Anfrage einer von 60
Absichten zu. Die Ausgabe für „Wie wird das Wetter morgen in
Berlin?“ ist `weather_query`. Die Anwendung führt keine der
erkannten Handlungen aus. Sie kann eine ausdrücklich gegebene
Korrektur speichern und nach einem Neustart abrufen.

Auf den 2 974 offiziellen deutschen Prüfbeispielen aus
[MASSIVE](https://huggingface.co/datasets/AmazonScience/massive)
trifft die vorab gewählte NERVA-Variante 2 424 Entscheidungen.
Das stärkere der beiden zusätzlich angepassten deutschen
Vergleichsmodelle trifft 2 506. Diese Aufgabe prüft die Auswahl
einer Kategorie. Freies Antworten, Verständnis und Planung
erfordern eigene Nachweise.

[Messwerte und Grenzen](RESULTS.md) · [Wiederholung](REPRODUCE.md)
· [Lernregel](LEARNING.md) · [Speicher](MEMORY.md) ·
[Regulation](REGULATION.md) · [Acht Aufteilungen](FOLDS.md)

## Ausprobieren

In der gemeinsamen lokalen Arbeitsumgebung vom Verzeichnis
`Project NERVA` aus läuft eine vorbereitete Kopie ohne Netzverbindung.
Sie enthält nur NERVAs eigenen Klassifikator und den genauen Speicher.
Die Ausführungsdatei und die Modellkopie sind lokale Messartefakte.
Für einen neuen Rechner beschreibt [REPRODUCE.md](REPRODUCE.md)
den Aufbau aus den Quellen.

```bash
./Messungen/Lernspeicher/absicht.sh "Stell bitte den Wecker für morgen früh um sieben Uhr"
./Messungen/Lernspeicher/absicht.sh --liste
./Messungen/Lernspeicher/absicht.sh --json "Spiel bitte ein Hörbuch ab"
```

Drei getrennte Aufrufe zeigen eine persönliche Korrektur. Das
Beispiel setzt einen eigenen, noch freien Ordner voraus.

```bash
demo="$(mktemp -d)"
./Messungen/Lernspeicher/absicht.sh "Merke dir bitte meinen Lindentag"
./Messungen/Lernspeicher/absicht.sh --speicher "$demo" --lernen calendar_set "Merke dir bitte meinen Lindentag"
./Messungen/Lernspeicher/absicht.sh --speicher "$demo" "MERKE DIR BITTE MEINEN LINDENTAG!"
```

* Ohne Speicherpfad bleibt das Grundmodell unverändert und liest
  keine persönlichen Korrekturen. Nur `--lernen` schreibt in
  den angegebenen privaten Ordner. Ein Rückwechsel zur
  allgemeinen Antwort gibt den Platz frei.
* Bei mehr als 256 gleichzeitigen Ausnahmen weicht der am
  seltensten bestätigte Eintrag, bei Gleichstand der am
  längsten unbestätigte. Die Anwendung meldet eine Verdrängung.
  Jede neue explizite Korrektur desselben Schlüssels ersetzt
  die frühere. Im Versuch hat diese Wahl messbare Grenzen.
* Gespeichert werden Verbindungen, Zielkanäle, Zähler und eine
  Modellbindung. Wort- und Wortpaarkanäle sind gekürzte
  SHA-256-Werte. Wörter lassen sich durch Ausprobieren erraten.
  Die Datei ist privat zu behandeln. Prüfsummen erkennen
  unbeabsichtigte Änderungen. Sie verschlüsseln keine Inhalte.
* Genau meint dieselbe **Menge** normalisierter Wörter und
  benachbarter Paare. Großschreibung und Satzzeichen fallen weg.
  Auch unterschiedliche Wiederholungen können zusammenfallen.
  Zwei widersprüchliche, identische Anfragen benötigen einen
  weiteren Hinweis. Die Anwendung stellt bisher keine Rückfrage.

## Was wo lernt

1. [Die erste Stufe](../examples/fast_memory/allocation.rs)
   verwendet NERVAs erregende und hemmende Eingangsneuronen,
   Synapsenpaare und die Membranpotenziale von 60 Ausgängen.
   Eine eigene Ereignisschleife bündelt simultane Impulse. Ein
   äußerer Vergleich wählt den stärksten Konkurrenten zum
   vorgegebenen Lehrkanal. Die gerichtete Änderung aktiver
   Verbindungen ist vom
   [passiv-aggressiven Lernen](https://www.jmlr.org/papers/v7/crammer06a.html)
   abgeleitet. Die gemittelten Gewichte bilden einen dünn
   besetzten linearen Klassifikator über vorgegebene Textmerkmale.
2. [Die zweite Stufe](../examples/fast_memory/slots.rs)
   vergleicht die frühe Antwort mit dem späteren Lehrsignal.
   Bei einer Abweichung kann sie eine freie Koinzidenzzelle mit
   der aktiven Kombination verbinden. Eine passende Zelle wird
   weiterverwendet. Das knüpft an die Rekrutierung bei unerwarteten
   Beobachtungen in [SUSTAIN](https://gureckislab.org/publications/love_etal_2004.pdf)
   an. In NERVA sind Belegung, Wettbewerb, Ersetzung und Vorrang
   des Abrufs programmiert. Es werden keine Beispielkennungen
   nachgeschlagen. Die Zahl der möglichen Zellen ist vorgegeben.
3. [Die Zusatzversuche](regulation.py) verändern die Lernstärke
   eines Eingangs anhand seiner Aktivierungen im bisherigen
   Unterricht. Der funktionale Bezug ist
   [Metaplastizität nach Abraham und Bear](https://pubmed.ncbi.nlm.nih.gov/8658594/).
   Auch [Laborieux et al.](https://www.nature.com/articles/s41467-021-22768-y)
   untersuchten Metaplastizität gegen Vergessen. Das hier verwendete
   Zählverfahren ist eine eigene Vereinfachung. Im lokalen
   Werkzeug bleibt die erste Stufe eingefroren.

Der Versuch läuft im Beispielprogramm `fast_memory allocate`.
Vorverarbeitung, Unterricht, Konkurrenz und Speicherverwaltung
werden explizit gesteuert. Das Ergebnis belegt weder autonom
entstandene Sprachmerkmale noch einen Vorteil der Impulse
gegenüber einer rechnerisch gleichen linearen Umsetzung. Es
gibt kein globales Belohnungsziel, wohl aber einen Lehrer. Die
Versuche verändern weder das 100-Millionen-Modell noch eine VM.

## Parallele formale Arbeit

Im benachbarten Repository `NERVA_Math` stehen die Beweise in
`research/lean/Research/Model/Allocation.lean`, die deutsche
Einordnung in `research/investigations/Allocation.md` und die
Katalogeinträge KM-630 bis KM-649. Ein Ergebnis erklärt den
Unterschied zwischen Kapazität und Organisation. Der Bedarf
kann schon während einer kurzen Folge höher liegen als an ihrem
Ende. Eine spätere Freigabe holt einen verdrängten Schlüssel
ohne erneute Ansprache nicht zurück.
