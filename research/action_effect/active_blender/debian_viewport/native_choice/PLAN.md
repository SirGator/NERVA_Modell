# Vorabfestlegung · Native Kamerawahl in Blender 4.5.3 unter Debian

Im [technischen Piloten](../PLAN.md) führten physische Pfeiltasten
zur direkten Änderung der Kamera im Blender-Programm. Nach einer
Wiederkehr konnten einzelne RGB-Kanalwerte um eine Stufe abweichen.
Hier wählen die beiden bekannten Motoranschlüsse des
[GTK-Versuchs](../../debian_choice/PLAN.md) die nächsten Tasten in der
echten Blender-Anwendung. Die Bilder werden dort live gezeichnet.
Es gibt keine eingespeisten PNGs.

## Sechs feste Abläufe

Der Host mit Prüfsumme
`3ab6834b476ebc2bda2c37c84f0cbddf54a94605d782f8c327569d1c4cf5946d`
behält beide Anschlüsse, 6.543 Zellen und 604.430 Kontakte.
Je Start 95701 und 95702 treten aktives Lernen, von Anfang an
eingefrorene Gewichte und eine unabhängige gleichverteilte
Zufallsfolge aus Links und Rechts mit `Random(seed ^ 0xD17E)` an.
Jeder Arm erhält einen eigenen Debian-Live-Gast ohne Netzwerkkarte
mit genau zwei schreibgeschützten Medien. Maximal zwei Gäste laufen
gleichzeitig. Die persönliche Entwicklungs-VM bleibt unberührt.

Der physische Vorlauf besteht wie zuvor aus achtmal Rechts und Links
für 95701 bzw. achtmal Links und Rechts für 95702. Das bedeutet
16 kontrollierte Anschläge je Gast zwischen Mitte und einem
Nachbarn. Anschließend bleiben der neuronale Zustand und der
Blender-Gast erhalten. Die nächsten 16 Möglichkeiten entstehen aus
dem nativen Vorschlag bzw. der Zufallsfolge. Keine Ausweichstrategie,
äußere Korrektur oder Rücksetzung. Die tatsächliche Tastenquittung
und die frischen Bildschirmabzüge bestimmen die gelieferte Rückmeldung.

## Technische Anforderungen

- Nur vollständig geprüfte QMP-Druck- und Loslassmeldungen für die
  Pfeiltasten sowie ein zutreffendes Ereignis des modalen
  Blender-Operators gestatten die Rückmeldung. Warten liefert keine
  Taste. Frische stabile Aufnahmen und ein Bereitschaftsdialog schließen
  jeden Schritt ab. Lesefehler, fehlende Quittung oder veränderte
  Vordergrundansicht vor der Handlung beenden den betroffenen Lauf.
  Alle Fehler bleiben mit der Zahl abgeschlossener Schritte verzeichnet.
  Kein Ersatzstart.
- Die transduzierten Impulse des vollständigen aktuellen RGB-Bildes
  sind der einzige sensorische Eingang der Wahl. Der alte Sensor und
  seine feste Schwelle liefern auch bei sichtbarer Rasterdrift
  unverändert die gemessenen signierten Impulse. Kein Ersetzen durch
  Referenzbilder, kein Glätten und keine Auswahl anhand der
  Kameraposition. Rückmeldung enthält nur Motoranschluss und Impulse.
- Es gelten die quittierten Kamerastufen und die Verschiebung beider
  Farbkörper als externe Prüfung. Bei bewegter Kamera müssen beide
  horizontal um mehr als 10 Pixel entgegen der Kamerabewegung
  verschoben sein. Bei Stillstand muss die jeweilige Verschiebung
  unter einem Pixel bleiben. Die genaue Gleichheit der Vollbilder,
  die Zahl aller betroffenen Pixel und der größte Kanalunterschied
  bleiben separate Messgrößen. Wiederholte Positionen zählen nie
  wegen anderer RGB-Hashes als neu.
- Die komplette technische Prüfung verlangt alle 96 Vorlaufschritte
  und alle 96 freien Gelegenheiten einschließlich der 64 nativen
  Antworten mit intakten Motor- und sensorischen Quittungen,
  erfolgreiche externe Bildprüfung und präzise Wiederholung der
  Sensor- und Modellantworten. Gewichtsänderungen in aktiven
  Sitzungen werden separat gezählt. Eingefrorene Netze dürfen
  keine Gewichtsänderungen zeigen.

Je Sitzung zählen verschiedene Ansichten einschließlich Mitte,
neue gerichtete Schritte gegenüber dem Vorlauf, tatsächliche
Bewegungen, wirkungslose Tasten, Rückwege und Warten. Wie zuvor
verlangt der explorative Verhaltensvergleich für beide Starts mehr
Ansichten und mehr neue Übergänge als bei beiden Kontrollen bei
mindestens ebenso vielen Bewegungen. Die zwei Starts teilen eine
einzige Szene. Dieser technische Test liefert keinen allgemeinen
Lernnachweis. Ein modaler Bedienweg mit zwei diskreten Anschlüssen
belegt keine selbstständige allgemeine Bedienung von Blender.
