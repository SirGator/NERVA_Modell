# Vorabfestlegung · Lokale Lernfreigabe nach zufälligen Impulsen

Kann die Schaltung anhand von Spikes selbst bestimmen, welche
Kontakte ihren Anfangswert behalten sollten? Im [Richtungsversuch](path_confirmation.md)
war die Zuordnung zu den zeitlichen Gruppen beim Eingriff bekannt.
Hier werden für die entscheidende Bedingung allein die Antworten
der zwei beteiligten Zellen auf zufällige Impulse verwendet.

## Vor der Übung

Die [native Auswahl][engine] erhält 48 verschiedene Zufallsmuster
mit je 24 der 128 Elektroden. Kein Muster ist eine Vorgabe für
eine Handlung. Die Impulse werden auf separaten, eingefrorenen
Kopien vor der ersten Übung präsentiert. Die Kontakte übertragen
zu jeder Zeit Signale. Die Auswahl begrenzt nur die spätere
Lernfreigabe der sechs lokalen Eingänge je Zelle in den beiden
Zusatzregionen. Alle übrigen Lernregeln entsprechen dem
[Richtungsversuch](PATH_PLAN.md).

Für jeden lokalen Kontakt wird der Median der beobachteten ersten
Spikezeiten getrennt für Quelle und Ziel bestimmt. Schweigen geht
in keinen der beiden Mediane ein. Liegt der Median der Quelle um
360 bis 960 µs vor dem des Ziels, bleibt das Gewicht während aller
Übungen beim Anfangswert. Beide Grenzen sind eingeschlossen. Ohne
Aktivität einer der beiden Zellen bleibt der Kontakt lernfähig.

## Zwei Hauptfragen

1. **Nützt die Auswahl der Quellen?** Ziehe für jede Zielzelle
   genau dieselbe Anzahl lokaler Kontaktplätze je Quellvorzeichen
   zufällig ohne Zurücklegen. Überschneidungen sind zulässig.
   Die Differenz lautet lokale Auswahl minus zufällige Auswahl.
2. **Wie viel kostet die verbleibende Plastizität?** Vergleiche
   die lokale Auswahl mit dem Festhalten aller 1.440 lokalen
   Gewichte. Die Differenz lautet lokale Auswahl minus alle fest.

Hauptgröße ist das Mittel der auf [neuen Darstellungen](README.md)
richtigen Wechsel beider Paare nach 72 Übungen. Je Wechsel müssen
beide gegensätzlichen Belegungen desselben Bildes stimmen.
Beide Übungsreihenfolgen, die beiden zeitlichen Orientierungen,
alle vier Belegungen und alle Ansichten bleiben beim Zusammenfassen
je Start gepaart.

Wir verwenden zwei zweiseitige 97,5-%-Perzentilintervalle mit
99.999 Ziehungen ganzer Starts mit Zurücklegen und NumPy
`default_rng(20261230)` in aufsteigender Startreihenfolge.
Eine Untergrenze über null stützt einen Vorteil, eine Obergrenze
unter null einen Nachteil. Ein Intervall vollständig innerhalb
von ±3 Prozentpunkten gilt als kleiner Unterschied. Ein praktisch
relevanter Vorteil erfordert eine Untergrenze über drei Punkten.
Die übrigen Größen erhalten beschreibende 95-%-Intervalle.

## Gegenproben und Umfang

Drei weitere Vergleiche betreffen die uneingeschränkte Lernfreigabe,
die bekannte frühe und späte Gruppe sowie jeweils mindestens ein
gemeinsames Ereignis von Quelle und Ziel im selben Zeitabstand auf
**demselben Muster**. Für diese dritte Regel wird eine eigene
Zufallskontrolle erzeugt. Die [unabhängige Auswahl](calibration.py)
rekonstruiert alle nativ ermittelten Kontaktplätze aus den separat
erhobenen Spikes. Das Kriterium für die zeitliche Richtung ist
vorgegeben. Das Experiment prüft, ob die Schaltung die passenden
Kontakte selbst finden kann. Es prüft keinen Erwerb des Kriteriums.

[40 neue Starts](calibration_confirmation.py) von 29920 bis 29959
× 7 Bedingungen × 2 Orientierungen × 2 Reihenfolgen × 4 Belegungen
ergeben 4.480 Simulationen. Es werden keine Starts nachgezogen.
Beginn nach Veröffentlichung dieses Plans.

~~~sh
export OPENBLAS_NUM_THREADS=1
python3 -B -m sensory_organization.calibration_confirmation /tmp/local-time.json.gz \
  --binary target/release/examples/sensory_organization --folder /tmp/nerva-local-time \
  --jobs 5 --estimates /tmp/local-time-estimates.json.gz
~~~

[engine]: https://github.com/SirGator/NERVA_Modell/blob/7a63c7cc30e6fb4a4d87dcc5f814ae4d33114b27/research/examples/sensory_organization/calibration.rs
