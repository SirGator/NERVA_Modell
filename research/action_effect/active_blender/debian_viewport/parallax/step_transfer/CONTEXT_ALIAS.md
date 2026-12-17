# Weshalb eine lokale Gruppe zwei Versätze weiterleitet

**Explorative Diagnose des veröffentlichten intakten Kohortenlaufs.** Bei sämtlichen 2.084 mehrfach weiterleitenden Trägern waren beide Ausgänge in früheren, verschiedenen Erwerbsfenstern derselben Gruppe bestätigt worden. Die Rekonstruktion ergab keine gleichzeitige doppelte Bestätigung am selben Ort. Der Befund betrifft die ursprüngliche [Schrittweitenmessung](../STEP_FORECAST.md). Das optische Material, die Lernregel, die Gewichte, die Auswertung vor C und die 8/16 richtigen Paare blieben unverändert.

## Was gemeinsam gelernt wurde

Eine Gruppe besteht aus Feldort, signiertem A→B-Versatz und zweitem Motorport. Innerhalb der Gruppe teilen sich verschiedene Bildorte und Farbkanäle die Kontakte für den nächsten Versatz. Als Träger zählen wir je Prüfepisode das Paar aus Feldort und aktivem A→B-Merkmal, das mindestens einen frühen B→C-Ausgang erreicht. Mehrere Träger können dabei dieselbe spätere Feldphase auslösen.

Von 5.902 aktiven Trägern erreichten 2.084 je zwei Größen derselben Bildrichtung. Das betrifft ausschließlich die beiden langen Fahrten. Die 32 physischen Erwerbsfälle wurden je dreimal in verschiedener Reihenfolge dargeboten. Eine Bestätigung zählt hier erst dann als verarbeitet, wenn derselbe Kontakt erneut aktiv wurde. Die letzte Beobachtung je Kontakt bleibt ausgenommen.

| Zweiter Motorport | Verschiedene mehrfach genutzte Gruppen | Träger mit zwei Ausgängen | Bestätigte Versätze in verschiedenen Fenstern |
|---|---:|---:|---|
| 1, lange Linksfahrt | 15 | 1.035 | +1 und +2 |
| 3, lange Rechtsfahrt | 18 | 1.049 | −1 und −2 |

Jeder der beiden Ausgänge erhielt je Gruppe 8 bis 12 positive Bestätigungen. Bei 25 der 33 Gruppen war die Aufteilung 11 zu 12 oder 12 zu 11. Die spätere Beobachtung nach C stützte bei 1.929 der 2.084 Träger einen der zwei vorgeschlagenen Ausgänge, bei 155 blieb sie uneindeutig oder aus. Das ist keine Treffsicherheit einer eindeutigen Entscheidung. Die vielen Träger teilen sich nur 33 Gruppen und wenige physische Bilder.

## Ein zusätzliches lokales Merkmal

Als einzige zusätzliche Unterscheidung markieren wir ein Feld, wenn mindestens die Hälfte seiner A→B-Anker den Betrag 2 hat. Ein Anker ist ein örtlich anschließbares Merkmal aus B-Rasterort, signiertem Farbkanal und signiertem A→B-Versatz. Wir zählen ihn pro Feld einmal, unabhängig von der Anzahl möglicher Ausgänge. Das Merkmal nutzt nur die vor C vorliegenden A→B-Impulse. Die Untersuchung berechnet es extern und verändert keinen Kontakt.

Für jeden Schlüssel betrachten wir zunächst die Menge und Häufigkeit der beobachteten Folgeklassen. Falls ein Beobachter für alle Fälle desselben Schlüssels genau eine Klasse vorhersagen muss, sind mindestens `Summe der Häufigkeiten − größte Häufigkeit` Fehlentscheidungen unvermeidlich. Die häufigste Klasse erreicht die Grenze je Schlüssel. Die Tabelle summiert diese exakte Untergrenze je Familie separat. Sie berechnet auch für die Prüffamilie die bestmögliche Belegung nach Kenntnis der Ereignisse. Eine trainierte Vorhersage auf frischen Fällen ist damit nicht gemessen.

| Familie, je 32 Aufnahmenfolgen einmal gezählt | Bestätigte Gruppenereignisse | Ohne Bestätigung | Mindestfehler bisher | Mindestfehler mit Zusatzmerkmal |
|---|---:|---:|---:|---:|
| Erwerb | 873 | 397 | 188 | 135 |
| Zurückgehaltene Familie | 948 | 484 | 227 | 165 |

Im zweiten Vergleich stammt die Menge möglicher nächster Klassen allein aus den Erwerbsfällen. Hier zählen wir für jedes der 948 bestätigten Gruppenereignisse in der Prüffamilie, welche Klassen derselbe Schlüssel im Erwerb schon einmal gestützt hatte.

| Stütze aus dem Erwerb | Bisher | Mit Zusatzmerkmal |
|---|---:|---:|
| Genau eine, passend | 312 | 370 |
| Genau eine, unpassend | 63 | 56 |
| Zwei einschließlich der eingetroffenen Klasse | 350 | 259 |
| Zwei ohne die eingetroffene Klasse | 2 | 0 |
| Keine | 221 | 263 |

Bezogen nur auf die **2.084 ursprünglich mehrfach weiterleitenden Träger** bleiben mit dem Zusatzmerkmal 1.399 zweifach gestützt. 681 haben genau eine Stütze und 4 keine. Die einzelne Stütze stimmt in 555 Fällen mit der späteren Beobachtung überein, in 53 widerspricht sie ihr und in 73 fehlt die spätere Bestätigung. Das Merkmal trennt einen Teil der Situationen, vergrößert jedoch die Lücke bei unbekannten Kombinationen. Ein funktionaler Nutzen müsste in einem eigenen, erneut kontrollierten Lernversuch gezeigt werden.

## Wie weit die Rekonstruktion reicht

- Der [native Lauf](https://github.com/SirGator/NERVA_Modell/blob/764744e52fde46b2bcd6879ffdc5384f8b5a0061/research/action_effect/active_blender/local_motion/parallax_forecast/src/cohort.rs) liefert aggregierte Zähler sowie den Rasterverlauf. Die Zuordnung zu einzelnen Kontakten ist rekonstruiert. Die [bestehende Phaseninversion](SITE_AUDIT.md) und die neue Rekonstruktion stimmen mit allen frühen Phasen, den Trägerzahlen, Ereigniszahlen und Mehrfachzahlen je Prüfepisode überein.
- Für die lokale Bestätigung wird jeder gleichzeitige erregende oder hemmende Beitrag dem Betrag nach zwischen 0,124 und 0,125 eingeschlossen. Der größte Abstand der beteiligten Zellen beträgt im Modell höchstens √12 · 0,01 bei Dämpfungslänge 5. Ein Beitrag von 0,125 vor Dämpfung bleibt also über 0,124. Bei a gleichgerichteten und b gegenläufigen Beiträgen liegt die Summe zwischen 0,124·a − 0,125·b und 0,125·a − 0,124·b. In allen 30.720 Vergleichen (128 Folgen × 40 Orte × 6 Vergleiche) bleibt dieses Intervall mindestens 0,034 von der Schwelle 0,18 entfernt. Für jeden Ort kann daher unter den angenommenen synchronen Beiträgen höchstens eine Folgeklasse bestätigt sein. Die gezählten Bestätigungen stimmen je Folge mit dem nativen Summenzähler überein.
- Der kleinste geschätzte Abstand eines Endgewichts zur Routenschwelle 0,050 beträgt 0,00144355. Die weiche Aktualisierung mit fester Schrittweite hat im reellen Modell eine Ableitung zwischen null und eins. Für die verbleibende Distanz r zur jeweiligen Grenze ist die Ableitung von r·exp(−d/r) gleich (1+d/r)·exp(−d/r) ≤ 1 bei d ≥ 0 und r > 0. Unter der **Annahme** von höchstens 0,00001 zusätzlichem numerischem Fehler je Aktualisierung wäre die Unsicherheit auch nach 23 Schritten kleiner als der beobachtete Abstand. Das ist eine bedingte Schranke, keine formale Verifikation der Rust-Gleitkommarechnung. Die Endgewichte wurden nicht direkt ausgelesen.

## Reproduktion und Einzelfälle

Ab `NERVA_Modell/research` mit dem [ursprünglichen nativen Programm](../STEP_FORECAST.md) ausführen. Die Prüfung erwartet den vollständigen nativen Spurenhash der veröffentlichten Kohorte und vergleicht alle Einzelzeilen mit dem [komprimierten Protokoll](results/context_alias.json.gz).

```bash
python3 -B -m action_effect.active_blender.debian_viewport.parallax.step_transfer.context_alias \
  --binary /pfad/zum/nerva-active-blender-parallax-forecast
```

Jeder Eintrag unter `carriers.groups` nennt `tile`, `prior` und `motor`. Die Zeilen von `history` enthalten Erwerbsindex ab null, bestätigten Versatz (0 bei ausbleibender Bestätigung) und Geschwindigkeitsmerkmal. `committed` zählt alle bis auf den letzten Eintrag. Jede Zeile von `instances` enthält Prüfindex ab null, x und y des B-Ankers, Kanal, Geschwindigkeitsmerkmal, spätere Bestätigung, aktive Versätze und die bei gleichem Zusatzmerkmal zuvor positiv gestützten Versätze. Die Indizes beziehen sich auf die unveränderte Reihenfolge aus [step_forecast.py](../step_forecast.py).
