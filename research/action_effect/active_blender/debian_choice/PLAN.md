# Vorabfestlegung · Native Bewegungswahl im isolierten Bildbetrachter

Der [bisherige Gast](../debian/README.md) zeigte fünf vorab gerenderte
Blender-Aufnahmen pixelgenau und bestätigte externe Tastendrücke.
Hier soll das native NERVA-Gewebe die nächste physische Taste selbst
bestimmen und aus der quittierten Folge weiterlernen. Im Gast läuft
der bisherige GTK-Betrachter. Eine Bedienung der Blender-Oberfläche
oder eine Schätzung räumlicher Tiefe wird damit nicht getestet.

## Festgelegter Ablauf

Das [native Programm](https://github.com/SirGator/NERVA_Modell/tree/bf030fbbcb9d91f125b99e190829f0f50b05f0cc/research/action_effect/affordance_native_opponent)
mit SHA-256 `3ab6834b476ebc2bda2c37c84f0cbddf54a94605d782f8c327569d1c4cf5946d`
bestätigte vorab im reinen Initialisierungstest zwei Anschlüsse, 6.543
Zellen und 604.430 Kontakte. Anschluss 0 liegt auf Links und Anschluss
1 auf Rechts. Rückweghemmung und frühe Motorwahl mit Vorhersage
bleiben eingeschaltet. Die Aufnahmen, die GTK-Anwendung und der
unveränderte Rezeptorpfad stammen aus der [ersten Anzeigeprüfung](../debian/PLAN.md).
Die SHA-256 ihres Messarchivs ist
`b670d5eb502ac39c44fbbb5c5a14988cab8ceb76a639c40d3d1a8eabb930636d`.

Zwei Starts 95601 und 95602 mit je drei Bedingungen in jeweils einem
frischen netz- und plattenlosen Debian-Live-Gast. Jeder Gast beginnt
in der mittleren Ansicht. Die ersten 16 physischen Schritte umfassen
achtmal Rechts und Links für 95601 bzw. achtmal Links und Rechts
für 95602. Dadurch erfahren die beiden nativen Arme pro Start jeweils
nur zwei Ansichten und je eine der beiden Tasten aus jeder Ansicht.
Die letzte Bewegung bringt den Betrachter in die Mitte. Alle
Erfahrungen verwenden die tatsächlich quittierte Taste sowie die
frisch gemessenen Eingangs- und Differenzimpulse. Der Zufallsarm
erhält denselben physischen Vorlauf.

Danach gibt es pro Gast **16 Gelegenheiten ohne Zurücksetzen**.
Der intakte Arm lernt weiter. Der eingefrorene Arm hat bereits im
Vorlauf deaktivierte Plastizität und dieselbe Anatomie. Die externe
Zufallskontrolle zieht je Schritt Links oder Rechts gleichverteilt
mittels `Random(seed ^ 0xD17E).choice(("left", "right"))`. Es gibt
weder eine erzwungene Umkehr am Rand noch eine Korrektur bei Stillstand.
Ein natives Warten sendet keine Taste.

## Sensorkette und Abbruch

Nur die tonischen Impulse des aktuellen vollständigen RGB-Bildes gehen
an `propose`. Vor der Ausführung wird die Ansicht nochmals geprüft.
Nur bestätigte Hardwareereignisse 113 und 114 mit vollständiger
Druck- und Loslassfolge sowie ein stabiler Bildschirm erlauben
die Rückmeldung. Für Warten sind ein unverändertes Bild und keine
Tastaturberichte erforderlich. Nur der bestätigte Motoranschluss
bzw. Warten und die frisch gemessenen signierten Rezeptorimpulse
gehen an `feedback`. Kamerastufe, Bildprüfsummen, Objektpositionen,
erwarteter Zielzustand und Ergebnismaße gelangen nie ins Gewebe.
Unbekannte Bilder oder Aktionen, ungültige Quittungen sowie
Abweichungen von der fortgesetzten physischen Übergangsfolge stoppen
die betroffene Sitzung. Fehlversuche werden protokolliert.
Es gibt keinen Ersatzstart.

## Entscheidung

Der technische Nachweis erfordert alle 96 freien Gelegenheiten,
darunter 64 lückenlos zugeordnete native Vorschläge mit korrekter
Motorkopie, Rezeptorantwort und nächster Vorgängerspur. Dazu kommen
die geprüften 96 Schritte im Vorlauf, ein unveränderter eingefrorener
Arm, Aktivität der lokalen Lernregel bei den intakten Netzen,
pixelgenaue Prüfung der privaten Abzüge gegen die fünf PNGs und eine
exakte Wiederholung der nativen Antworten aus den gemessenen Eingängen.

Separat und explorativ zählen wir pro Start die verschiedenen
Ansichten einschließlich der Mitte, sichtbare Wechsel, im Vorlauf
unbeobachtete gerichtete Übergänge, direkte Rückkehr, Warten und
wirkungslose Anschläge. Ein erster Verhaltensvorteil verlangt in
**beiden** Starts mehr Ansichten und mehr neue Übergänge als in
beiden Kontrollen bei mindestens ebenso vielen sichtbaren Wechseln.
Zwei Starts auf derselben Bildserie reichen für keinen allgemeinen
Lernnachweis. Übungsrichtung und Netzstart variieren gemeinsam.
