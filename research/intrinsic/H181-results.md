# H181 · Eine Grenze für jede längere Folge derselben Unterrichtsblöcke

[Bis 64 Blöcke](H180-results.md) · [Berechnung](panel_cone.py) · [Unabhängige Prüfung](panel_bound.py) · [Tests](test_panel_order.py) · [Lean zum Bereich](https://github.com/SirGator/NERVA_Math/blob/3baab908f5a92e25a6b7a80b5ab6c5e9d2240e4f/research/validation/CheckPanelDomain.lean) · [Lean zur Schranke](https://github.com/SirGator/NERVA_Math/blob/3baab908f5a92e25a6b7a80b5ab6c5e9d2240e4f/research/validation/CheckPanelCone.lean)

**Ab 65 Blöcken ist der lokale Strom für z bei sämtlichen zwölf
„Now“-Ansichten negativ, unabhängig von der Abfolge der beiden
Menüs im Unterricht.** Damit würde die Zelle selbst bei allen
sechs Kopieraufträgen die schnelle Abklingrate wählen.

Das Ergebnis setzt die festgehaltenen Übergänge aus [H177](H177-results.md)
und die unveränderte Auslese aus [H176](H176.md) voraus. Für jeden
Übergang gehen stets dieselben 48 Paare aus verzögertem Eingang
und aktueller Erregung ein. Wir erweitern ausschließlich die
mathematische Rechnung der lokalen Kontaktstatistik. Der echte
Laborbau endet bei 288 Beobachtungen. Die geprüften Ströme sind
die Ströme während der Vorlage. Weder ein neuer Gastversuch noch
eine Vorhersage des vollständigen Motorzustandes ist enthalten.

Zusammen mit der endlichen Zählung in H180 folgt eine Obergrenze
für **jede positive Blockzahl**. Pro Menü können höchstens sechs
der acht lokalen Raten passen. Bis 64 zeigt das die Auszählung.
Ab 65 können für z höchstens die beiden Warteaufträge passen.
Selbst vier passende Raten für p ergeben dann höchstens sechs
zusammen. Die Grenze wird bei „Programs“ schon nach zwei Blöcken
mit „Apps“ tatsächlich in der lokalen Rechnung erreicht.

## Vom Unterricht zu sechs Ecken

Für eine beliebige Menüfolge der Länge L ab 65 setzen wir

    α = Anzahl A / L
    ρ = Anzahl Übergänge AB / L
    t = 1 / L
    d = 1[Ende B] − 1[Anfang B].

Jeder Übergang AB benötigt links ein A und rechts ein B. Somit
liegt ρ zwischen null und min(α, 1−α). Der Wert t liegt zwischen
null und 1/65, den Grenzwert null schließen wir in die Rechnung
ein. Die durch L geteilten Anzahlen der vier Übergänge sind

    AA = α − ρ − t · 1[Ende A]        AB = ρ
    BA = ρ − d · t                   BB = 1 − α − ρ − t · 1[Anfang B].

Der erste Block einschließlich Vorgeschichte hat Gewicht t.
Wir behandeln jede der vier Kombinationen aus Anfang und Ende
getrennt. Damit sind die skalierten Größen n, X, Z und P
affine Funktionen derselben drei Variablen. n zählt die
Beobachtungen, X und Z summieren die Bildeingänge und Erregungen,
P summiert deren Produkte.

Zunächst verwendeten wir das gesamte Dreieck mit Ecken (0,0),
(1/2,1/2), (1,0) auf beiden Höhen. Bei Auftrag 50 blieben
28 der insgesamt 1 728 geordneten Schranken nichtnegativ.
Dadurch war die Prüfung für diese Zeile offen. Eine positive
obere Schranke belegt keinen positiven Strom.

Wir teilen deshalb die Grundfläche bei α = 1/2. Jede Hälfte
hat die Ecken (s,0), (1/2,1/2) und (1/2,0), links mit s = 0,
rechts mit s = 1. Mit u = min(α,1−α) lauten die drei Anteile
1−2u, 2ρ, 2(u−ρ). Die Anteile auf den beiden Höhen erhalten wir
durch Multiplikation mit 1−65t beziehungsweise 65t. Lean zeigt,
dass die sechs Anteile nichtnegativ sind, sich zu eins summieren
und für alle affinen Größen die Darstellung liefern. Einzelne
Ecken beschreiben keine ausführbaren Kurse. Sie bleiben Teil
des umfassenderen Prüfraums.

## Wie die Vorzeichen kontrolliert werden

Alle Eckwerte werden für die Ganzzahlrechnung mit 130 multipliziert.
Je Kontakt ist der Koeffizient C = nP − XZ. Für zwei Ecken i und j
berechnen wir

    Kᵢⱼ = nᵢPⱼ + nⱼPᵢ − XᵢZⱼ − XⱼZᵢ.

Gewichten wir die geordneten Paare mit den Produkten ihrer
Anteile und summieren, entsteht genau 2C. Für den Bildeingang q
ist Y = nq − X affin. Ist Y an allen sechs Ecken strikt positiv,
nehmen wir Kᵢⱼ, bei strikt negativem Y nehmen wir −Kᵢⱼ. Ist Y
überall null, ist der Beitrag null. In allen übrigen Fällen
verwenden wir den Betrag des Kreuzterms als obere Schranke.

Lean zeigt, dass strikt negative Summen dieser Schranken über
alle 4 096 Kontakte bei jedem Eckpaar einen negativen Gesamtstrom
garantieren. Die positive Skalierung erhält das Vorzeichen.
Die konkreten Eckwerte aus H176 haben wir separat mit zwei
Implementierungen geprüft. Die eine liest die Unterrichtsbilder
und berechnet lokale Paare. Die zweite verwendet Differenzen
zwischen gespeicherten Zuständen, eine eigene Bildkodierung und
unbeschränkte Ganzzahlen für die Zertifikate.

| Erstes und letztes Menü | Größte Schranke links | Größte Schranke rechts |
|---|---:|---:|
| A, A | −5 329 705 020 | −8 533 926 720 |
| A, B | −6 006 347 044 | −8 777 906 232 |
| B, A | −5 281 877 196 | −7 747 405 148 |
| B, B | −5 958 867 828 | −8 019 987 720 |

Die beiden Verfahren liefern für alle 2 016 Fälle mit i ≤ j
dieselben ganzzahligen Schranken. Die zweite Rechnung prüft auch
die vertauschten Eckpaare, insgesamt 3 456 Fälle. Die größte
Schranke tritt bei Aufgabe 50 auf. Dort tragen feststehende
Vorzeichen −29 717 325 594 bei. Die verbleibenden 796 Kontakte
dürften selbst mit zusammen +24 435 448 398 die Grenze null
nicht erreichen. Für „Programs“ allein ist die größte Schranke
−19 038 389 516. Das sind Skaleneinheiten der Schranken und
keine gemessenen Stromwerte aus der VM.

Die Grenze betrifft genau zwei Unterrichtsblöcke als wiederholbare
Vorlagen, feste Übergangspaare, einen Ausgangszustand und zwölf
konkrete Bilder. Andere Beispiele, andere Bildwechsel oder weiter
lernende Musterkontakte sind durch das Ergebnis nicht abgedeckt.
65 ist die Anschlussstelle an die endliche Zählung. Eine
Entwicklungsschwelle wurde damit nicht festgestellt.

## Nachrechnung

Aus `research` mit H176-Archiv D und neuem privatem Ausgabeordner OUT

```bash
export OPENBLAS_NUM_THREADS=1
python -B -m intrinsic.panel_cone "$D" "$OUT/cone.json"
python -B -m intrinsic.panel_bound "$D" "$OUT/integer.json"
python -B -m unittest intrinsic.test_panel_order
cd ../../NERVA_Math
for name in PanelOrder PanelDomain PanelCone
do
  lake env lean -j2 -DwarningAsError=true "research/validation/Check$name.lean"
done
```

| Lokales Ergebnis | SHA-256 |
|---|---|
| cone.json | `a231c840b4cb0fb819eb2d41dda133b017ee7caaf547d308b193dfbcf6ba0817` |
| integer.csv | `06b67f7f9b3cff4431982e14a4e8d5dccf26724e3105dcafbc3d0dd794bdcd23` |
