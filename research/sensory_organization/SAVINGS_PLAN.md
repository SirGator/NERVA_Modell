# Vorabfestlegung · Wiederlernen eines nachweislich verlorenen Wechsels

Nach der [Vorserie](relearning.md) werden 48 neue Starts von
29820 bis 29867 geprüft. Grundlage sind [dieselbe native Schaltung][engine],
[festgelegte Eingaben](relearning.py) und [dieselbe Auszählung](savings.py).
Das Netz hat 640 Zellen und 11.520 Kontakte, zwei Hauptregionen und
zwei zusätzliche Regionen mit gemischten Laufzeiten. Die frühere
Zuordnung bleibt während des Tests verborgen. Nur in der Übung wird
die Zielgruppe von außen angeregt. Es gibt keine Rückführung der
motorischen Aktivität zu den inneren Zellen.

## Zeitplan und Vergleiche

Vier Paare `im`, `cx`, `wg` und `hr` wechseln zyklisch durch die Rollen
A bis D. A und B werden je Start auch vertauscht. Nach jeweils vier
Starts kehrt sich die zeitliche Belegung um. Zwei Zuordnungen je
übendem Paar ergeben vier Belegungen. Ein Wechsel verlangt wieder
beide richtigen Ausgaben für dasselbe Bild bei unveränderter
Belegung des anderen Paars.

1. Übe 36 Bilder A, danach 36 Bilder B. **Stabil verloren** sind
   Fälle mit richtigem Wechsel nach 30 und 36 sowie fehlendem
   Wechsel nach 66 und 72 Beispielen. Dazu zählen nur die übrigen
   drei Bildansichten. Prüfe auf einer Kopie die kurze Sperre der
   lokalen Kontakte nach 72 Beispielen. Gib die Kontakte wieder frei.
2. Vergleiche dasselbe Netz nach A und B mit einem frischen Netz
   desselben Starts, demselben Netz nach B allein und nach C und B.
   C verwendet dieselben zwei Ausgänge wie A. Seine Belegung ist
   innerhalb eines Starts unabhängig vom untersuchten A-Wechsel.
   B hat zwischen den Vorgeschichten genau dieselbe Folge.
3. Übe auf getrennten Netzen jeweils 36-mal A auf den ursprünglichen
   Darstellungen, A auf genau einer bisher untrainierten Darstellung
   oder das bisher unbekannte Paar D. Für D bleibt die historische
   Belegung von A innerhalb des geprüften D-Wechsels unverändert.
   Keine Probe verändert das Netz. Dieselbe lokale Plastizität und
   derselbe feste Graph gelten für alle Bedingungen. Ein frisches
   und ein nur mit B geübtes Netz haben weniger Übungsschritte.
4. Prüfe vor dem Auffrischen sowie je sechs Beispiele bis einschließlich
   36. Danach übe zwölf weitere Beispiele B. Prüfe den Erhalt beider
   Paare. Beim frischen Netz ist das der erste Kontakt mit B.

## Zwei Hauptvergleiche

Auf den stabil verlorenen Fällen mit ursprünglichen A-Übungsbildern
zählt der **Beginn der ersten Folge von zwei erfolgreichen Wechseln**.
Die Wartezeit beginnt bei null und wird bei 30 Beispielen begrenzt.
Der Messpunkt bei 36 kann noch einen Beginn bei 30 bestätigen.
Fälle ohne bestätigte Serie bleiben bei 30 rechtszensiert.
Berichte deren Anzahl gesondert. Ein Treffer nach 36 allein zählt
für die letzte Aufnahme, reicht aber für keine Serie aus.

Die vorab festgelegten Differenzen der begrenzten mittleren
Wartezeit sind **frisch minus AB** und **CB minus AB**. Ein positiver
Wert bedeutet eine Ersparnis. Berechne über dieselben verlorenen
Fälle jeweils die Summe der Differenzen geteilt durch ihre Zahl.
Ziehe 99.999-mal die 48 vollständigen Netzstarts mit Zurücklegen
in aufsteigender Startreihenfolge mit NumPy `default_rng(20261230)`.
Ermittle die zweiseitigen 97,5-%-Perzentilintervalle aus den jeweils
neu summierten Zählern und Nennern. Starts ohne Verluste bleiben
als leere Beiträge enthalten. Ziehungen ohne einen einzigen Fall
liefern keinen Wert und werden gezählt. Bei weniger als acht
beitragenden Starts entfällt die Entscheidung.

Eine Untergrenze über null stützt eine Ersparnis gegenüber der
jeweiligen Kontrolle. Für eine deutliche Ersparnis gegen beide
müssen beide Untergrenzen über sechs Beispielen liegen. Eine
Obergrenze unter null spricht für einen Rückstand. Die übrigen
Fälle bleiben offen. Es werden keine Starts nachgezogen.

## Ergänzende Prüfungen

- Stelle denselben Vergleich für alle Fälle, die weniger strenge
  Auswahl der Vorserie, die bekannten Bilder und die übrigen zwei
  Ansichten des Zweigs mit neuen Übungsbildern dar.
- Vergleiche die Teilmengen mit gleich vielen richtigen Einzelantworten
  bei null Beispielen. Unterscheide auch die mit der kurzzeitigen
  Sperre wieder erreichbaren Fälle. Die Auswahl nach erfolgreichem
  Ersterwerb kann das frische Netz begünstigen.
- Ermittle für alle A- und D-Fälle den Unterschied zwischen AB und
  CB. Berichte den zusätzlichen Vorteil für A gegenüber D,
  die Erfolgsanteile pro Zeitpunkt, die Fläche der Lernkurve und
  den Erhalt von B.
- Verwende im Zweig mit neuen Übungsbildern die nächste Darstellung
  nach der Übungsansicht in der zyklischen Folge `zoom2, joint, bold`
  zur Bestimmung der Rückkehr. Prüfe an dem so bestimmten zweiten
  Erfolg die dritte Darstellung derselben Zuordnung. Ihre Antworten
  sind an der Wahl des Messpunkts unbeteiligt.

Diese Kontrollen liefern beschreibende Befunde. Ein ausbleibender
Vorteil beweist keine Zerstörung einer erlernten Struktur.
48 Starts × 2 Reihenfolgen × 4 Vorgeschichten × 3 Zweige ×
4 Zuordnungen ergeben 4.608 Simulationen. Beginn erst nach
Veröffentlichung dieser Festlegung.

~~~sh
export OPENBLAS_NUM_THREADS=1
python3 -B -m sensory_organization.savings_confirmation /tmp/savings.json.gz \
  --binary target/release/examples/sensory_organization --folder /tmp/nerva-savings \
  --jobs 6 --estimates /tmp/savings-estimates.json.gz
~~~

[engine]: https://github.com/SirGator/NERVA_Modell/tree/0358f104bf86b087af62afdffef0d4919e959e03/research/examples/sensory_organization
