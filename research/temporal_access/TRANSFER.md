# LR-0075 · E09d · Bedingte Vorhersage an neuen Gewichten und Abständen

Die Nachrechnung der E09c-Abstandskurve motiviert eine zusätzliche
Prüfung. Das Modell aus NERVA_Math verwendet die vier **gemessenen
Endgewichte** eines neuen Lernlaufs. Vorherzusagen ist ausschließlich
die anschließende Trennung von zwei Reizfolgen. Der Lernverlauf und die
Endgewichte selbst sind keine Vorhersagen des Modells.

1. Exakt der E09c-Arm mit differenziellen Laufzeiten und gemeinsamem
   Zusatzpuls. Neue Gewichtsstarts 1201–1232, beide Lernreihenfolgen.
   Zuerst 64 Läufe ohne Diagnoseproben, nur Endgewichte als CSV an die
   mathematische Auswertung. Nichts aus der Prognose gelangt ins Netz.
2. Für jede Sitzung wird vor den Testläufen unabhängig berechnet, ob
   bei 1300 bzw. 2700 µs Abstand beide Richtungen allein den jeweils
   koinzidenznahen Ausgang aktivieren. Vorhersagedatei im Nachbarrepository
   unter `NERVA_Math/research/validation/E09d.csv`. Vor dem ersten Test
   jeweils die SHA-256 der Gewichtstabelle und der Prognosen festhalten.
3. Identisches Training erneut ausführen und prüfen, dass sämtliche
   vorangehenden Lern- und Ruhefenster übereinstimmen. Vier Diagnosezweige
   aus dem vollständigen Zustand nach der letzten Ruhe. Auswertung nur
   der aktiven Ausgangsmengen im jeweiligen 32-ms-Fenster. Falscher
   Ausgang, Stille oder beide Ausgänge bedeuten Misserfolg.
4. Kriterium für diese deterministische Prüfung ist exakte Übereinstimmung
   aller 128 Vorhersagen und mindestens je ein Erfolg und ein Ausfall
   pro Abstand. Alle Sitzungen einschließen. Keine Rundung der Gewichte
   vor Übergabe, keine nachträgliche Toleranz, keine Anpassung. Gleiches
   Gewicht in zwei Lernreihenfolgen zählt als ein Gewichtsstart.

Die Prüfung gilt für zwei neue Abstände in derselben Vier-Zellen-Geometrie.
Sie prüft keinen Transfer auf neue Graphen oder Bildfolgen.
