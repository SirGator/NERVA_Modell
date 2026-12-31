# Warum feuert A mit den Sehgewichten von B?

Im ersten Testbild des [Profilversuchs](INTRINSIC_PEER.md) überschreitet
ein einzelner starker Eingang die Schwelle. Mit Mittelung je Ziel lösen
erst zwei zeitlich versetzte Eingänge an einer anderen Zelle aus. Mit dem
globalen Mittel bleibt der Kern im gesamten 50-ms-Fenster still. Das gilt
auch nach Tausch der Bildhälften.

Gemessen wurde auf eingefrorenen Kopien von A nach 1.800 s zusätzlichem
Lernen (Fensterstand 38.853) und 50 gemeinsamen Hintergrundfenstern.
Testpaar 24 (ab null, Segment 4, Bild 70) wurde mit den drei Sehprofilen
von B erneut abgespielt. Alle sechs Antworten stimmen einschließlich
Zellzählungen und Transferzahlen mit den Erstmessungen überein. Je Ziel
gibt es genau vier Sehkontakte, zusammen 1.024 mit Gewichtssumme
165,69300 (Differenz unter 0,00001).

## Erste Entladungen im ursprünglichen Bild

Zeit ab Ende des letzten Hintergrundfensters in µs. Gezeigt sind
Membranpotenzial unmittelbar vor der Integration plus tatsächlich
eingetroffene Amplitude. Die Schwelle beträgt 1, die Refraktärzeit
war jeweils abgelaufen. Fett bedeutet Entladung mit Reset auf null.

| µs | Quelle → Ziel | Original B | Mittel je Ziel | globales Mittel |
|---:|:---|:---|:---|:---|
| 1.811 | 58 → 311 | **0,02526 + 1,05472** | 0,02526 + 0,75066 | 0,02526 + 0,13093 |
| 2.116 | 46 → 334 | 0,24101 + 0,49616 | 0,24101 + 0,60000 | 0,24101 + 0,12832 |
| 2.609 | 107 → 334 | **0,71435 + 0,66649** | **0,81566 + 0,60518** | 0,35546 + 0,12943 |

Bei Zelle 311 fehlen anfangs in allen drei Fällen 0,97474 zur Schwelle.
Die Gewichte 1,30345, 0,92768 und 0,16181 werden mit annähernd gleichem
Faktor 0,809 in ankommende Amplituden umgesetzt. Damit ist der Fall mit
gleichem Ausgangszustand aus der [mathematischen Analyse](https://github.com/SirGator/NERVA_Math/blob/main/research/validation/VisualBudget.md)
direkt beobachtbar. Der Faktor allein identifiziert keinen einzelnen
Freisetzungsmechanismus.

Bei Zelle 334 verändert der erste Eingang bereits den Zustand. Nach
493 µs fehlen beim Zielmittel nur 0,18434, beim globalen Mittel noch
0,64454. Setzt man rechnerisch nur die größere zweite Amplitude zum
globalen Vorpotenzial hinzu, ergibt sich 0,96065. Der umgekehrte Tausch
ergibt 0,94509. Erst **beide Beiträge zusammen** reichen in diesem
Vergleich. Die gekreuzten Summen sind Rechnungen an gemessenen Werten.
In der Originalbedingung hatte der Kern zu diesem Zeitpunkt bereits
gefeuert. Alle hier aufgeführten Eingänge an diesen Zellen stammen
aus nach dem Profilwechsel ausgesendeten visuellen Impulsen.

Beim Halbentausch feuert zuerst 319 nach 1.730 µs im Original und 334
nach 2.624 µs beim Zielmittel. Auch hier liegen beide gekreuzten Summen
unter 1. Global erreichen die jeweils 3.108 und 3.068 Integrationen
höchstens 0,60797 und 0,58825. Der Befund erklärt den Beginn der
Aktivität in **einem Bildpaar**. Er quantifiziert weder spätere
Rückkopplung noch die Erkennbarkeit der Bildhälften.

## Nachrechnung

Aus `research/` prüft die erste Zeile die [kompakten Messwerte](intrinsic-threshold.json.gz).
Die zweite erfordert die lokalen Archive, Pilotzustände und das ursprüngliche
Panel unter `target/intrinsic-peer/profiles`. Sie baut isoliert gegen
NERVA `4f2a8de` und vergleicht die Antworten erneut. Vollständige Ereignisse
liegen danach unter `target/intrinsic-threshold/observations.json.gz`.

```sh
python3 -B -m observatory.intrinsic_threshold
python3 -B -m observatory.intrinsic_threshold --build --collect ../../.nerva-runs/free01 target/intrinsic-pilot
```
