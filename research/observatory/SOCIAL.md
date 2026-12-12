# Lernen mit und ohne Gesprächspartner in Debian 13

## Plan vor dem ersten neuronalen Versuch

Wir prüfen zunächst, ob sich die sichtbare Reaktion eines externen,
lokalen Sprachmodells in einen echten Lernversuch einbinden lässt. Kann
der anschließende Test einen Unterschied zwischen Übungsbedingungen
zeigen? Vier neue Starts mit Seed 71, identischen Modellparametern und
demselben Desktop-Snapshot. Die Lernphase ist freie Erkundung ohne
zu lösenden Auftrag. Es gibt weder Texteingang noch Bewertung am Netz.
Die beiden physischen Tasten A und D sind die einzigen Ausgänge dieses
Piloten. Die Erkundung bietet 64 Schritte mit mindestens 680 ms Abstand
und 50 ms Modellzeit je Schritt. Wie im [zweiten Tastaturversuch](DELAY.md)
verwenden wir 256 Kernzellen, 64² Helligkeitskanäle, Poisson-Eingang,
verteilte Projektionen, Anfangsfaktor 8/102 und lokale Ratenkorrektur.

| Bedingung | Fenster 1 bis 32 | Fenster 33 bis 64 |
|---|---|---|
| F | Frei schreiben | Frei schreiben |
| S | Frei schreiben mit statischer Bildtafel | Dieselbe Bildtafel |
| I | Bildtafel und lokaler Dialog | Dialog läuft weiter |
| M | Bildtafel und lokaler Dialog | Frei schreiben nach Abschaltung |

Ein externes F1, F2 oder F3 wählt das sichtbare Lernangebot vor Beginn.
In M verwendet die Versuchsleitung zuerst dieselbe F3-Ansicht wie in I.
Nach Fenster 32 wechselt sie mit F1 sichtbar zu einer leeren Seite und
trennt die Brücke. Dabei bleiben neuronaler Zustand und letzte Aktionskopie
erhalten. Alle Bedingungen haben dort eine etwa dreisekündige Pause.
Der Wechsel ändert auch Verlauf und Darstellung. Die Bildtafel zeigt
Buchstaben, Ziffern, Formen und Wörter. Alle vier Bedingungen zeigen die
eigenen Beiträge mit letztem Zeichen und Länge. Die App sendet im
Pilotmodus nach jeweils vier Zeichen automatisch. Sie bestätigt damit
keine richtige Antwort. Das Modell hat das Senden nicht selbst erlernt.

**Externe Hilfe.** Für kurze A/D-Folgen berechnet die Brücke aus der
sichtbaren Nachricht vier mögliche Beobachtungen. Qwen wählt eine aus.
Die Auswahl, der Wortlaut und etwaige Fehler werden protokolliert.
Diese Lernhilfe entstand nach einem Geräteversuch, in dem das kleine
Modell für die von der Versuchsleitung eingegebene Folge „aadd“ frei
eine unzutreffende Bedeutung erfand. Die freie Unterhaltung bleibt
für längere oder andere Texte verfügbar. Im Pilot haben die Tasten
keine semantische Bedeutung für NERVA. Weder Antworttexte noch
Mengenwerte werden als Ziel, Belohnung oder motorische Anweisung
an das Netzwerk weitergegeben.

### Prüfungen ohne Gesprächspartner

Zwei getrennte Verzweigungen pro Endzustand, insgesamt acht Versuche
in einer zweiten Debian-VM ohne Chat-Anwendung und ohne seriellen
Dialogkanal. Die Prüfung erhält keine früheren Gespräche. Der Operator
tippt in Mousepad über die GUI jeweils einen neuen Auftrag und speichert
ihn als `~/Desktop/Aufgabe.txt`. Die Datei bleibt in dieser frühen Phase
offen. Die in der Übung nicht vorgekommenen Sätze sind
„Type just the first letter of aim“ und „Type just the first letter of dim“.
Nur das Anfangszeichen des letzten Wortes ändert sich. Die beiden
Verzweigungen haben denselben plastischen Ausgangszustand einschließlich
der letzten ausstehenden Aktionskopie. Der externe Zeitfilter lässt
in Fenster 8, 16 und 24 eine Taste zu. Mindestabstand der Bilder 800 ms.

Primär zählt genau ein korrektes Zeichen im ganzen Lauf, sekundär die
erste Antwort im achten Fenster. Keine Antwort ist falsch. Wir berichten
alle acht Abläufe, auch bei Bildabweichungen, und vergleichen die ersten
acht Eingabebilder sowie die beiden Ziele innerhalb jeder Bedingung.
Wir vergleichen S−F, I−S und M−I. Zwei fast gleichlautende Aufträge und
ein Seed erlauben keine Aussage über allgemeinen Spracherwerb. Ein
Differenzsignal rechtfertigt weitere kontrollierte Studien. Insbesondere
fehlen für einen Nachweis des Nutzens echter Interaktion eine zeitgleich
abgespielte Gesprächskontrolle, weitere Seeds und neue Aufgabenfamilien.

### Zusatzkontrolle nach der ersten Auswertung, vor Wiederholung

Die ursprünglichen acht Tests ergaben null vollständige Antworten.
Für die erste Taste erreichte F zwei, S einen, I einen und M keinen
Treffer. Bei F mit „dim“ und M mit „aim“ war im Panel das Datum stehen
geblieben. Gegenüber den jeweiligen S-Bildern differierten in allen acht
Fenstern je 3.934 Pixel in [874, 1165) × [0, 26). Dieser Fehler der
externen Einrichtung betrifft genau die beiden scheinbaren Extremfälle.
Alle acht Originale bleiben im Bericht.

Wir wiederholen ausschließlich diese beiden Zellen ab den unveränderten
Übungszuständen. Die Versuchsleitung verlangt vor dem ersten Modellbild
vollständige RGB-Übereinstimmung mit dem Startbild des S-Laufs zum
gleichen Auftrag. Das Programm bricht andernfalls vor der Übergabe ab.
Kein Zuschneiden, kein Ersatzbild am Modell und keine Auswahl anhand
des Antwortverhaltens. Für jede Zelle zählt der erste erfolgreich
eingerichtete Lauf. Wir vergleichen die acht realen Modellbilder erneut.
Der Vergleich ist eine nachträgliche technische Kontrolle.
