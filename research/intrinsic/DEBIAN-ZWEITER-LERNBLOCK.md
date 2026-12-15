# Zweiter Lernblock im persistenten Debian-Modell

## Versuchsplan vor der Auswertung

Kann eine zuvor gelernte Frageform die lokale Bindung einer weiteren visuellen Form ermöglichen? Alle drei Arme beginnen mit dem gespeicherten Zustand bei Takt 36.272 aus dem [ersten Lernblock](DEBIAN-ANSICHTSLERNEN.md), einschließlich seiner zwei bestätigten Assoziationen. Sie erhalten dieselben acht Bilder aus der Debian-VM. In zwei bekannten Ordnerlisten folgt auf die zuvor gelernte Frageform die neue Form für dieselbe Rolle. Die ursprünglichen Frageformen kommen in dieser Exposition nicht vor. Die Motorantworten bleiben während der Exposition ohne Wirkung auf die VM. Das Modell erhält dabei keine Zielzeichen oder Bewertungslabels.

| Arm | Lokale Lernquelle |
| --- | --- |
| `recall` | Direkte Kandidaten und, falls diese fehlen, der bestätigte Abruf des vorangegangenen Bilds |
| `direct` | Nur direkte Kandidaten wie im ersten Lernblock |
| `frozen` | Der Speicher für Ansichtsassoziationen bleibt während der Exposition eingefroren |

Die neuen Fragen lauten `Find the opening letter of the final directory name.` und `Find the ending letter of the initial directory name.`. In der anschließenden Prüfung ist die Ansichtsplastizität in allen Armen deaktiviert. Alle sechs Frageformen werden auf beiden neuen Listen `Bivox/Ymoox` und `Bivoy/Xmoox` geprüft. Die Reihenfolge verwendet den vorab festgelegten Seed `20261219`. Eine Aufgabe zählt genau dann als gelöst, wenn die VM `ls` und Enter empfängt, die korrekte Liste zeigt und das Modell das erwartete einzelne Antwortzeichen sichtbar eintippt. Jede Aufgabe startet separat aus dem jeweiligen Endzustand des Lernblocks.

Das Kriterium für die Hypothese sind mindestens 3/4 der neuen Aufgaben in `recall` und höchstens 1/4 je Kontrolle. Für den Nachweis der Erhaltung muss `recall` zusätzlich 4/4 ursprüngliche und 4/4 zuvor gelernte Aufgaben lösen und beide zuvor bestätigten Speicherbindungen unverändert behalten. Das Ziel umfasst zwei weitere zweifach bestätigte Kontakte aus abgerufenem Signal. Die unabhängige VM-Referenz und die Prüfaufgaben verändern das Lernergebnis nicht. Ein vorgegebener Aufgabenraum, die Darstellung, die vorhandenen visuellen Felder und die bestehende Auswahl- und Motorarchitektur begrenzen den Geltungsbereich.

## Zusatzkontrolle der zeitlichen Paarung

Die Wiederholung mit `adapt --swap` verwendet dieselben acht Bilder, vertauscht aber die beiden neuen Frageformen pro Ordnerliste. Die Hypothese für diese Zusatzkontrolle sagt bei den neuen Prüffragen die Taste der jeweils anderen Rolle voraus. Dazu werden die aufgezeichneten Live-Verläufe des `recall`-Arms bis zum ersten abweichenden motorischen Entscheid nachgerechnet. Spätere Bilder wären nach einer anderen Taste ein anderer Umweltverlauf und werden hier nicht ausgewertet. Die Zusatzkontrolle verändert die Kriterien des Hauptversuchs nicht.

Eine technische Wiederholung führt die drei Lernprozesse während der Live-Darbietung mit. Sie prüft, ob die Sensorbilder, die lokalen Updates und die vollständigen Zustandsdateien mit der separat nachgerechneten Exposition übereinstimmen. Ihre Lernbeispiele entsprechen denen des Hauptversuchs.

## Zusatzprobe zur Korrektur widersprüchlicher Zuordnungen

Zwei Kopien des `recall`-Endzustands sehen auf der ersten Lernliste die Form aus Block 1 für Rolle 1 unmittelbar vor der Form aus Block 1 für Rolle 0. Die neue zeitliche Paarung widerspricht der gespeicherten Zuordnung von Rolle 0. Eine Kopie verarbeitet den Übergang mit Abruf als Lernquelle, die andere mit eingefrorener Plastizität. In beiden Kopien prüfen wir danach bei eingefrorener Plastizität die Form für Rolle 0 aus Block 1 und die davon abgeleitete Form aus Block 2. Die Hypothese sagt voraus, dass die widersprüchliche Paarung die frühere Zuordnung sperrt und die abgeleitete Form weiterhin das ursprüngliche Signal aktiviert. Gezählt werden Feldabruf und native Tastenentscheidung auf archivierten Bildern. Daraus wird keine zusätzliche gelöste Live-Aufgabe abgeleitet.

## Beobachteter Neuerwerb und Erhalt

| Arm | Ursprüngliche Fragen | Fragen aus Block 1 | Fragen aus Block 2 | Sichtbare Listen | Bestätigte Zuordnungen |
| --- | ---: | ---: | ---: | ---: | ---: |
| Abruf als Lernquelle (`recall`) | 4/4 | 4/4 | 4/4 | 12/12 | 4 |
| Lernen aus direkter Evidenz (`direct`) | 4/4 | 4/4 | 0/4 | 12/12 | 2 |
| Eingefroren (`frozen`) | 4/4 | 4/4 | 0/4 | 12/12 | 2 |

Alle Kriterien des Hauptversuchs sind erfüllt. Die drei Zustände starteten bei Takt 36.272 und endeten bei Takt 36.528. Im Arm `recall` lieferten alle vier vorgesehenen Übergänge ein positives Update aus dem bestätigten Abruf. Zwei Wiederholungen pro Rolle erzeugten zwei neue Zuordnungen. Die beiden älteren Kontakte, die geschützten Speichergewichte und die ursprünglichen optischen Kontakte blieben in allen Armen erhalten. Über alle zwölf Aufgaben stimmten die 120 Sensorfenster bis einschließlich des jeweiligen ersten Antwortfensters zwischen den Armen bytegenau überein. Bei allen vier neuen Erfolgen stellte der neue Kontakt den fehlenden Feldkandidaten bereit. Die übrigen Teile der Aufgabenausführung liefen über den bestehenden Beobachter. [Einzelergebnisse](debian-zweiter-lernblock-ergebnisse.csv)

Das Lernen nutzt die zeitliche Anordnung der Darbietung als Evidenz für die Zuordnung. Der Transfer gilt für zwei zuvor ungesehene Namenspaare mit den bekannten Zielzeichen `x` und `y`. Fragefassungen, Rollen und Bildschirmdarstellung blieben im erprobten Aufgabenraum. Der Test verwendet einen fortgesetzten Netzwerkzustand und einen festgelegten Reihenfolge-Seed. Unabhängige Netzinitialisierungen und andere Darstellungen stehen als getrennte Validierungen aus.

Die vertauschte Paarung führte bei allen vier neuen Aufgaben im ersten Antwortfenster zur Taste der jeweils anderen Rolle. Die vier zusätzlich nachgerechneten Aufgaben mit den Block-1-Formen behielten ihre Tastenausgaben über alle Fenster. Der Vergleich endete bei den neuen Aufgaben am ersten abweichenden Tastendruck.

Die Livereplikation lieferte dieselben acht Sensorbilder und reproduzierte alle protokollierten Lernentscheidungen sowie die vollständigen Zustandsdateien aller drei Arme bytegenau. Die Nachrechnung der unveränderten Prüfaufgaben reproduzierte alle 612 neuronalen Fenster. Der dauerhafte Gast verweist in `nerva-view-state.json` jetzt auf den live erworbenen `recall`-Zustand mit vier bestätigten Zuordnungen bei Takt 36.528. Der vorherige Zustand bleibt für Wiederholungen archiviert.

## Beobachtete Reaktion auf widersprüchliche Paarung

| Zusatzprobe | Gesperrte Kontakte | Abruf Block 1, Rolle 0 | Abruf Block 2, Rolle 0 |
| --- | ---: | --- | --- |
| Widerspruch bei aktiver Plastizität | 1 | Kein Feldabruf, Taste `f` | Feldabruf, Taste `y` |
| Dieselben Bilder bei eingefrorener Plastizität | 0 | Feldabruf, Taste `y` | Feldabruf, Taste `y` |

Ein späterer Konflikt kann den lernenden Ursprungskontakt sperren, während eine daraus abgeleitete Bindung ihr altes Signal weiterliefert. `Research.Tissue.ViewLearning` formalisiert den Vorrang direkter Evidenz, die notwendige Bestätigung für den abgerufenen Lernquellkontakt, zwei Wiederholungen für einen neu bestätigten Kontakt und den Fortbestand einer Ableitung nach Sperrung der Quelle. Es enthält außerdem ein Gegenbeispiel zur Gleichsetzung von wiederholter Bestätigung mit korrekter Zuordnung. Der Rust-Testlauf umfasste 36 erfolgreiche Tests. `lake build Research` war erfolgreich.

Eine Folgeprobe kann prüfen, ob eine lokal gespeicherte Abhängigkeit bei einem Quellenkonflikt genau die betroffene Ableitung deaktiviert. Der unveränderte Beobachter dient als Kontrolle. Eine zweite, gleich häufig bestätigte Ableitung aus einer intakten Quelle kontrolliert, ob die Korrektur selektiv bleibt. Als Endpunkte eignen sich der Feldabruf und die korrekte sichtbare Antwort nach Neustart aus dem konfliktbehandelten Zustand.

## Wiederholung

Die Befehle laufen aus `NERVA_Modell/research`. `START` ist die live erworbene `plastic.nvm` aus Block 1 bei Takt 36.272. Der Build verwendet dieselben historischen H275-Quellen wie der erste Lernblock. `GUEST` ist ein vorbereiteter Debian-Gast mit dem Snapshot `terminalH120x8`. Für unabhängige parallele Läufe benötigt jeder Prozess einen eigenen Gast und einen freien Ausgabeordner.

```bash
python -B -m intrinsic.debian_view_build "$INTR/H275" "$LIBRARY" "$RETINAL" "$BUILD" "$TARGET"
python -B -m intrinsic.debian_view_learning capture "$INTR" "$GUEST" "$EXPOSURE" --stage second
python -B -m intrinsic.debian_view_learning oracle "$INTR" "$GUEST" "$ANCHOR"
python -B -m intrinsic.debian_view_learning adapt "$INTR" "$EXPOSURE" "$BUILD/observer" "$START" "$STATES"
python -B -m intrinsic.debian_view_learning test "$INTR" "$GUEST" "$BUILD/observer" "$STATES" "$ANCHOR" "$RESULT" "$ARM"
python -B -m intrinsic.debian_view_learning replay "$BUILD/observer" "$STATES/$ARM.nvm" "$RESULT" same
python -B -m intrinsic.debian_view_learning conflict "$EXPOSURE" "$BUILD/observer" "$STATES" "$CONFLICT"
```

`ARM` ist `recall`, `direct` oder `frozen`. Für die Zusatzkontrolle wird `adapt` mit `--swap` und einem eigenen Zustandsordner ausgeführt. Danach folgt `replay` im Modus `swapped` mit dem vertauschten `recall`-Checkpoint und der Aufzeichnung des ursprünglichen `recall`-Tests. Für die Livereplikation ergänzt man `capture --stage second` um `--candidate "$BUILD/observer" --start "$START" --online "$LIVE_STATES"` und einen eigenen Aufnahmeordner.
