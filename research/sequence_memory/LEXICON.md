# Neue Wörter ohne Änderung bisheriger Eingangsvektoren

## Prüfplan nach dem ersten Blindtest

Von 384 Fällen mit neuen Ausdrücken wurden im ersten Blindtest nur 74
durch die diskrete Schaltung gelöst. Wir prüfen, wie weit zusätzliche
Beispiele allein durch neue Wortvektoren helfen. Hintergrund sind
[Herbelot und Baroni, EMNLP 2017](https://aclanthology.org/D17-1030/)
zum Erwerb einzelner Vektoren aus wenigen Beispielen. Das hier verwendete
Lernsignal kommt aus vollständig vorgeführten Antworten.

* Der erste Leser und seine gelernten Gewichte bleiben eingefroren.
  Neue Eingangsvektoren werden für solche unbekannten Wörter angelegt,
  die in mindestens zwei zusätzlichen Trainingsgeschichten vorkommen.
  Die Initialisierung entspricht dem bisherigen gemeinsamen Vektor für
  seltene Wörter. Pro neuem Wort sind 16 Werte veränderlich.
* Im ersten Versuch liefern 12, 48 oder 192 Geschichten mit neuen
  Verben und Fragewörtern die zusätzliche Information. Jede Stufe
  beginnt mit demselben eingefrorenen Modell. Ausgewertet werden
  jeweils 384 weitere Situationen mit einem neuen Startwert. Die
  sprachlichen Bauformen dieser Gruppe sind bereits aus der ersten
  Messung bekannt. Zusätzlich wird geprüft, ob Antworten auf die alten
  Eingaben ohne eines dieser Wörter erhalten bleiben.
* Im zweiten Versuch unterscheiden sich zwei Geschichten nur durch
  „behält“ oder „hinterlegt“. Die Person hat vorher einen Gegenstand
  aufgenommen und wechselt anschließend die Stadt. Beide neuen Verben
  erhalten beim ursprünglichen Leser die gleiche Darstellung. 2, 4
  oder 12 Paare zum Lernen. 96 neue Paare zum Test. Kontrolle mit
  genau vertauschten Unterrichtsantworten. Die kausale Prüfung verlangt
  beide korrekten Ausgaben desselben Paares. Einzelantworten werden
  zusätzlich gezählt.
* Keine Stufenauswahl anhand des Tests. Adam, 180 Schritte zu höchstens
  48 Beispielen, Schrittweite 0,12, Startwert 8306. Die Ausführung
  verwendet wie zuvor die diskreten NERVA-Bindungen. Das vorläufige
  Resultat betrifft eng kontrollierte Texte. Neue Wortbedeutungen
  in beliebigen Sätzen sind eine weitergehende Anforderung.
