# LR-0090-I · Geschlossener Motorversuch in vier frischen Debian-Gästen

## Reichweite

Der [bisherige Versuch](../affordance_policy/README.md) verwendete
eine Tabelle gemessener Übergänge. Hier liefern die vier nativen
Ausgangsgruppen ihre jeweils gewählte Taste an eine echte, isolierte
Instanz des [Leseraums](../affordance_lab/README.md). Vor jeder
Entscheidung wird das vollständige Bild neu gemessen. Erst nachdem
der Gast die Taste bestätigt hat und das Nachbild stabil ist,
gelangen die quittierte Motorgruppe und die aus den Bildbytes
bestimmte Änderung in das laufende Gewebe. Bei Warten wird keine
Taste gesendet. Die einmalige Entscheidung des Modells wird auch
bei abweichendem oder unverändertem Bild nicht ersetzt.

Diese Basismessung verwendet vertraute Inhalte, unberührte Netzstarts
und neu gestartete Gäste. Sie prüft die physische Rückkopplung.
Ein Übergang auf unbekannte Inhalte oder neue Lernmechanismen ist
ein eigener Versuch.

## Messplan vor Beginn

Verwendet wird der veröffentlichte indexierte Motor
`9ae4d68c2b594908d900d609d3a02caa1f72fb3a` mit denselben
Gruppenbindungen und Zufallsziehungen wie im [Replay](../affordance_policy/study.py).
Je Netzstart erhält derselbe Desktop vier getrennte Verläufe in
fest permutierter Reihenfolge. Jeder native Verlauf erhält einen
frischen Prozess. Die Gruppen von je acht motorischen Zellen
werden pro Start gleich gewählt. Sechs verschiedene Anschlüsse und
mindestens 390 µs Vorsprung ergeben eine Taste, sonst folgt Warten.
Die vier Gruppen sind in der Reihenfolge Hoch, Runter, Eingabe,
Escape an die Anschlüsse gebunden.

1. Ein zusätzlicher flüchtiger Gast prüft nur die Technik. Die ersten
   acht Entscheidungen von `frozen` und `copy_off` für den bekannten
   Start 94601 müssen exakt zum archivierten Verlauf passen. Dies
   umfasst alle neuronalen Ausgaben, Quittungen und Bildübergänge.
   Ein zusätzlicher Warteaufruf vor jedem Lauf muss ohne Bildänderung
   bleiben. Die Kontrollläufe gehen in keine Leistungsbewertung ein.
   Bei Fehlschlag wird die Hauptmessung zurückgehalten.
2. Vier eigenständige Gast- und Netzstarts 94811–94814 erhalten
   jeweils die Arme `local`, `frozen`, `copy_off` und `uniform`.
   Die Zufallskontrolle zieht unabhängige gleichverteilte Tasten
   ohne Warten. Die Armreihenfolge verwendet
   `Random(seed ^ 0xD024).sample(arms, len(arms))`.
3. Vor jedem Verlauf stellen zweimal Escape und zweimal Hoch unabhängig
   vom Bild die erste Ordnerauswahl her. Vor jeder der 64 Entscheidungen
   muss das Bild dem letzten Nachbild entsprechen. Innerhalb des
   Verlaufs erfolgen weder Rückstellungen noch Aufforderungen von
   außen. Das Gewebe läuft durch alle 64 Gelegenheiten weiter.
4. Steuerzeichen, Ordner, Dateinamen, Zustandscodes und Erläuterungen
   bleiben außerhalb der Modellanfragen. Das einzige Aktionssignal
   ist der Index des wirklich bestätigten Anschlusses oder Warten.
   Die Eingabe umfasst das tonische 8×8-Feld vor der Entscheidung
   und die bereits kalibrierten phasischen Differenzimpulse nach ihr.
   Die frühere Übergangstabelle ist ausschließlich Prüfmaterial.
   Sie füllt keine fehlenden Beobachtungen auf.
5. Die externe Prüfung rekonstruiert alle Handlungen aus motorischen
   Spikefolgen und prüft Hardwarecodes, notwendige Tastendrücke und
   Loslassereignisse, die gesamte Bildfolge und jeden Rezeptorcode.
   Eine separate deterministische Wiederholung spielt die gemessenen
   Folgen bei denselben Startwerten durch. Der Abgleich mit der
   statischen Tabelle wird zusätzlich für die neuen Starts durchgeführt.

## Vorabkriterien

Die technische Primärfrage verlangt für alle 1 024 Hauptgelegenheiten
die erwartete physische Quittung oder das eingehaltene Warten, exakte
Übereinstimmung der Bild- und Sensorübergänge mit der bekannten
Umgebung sowie den exakten Replay der nativen Entscheidungen. Ein
fehlender Verlauf bleibt im Nenner. Technische Abweichungen werden
dokumentiert, die Starts werden nicht ersetzt.

Als getrennte Erkundungsfrage wird der Maßstab des früheren Replays
für die kleine Paarzahl übernommen. `local` muss gegenüber
`frozen` und `uniform` im Median jeweils mindestens zwei verschiedene
Ansichten mehr erreichen und in mindestens drei der vier Starts
beide Kontrollen übertreffen. Zusätzlich sind mehr sichtbare Wirkungen
als in jedem Kontrollarm, höchstens 32 Warteentscheidungen insgesamt
und mindestens ebenso viele verschiedene Dokumente über die vier
Starts wie bei `frozen` und bei `uniform` erforderlich. Verschiedene
Ansichten, gerichtete Übergänge, Dokumente, Seiten, Warteentscheidungen
und erneute Besuche werden getrennt je Lauf gemessen.

Alle vier Starts gelten als gepaarte Einheiten. Die 64 Gelegenheiten
innerhalb eines Verlaufs sind abhängig. Wegen des negativen früheren
Befunds ist auch ein erneutes Verfehlen der Erkundungskriterien
inhaltlich relevant. Eine optionale neue lokale Regel erfordert eine
eigene vorab festgelegte Studie auf getrennten Starts.
