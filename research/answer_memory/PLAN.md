# Vorabfestlegung · Vom Beleg zum eigenen Satz

Nach einer Struktursichtung von GermanRAG und dem Abgleich der
Fragen mit GermanQuAD, vor Training des neuen Schreibers.
Der eingefrorene [Leser](../binding_reader/README.md) kann einen
Ausschnitt ausgeben. Kann eine Ausgabeschaltung aus einer Frage
und den gelieferten Fakten einen neuen Satz bilden? Untersucht
wird insbesondere die Funktion zweier getrennt abklingender
Zustände pro Ausgabestelle.

## Material und Trennung

* [GermanRAG](https://huggingface.co/datasets/DiscoResearch/germanrag)
  enthält 2 243 Einträge mit positiver Quelle. Wir benutzen die
  zugehörige Frage, die passende GermanQuAD-Kurzantwort und die
  ausformulierte Referenz von GermanRAG. Der eigentliche Schreiber
  sieht keine Absätze. Die Gruppierung des bisherigen Lesers
  bleibt erhalten. 2 055 Beispiele aus 342 Lernartikeln stehen für
  Training und Entwicklung des Schreibers zur Verfügung. 188 aus
  allen 29 übrigen Artikeln werden für die Prüfung zurückgelegt.
  Sie waren Entwicklungsfragen beim früheren Leser. Deshalb wird
  die Leistung auch bei vorgegebenem korrektem Beleg ausgewiesen.
* Innerhalb der Lernartikel bestimmt der Rest der ersten acht
  Hexadezimalstellen von SHA-256 über `satz/11701/` und den
  Artikelschlüssel bei Division durch zehn die Entwicklung
  (Rest null). Für das Lernen dürfen nur Aufgaben mit einem
  identifizierbaren Kurzbeleg im Ziel und darstellbaren
  Ausgabeaktionen verwendet werden. Alle Prüffälle bleiben in der
  Auswertung, auch wenn ihre Referenz den Beleg anders formuliert.
  Es gibt keine Auswahl anhand der Testwerte.
* Zusätzlich gibt es konstruierte Beispiele für die Verbindung
  zweier Belege. Beide Teilauskünfte müssen in einem gemeinsamen
  Satz erscheinen. Namen, Orte und Bezeichnungen der Prüfserie
  stammen aus anderen Listen. Die festen Regeln zur Erzeugung der
  Aufgaben bleiben außerhalb des Schreibers. Wir trennen vertraute
  Satzformen von zurückgehaltenen Formulierungen und testen auch
  vertauschte Reihenfolgen der Fragen und ausgetauschte Belegwerte.
* Auf den 1 190 deutschen XQuAD-Fragen geben wir den tatsächlich
  gefundenen Ausschnitt des zeitlichen Lesers weiter. Hier gibt
  es keine Referenz für einen ganzen Satz. Wir messen die Erhaltung
  des Belegs, Länge, Abbrüche und Kopien. Die Satzqualität wird an
  einer vorgegebenen Stichprobe getrennt inspiziert.

## Auslese

Eine Aktion kann auf ein Wort der Frage, ein gelerntes Wort,
einen vollständigen Beleg oder das Ende verweisen. Die Länge
wird begrenzt. Jeder angeforderte Beleg darf nur einmal als
Aktion erscheinen. Vor vollständiger Belegausgabe ist das
Endsignal gesperrt. Diese technische Bedingung allein garantiert
weder eine passende Satzstellung noch die Richtigkeit des Belegs.
Wir rechnen auch ohne diese Bedingung nach. Ein unverändert
ausgegebener Beleg ist von der richtigen Zuordnung in einem Satz
zu unterscheiden.

Jede Ausgabestelle besitzt eine NERVA-Zelle. Ein Impuls erhöht
ihre Aktivitätsspur und ihre Schwelle. Beide fallen zwischen
den Wortentscheidungen mit unterschiedlichen Zeitkonstanten ab.
Nur diese Zustände tragen die Identität früherer Ausgaben zur
nächsten Wortentscheidung. Der Schreiber darf die Eingabe, die
Nummer des Ausgabeschritts und die Zulässigkeit der Belegaktionen
weiterhin kennen. Die Sprachmerkmale stammen aus einem eingefrorenen
deutschen Encoder. Der Ausgabeteil wird neu gelernt.

## Prüfgrößen

Hauptvergleich auf den 188 Fragen mit gegebenem Kurzbeleg ist der
Unterschied des mittleren Zeichen-F-Werts (chrF, n = 1 bis 6,
β = 2, ohne Leerraum) zwischen vollständiger Auslese und einer
nur mit der kurzen Spur trainierten Kontrolle. Geplante Startwerte
11701, 11702 und 11703 mit identischen Eingaben und Anfangswerten
für die jeweiligen Paare. Wir berichten die drei Unterschiede
und das gepaarte 95-Prozent-Intervall über 2 000 Ziehungen ganzer
Artikel für den Mittelwert über die Startwerte, Ziehungsstart 11713.
Ein zweiter Vergleich schaltet die lange Spur erst bei der
Ausgabe aus. Weitere Kontrollen sind der Kurzbeleg allein,
die Frage gefolgt vom Beleg und der Verlust beider Spuren.
Für die Zusatzversuche und die Anwendung wird vorab der erste
Startwert der vollständigen Variante bestimmt.

Für die Verbindungsaufgaben ist die vollständige Übereinstimmung
der Wörter und Satzzeichen im frei erzeugten Satz entscheidend.
Wir berichten auch, ob beide Werte zumindest vorkommen.
Für die Belege aus dem Leser wird der Fehler gegenüber
vorgegebenen Fakten getrennt bestimmt. Die Stichproben werden
vor der Erzeugung der Prüfausgaben per SHA-256 festgelegt.
Einen lokalen generativen Vergleich werten wir separat aus.
Die Gewichtsauswahl beruht ausschließlich auf den Entwicklungsdaten.
