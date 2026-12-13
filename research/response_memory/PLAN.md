# Wann sagt ein Schreiber jede Angabe genau einmal?

13. Dezember 2026. Vor dem Training. Bei der Erkundung des GEM-Archivs
wurden die Feldhäufigkeiten und die Verfügbarkeit wörtlicher Werte
in den Aufteilungen gezählt. Frühere Versuche haben die Antworten
der Auftragsleser auf MTOP ausgewertet.

## Aufgaben

* Englische Assistenzantworten aus GEM-SGD aus Dienst und Dialogakten.
  Alle Beispiele mit mindestens einem Wert und ohne abstrakte
  Wahrheitswerte oder Absichtsnamen. Keine Einschränkung auf
  gelernte Felder. Bei der Erkundung waren dies 81 486 Trainings-
  und 4 691 Testfälle. Es zählt auch der Fall einer fehlenden
  sprachlichen Lösung. Keine Benutzernachricht und kein Dialogverlauf
  als Zusatzinformation. Die vorgegebene Dialoghandlung bildet den
  Inhalt, die Untersuchung gilt ihrer sprachlichen Realisierung.
* Deutsche und englische Aufträge aus der äußersten MTOP-Absicht
  und deren Angaben. Die Ausgaberichtung wird vorgegeben. Die
  Wiederformulierung des Nutzerauftrags ist eine eigene Aufgabe.
  Auch den Anschluss an die tatsächlichen Vorhersagen des
  zweisprachigen Lesers getrennt untersuchen.
* Die Reihenfolge der Felder im ursprünglichen Satz darf kein
  Eingangsmerkmal sein. Die Planung verwendet nach Rolle und Wert
  sortierte Eingänge. Keine Wörter der gewünschten Formulierung
  außer den übergebenen Werten. Nie aus Testzielen lernen.

## Mechanismus und Messung

Für k Werte erzeugt ein Wettbewerb k Adressen. Jeder gewählte
Eingang erregt eine eigene Gedächtniszelle. Deren Potenzial hemmt
eine baldige Wiederholung. Bei gleicher Anregung ohne Erinnerung,
mit kurzer Spur und mit längerer Spur vergleichen. Als starre
Kontrolle bereits verwendete Adressen entfernen. Zeiten und
Hemmstärke für alle Sprachaufgaben gleich. Die Reihenfolge lässt
sich aus dem Unterricht lernen. Den Nutzen gegenüber der festen
Sortierung sowie einer Häufigkeitskontrolle untersuchen. Für die
sprachliche Ausgabe ganze gelernte Formen und zwischen Werten
gelernte Satzteile vergleichen. Gemessen werden getrennt

1. Adressen genau einmal, in der gezeigten Reihenfolge und mit
   geänderter Zuordnung bei rückwärts eingespeisten Eingängen,
2. Übernahme der Werte im fertigen Text, Wortüberlappung und
   Zeichenähnlichkeit zur Referenz, auch für neue Feldkombinationen,
3. inhaltliche und sprachliche Fehler an einer vorab per Prüfsumme
   gezogenen, verdeckt gemischten Stichprobe. Getrennt von diesem
   Urteil die rein technischen Prüfungen berichten.

Als externe Vergleichsbedingung Qwen2.5-Coder 7B lokal auf der CPU,
ohne Beispiele, mit denselben strukturierten Eingängen. Je 48
GEM-Testfälle mit bekannter und neuer Feldkombination, maximal eine
Antwort pro Dialog. Gleicher Eingabetext unabhängig von der Wahl des
NERVA-Verfahrens. Die manuelle Prüfung umfasst die ersten je acht
Fälle der beiden Gruppen. Diese Stichprobe ist klein. Jede zusätzliche
Analyse nach Sichtung der Ergebnisse kennzeichnen.

Vor der Testbenotung Vorhersagen und Entwicklungsentscheidung
getrennt sichern. Intervalle über Wiederziehungen von Dialogen bzw.
normalisierten MTOP-Aufträgen. Der Zeitplan, die vorgegebene Länge
der Adressfolge und die Kopie der Werte bleiben externe Hilfen.
