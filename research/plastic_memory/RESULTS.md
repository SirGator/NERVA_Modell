# Erhalten, umlernen und gezielt hinsehen

Messung vom 12. Dezember 2026. Jede der sechs Untersuchungen verwendet
32 neu erzeugte Folgen. Alle Bedingungen innerhalb einer Untersuchung
erhalten dieselben Reize. Ein Gleichstand der beiden Antwortpotenziale
zählt als Fehler. Alle Tabellenwerte für Treffer sind Prozentwerte.
Die Intervalle beruhen auf jeweils 2 000 paarweisen Ziehungen ganzer
Folgen. Sie beschreiben Unterschiede zwischen den getesteten
Umgebungen bei fester Architektur und festen Einstellungen.

## 1 · Wann schützt Metaplastizität eine Erinnerung?

[Plan vor der Messung](PLAN.md) · [Beobachtungen](experiment.py) ·
[Auswertung](score.py)

Vier Reizgruppen mit acht Kanälen liefern je ein Merkmal. Auf 96
alte Zuordnungen folgen Störungen, dauerhafte Wechsel und 32 neue
Zuordnungen. Jede Zelle der folgenden vier Aufgabenspalten beruht
auf 1 024 Entscheidungen. Der Mittelwert gewichtet alle vier gleich.

* **Störung** misst den Abruf des alten Ausgangs nach zwei umgekehrten
  Beobachtungen.
* **Unberührt** misst die verbleibende Leistung nach sechs weiteren
  Durchgängen mit anderen Reizen.
* **Neu** misst den erstmals eingeführten Ausgang nach zwei
  Darbietungen.
* **Wechsel** misst den neuen Ausgang nach sechs entgegengesetzten
  Beobachtungen.

| Eingänge | Regel | Störung | Unberührt | Neu | Wechsel | Mittel |
|---|---|---:|---:|---:|---:|---:|
| Einzelmerkmale | Paar-STDP | 29,39 | 51,17 | 66,41 | 73,63 | 55,15 |
| Einzelmerkmale | Viertel | 42,09 | 54,88 | 74,90 | 73,63 | 61,38 |
| Einzelmerkmale | Sperre | 65,82 | 63,87 | 49,32 | 35,35 | 53,59 |
| Einzelmerkmale | Adaptiv | 30,37 | 50,98 | 69,43 | 72,36 | 55,79 |
| Wiederholungen | Paar-STDP | 29,88 | 49,80 | 66,89 | 73,83 | 55,10 |
| Wiederholungen | Viertel | 41,99 | 54,98 | 75,39 | 72,85 | 61,30 |
| Wiederholungen | Sperre | 65,72 | 65,14 | 49,32 | 34,38 | 53,64 |
| Wiederholungen | Adaptiv | 31,54 | 50,49 | 69,63 | 71,68 | 55,83 |
| Koinzidenzen | Paar-STDP | 24,32 | 67,87 | 94,34 | 94,14 | 70,17 |
| Koinzidenzen | Viertel | 68,95 | 79,79 | 88,77 | 83,98 | **80,37** |
| Koinzidenzen | Sperre | 89,84 | 92,48 | 60,64 | 15,04 | 64,50 |
| Koinzidenzen | Adaptiv | 51,86 | 74,61 | 91,41 | 88,67 | 76,64 |

Mit Koinzidenzen liegt der adaptive Schutz in allen 32 Folgen vor
der normalen Paarregel. Die mittlere Differenz beträgt 6,47 Punkte
mit einem 95-Prozent-Intervall von 5,57 bis 7,42. Bei gleicher
adaptiver Regel bringen Koinzidenzen gegenüber bloßen Wiederholungen
20,80 Punkte, Intervall 19,36 bis 22,22. Die beiden Schaltungen
haben jeweils 418 Zellen, 1 600 Kontakte, davon 832 lernend, und
zehn aktive Merkmale je Reiz. Die Wiederholungen verteilen sich
auf weniger unterschiedliche aktive Zellen über alle Reize.

**Ein pauschales Viertel ist im Mittel besser als der adaptive Schutz.**
Der Schutz hilft vor allem dabei, nach anfänglichem Festhalten
zügiger zur neuen Antwort überzugehen. Die folgende Tabelle zeigt
den Anteil bereits umgelernter Antworten bei Koinzidenzen.

| Regel | Nach 1 | Nach 2 | Nach 3 | Nach 4 | Nach 6 |
|---|---:|---:|---:|---:|---:|
| Paar-STDP | 38,8 | 71,2 | 88,1 | 91,5 | 94,1 |
| Viertel | 12,8 | 29,2 | 56,0 | 70,4 | 84,0 |
| Sperre | 11,3 | 11,8 | 13,5 | 13,9 | 15,0 |
| Adaptiv | 16,7 | 45,5 | 68,5 | 80,4 | 88,7 |

## 2 · Wo sollte das Netz schneller lernen?

[Plan](SPECIALIZATION.md) · [Auswertung](specialization.py)

Auf 32 neuen Folgen erhalten alle Schaltungen dieselben zehn aktiven
Merkmale. Die Summe der nominalen Faktoren vor einem möglichen
Schutz beträgt je Ausgang 2,5. Bei schnellen Paaren beträgt der
Faktor für Einzelmerkmale 1/16, für Paare 3/8. Die kontrollierte
Gegenrichtung verwendet 7/16 und 1/8.

| Zuteilung | Schutz | Störung | Unberührt | Neu | Wechsel | Mittel |
|---|---|---:|---:|---:|---:|---:|
| Gleich | Aus | 69,63 | 77,15 | 89,75 | 83,59 | 80,03 |
| Schnelle Paare | Aus | 77,34 | 84,38 | 92,87 | 90,33 | **86,23** |
| Langsame Paare | Aus | 50,78 | 69,14 | 84,57 | 78,81 | 70,83 |
| Gleich | Ein | 74,90 | 79,20 | 82,81 | 72,75 | 77,42 |
| Schnelle Paare | Ein | 83,59 | 88,38 | 80,86 | 71,58 | 81,10 |
| Langsame Paare | Ein | 56,54 | 69,34 | 82,52 | 73,05 | 70,36 |

Schnelle Paare gewinnen ohne weiteren Schutz in allen 32 Folgen
gegen die Gleichverteilung und gegen langsame Paare. Der Abstand
zur Gleichverteilung beträgt 6,20 Punkte, Intervall 5,35 bis 7,01.
Zu langsamen Paaren sind es 15,41 Punkte, Intervall 14,14 bis 16,65.

Der zusätzliche Schutz kostet im Mittel 2,61 Punkte bei Gleichverteilung,
5,13 bei schnellen und 0,46 bei langsamen Paaren. Der Unterschied
der Schutzeffekte zwischen schnellen Paaren und Gleichverteilung
beträgt −2,51 Punkte, Intervall −3,49 bis −1,46. Besonders deutlich
ist der Zielkonflikt bei schnellen Paaren. Der Schutz erhält nach
Störung 6,25 Punkte mehr, beim dauerhaften Wechsel gehen 18,75
Punkte verloren. Diese Variante eignet sich daher nur, wenn der
Erhalt älterer Antworten entsprechend hoch gewichtet wird.

## 3 · Übertragung auf ungesehene Kombinationen

[Plan](TRANSFER.md) · [Auswertung](transfer.py)

Jede Aufgabe umfasst 2 048 gelernte und 2 048 unbekannte Kombinationen.
Das jeweils relevante Paar war beim Einprägen vorhanden. Die
irrelevanten Merkmale ändern sich. Für die erste Aufgabe genügt
ein Merkmal. Bei XOR müssen die beiden relevanten binären Merkmale
verschieden sein, damit Ausgang B richtig ist.

| Schaltung | Ein Merkmal, bekannt | Ein Merkmal, neu | XOR, bekannt | XOR, neu |
|---|---:|---:|---:|---:|
| Direkt | 95,90 | 88,33 | 67,68 | 47,22 |
| Wiederholungen | 94,92 | 87,11 | 67,29 | 47,27 |
| Koinzidenzen, gleich | 99,90 | 92,68 | 95,61 | 57,91 |
| Schnelle Paare | 100,00 | **95,56** | 98,78 | **64,55** |
| Langsame Paare | 99,32 | 87,89 | 87,60 | 54,10 |

Gegenüber gleichen Faktoren bringen schnelle Paare auf unbekannten
Kombinationen 2,88 Punkte beim Einzelmerkmal, Intervall 2,05 bis
3,86. Bei XOR sind es 6,64 Punkte, Intervall 5,37 bis 7,96. Der
Unterschied der Effekte beträgt 3,76 Punkte, Intervall 2,29 bis 5,18.
Die Lücke von 98,78 zu 64,55 bei XOR ist eine deutliche Schwäche.
Die Schaltung nimmt auch unwichtige Verknüpfungen auf.

## 4 · Kann eine Blickbewegung störende Information ausblenden?

[Plan](FOCUS.md) · [Ablauf](focus.py) · [Motorische Auswahl](../examples/fast_memory/focus.rs)

Je Kontext ist eines von drei Feldern relevant. Die Zuordnung wird
für jede Umgebung neu ausgelost. Die Blickschaltung sieht während
der Auswahl nur den Kontext und die eingeprägten Kontaktdifferenzen.
Sie entscheidet einmal pro Kontaktgruppe und Kontext. Damit gibt
es 256 Ortsentscheidungen und je acht neue Szenen für eine gewählte
Position, insgesamt 2 048 Antworten.

| Regel | Durchgänge | Richtiger Ort | Aktive Antwort | Zufälliges Feld | Alle Felder | Zielort vorgegeben |
|---|---:|---:|---:|---:|---:|---:|
| Gleiche Raten | 1 | 30,47 | 57,42 | 58,92 | 63,23 | 77,25 |
| Gleiche Raten | 4 | 100,00 | 90,09 | 63,13 | 71,34 | 90,09 |
| Schnelle Paare | 1 | 30,47 | 63,67 | 65,66 | 66,80 | 100,00 |
| Schnelle Paare | 4 | 100,00 | **100,00** | 65,89 | 77,54 | 100,00 |
| Schnelle Paare mit Schutz | 1 | 30,47 | 63,13 | 65,10 | 65,92 | 97,51 |
| Schnelle Paare mit Schutz | 4 | 100,00 | 99,90 | 66,11 | 73,97 | 99,90 |

Nach einem Durchgang waren alle drei Blickaktivierungen bei
jedem Kontext gleich. Jedes Feld hatte jeden Wert einmal gezeigt.
Die feste Regel für Gleichstand wählte jeweils das erste Feld.
Die Quote richtiger Orte für schnelle Paare steigt um 69,53
Punkte, Intervall 67,19 bis 71,48. Nach vier Durchgängen gab
es keinen Gleichstand mehr.

Mit schnellen Paaren beträgt der Vorsprung der aktiven Wahl vor
der gleichverteilten Wahl nach vier Durchgängen 34,11 Punkte,
Intervall 33,20 bis 35,03. Die Zufallskontrolle mittelt die
Ergebnisse aller drei möglichen Einzelblicke pro Szene. Die
Vorgabe des über alle Kontexte am stärksten aktivierten Feldes
erreicht 67,53 Prozent. Eine zyklische Vertauschung der gewählten
Felder zwischen den Kontexten erreicht 61,28 Prozent. Nur der
Kontext ergibt 50,00 Prozent.

Die Aufgabe unterscheidet den Nutzen von Auswahl und Interpretation.
Die aktive und die vollständige Sicht teilen die gelernten Gewichte.
Bei vollständiger Sicht gehen auch alle unbedeutenden Kontakte in
dieselbe ungeregelte Summe ein. Die Messung belegt keinen Vorteil
gegenüber jedem möglichen Verfahren mit vollständiger Sicht.
Die Auswahl verwendet eine vorgegebene Projektion der absoluten
Gewichtsdifferenzen. Sie ist für Situationen mit einer stabilen
Verknüpfung je Kontext besonders geeignet.

## 5 · Was passiert bei widersprüchlichem Unterricht?

[Plan](NOISE.md) · [Auswertung](noise.py)

32 weitere Folgen mit identischer Häufigkeit aller Reize und beider
Ausgänge. Ausschließlich die zeitliche Reihenfolge eines festgelegten
Anteils der Lernerfahrungen wird umgekehrt. Je Stufe sind es erneut
256 Ortsentscheidungen und 2 048 Antworten. Die Prüfung bleibt sauber.

| Vertauscht | Richtiger Ort | Aktive Antwort | Zufälliges Feld | Alle Felder | Zielort vorgegeben |
|---|---:|---:|---:|---:|---:|
| 0 % | 100,00 | 100,00 | 65,53 | 76,51 | 100,00 |
| 12,5 % | 100,00 | 97,27 | 64,99 | 71,48 | 97,27 |
| 25 % | 82,42 | 80,13 | 62,71 | 66,85 | 86,77 |
| 50 % | 24,61 | 49,90 | 50,46 | 50,20 | 48,00 |

Bei 25 Prozent Störung trifft das Netz 211 von 256 Ortsentscheidungen
und 1 641 von 2 048 Antworten. Der Vorsprung vor gleichverteilter Wahl
beträgt 17,42 Punkte, Intervall 15,10 bis 19,60. Gegenüber sauberem
Unterricht gehen 19,87 Punkte verloren, Intervall 17,58 bis 22,07.
Bei 50 Prozent Störung liegt die Leistung beim Antworten nahe
dem Zufallsniveau. Der richtige Ort allein hilft hier kaum noch.

## 6 · Kann das Netz bei eingeschränkter Sicht lernen?

[Plan](EXPLORATION.md) · [Geschlossener Ablauf](exploration.py) ·
[NERVA-Simulation](../examples/fast_memory/exploration.rs)

In 32 weiteren Umgebungen wählt ein fortlaufender Simulator vor
jedem Lernblock ein Feld je Kontext. Pro Kontext wird dieses Feld
für die nächsten acht Beobachtungen beibehalten. Der Simulator
erhält ausschließlich Kontext, sichtbaren Wert und die beiden
geordneten Ausgangsimpulse. Alle Varianten sehen pro Folge
576 Beobachtungen. Die ungewählten Felder werden nie eingegeben.

S ist die Summe der gelernten absoluten Kontaktdifferenzen.
U = 8/(1 + n) ist der zusätzliche Antrieb für ein bisher n Mal
besuchtes Feld in diesem Kontext. Beim anschließenden Test steuert
allein S die Blickwahl. Die Tabelle zeigt die Antworttreffer in
jeweils 2 048 neuen Szenen bei unterschiedlicher Lerndauer. Die
letzten beiden Spalten beziehen sich auf alle neun Lerndurchgänge.

| Auswahl beim Lernen | Nach 1 | Nach 3 | Nach 6 | Nach 9 | Erkundete Orte | Blicke auf relevante Orte |
|---|---:|---:|---:|---:|---:|---:|
| Gelernte Stärke S | 67,68 | 66,94 | 65,43 | 65,58 | 33,33 | 34,77 |
| Besuchszahl U | 67,68 | 67,63 | 99,61 | 100,00 | 100,00 | 33,33 |
| Beide Antriebe | 67,68 | 67,63 | 99,61 | 100,00 | 100,00 | 55,43 |

Die Auswahl nach S allein bleibt beim anfangs durch Gleichstand
ausgewählten Feld. Das Netz erfährt dadurch nichts über die anderen
Felder. Gegenüber dieser Variante erreicht S + U nach neun
Durchgängen 34,42 Punkte mehr, Intervall 32,37 bis 36,47. **Ein
regelmäßiger Wechsel erreicht dieselbe Testgenauigkeit.** Das
Intervall der Differenz zu U allein ist [0, 0]. Die kombinierte
Variante verwendet ab dem siebten Durchgang mehr Blicke auf den
relevanten Ort. Der Test zeigt keinen zusätzlichen Nutzen dieser
Konzentration für die Endgenauigkeit in der gleichmäßig aufgebauten
Umgebung.

## Tragweite

Das System lernt unter vorgegebenen Impulsfolgen eine Zuordnung
und verwendet sie, um den nächsten verfügbaren Sinneseingang zu
bestimmen. In den ersten beiden Blickversuchen sieht es beim Lernen
alle Felder. Der sechste Versuch schließt diese Lücke in einem
begrenzten, regelmäßig aufgebauten Szenario. Das System bekommt
weiterhin von außen vorgegebene Ausgangsimpulse, eine feste Formel
für die Besuchszahl und klar getrennte Durchgänge. Freie
Handlungsplanung und Übertragung auf reale Bildschirmaufgaben
bleiben offen. Die Ergebnisse begründen einen
kontrollierten Folgeversuch mit selektiver Sensorik im größeren
Netz. Dafür müssten insbesondere der Aufwand für die zusätzlichen
Kontakte, die Blickauswahl und die fehlende Beobachtung ungeöffneter
Felder berücksichtigt werden.
