# NDM-0 · Kopplungsprüfung vor der ersten Modellsitzung

Die technische Vorprobe auf der separaten Debian-Live-ISO hat sichtbare
Bewegung, Klick, Buchstabentaste und Texttransport bestätigt. Der erste
Modelltest bleibt von dieser Vorprobe getrennt. Der Test darf keinen
bestehenden Gast, die Hintergrundplatte des Labors oder das Hostfenster
bedienen. Für die optische Rückmeldung dient ein grafisches Testfeld mit
beweglichem Punkt, umschaltbarer Markierung und zwei lokalen Textzeilen.
Nur die RGB-Werte gelangen in das Modell. Keine Antwortvorgabe.

* Zuerst 200 passive Aufnahmen des aktiven Vollbilds ohne Modell.
* Dann 200 aufeinanderfolgende Modellschritte mit den Seeds 85010 und
  8510, je 100 ms simuliert. Nach Schritt 100 Modellzustand schreiben,
  Prozess beenden und aus dieser Datei neu starten, Gast fortführen.
  Keine manuelle Übernahme oder Textzufuhr in der Messung.
* Erstes Bild gegen Schwarz separat ausweisen. Danach je Modellantwort
  genau eine Aktion erlauben, inklusive Abwarten. Reale Mindestpause nach
  einer Aktion 100 ms. Eine zusätzliche Abschlussaufnahme nach der letzten
  Aktion geht nicht in das Modell. Pixelunterschiede und Zeitskalen
  erfassen. Keine nachträgliche Auswahl aufgrund von Aktionen oder Spikes.
* Die identischen Modellbilder erneut ohne Unterbrechung einspielen.
  Modellantworten, auch Spikehashes, sowie die Endzustandsdatei müssen
  exakt übereinstimmen. Zweiter Durchlauf mit eingefrorenem Modell und
  denselben Bildern als offene Kontrolle. Zusätzlich die passiven Bilder
  mit frischem aktivem Modell abspielen. Die Kontrollantworten steuern
  keinen Gast. Aus diesen Paarungen folgt keine unabhängige Replikation.
* Ziel ist funktionierende Kopplung mit überprüfbaren Sensor- und
  Aktionsprotokollen. Weder Lernen noch Kommunikationserfolg oder
  Handlungsabsicht sind Erfolgskriterien. Abbrüche protokollieren,
  ausgeschaltete oder verlorene Testoberfläche sperrt die Eingabe.
