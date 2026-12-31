
# Welchen Anteil hat ein einzelner Kontakt an der nächsten Entladung?

In 768 Blockaden auf eingefrorenen Sensory-Kopien änderte sich bei 633
der erste Impuls innerhalb des 50-ms-Fensters. Eine lokale Abschätzung
mit Membranleck traf Zeitpunkt, Zielzelle und Richtung in allen 633
Fällen. Sie meldete bei den übrigen 135 keine Abweichung. Eine
Abschätzung nur aus dem gerade eintreffenden Beitrag traf 65 der 633
ersten Abweichungen.

## Messung

Für die beiden frischen Starts vergleichen wir die Stände nach 50 s
mit E und Efine. Jedes der vier Modelle erhält dieselben folgenden
32 aufgezeichneten 50-ms-Fenster aus dem zweiten Debian-Abschnitt.
Aus den Fenstern 0, 1, 16 und 31 zweigen wir je 48 einzelne Blockaden
ab. Pro Polarität wählen wir nach der Ankunftsstärke in den ersten 5 ms
zwölf Kontakte aus der Mitte und die zwölf stärksten. Alle ausgewählten
Kontakte verbinden zwei Kernzellen. Die Auswahl bevorzugt aktive
Kontakte. Gleiche Quellen, Ziele und ähnliche Bilder können mehrfach
vertreten sein.

Eine Kopie blockiert die ausgewählte Synapse samt ihren ausstehenden
Impulsen. Alle übrigen Eingaben und die Kamera bleiben identisch.
Gewichtsanpassung, Homöostase und Umbau sind bei der Diagnose eingefroren.
Die Referenz liefert die Spannung vor der jeweiligen Integration,
Schwelle, Sperrzeit und die Summe aller gleichzeitig eingehenden
Beiträge. Beide Schätzungen verwenden dieselben Informationen aus der
Referenz. Die Blockade liefert ausschließlich den Prüfwert.

## Lokale Rechnung

Zwischen zwei aufeinanderfolgenden Integrationen nimmt der noch
wirksame Spannungsbeitrag der Synapse exponentiell mit der Zeitkonstante
der Zielmembran ab. Ankünfte derselben Mikrosekunde werden gemeinsam
addiert. Ankünfte während der Refraktärzeit ändern den Spannungsbeitrag nicht. Bei einem gemeinsamen Impuls
setzt der Reset die Spannungsdifferenz zurück.

$$
d_t = \exp(-(t-t_{\mathrm{vor}})/\tau_m)\, d_{\mathrm{vor}} + a_t
$$

`a` bezeichnet die signierte Ankunftssumme des betrachteten Kontakts
außerhalb der Refraktärzeit. In der einfacheren Schätzung wird
`d_{
m vor}` bei jeder Integration auf null gesetzt. Beide
prüfen, ob die beobachtete Spannung zuzüglich Eingänge abzüglich `d_t`
die Schwelle erreicht. Beim Blockieren einer erregenden Synapse kann ein Impuls
des Ziels entfallen. Entfernte Hemmung kann im selben Takt
einen Impuls ermöglichen.

| Prüfdauer | Polarität | Blockaden | Erste Abweichung beobachtet | Nur aktuelle Ankunft exakt | Abklingender Beitrag exakt |
|---|---|---:|---:|---:|---:|
| 5 ms | Erregend | 384 | 97 | 36 | 97 |
| 5 ms | Hemmend | 384 | 43 | 0 | 43 |
| 50 ms | Erregend | 384 | 329 | 65 | 329 |
| 50 ms | Hemmend | 384 | 304 | 0 | 304 |

Innerhalb von 50 ms sagte die Rechnung ohne Spur weitere 43 erregende
Abweichungen mit falschem Zeitpunkt, Ziel oder falscher Richtung voraus. Das zeigt, warum bei
mehreren Ankünften die Entscheidung an der ersten betroffenen
Integration zählt. In den ersten 5 ms traten bei erregenden
Kontakten 47 von 192 Abweichungen in der mittleren Gruppe und 50 von
192 in der stärksten Gruppe auf. Bei hemmenden Kontakten waren es
23 bzw. 20. Die Stichprobe erlaubt lediglich einen beschreibenden
Vergleich. Große Ankunftssummen liefern für sich allein keine
zuverlässige Rangfolge der unmittelbaren Wirkung.

Die getesteten Zielzellen hatten Rebound-Verstärkung null. Eine
direkte Übertragung auf Zellen mit Rebound oder auf veränderte
Ereigniszeitpunkte erfordert weitere Prüfungen. Nach der ersten
Abweichung können Ereignisse im ganzen Netzwerk anders entstehen.
Die Messung erfasst weder Nutzen für eine Aufgabe noch längerfristige
Folgen des Abbaus. Sie liefert einen lokal berechenbaren Kandidaten
für den kurzfristigen Einfluss erregender und hemmender Kontakte.
Für linear additive Zellen mit gleichem Zeitraster beweist Lean die
Gleichheit von lokaler Rechnung und Blockade bis zur ersten Abweichung
an der Zielzelle. Das Vorzeichen des Beitrags bestimmt, in welche
Richtung die erste Abweichung möglich ist.
[Formale Herleitung](https://github.com/SirGator/NERVA_Math/blob/0a500aaac66d72bec7ef823a2fbdcc031536bc84/research/validation/PassiveContribution.md)

## Reproduktion

Die [kompakten Entscheidungen](intrinsic-contribution.json.gz)
verknüpfen jede Intervention mit dem Ausgangszustand der
[Zeitauflösungsversuche](INTRINSIC_RESOLUTION.md). Die Prüfung läuft
ab `research`. Für die Wiederholung lädt das native Beispiel die
Ausgangszustände aus `target/intrinsic-resolution/runs`.

```sh
OPENBLAS_NUM_THREADS=1 python3 -B -m observatory.intrinsic_contribution
root=../../.nerva-runs/free01
rev=2b5264e670ad6496bb074e954208c9d256ff0e41
target=target/intrinsic-resolution
NERVA_OBSERVER_FRAMEWORK="$rev" cargo --config 'paths=["target/intrinsic-resolution/framework"]' build --offline --locked --release --example intrinsic_contribution --target-dir "$target"
OPENBLAS_NUM_THREADS=1 python3 -B -m observatory.intrinsic_contribution --collect "$root" "$target/runs" --archive "$target/contribution-repeat.json.gz"
```
