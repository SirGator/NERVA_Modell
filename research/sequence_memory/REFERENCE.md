# Ein gelernter Bezug über Satzgrenzen

Nach dem ersten Vergleich mit Qwen dient dessen kleiner Satz von
40 Fragen nur noch zur Diagnose. Die folgenden Aufgaben entstehen
getrennt. In der freien Fassung stand der Name einer beteiligten
Person mehrfach im vorangegangenen Satz. Der erste Leser kann als
Schlüssel oder Quelle nur Wörter des aktuellen Satzes auswählen.

Die Forschung zu [Koreferenz von Lee et al.](https://aclanthology.org/D17-1018/)
motiviert, dass ein Bezug auf eine vorherige Erwähnung selbst
gelernt werden kann. Unser enger Versuch stellt genau eine weitere
Speicheradresse zur Verfügung. Jede Aussage kann einen Wortverweis
hinterlegen, seinen Vorgänger behalten und diesen statt einer der
beiden lokalen Wortauswahlen einsetzen. Die Steuerung sieht keine
Kennzeichen für Personen, Pronomen oder die richtige Auflösung.

## Festlegung vor dem Training

* Von Grund auf je ein Leser mit und ohne Verweis bei gleichem
  Unterricht. Startwert 3491. 20 Epochen mit denselben Lernraten
  und derselben Entwicklungsregel wie im ersten Versuch. Hinzu
  kommen die Abschaltung des Verweises bei gleichem Gewichtssatz
  und der Austausch eines Pronomens durch den Namen.
* 12 288 Aufgaben. Davon 6 144 aus den bisherigen drei Sprachformen
  in gleicher Zahl und 6 144 neue mit optionalen Pronomen, Wechsel
  der zuletzt genannten Person, längeren Satzformen und Ablenkung.
  Entwicklung auf je 192 vertrauten und 384 neuen Geschichten.
  Wahl des frühesten Maximums aus diskreten und kontinuierlichen
  Entwicklungstreffern wie zuvor. Kein Test zur Gewichtsauswahl.
* Neue Stichprobe von 384 Geschichten mit Pronomen sowie den
  paarweise entsprechenden ausgeschriebenen Namen. Weitere
  384 mit neuen Kombinationen der bekannten Satzteile. Prüfung
  der drei älteren Sprachformen auf den 384 bereits bekannten
  Situationen. Diese Wiederholung ist eine Kontrolle des Erhalts.
* 192 zusätzliche Paare mit der Frage nach demselben Namen und
  identischer Schlussaussage. Davor wird allein der Name geändert,
  auf den sich das folgende Pronomen bezieht. Beide Antworten müssen
  stimmen. Die Änderung darf die Antwort auf eine Frage nach einer
  dritten, unbeteiligten Person nicht ändern.
* Primär die gesamte korrekt abgeschlossene Antwort. Getrennte
  Kontrolle der gelesenen Adressen und der übereinstimmenden
  Ausführung mit diskreten Tensoren. Auch die älteren 40 Fragen werden
  als Diagnose nachgerechnet. Kein Rückschluss auf freie Konversation.
