# Vorabfestlegung · Muss das Netz die Frage unterscheiden?

Auf den [Einzelbildern](selection.md) prüft ein Wechsel, ob dasselbe
Bild unter der einen Fragenbelegung die richtige Handlung und unter
der anderen völliges Schweigen hervorruft. Ein einzelner Wechsel wäre
auch ohne Unterscheidung der beiden Fragebilder möglich. Deshalb muss
das Netz jetzt beide Fragen zur selben Position richtig beantworten.

## Zwei Hauptvergleiche

Pro Zeichen, Ansicht und besetzter Position sind vier Antworten nötig.
Zwei Fragebilder werden in den beiden entgegengesetzt gelernten
Belegungen gezeigt. Genau einmal pro Belegung muss die richtige
motorische Gruppe eindeutig gewinnen, einmal müssen alle 32 Zellen
stumm bleiben. Alle vier Entscheidungen müssen stimmen. Der
Nenner umfasst 24 Vierergruppen pro Start auf neuen Darstellungen
von `i`, `m`, `c` und `x`. Die Fragebilder `w` und `g` bleiben
in der geübten Ansicht.

Ein Netz übt zweimal dieselbe Zuordnung (SS). Die Gegenproben
drehen die Zuordnung im ersten (NS) oder zweiten (SN) Block um.
Die Bildfolgen stimmen exakt überein. Je Block ist die Zahl der
äußeren Zielimpulse pro Zeichen, Frage und Zeitposition jeweils
gleich. Die Auswertung vergleicht SS mit dem Mittel aus NS und SN.
Die Reihenfolge der letzten Übung wird dadurch ausgeglichen.

Die erste Hauptfrage gilt dem Weg durch zwei Zusatzregionen mit
Eingangsstärke 0,38. Die zweite gilt einer einzelnen Region mit
Eingangsstärke 0,51. Die Einstellungen stammen aus der offenen
Vorserie auf den Starts 29730 bis 29735. Die beiden Werte werden
zusätzlich zwischen den Schaltungen getauscht. Ein direkter
Vergleich der beiden Haupteinstellungen wäre durch die
unterschiedliche Eingangsstärke beeinflusst.

Je Hauptfrage verwenden wir das zweiseitige 97,5-%-Perzentilintervall
von 99.999 Ziehungen ganzer Starts mit Zurücklegen, aufsteigend
sortiert, NumPy `default_rng(20261230)`. Eine Untergrenze über
null stützt einen Vorteil des konsistenten Lernens. Als praktisch
relevant gilt eine Untergrenze über 5 Prozentpunkten. Deskriptiv
zählen wir außerdem einzelne Wechsel, vollständige Achtergruppen
über beide Positionen, beide Fragen zur gleichen Position,
Positionswechsel bei gleicher Frage und die vollständigen Folgen
mit zwei Zeichen. Die Frage nach allgemeinem Verständnis bleibt
auch bei einem positiven Ergebnis offen.

## Umfang

36 neue Starts 29760 bis 29795 × 2 Verschaltungen × 2 Eingangsstärken
× 3 Übungsfolgen × 2 Belegungen ergeben 864 Simulationen. Keine
Nachziehung. Die [Aufgaben](conditioned.py) laufen nach dem
Veröffentlichen dieses Plans mit [Programm bc67eaa][engine].

~~~sh
python3 -B -m sensory_organization.conditioned /tmp/conditioned.json.gz \
  --binary target/release/examples/sensory_organization \
  --folder /tmp/nerva-conditioned --jobs 6
~~~

[engine]: https://github.com/SirGator/NERVA_Modell/tree/bc67eaa1416ee45ca902b214cfc39278e902fc31/research/examples/sensory_organization
