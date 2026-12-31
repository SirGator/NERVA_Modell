# Sichtbare Eingänge und rekurrente Verstärkung nach 1.800 Sekunden

**B braucht für seine hohe Aktivität beide Gewichtsgruppen.** Bei A
bleibt der Kern auf den 48 Testreizen stumm, selbst mit den rekurrenten
Gewichten von B. Allein die Sehgewichte von B lösen dagegen 7.227
Kernspikes aus. Mit beiden Gruppen steigt die Zahl auf 39.843.
Die Zahl korrekt ausgelesener Bildhälften steigt dabei nicht weiter.

## Akute Gegenprobe

A verwendet die Paarregel, B zusätzlich die lokale Ratenkorrektur über 2 s.
Beide Kopien stammen von Fenster 38.853, nach 36.000 gemeinsamen
Lernfenstern. Die [Messung](intrinsic_peer.py) prüft Eltern-, Modell- und
Journalhashes. Der [native Versuch](../examples/line_information.rs)
erlaubt über `matched_peer` den gleichaltrigen Tausch nur bei eingefrorenem
Hintergrund, identischer Konfiguration, gleicher Zellanordnung,
Hemisphärenaufteilung und Kontaktstruktur sowie passender A/B-Regelkombination.

Der Empfänger durchläuft 96 Hintergrundbilder bei abgeschalteter
Plastizität und Homöostase. Nach je zwei Bildern entstehen getrennte Kopien
für die Probe. Erst hier ändern sich die gewählten Gewichte. Zellzustände,
Spuren, bereits unterwegs befindliche Impulse und Motorverbindungen bleiben
beim Empfänger. Von 1.024 Sehkontakten unterscheiden sich 1.019 Gewichte,
von 2.044 rekurrenten 1.649. Davon entfallen 832 auf die 1.039 Kontakte
innerhalb von Hemisphären und 817 auf die 1.005 dazwischen.

Wie in der [ursprünglichen Messung](intrinsic_information.py) dienen 24
Bildpaare aus Segment 2 zur Kalibrierung und 24 aus Segment 4 zur Prüfung.
Die zweite Orientierung vertauscht die Bildhälften. Die Originalbilder
kamen in der Entwicklung bereits vor. Die Proben verändern keine spätere
Probe. Beide Basismessungen reproduzieren die ursprünglichen Punktzahlen
und Spikezahlen. Die Rezeptoren erzeugten jeweils 36.035 Testspikes.

## Ergebnisse im ersten Fenster von 50 ms

Spikes sind Summen über die 48 Testorientierungen. Der Ausleser bestimmt
die hellere Bildhälfte aus dem räumlichen Kernmuster. „Neu“ kalibriert
pro Eingriff auf den separaten Kalibrierbildern, „fest“ behält die
Kalibrierung des unveränderten Empfängers. „Zentriert“ zieht pro Antwort
die mittlere Zellaktivität ab, „Zahl“ nutzt allein die Gesamtaktivität.
Alle vier Werte zählen richtige Antworten von 48.

| Empfänger | Gewichte der Gegenkopie | Kernspikes | Motorspikes | Neu | Fest | Zentriert | Zahl |
|---|---|---:|---:|---:|---:|---:|---:|
| A | keine | 0 | 0 | 24 | 24 | 24 | 24 |
| A | Sehkontakte | 7.227 | 1.936 | 35 | 26 | 34 | 24 |
| A | Rekurrenz | 0 | 0 | 24 | 24 | 24 | 24 |
| A | beide | 39.843 | 9.956 | 33 | 23 | 32 | 28 |
| A | Sehkontakte rotiert | 7.138 | 1.881 | 32 | 22 | 30 | 24 |
| A | nur innerhalb | 0 | 0 | 24 | 24 | 24 | 24 |
| A | nur dazwischen | 0 | 0 | 24 | 24 | 24 | 24 |
| B | keine | 39.592 | 11.462 | 31 | 31 | 32 | 24 |
| B | Sehkontakte | 3.539 | 1.269 | 23 | 24 | 24 | 22 |
| B | Rekurrenz | 7.781 | 2.928 | 33 | 24 | 33 | 22 |
| B | beide | 718 | 394 | 24 | 24 | 24 | 26 |
| B | Sehkontakte rotiert | 3.816 | 1.351 | 25 | 24 | 25 | 26 |
| B | nur innerhalb | 20.710 | 7.099 | 29 | 24 | 30 | 26 |
| B | nur dazwischen | 22.936 | 7.916 | 32 | 27 | 29 | 25 |

Der zusätzliche Effekt beider Gewichtsgruppen auf die Kernaktivität
beträgt bei A 32.616, bei B 28.990 Spikes. Berechnet wird jeweils
„beide minus Sehkontakte minus Rekurrenz plus unverändert“. Die
Wechselwirkung gilt für den beobachteten Empfängerzustand. Die
Teilversuche bei B zeigen Beiträge beider Verbindungstypen, aber keine
gesicherte Rangfolge der Hemisphären oder ihrer Aufgaben.

Bei A verbessern die Sehgewichte von B die neu kalibrierte Auslese auf
12 Bildpaaren und verschlechtern sie auf einem. Der deskriptive
zweiseitige Vertauschungstest liefert 0,00342. Beim zyklischen Vertauschen
der eingehenden Sehgewichte innerhalb jeder Zielzelle bleiben 32 Treffer.
Der Vorteil der originalen Zuordnung von drei Treffern ist unsicher
(0,607). Auch der Unterschied von 35 zu 33 beim Hinzufügen der
Rekurrenz ist unsicher (0,827). Eine einzige Entwicklungsgeschichte,
mehrere Vergleiche und wiederholte Bilder begrenzen die Aussage.
Übertragung auf neue Bilder und Nutzen im geschlossenen Betrieb bleiben offen.

## Reproduktion aus research

```sh
python3 -B -m observatory.intrinsic_peer
python3 -B -m unittest observatory.test_intrinsic_peer
python3 -B -m observatory.intrinsic_peer --build --collect ../../.nerva-runs/free01 target/intrinsic-pilot
```

Der erste Befehl prüft die [kompakten Messwerte](intrinsic-peer.json.gz)
mit paarweisen Entscheidungen und Spikezahlen. Für die vollständige
Wiederholung werden die archivierten Eingaben und Pilotkopien benötigt.
Der Build gegen NERVA `4f2a8de` und die Rohmessungen bleiben in
`target/intrinsic-peer`.

## Wie wichtig ist die Verteilung der Sehgewichte?

Die Summe der Sehgewichte ist in B mit 165,69 kleiner als in A mit
174,92. Trotzdem reaktivieren die B-Gewichte den Kern von A. In einer
[zusätzlichen Messung](intrinsic_profiles.py) haben wir beim Tausch nur der
Sehgewichte die Gesamtsumme des **Spenders** erhalten. Die native Prüfung
erlaubt höchstens $10^{-6}$ relative Abweichung durch Rundung. Das
Verfahren greift ausschließlich auf eingefrorenen Kopien ein.

* **Je Ziel gemittelt** ersetzt alle Sehgewichte einer Zielzelle durch
  ihren Mittelwert. Das erhält auch deren Eingangssumme.
* **Global gemittelt** setzt alle 1.024 Sehgewichte auf einen Wert.
* **Rückwärts zugeordnet** kehrt die nach Ziel-ID und danach Kontakt-ID
  sortierte Liste aller 1.024 Gewichte um. Die Einzelwerte bleiben
  erhalten. Das ist eine deterministische Permutation. Ihre Wirkung lässt
  sich nicht auf alle zufälligen Umverdrahtungen verallgemeinern.

| Empfänger | Sehgewichte der Gegenkopie | Kernimpulse | Mindestens einmal aktive Kernzellen /256 | Neu /48 | Fest /48 |
|---|---|---:|---:|---:|---:|
| A | unverändert übernommen | 7.227 | 161 | 35 | 26 |
| A | je Ziel rotiert | 7.138 | 163 | 32 | 22 |
| A | je Ziel gemittelt | 6.556 | 151 | 32 | 24 |
| A | global gemittelt | 0 | 0 | 24 | 24 |
| A | rückwärts zugeordnet | 6.061 | 107 | 34 | 25 |
| B | unverändert übernommen | 3.539 | 221 | 23 | 24 |
| B | je Ziel rotiert | 3.816 | 226 | 25 | 24 |
| B | je Ziel gemittelt | 3.126 | 215 | 24 | 24 |
| B | global gemittelt | 2.993 | 215 | 24 | 24 |
| B | rückwärts zugeordnet | 3.335 | 216 | 23 | 24 |

**In A genügt eine ungleiche Verteilung über die Zielzellen für eine
deutliche Reaktion.** Die Originalzuordnung jedes Gewichts zu einer
bestimmten Quelle ist dafür entbehrlich. Der Vorsprung der ursprünglichen
Sehgewichte von B gegenüber dem Mittel je Ziel von drei Treffern ist
unsicher (Tauschwert 0,549). Gegenüber dem globalen Mittel beträgt der
Abstand elf Treffer (0,00342). Umgekehrt bleibt B auch mit gleichmäßig
verteilten A-Gewichten aktiv. Die Aussage hängt vom Empfängerzustand
einschließlich seiner Rückkopplung ab. Der direkte Effekt der kurzfristigen
Freisetzung und die genauen Schwellenabstände bleiben zu untersuchen.

Die [kompakten Daten](intrinsic-profiles.json.gz) enthalten die paarweisen
Vorhersagen und Impulssummen. Vier bereits gemessene Bedingungen werden
an beiden Empfängern erneut geprüft.

```sh
python3 -B -m observatory.intrinsic_profiles
python3 -B -m observatory.intrinsic_profiles --build --collect ../../.nerva-runs/free01 target/intrinsic-pilot
```
