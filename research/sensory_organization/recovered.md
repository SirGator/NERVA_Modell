# Welche früher richtigen Zuordnungen kehren zurück?

**Bei gemischten Laufzeiten kommen 226 von 642 verlorenen
Zuordnungswechseln ohne erneutes Lernen zurück.** Die gleiche
Sperre kostet gleichzeitig 109 der 466 noch erhaltenen Wechsel.
Die Erkenntnis stammt aus einer ergänzenden Auswertung der
[40 Startfamilien](timing.md). Sie ist keine weitere unabhängige
Bestätigung.

Wir betrachten nur das zuerst gelernte Zeichenpaar. Ein Fall
behält seine Identität über die Messzeitpunkte. Dazu gehören der
Start, die Lernreihenfolge, die Zeitlage, das konkrete Bild und
die beiden gegensätzlichen Zuordnungen bei unveränderter zweiter
Aufgabe. Nur zwei richtige Antworten auf dasselbe Bild zählen.

| Was geschieht nach der zweiten Übung? | Regional getrennt | Gemischt | Einheitlich |
|---|---:|---:|---:|
| Anfangs erworben | 1.288/1.920 | 1.108/1.920 | 638/960 |
| Erhalten, bezogen auf erworbene Fälle | 821/1.288 | 466/1.108 | 412/638 |
| Verloren, beim Sperren zurück | 36/467 | **226/642** | 11/226 |
| Erhalten, beim Sperren verloren | 19/821 | **109/466** | 10/412 |
| Erstmaliger Erfolg beim Sperren | 8 | 154 | 1 |

Bei den gemischten Laufzeiten beträgt der wieder zugängliche Anteil
35,20 % [30,95 bis 39,40 %]. Von den erhaltenen Fällen verschwinden
23,39 % [18,72 bis 27,97 %]. Der Nettozuwachs **unter den früher
erworbenen Fällen, geteilt durch alle 1.920 Prüfgelegenheiten**
beträgt 117/1.920 oder 6,09 Prozentpunkte [3,75 bis 8,33]. Die 154
erstmals richtigen Wechsel sind darin ausgeschlossen. Sie würden
den Eindruck einer Wiederherstellung vergrößern.

Bei regionaler Trennung ergibt derselbe Vergleich +0,89 Punkte
[−0,10 bis +1,93]. Bei einheitlicher Laufzeit sind es +0,10 Punkte
[−1,15 bis +1,46]. Diese Bedingung hat nur eine Zeitbelegung.
Die deskriptiven 95-%-Intervalle ziehen 99.999-mal jeweils 40 ganze
Starts mit Zurücklegen. Bei bedingten Anteilen werden Zähler und
Nenner in derselben Ziehung gemeinsam neu summiert.

## Was bedeutet die Rückkehr?

Die Sperre betrifft ausschließlich die lokalen Kontakte beider
Zusatzregionen. Auf der Kopie ist das Lernen während des Tests
ausgeschaltet. Nach ihrer Freigabe kehren die Antworten von vor dem
Eingriff zurück. Für diese Fälle lässt sich die frühere richtige
Wahl also noch erzeugen, obwohl sie nach weiterem Lernen zunächst
ausbleibt. Das sagt wenig darüber aus, ob dieselbe innere Aktivität
wie beim ersten Erwerb verwendet wird.

Für 416 der 642 verlorenen Fälle mit gemischten Laufzeiten hilft
dieser eine Eingriff nicht. Sie können mit anderer zeitlicher
Anregung oder erneutem Lernen weiterhin erreichbar sein. Eine
dauerhafte Zerstörung von Zusammenhängen ist damit offen. Ebenso
wenig prüft die Aufgabe ein abstraktes Regelverständnis.

## Nachrechnen

Die [Auszählung](recovered.py) speichert für jeden Start alle acht
möglichen Verläufe in den [Fallzahlen](results/recovered.json.gz).
Die drei Stellen geben Erfolg nach der ersten Übung, nach beiden
Übungen und bei gesperrten Kontakten nach beiden Übungen an.
`101` steht für Rückkehr, `110` für zusätzlichen Verlust.
Alle drei Randsummen müssen je Start und Zeitbelegung mit der
[Hauptauswertung](results/timing-estimates.json.gz) übereinstimmen.

~~~sh
export OPENBLAS_NUM_THREADS=1
p=sensory_organization/results
python3 -B -m sensory_organization.recovered "$p/timing.json.gz" "$p/timing-estimates.json.gz" "$p/recovered.json.gz"
~~~
