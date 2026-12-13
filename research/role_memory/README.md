# Deutsche Aufträge lesen und gezielt berichtigen

[Ergebnisse](RESULTS.md) · [Wiederholung](REPRODUCE.md) ·
[Versuchsplan](PLAN.md) · [Korrekturen](UPDATE.md)

Das System gibt zu einer kurzen deutschen Anfrage eine Absicht
und konkrete Textstellen zurück. Für Orte, Personen oder Zeiten
ist keine Liste möglicher Ausgabetexte nötig. Die Wörter kommen
aus der Anfrage. 60 Absichten und 55 Rollen sind vorgegeben.
Es findet keine Buchung, Gerätesteuerung oder Kalenderänderung statt.

## Ausprobieren

Nach dem [lokalen Aufbau](REPRODUCE.md) im Verzeichnis
`NERVA_Modell/research` mit gesetztem `NERVA_TASK` und `NERVA_LAB`

```bash
bash role_memory/ask.sh 'Stell bitte den Wecker für morgen früh um sieben Uhr'
bash role_memory/ask.sh --tokens 'Wie wird das Wetter morgen in Berlin?'
bash role_memory/ask.sh --json 'Spiele Musik von Adele'
bash role_memory/ask.sh --liste
```

Der geprüfte Lauf gibt für das erste Beispiel Folgendes aus.

```text
Wecker stellen (alarm_set)
  Datum                morgen
  Tageszeit            früh
  Uhrzeit              sieben Uhr
Keine Handlung ausgeführt.
```

Die Wortnummern beginnen bei eins. Bei JSON bezeichnen `first` und
`last` das erste und letzte Wort einschließlich beider Grenzen. Die
Versuchsdateien verwenden intern nullbasierte Intervalle mit exklusivem
Ende. Eine Vorhersage kann falsch sein, auch bei unbekannten Wörtern
oder Fragen außerhalb der 60 Absichten. Es gibt keine allgemeine
Erkennung solcher Fragen.

## Persönliche Korrektur

Ohne Speicher wird ausschließlich gelesen. Für eine erste Lektion
einen eigenen leeren privaten Ordner verwenden. Ohne `--allgemein`
gilt die Änderung nur an dieser Position in derselben normalisierten
Wortfolge. Großschreibung, Leerzeichen und Interpunktion bilden
keine eigenen Adressen. Das folgende absichtlich abweichende
Beispiel zeigt die Reichweite.

```bash
privat="$(mktemp -d)"
frage='Wie wird das Wetter morgen in Berlin?'
bash role_memory/ask.sh --speicher "$privat" --position 7 --rolle person "$frage"
bash role_memory/ask.sh --speicher "$privat" --tokens "$frage"
bash role_memory/ask.sh --speicher "$privat" --tokens 'Wie wird das Wetter in Berlin?'
bash role_memory/ask.sh --speicher "$privat" --position 7 --rolle place_name "$frage"
```

`--rolle kein` hebt die Markierung eines Worts auf. Eine Rolle
beginnt normalerweise eine neue Angabe. `--fortsetzung` schließt das
Wort bei gleicher Rolle an die vorherige Angabe an. Wenn eine
Korrektur eine bereits vorhergesagte Fortsetzung allein lässt,
beginnt dort eine neue Angabe. Die Ausgabe mit `--tokens` zeigt
die Kanäle vor dieser Zusammenfassung. Ein Plus kennzeichnet eine
Fortsetzung.

**Vorsicht bei der Übertragung.** Mit `--allgemein` werden zusätzlich
Wortregeln gelesen. Eine gleichzeitig gelehrte Korrektur gilt dann
zunächst für alle Verwendungen dieses Wortes. Das kann viele richtige
Antworten beschädigen. Satzkorrekturen behalten Vorrang. Beim Konflikt
unter einer anderen erkannten Absicht wird der erste Zusammenhang
erneut erfragt. Wird dort die ursprüngliche Antwort bestätigt,
bleiben zwei getrennte Zuordnungen bestehen. Bei Einigung kann ein
Platz frei werden. Dasselbe Wort in derselben erkannten Absicht lässt
sich auf diesem Weg nur gemeinsam berichtigen.

```bash
probe="$(mktemp -d)"
beispiel=(bash role_memory/ask.sh --speicher "$probe" --allgemein)
"${beispiel[@]}" --position 7 --rolle place_name "$frage"
"${beispiel[@]}" --position 4 --rolle artist_name 'Spiele Musik von Berlin'
"${beispiel[@]}" --tokens "$frage"
"${beispiel[@]}" --position 7 --rolle place_name "$frage"
"${beispiel[@]}" --tokens 'Spiele Musik von Berlin'
```

Für die frühere, noch offene Verwendung erscheint die Modellantwort
als vorläufig. Erneutes Vorlegen der neuen Verwendung entscheidet die
Frage nicht. Die Anwendung fordert eine ausdrückliche Korrektur im
früheren Zusammenhang. Der vorherige Satz selbst wird nicht gespeichert.
Die 256 Plätze für beide Arten von Korrekturen enthalten abgeleitete
Adressen und Rollen. Eine volle Bank weist neue Einträge zurück.
Eigene Ordner mit Modus 700 und getrennte Speicher für jedes Modell
verwenden. Adressen mit 47 Nutzbits und getrenntem Bereich pro Art
können kollidieren und sind kein Schutz vor Rückschlüssen auf Inhalte.

## Wie der Versuch aufgebaut ist

1. Der [Absichtsleser](../allocation/README.md) bleibt eingefroren.
   Im Training der zweiten Stufe kommt die Absicht jeweils aus
   einem von acht Lesern, der die jeweilige normalisierte Wortfolge
   nie im Training hatte. Eine unbekannte Absicht hat einen eigenen
   Kontextkanal. Das richtige Absichtsetikett wird beim Abruf nicht
   zugespielt.
2. [Merkmalskanäle](signals.py) kodieren Wortform, Nachbarschaft,
   Position, geschätzte Absicht und bestimmte Kombinationen.
   Die [native Lernregel](../examples/fast_memory/allocation.rs)
   ändert Kontakte aktiver Eingänge zum Ziel und zum stärksten
   Konkurrenten bei zu kleinem Abstand. NERVA-Neuronen integrieren
   die Eingänge. Potenziale, zeitlich gemittelte Kontaktgewichte
   und ein expliziter Lehrer sind Teile dieses Forschungsbeispiels.
3. Pro Wort gibt es 111 Ausgänge für Beginn, Fortsetzung oder
   fehlende Rolle. Der zweite kombinierte Leser lernt zusätzlich
   Übergänge mit unterrichtetem Vorgänger. Im freien Abruf wählt
   eine programmierte dynamische Suche die beste zulässige Folge.
   [Integration](INTEGRATION.md) beschreibt die nachträgliche
   Mischung. Rollen und Absichten werden gemeinsam bewertet.
4. Eine [eigene Schaltung](../examples/fast_memory/roles.rs) mit
   zwei eingehenden und einer ausgehenden Synapse je belegtem Platz
   kann Antworten überschreiben, einen Konflikt offenhalten oder
   Verwendungen trennen. Die Ansteuerung, Prüfung der Rückfrage und
   Platzvergabe sind vorgegeben. Ein automatisches globales
   Belohnungssignal gibt es hier nicht.

Die Rollenleser nutzen die Bauteile der Bibliothek in einem eigenen
Versuchsablauf mit Python und Rust. Das große Netz wurde nicht
verändert. Selbständig entstandene Sprachbegriffe, eine gelernte
Hierarchie der gesamten Architektur und allgemeine Handlungsplanung
sind damit weiterhin offen.

## Einordnung

Das deutsche Material stammt aus [MASSIVE von FitzGerald et al.](https://aclanthology.org/2023.acl-long.235/).
[Goo et al.](https://aclanthology.org/N18-2118/) untersuchen die
Verbindung von Absicht und Wortrollen. [Collins](https://aclanthology.org/W02-1001/)
behandelt diskriminatives Sequenzlernen. Die Unterscheidung von
vorübergehendem Widerspruch und dauerhafter Änderung ist auch in
[DriftSurf](https://proceedings.mlr.press/v139/tahmasbi21a.html)
ein Thema. Hier untersuchen wir gezielte erneute Beobachtung in
einem begrenzten persönlichen Speicher mit einem eigenen Protokoll.

Im Schwesterprojekt stehen die formalen Aussagen in
`NERVA_Math/research/lean/Research/Model/RoleMemory.lean`.
Die Erläuterung in `research/investigations/RoleMemory.md`
grenzt sie vom empirischen Versuch ab.
