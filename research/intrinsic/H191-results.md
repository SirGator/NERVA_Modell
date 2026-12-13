# H191 · Warum wiederholt der Motor den eigenen Buchstaben nicht?

[Gastversuch H186](H186-results.md) · [Gegenrechnung](own_effect.py) · [Tests](test_own_effect.py) · [Erste Wahl H187](H187-results.md) · [Lean](https://github.com/SirGator/NERVA_Math/blob/e2bb43319e8a22be8165a4780ec4531c515a2ed0/research/validation/CheckSequenceTail.lean)

**In 20 Prüfungen tippte NERVA einen Buchstaben. Im ersten Fenster
danach blieb der Motor jedes Mal still. Ohne den lokalen Abzug für
die eben gedrückte Taste hätte der Motor in allen 20 Fällen dieselbe
Taste noch einmal gewählt.** Diese zweite Wahl ist eine Rechnung mit
den aufgezeichneten Eingängen. Sie wurde nie an die VM gesendet.

## Gleiche Bilder innerhalb derselben Prüfung

Zuerst zeigte das Labor im Terminal ein p oder z und löschte es.
Danach durfte NERVA selbst tippen. Bei jeder eigenen Eingabe stimmten
sowohl das vorherige Bild des leeren Eingabefelds als auch das Bild
mit Buchstaben exakt mit dem entsprechenden Bild der Vorführung
überein. Das gilt für alle RGB-Werte des Desktops und für die
gedämpften Sensorbilder. Der Unterschied lag in der Rückmeldung
der eigenen Taste.

| Unterricht | Prüfungen | Eigene Eingaben | Tatsächliche Wiederholungen | Rechnerisch ohne lokalen Abzug |
|---|---:|---:|---:|---:|
| NN | 16 | 6 | 0 | 6 |
| WW | 16 | 6 | 0 | 6 |
| RR | 16 | 8 | 0 | 8 |

Die 28 Prüfungen ohne eigene Taste liefern kein eigenes Bildpaar.
Die 20 Vergleichsfälle umfassen acht verschiedene Bildpaare und je
zehn Eingaben von p und z. 18 Eingaben waren verlangt, zwei bei RR
verstießen gegen den Warteauftrag. Die Hemmung wirkte auch dort.

## Was die Tastenkopie bewirkt

Die [bestehende Schaltung](cue_build.py) zieht an der lokalen Zelle
der zurückgemeldeten Taste 128 Einheiten ab. Ab 8 feuert die Zelle.
Bei p sank der Wert von 106 auf −22, bei z von 88 auf −40. In beiden
Fällen blieb der Impuls aus, den die Vorführung ausgelöst hatte.

Für die Gegenrechnung begann der Motor direkt vor dem ersten Bild
nach der eigenen Taste im rekonstruierten Originalzustand. Wir
entfernten allein den Abzug an dieser lokalen Zelle. Die Kopie
setzte die motorische Restladung von 24 279 weiterhin auf null.
Ankünfte und Kontextströme blieben gleich. Der nun wieder mögliche
lokale Impuls lud die Spur erneut auf. In diesem Fenster entstanden
14 oder 15 Motorimpulse statt null. Auf den übrigen 28 Motorbahnen
stimmten Impulse, Strom und Spur in jedem Takt überein. Die Rechnung
endet vor dem nächsten Bild, dessen Inhalt nach einer Wiederholung
unbekannt wäre.

Zwei weitere Proben betrafen nur die lokalen Zellen. Die Tastenkopie
blieb jeweils erhalten. Blieb das Eingabefeld leer, feuerte in
keinem der 20 Fälle eine Zelle. Ersetzten wir das Zeichen durch das
andere aus der Vorführung zum selben Auftrag und Unterrichtsverlauf,
feuerte in allen 20 Fällen nur die Zelle des anderen Buchstabens.

## Grenze der Aussage

H187 untersuchte die Pause anstelle einer ersten Taste. Hier geht es
um die Wiederholung **nach** einer Taste. Der lokale Abzug ist fest
eingebaut. Er kann auch ein fremdes, gleich aussehendes Zeichen nach
derselben eigenen Taste unterdrücken. Der Versuch belegt weder
erlernte Urheberschaft noch eine Prüfung, ob die erwartete Wirkung
wirklich eingetreten ist. Dazu müssten eigene und fremde Eingaben
beim Lernen unabhängig von ihren sichtbaren Folgen variiert werden.

## Nachrechnung

Alle 7 680 ursprünglichen Motortakte und 48 Endzustände der Motorik
stimmten mit dem [Nachlauf](wait_intervention.py) überein. `INTR`
bezeichnet den privaten Archivordner. Die Ausgabedatei muss neu sein.

```bash
python -B -m unittest intrinsic.test_own_effect
python -B -m intrinsic.own_effect "$INTR/H186" "$INTR/setup-H191/own.json"
```

SHA-256 von `own.json`
`c8db13e442ce7dfd804ee622ecc2706047f2651841d610ec9aafcf42abfcf559`
