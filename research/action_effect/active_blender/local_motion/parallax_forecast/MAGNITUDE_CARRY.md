# Lokaler Betragstransport für gelernte Bewegungsrichtung

Bei gleichen realen Schrittlängen verbesserte der feste lokale
Betragstransport die blinde relative Nah-Fern-Feldordnung von je 1/6
auf je 5/6. Das Vorzeichen stimmte bereits im Scheinarm in allen sechs
Rückkehren und allen sechs Fortsetzungen. Eingefrorener Erwerb und
unterbrochene Bestätigung blieben stumm. Der Vergleich verwendet
dieselben sechs zuvor ausgewerteten Aufnahmepaare.
[Vorabplan](MAGNITUDE_CARRY_PLAN.md) · [Native Einzelantworten](magnitude_results.json.gz)

| Arm | Zeichen Rückkehr / Fortsetzung | Zeichen und Rang Rückkehr / Fortsetzung |
|---|---:|---:|
| Lernend, feste lokale Betragsweitergabe | 6/6 / 6/6 | 5/6 / 5/6 |
| Lernend, anatomisch gleiche Scheinkontrolle | 6/6 / 6/6 | 1/6 / 1/6 |
| Eingefroren | 0/6 / 0/6 | 0/6 / 0/6 |
| Bestätigung getrennt | 0/6 / 0/6 | 0/6 / 0/6 |

Alle vier Arme besaßen 167.212 Zellen, 554.596 Kontakte und 40
Felder. Gegenüber dem bisherigen Referenzgraphen kamen 320
Richtungsrelais und 38.944 Kontakte hinzu. Beide lernenden Arme
aktivierten insgesamt 481 gelernte Routen über zwölf Proben. Im
Scheinarm leiteten 947/2.286 aktive Träger mehrfach weiter. Mit
Betragstransport waren es 0/2.229. Die Zahl der gesendeten Ereignisse
fiel von 3.233 auf 2.229 und die Zahl der verschiedenen Feldphasen
von 2.266 auf 2.007. Der zusätzliche Pfad brachte die verbleibenden
Trägerspikes weiterhin exakt nach 20,3 ms zur nativen Auslese.

Die Relais verwenden die bisher gelernte Richtung und lassen
gleichzeitig nur den lokalen Versatzbetrag des vorherigen Reizes am
jeweiligen B-Anker durch. Die Wirksamkeit des Weges hängt von seiner
Lerngeschichte und einem vorhandenen B-Anker ab. Weder der Host noch
die Lernregel verwenden eine Kennzeichnung als Rückkehr. Die
Auswertung verwendet den festgelegten B-Ausschnitt und das gemessene
Folgebild ausschließlich als externe Referenz. Die Wahl der geprüften
Motorports erfolgt in dieser Versuchsart über den vorgegebenen
Aktionsimpuls. Freie Wahl, Lernen neuer Folgegrößen und Vorhersage
eines vollständigen RGB-Folgebildes sind damit offen.

Die Testantwort war exakt dieselbe, wenn das Folgebild später
eingespielt oder vollständig abgeblendet wurde. Die tatsächliche
späte Bildverarbeitung stimmte mit der früheren Auslese überein.
Der einzige frühe Rangfehler je Bewegungsart betraf die kurze
Bewegung der rechten Tiefenanordnung.

## Unterschiedliche Schrittlängen

Im synthetischen Test führen zwei unterschiedlich große beobachtete
Folgebewegungen bei demselben Präfix zu verschiedenen Antworten im
Scheinarm. Die feste Betragsweitergabe behielt den erkannten
Vorgängerbetrag und wich beim kleineren Schritt entsprechend ab. Ein
Schnitt der Motorkopie beseitigte die frühe Vorhersage.

Die separat ausgewerteten **15 bereits veröffentlichten physischen
Paare** mit exakt übereinstimmenden Präfixen zeigten dieselbe Grenze
bei 0,20 gegen 0,30 Blender-Einheiten. Der vorab bestehende
Schrittweitenscore erkannte die größere Folgebewegung in **4/15**
Paaren mit Betragstransport und **15/15** im Scheinarm. Die anderen
elf Carry-Paare hatten Gleichstand. Alle 30 Einzelvorhersagen hatten
das richtige Bewegungszeichen in beiden Armen. Verschiedene
Motorports können dabei unterschiedliche lokale Träger rekrutieren.
Der Vorhersagebetrag eines aktivierten Trägers bleibt im Carry-Arm
durch den Vorgänger festgelegt.
[Einzelantworten bei verschiedenen Schrittweiten](magnitude_unequal.json.gz)

## Reproduktion

Alle acht nativen Unit-Tests, der bestehende Kaltstart-Test und zehn
Vergleiche der bisherigen Auftragsvarianten bestanden. Die zehn
Vergleiche schlossen alle vier Motor-Auslesen des untersuchten
Quellstands ein und lieferten jeweils bytegleiche Ausgaben.
Die Wiederholung beider physischen Vergleiche stimmte jeweils
einschließlich der komprimierten Einzelantworten bytegleich.
Native Quelle `f3701ab482d925404b649d48d1ef46d47916cd2d`,
mit NERVA-Kern `6080dca17177925178b4e64656757a212420207e`.
Das Release-Binary hat SHA-256
`76c2475f40b7c248eec0db6a1dd4f4ec10d1040d7f5ede61678f7b97d9a5f791`.
Das Innenraumarchiv hat SHA-256
`841c5fc2a482d7e2ffab6d19ecf6d82add86001e472042323d2575cba1328318`.
Das Schrittweitenarchiv hat SHA-256
`1817db9a05eb1650d1376c39c2265b14663bcba81523cd635e8a82cfe439a94c`.

Die öffentlich versionierte [Datenauswertung](https://github.com/SirGator/NERVA_Modell/tree/579c95fb85d801a963b9c462c5174cde5864166c/research/action_effect/active_blender/debian_viewport/parallax)
steht unter `DATA_REPO` zur Verfügung. Ab dem Verzeichnis
`parallax_forecast` mit dem genannten Binärprogramm unter `host`
und einer frischen Ausgabedatei ausführen.

```bash
data="$DATA_REPO/research/action_effect/active_blender/debian_viewport/parallax"
PYTHONPATH="$DATA_REPO/research" python3 -B magnitude_replay.py \
  --source "$data/step_transfer/results/observations.json.gz" \
  --confirmation "$data/step_confirmation/results/observations.json.gz" \
  --reference "$data/step_confirmation/results/interior.json.gz" \
  --binary "$host" \
  --binary-sha256 76c2475f40b7c248eec0db6a1dd4f4ec10d1040d7f5ede61678f7b97d9a5f791 \
  --output "$neue_ausgabe" --verify-against magnitude_results.json.gz
```

Für den Schrittweitenvergleich denselben Befehl mit
`--assay unequal --verify-against magnitude_unequal.json.gz` und einer
eigenen neuen Ausgabedatei ausführen.
