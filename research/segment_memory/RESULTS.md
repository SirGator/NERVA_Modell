# Was trägt die Hierarchie zur Ausgabe bei?

13. Dezember 2026 · [Anwendung](README.md) · [Wiederholen](REPRODUCE.md)

**Bei identischen äußeren Angaben** trifft der Abruf kompletter
Teilaufträge 64 von 264 verschachtelten deutschen MTOP-Anfragen.
Ein geteilter Leser, der dieselben Angaben rekursiv verarbeitet,
trifft 129. Von 160 Anfragen mit einer neuen Wortgruppe und mindestens
einem unbekannten direkten Kind gelingen 53. Die Hierarchie der
Verarbeitung wurde vorgegeben. Die Übertragung zeigt sich in den
gelernten Entscheidungen innerhalb dieser Hierarchie.

## Was als Treffer zählt

* **Äußere Aufgabe** verlangt die richtige Hauptabsicht und alle
  Rollen mit exakten Wortpositionen. Die Mikro-F1 zählt einzelne
  Rollen mit beiden Wortgrenzen. Diese Messung ist mit dem
  [vorigen Versuch](../role_feedback/RESULTS.md) vergleichbar.
* **Ganzer Baum** verlangt Hauptabsicht, alle Teilabsichten und
  Rollen mit den vollständigen Wörtern der Blattwerte aus der
  siebten Spalte von [MTOP](https://aclanthology.org/2021.eacl-main.257/).
  NFC und `casefold` werden auf jedes Wort angewendet. Die Reihenfolge
  innerhalb eines Werts bleibt erhalten. Geschwister werden sortiert,
  gleiche Angaben mit ihrer Häufigkeit gezählt. Wortpositionen sind
  dafür unerheblich. **Form** lässt zusätzlich die Blattwörter weg.
  Das ist eine eigene Metrik. Die äußere und die Baumannotation
  können voneinander abweichen.

Die äußeren Aufgaben waren bereits bekannt. Die Richtung der Leser
wurde zuerst untersucht, danach die inneren Bäume, anschließend
unterbrochene Angaben und schließlich die Übertragung. Die Wahl der
Modelle und Schwellen erfolgte jeweils auf Entwicklung. Die Testausgaben
wurden vor der jeweiligen Bewertung gesichert. Die letzte Diagnose
verwendet die bekannte Prüfung ausdrücklich einschließlich einer
Hilfsbedingung. Die Resultate sind explorativ.

## 1. Unveränderte Leser, verschiedene Tiefen

[Diagnoseplan](DIAGNOSIS.md). Auf jeder Zeile verwenden alle
regulären Varianten dieselbe Hauptabsicht und dieselben gruppierten
Wortbereiche. Eine Ebene gibt nur die wörtlichen Angaben des
Hauptauftrags aus. Ab zwei Ebenen kann der Leser Kinder erzeugen.
Das Tiefenbudget ändert keine Gewichte. Der Speicher erhält dieselben
Schlüssel aus Absicht, Rolle und Wortfolge wie der erste innere Leser.

| Zielmenge | Anzahl | Speicher | 1 Ebene | 2 | 3 | 4 |
|---|---:|---:|---:|---:|---:|---:|
| Alle Bäume | 3 549 | 2 406 | 2 342 | 2 457 | 2 467 | **2 468** |
| Verschachtelt | 264 | 64 | 0 | 118 | 128 | **129** |
| Mindestens drei Ebenen im Ziel | 26 | 6 | 0 | 0 | 11 | 12 |
| Unbekanntes direktes Kind | 161 | 0 | 0 | 49 | 53 | 54 |
| Zusätzlich neue Wortgruppe | 160 | 0 | 0 | 48 | 52 | 53 |
| Bekannte verschachtelte Form | 231 | 61 | 0 | 111 | 119 | 120 |
| Neue Kombination bekannter Regeln | 19 | 0 | 0 | 3 | 4 | 4 |
| Mindestens eine neue lokale Regel | 14 | 3 | 0 | 4 | 5 | 5 |

Ein unbekanntes direktes Kind ist ein Teilbaum einschließlich
seiner Blattwörter, der im Training an keiner inneren Stelle vorkam.
Der Abruf ganzer Kinder kann solche Ziele prinzipiell nicht erfüllen.
Eine neue Wortgruppe fehlt in Training und Entwicklung. Pro Gruppe
zählt hier nur die erste Testanfrage. Eine lokale Regel enthält die
Absicht und die unmittelbaren Rollen mit jeweiligem Kindtyp oder
Blattzeichen. Eine neue Regel kann schon die äußere Aufteilung
betreffen. Daher kann dort auch der Speicher einzelne Treffer
erzielen.

Die 33 Anfragen mit neuer verschachtelter Form liefern neun
vollständige Treffer. Vier davon sind Kombinationen bekannter Regeln.
Fünf weitere erfordern mindestens eine bisher ungesehene Regel.
Für diese wenigen Fälle reicht die Vorhersage einzelner Rollen
über ein festes Inventar lokaler Regeln hinaus. Das ist eine
kleine nachträglich gebildete Teilmenge.

Gegenüber dem Speicher gewinnt der rekursive Leser insgesamt
66 Anfragen und verliert vier. Innerhalb der verschachtelten
Menge sind es 66 Gewinne und ein Verlust. Der Unterschied dort
beträgt 24,62 Prozentpunkte mit einem Gruppenintervall von 19,32
bis 29,77. Vier statt zwei Ebenen gewinnen zwölf Anfragen und
verlieren eine. Mehr erlaubte Tiefe erweitert die Möglichkeiten.
Sie kann im Einzelfall auch zur falschen Verschachtelung führen.

### Wo Fehler entstehen

Mit vorgegebener äußerer Zielabsicht und den korrekten flachen
Wortbereichen bleiben das Verbinden der Angaben und die innere
Auswertung gelernt. Dadurch steigt die Zahl richtiger Bäume
von 2 468 auf 3 449. Innerhalb der 264 verschachtelten Fälle
steigt sie von 129 auf 182. Es kommen 56 richtige hinzu und drei
gehen verloren. Bei unbekannten direkten Kindern steigt die Zahl
von 54 auf 80. Die Werte mit Hilfestellung sind eine Diagnose.
Die drei Verluste zeigen, warum diese Intervention keine garantierte
Obergrenze liefert. Unter Hilfestellung bleiben 82 verschachtelte
Fälle ungelöst.

Im Nachversuch wurde jeweils nur ein Teil ersetzt. Die andere
äußere Vorhersage blieb fest. Die Gruppierung und die innere
Auswertung wurden mit denselben Gewichten erneut berechnet.

| Vorgabe nach der äußeren Vorhersage | Alle | Verschachtelt | Unbekanntes direktes Kind |
|---|---:|---:|---:|
| Keine | 2 468 | 129 | 54 |
| Nur Hauptabsicht | 2 585 | 129 | 54 |
| Nur Wortbereiche samt Rollen | 3 204 | 176 | 79 |
| Beides | 3 449 | 182 | 80 |

Bei den verschachtelten Aufträgen reicht die nachträgliche
Korrektur der Hauptabsicht allein für keinen zusätzlichen Treffer.
Die richtigen Bereiche samt Rollen gewinnen dagegen 50 und verlieren
drei. Das entspricht netto 17,80 Prozentpunkten mit einem
Gruppenintervall von 12,88 bis 23,11. Die Kombination hilft über
die Einzelbeiträge hinaus. Für einen Folgeversuch liegt es nahe,
die Erkennung der Wortbereiche und ihrer Rollen zu verbessern.
Ein früherer Eingriff in die Absicht könnte auch die Wortbereiche
ändern und ist durch diesen Test nicht abgedeckt.

## 2. Gleiche Anzahl zusätzlicher Eingangskanäle

[Plan](PLAN.md). Auf MTOP und
[MASSIVE](https://aclanthology.org/2023.acl-long.235/) bleiben
die Hauptabsichten des früheren Lesers fest. Die zweite Gruppe
lernt in beiden Richtungen acht Durchgänge mit denselben Beispielen
in derselben Satzfolge. Beide Varianten haben auf MTOP 131 698
direkte und 132 298 sequenzielle Eingangskanäle, auf MASSIVE
111 096 und 111 544. Die am Ende gespeicherten Kontaktzahlen
unterscheiden sich. Vorwärts und rückwärts sind es auf MTOP
1 811 622 und 1 791 007, auf MASSIVE 1 386 263 und 1 365 609.

| Äußere Ausgabe | MTOP von 3 549 | Rollen-F1 | MASSIVE von 2 974 | Rollen-F1 |
|---|---:|---:|---:|---:|
| Bisheriger Leser | 2 494 | 83,44 % | 1 848 | 74,95 % |
| 50 % zusätzlich vorwärts | 2 489 | 83,28 % | 1 853 | 75,01 % |
| 50 % zusätzlich rückwärts | 2 514 | 83,73 % | 1 850 | 75,49 % |
| 25 % zusätzlich rückwärts | 2 510 | 83,72 % | 1 856 | 75,67 % |
| Nur neuer Vorwärtsleser | 2 487 | 83,16 % | 1 848 | 74,96 % |
| Nur neuer Rückwärtsleser | 2 486 | 83,04 % | 1 830 | 74,16 % |
| Separat angepasstes GELECTRA | 2 622 | 85,84 % | 1 861 | 73,45 % |

Auf Entwicklung gewinnt bei MTOP die Hälfte rückwärts mit
1 233 von 1 815 gegenüber 1 231. Bei MASSIVE gewinnt ein Viertel
rückwärts mit 1 304 gegenüber 1 299. Der Anteil benennt das Gewicht
der zweiten Bewertung für dieselbe Zerlegung.

* Bei gleichem Gewicht gewinnt rückwärts gegenüber vorwärts auf
  MTOP 60 und verliert 35, Intervall +0,17 bis +1,27 Prozentpunkte.
  Auf MASSIVE sind es 29 Gewinne und 32 Verluste, −0,61 bis +0,40.
  Ein allgemeiner Vorteil der Richtung ist damit offen.
* Auf MTOP unterscheiden sich 38 gemeinsame Antworten von beiden
  Einzelantworten, darunter fünf neue vollständige Treffer. Auf
  MASSIVE sind es 24 und drei. Kein gemeinsamer Treffer beider
  Einzelleser ging bei gleicher Gewichtung verloren.
* Die gewählte Variante gewinnt gegenüber dem bisherigen Leser
  auf MTOP 53 und verliert 33, Intervall +0,06 bis +1,10. Auf
  MASSIVE sind es 19 Gewinne und elf Verluste, −0,10 bis +0,64.
  Gegenüber GELECTRA sind es auf MASSIVE 245 Gewinne und 250
  Verluste, −1,61 bis +1,28. Daraus folgt keine Gleichwertigkeit.

## 3. Innere Aufgaben und getrennte Textstücke

[Baumversuch](TREES.md). Von 13 424 Trainingsanfragen enthalten
1 020 eine verschachtelte Absicht. Der Unterricht liefert 24 432
Entscheidungen, darunter 1 134 positive Zuordnungen zu Teilaufträgen.
Für 951 davon wird eine vollständige Belegung der inneren Wortbereiche
gefunden. Für 183 fehlt sie bei der gewählten Zuordnung. Wenn mehrere
Belegungen möglich sind, verwendet der Algorithmus die erste passende.
Die Wahl der äußeren Bereiche wird dabei nicht erneut optimiert.
Der Unterricht enthält zehn innere Absichten und 16 innere Rollen.

| Verarbeitung | Entwicklung | Test | Davon verschachtelt |
|---|---:|---:|---:|
| Bisherige flache Ausgabe als Baum | – | 2 299 | 0 |
| Neue flache Ausgabe als Baum | 1 127 | 2 321 | 0 |
| Exakter Abruf ohne Verbindung | 1 149 | 2 383 | 62 |
| Auslösung nur über Absicht und Rolle | 1 127 | 2 320 | 0 |
| Innerer Leser mit Wörtern | 1 190 | 2 440 | 122 |
| Alle gleichen Rollen verbinden | 1 151 | 2 405 | 121 |
| Verbindung nur nach Rollenart | 1 204 | 2 468 | 129 |
| Verbindung mit Wortkontext | **1 205** | **2 468** | **129** |
| GELECTRA außen, derselbe innere Leser und dieselbe Verbindung | – | 2 574 | 147 |

Ohne Verbindungen gewinnt der innere Leser gegenüber Nachschlagen
61 und verliert vier, Intervall +1,18 bis +2,09 Prozentpunkte.
Für [Verbindungen](JOIN.md) sind 1 243 Lektionen verfügbar, darunter
538 positive. 30 unklare Paare bleiben im Unterricht aus.
Die gewählte Variante gewinnt gegenüber dem getrennten Lesen 31
und verliert drei, Intervall +0,48 bis +1,13. Gegenüber der Entscheidung
nur nach Rollenart gibt es je einen Gewinn und Verlust. Für diese
Verbindungsentscheidung ist kein zusätzlicher Nutzen der Wörter
nachgewiesen. Die Wörter sind beim Erkennen eines Teilauftrags
hingegen wichtig.

Mit vorgegebenen Wörtern stimmt die gewählte Baumform 2 715-mal.
Der Leser schlägt 239 Verschachtelungen vor, davon liegen 221
in den 264 tatsächlich verschachtelten Fällen. Das ergibt 87,87 %
F1 für das bloße Vorliegen einer Verschachtelung. Die genauen
Inhalte stimmen seltener. In der Teilmenge neuer Wortgruppen
gelingen 2 325 von 3 399 ganzen Bäumen.

Das separat trainierte [GELECTRA](../role_feedback/REPRODUCE.md)
liefert im letzten Vergleich nur die äußeren Entscheidungen. Das
kombinierte System liegt 106 Bäume vor dem reinen NERVA-Versuch.
NERVA gewinnt 208 Anfragen und verliert 314, Intervall −4,24 bis
−1,74 Prozentpunkte. Vortraining und Rechenaufwand unterscheiden
sich. Der Vergleich untersucht eine enge Aufgabe und erlaubt
keine Rangfolge allgemeiner Sprachmodelle.

## 4. Grenze der Ausgabe und freie Texteingabe

Bei 3 429 Anfragen kommt jedes Zielblatt zusammenhängend in der
Eingabe vor. Weitere 88 brauchen an mindestens einer Stelle zwei
Stücke, zwei weitere drei. Damit sind höchstens 3 519 Ziele durch
beliebig viele geordnete Kopierstücke pro Blatt erreichbar. Für 30
Ziele ist mindestens ein Blatt selbst so nicht darstellbar. Mehr
Neuronen allein ändern diese Grenze bei gleichen Eingaben und
derselben Art der Ausgabe nicht. Die 3 519 sind eine großzügige
Obergrenze. Geschwister dürfen in dieser Rechnung dieselben Wörter
nutzen. Grammatik und erkannte Rollen bleiben unberücksichtigt.

Von den 90 neu möglichen Fällen löst der gewählte Leser 24,
der Vergleich mit GELECTRA außen 34. Auf den übrigen darstellbaren
Fällen steigt die Trefferzahl von 2 440 auf 2 444. Das ergibt den
Nettozuwachs von 28.

Die Anwendung mit Kontaktindex liefert bei vorgegebenen Wörtern
dieselben äußeren Vorhersagen und Bäume. Bei unmarkierter Texteingabe
weicht die Worttrennung von 16 MTOP-Sätzen ab. 15 Ausgaben ändern sich,
sieben vollständige Treffer gehen verloren. Damit erreicht die
Anwendung **2 461 von 3 549**. Auf MASSIVE ändern sich bei freier
Worttrennung weder Eingaben noch Ausgaben.

Intervalle bezeichnen die 2,5- und 97,5-Prozent-Quantile aus
4 000 paarweisen Wiederziehungen von Gruppen gleicher normalisierter
Wortfolgen. Startwert 15001. Die Wiederziehungen beschreiben die
Streuung über diese Gruppen bei festen Gewichten. Wiederholungen
des Trainings mit anderen Startwerten und eine Korrektur für
Mehrfachvergleiche fehlen.
