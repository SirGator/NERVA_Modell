# Lokale, bestätigungsbasierte Metaplastizität

Wann sollte eine Synapse eine eigene Erfahrung länger bewahren?
Ein wiederkehrendes Muster kann verlässlich und zugleich
irreführend sein. Wir prüfen deshalb getrennt, ob eine lokale
Reaktion stabiler wird, ob sich ein Fehler korrigieren lässt und
ob dadurch eine Aufgabe in der VM besser gelingt.

## Was als Bestätigung zählt

Die beiden folgenden Regeln sind getrennte Versuchsvarianten.
Beide behalten eine Kontrolle ohne den untersuchten Zusatz.
Keine erhält eine externe Bewertung. Die Auswertung kennt das
erwartete Ergebnis und gibt es dem Netz nie zurück.

| Regel | Wo sie geprüft wurde | Was stabilisiert wird | Was bei fehlender Bestätigung geschieht |
|---|---|---|---|
| Vorübergehende Festigung | [H188](H188-results.md), Nachlauf | Ein vorhandener gleichgerichteter Kontaktbeitrag bei wiederholter lokaler Aktivität | Die zusätzliche Wirksamkeit sinkt, die Grundzähler laufen weiter |
| Vorläufige Leitung | [H201](H201-results.md), ab [H203](H203-results.md) im Gastversuch | Ein Kontakt kann schon bei der ersten Erfahrung leiten. Nach Bestätigung entscheidet auch der vorherige Leitungszustand | Bei widersprechenden Merkmalen kann die Zuordnung wechseln. [H211](H211-results.md) schützt vor Aktualisierungen bei vollständig leerer Rückmeldung |

In H188 liegt der Faktor der zusätzlichen Wirkung zwischen null
und eins. Eine wiederholte lokale Erfahrung kann auch einen
hemmenden Beitrag stützen. In H211 bleiben Gewichte zwischen
null und vier. Eine Kopie der eigenen ausgeführten Taste ordnet
die sichtbare Folge lokal zu. Sie sagt nichts darüber aus, ob
die Taste erwünscht war. Das reguläre Abklingen einzelner
Gewichte hängt von der lokalen Beobachtung ab. Für einen Fehler
wird keine zusätzliche Abschwächung ausgelöst.

## Sieben Fragen an den Mechanismus

| Frage | Befund und Grenze | Prüfung |
|---|---|---|
| Welche Kontakte werden verändert? | Ohne passende lokale Aktivität wächst der Zusatz in H188 nicht. In H211 kann nur die Zelle mit der eigenen Tastenkopie ihre Musterkontakte aktualisieren. Die rekurrente Plastizität läuft separat. | [H188](H188.md), [H210](H210-results.md) |
| Kann die Festigung unbegrenzt wachsen? | Für begrenzte Grundkoeffizienten bleibt auch der Zusatz bei beliebiger Wiederholung begrenzt. Die lokale Gewichtsgrenze garantiert noch keine geeignete Aktivitätsverteilung. | [Lean zur Spur](https://github.com/SirGator/NERVA_Math/blob/3fba4acb7a9f0a33829123bff06d3a0454dd1166/research/validation/CheckConfirmation.lean) |
| Bleibt Wissen länger erhalten? | In H213 überstanden elf bereits stärker gewichtete Antworten die einzelne Störung, fünf nur vorläufige fielen aus. In H188 sank die Zahl passender erster Wahlen von 40 auf 36 bei 48 Aufträgen. | [H213](H213-results.md), [H188](H188-results.md) |
| Ist falsche Festigung korrigierbar? | Vier passende Kopien reichen im Kontaktmodell nach vier identischen falschen. Bei der einzelnen Pixelstörung genügten in den fünf beobachteten Fällen zwei. | [H202](H202-results.md), [Lean zur Korrektur](https://github.com/SirGator/NERVA_Math/blob/3fba4acb7a9f0a33829123bff06d3a0454dd1166/research/validation/CheckSinglePixel.lean) |
| Welche Erfahrung erreicht eine verzögerte Spur? | Das Zeitfenster begrenzt die Zuordnung. Gleich aussehende Beobachtungen lassen mehrere Ursachen zu. Eine äußere Löschung vor dem nächsten Blick kostete in H209 vier bereits vorhandene Treffer. | [H193](H193-results.md), [H209](H209-results.md) |
| Bleibt Exploration möglich? | Spätestens nach acht Schritten ohne Bestätigung ist der Zusatz in H188 abgebaut. Die Grundmotorik kann trotzdem stumm bleiben. Es gibt keinen Beweis dauerhafter Exploration. | [H188](H188-results.md), [H194](H194-results.md) |
| Kann das System eine Bestätigung selbst erzeugen? | Schon doppelt angebotene Beobachtungen können die Spur auslösen. Wiederholte falsche Wirkungen können ein echtes Muster verdrängen. Gleiche Beobachtungen mit verschiedener verborgener Herkunft bleiben ununterscheidbar. | [H202](H202-results.md), [H207](H207-results.md), [H213](H213-results.md) |

## Was Warten bedeuten kann

Bei einer vom Labor gesperrten Ausgabe gibt es keine freie Wahl.
Bei einer freien Pause prüfen wir zunächst die Motorimpulse und
den Ausleser. Ein Gleichstand bei hoher Aktivität und das Fehlen
jedes Impulses können dasselbe sichtbare Ergebnis haben. Erst
ein Gegenversuch ab gleichem Zustand kann zeigen, ob eine
bestimmte lokale Hemmung eine verfügbare Taste zurückgehalten hat.

[H196](H196-results.md) lokalisierte solche Beiträge vor 49
Pausen. In 36 Fällen war Warten verlangt, in 13 eine Kopie.
[H208](H208-results.md) zeigte unter anderem eine Pause mit
50 Motorimpulsen. [H212](H212-results.md) zeigt, wie ein
Unterschied der Motorzustände über sechs Fenster ohne Impuls
der betroffenen Zelle erhalten bleiben kann. Eine Pause allein
ist daher kein geeignetes Signal zur zusätzlichen Festigung.

## Vom beobachteten Bild zur Hemmung

Die Zusatzversuche unterscheiden drei Fragen. Sie betreffen
verschiedene Stufen zwischen einer Erfahrung und der Handlung.

1. **Wann darf ein Kontakt lernen?** In [H214](H214-results.md)
   bewahrte eine Wiederholungsbedingung alle 16 zuvor erkannten
   Zuordnungen bei einer einmaligen Pixelstörung. Die zweite
   gleiche Störung kostete fünf Treffer. Bei späteren echten
   Wirkungen war auch die Korrektur langsamer.
2. **Welche Folge kann das Netz vorhersagen?** In
   [H216](H216-results.md) und [H217](H217-results.md)
   verbanden lokale Zähler ein visuelles Muster mit der
   nachfolgenden optischen Wirkung. Wiederholte Koinzidenzen
   stärkten den Kontakt. Ab zwei Bestätigungen bleibt er
   gesättigt. Das ist eine eigene Assoziationsregel. Die in
   H211 untersuchte Korrekturfähigkeit gilt dafür nicht.
3. **Welche Wirkung hat die bestätigte Spur auf eine Handlung?**
   [H219](H219-results.md) untersuchte, auf welche Muster in der
   Vorführung kein sichtbarer Wechsel folgte. Die nachgeschaltete
   Hemmung in [H220](H220-results.md) war vorgegeben. Welche
   Bilder sie auslösten, hing vom lokalen Lernen ab. Die
   zeitversetzte Kontrollspur hemmte oft schon vor der ersten
   benötigten Taste.

In H220 führte die reguläre Hemmung bei acht bekannten
Aufträgen zu acht vollständigen Eingaben ohne Zusatzanschlag.
[H221](H221-results.md) zeigt bei allen acht Endzuständen eine
verfügbare Taste, wenn die Hemmung für ein weiteres Fenster
ausgeschaltet wird. [H222](H222-results.md) trennt Wort- und
Terminalpixel. Das Leeren der Ansicht löste die Hemmung in
diesen Nachläufen. Der Wortwechsel allein genügte nie.
Damit ist die Unterdrückung einer verfügbaren Taste untersucht.
Das Verständnis einer Anweisung zu warten bleibt offen.

## Wann die Hemmung wieder nachlässt

[H223](H223-results.md) stellte einen zweiten Auftrag bei
weiterhin sichtbarer Ausgabe. Das Abtrennen der Hemmung
ermöglichte im ersten Folgeschritt acht Tasten, darunter
sieben unpassende. Das Ausbleiben einer Taste allein ist
hier weder ein Fehlermaß noch ein Bestätigungssignal.

In [H225](H225-results.md) und [H226](H226-results.md) speichert
eine Spur nach eigener motorischer Aktivität den vorigen
Eingangswert. Zwei aufeinanderfolgende bestätigte Vorhersagen
sensorischer Ruhe stabilisieren diese Spur. Die Bestätigung
betrifft das Ausbleiben einer sichtbaren Änderung. Sie sagt
nichts über die Richtigkeit des Auftrags. In allen vorliegenden
Folgen gab es genügend Ruhefenster. Eine Grenze von null, einer
oder zwei Bestätigungen ergab in H225 dieselbe erste Vorhersage.

Die Unterscheidung des Ortes war wesentlich. Beim Zusammenfassen
vor der Bestätigung konnte die Regel auch Hinweise des neuen
Textes am anderen Ort entfernen. Mit getrennter Verarbeitung
in [H227](H227-results.md) tippte das Netz wieder. Die alte
Wirkung und die neue Terminalzeile störten jedoch die zweite
Vorhersage unabhängig voneinander, wie [H228](H228-results.md)
zeigt. Den einzelnen Zustandsübergang kann man jetzt über
[`nerva::learning::SensoryTrace`](H229-results.md) unabhängig
von Bildschirm, Labor und Tasten verwenden.

## Fortsetzung und der Wert einer früheren Ausgabe

Die zeitliche Bestätigung aus [H230](H230-results.md) festigt
einen gerichteten Kontakt nach zwei beobachteten Übergängen.
[H231](H231-results.md) zeigt den Vorteil bei passendem Anfang
und die Fortsetzung falscher Befehle. In [H232](H232-results.md)
unterdrückt die zusätzliche Hemmung fünf unmittelbar folgende
Tasten. Auch nach zwei unpassenden Befehlen greift sie.
Der wiederverwendbare [Bibliothekskontakt](H233-results.md)
ist gesättigt und enthält keine Revision.

Die [neuen Formulierungen](H234-results.md) führen bei zwölf von
16 Folgezielen zur richtigen Terminalausgabe. Deren gezielte
Verwendung für eine andere Aufgabe bleibt offen. Der Versuch
zur [eigenständigen Informationssuche](H237-results.md) zeigt
eine neue Grenze. Gerade die lokal ausgeblendete frühere Ausgabe
könnte die benötigte Information enthalten. [H238](H238-results.md)
prüft diesen Verlust für die Bildvorhersage getrennt vom Kern.

## Quellen von Evidenz

Bisher geprüft wurden die Wiederholung lokaler Aktivität und
die zeitliche Nachbarschaft einer eigenen Taste zu einem
Bildwechsel. Das Labor demonstriert oder stört sichtbar.
Ob eine Wirkung wirklich selbst verursacht wurde, prüft die
Forschung durch Kontrollversuche. Eine solche Ursachenerkennung
im Netz selbst bleibt offen.

Soziale Zustimmung müsste als sichtbare Äußerung gelernt werden.
Treffsichere Vorhersagen, Lernfortschritt und homöostatische
Stabilität beantworten jeweils andere Fragen. Wir führen sie
nicht zu einem gemeinsamen Punktwert zusammen. Auch eine
vollständige lokale Zeichenzuordnung kann mit null gelösten
Terminalaufträgen einhergehen, wie [H211](H211-results.md) zeigt.
