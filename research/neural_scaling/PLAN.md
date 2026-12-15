# NSCRD · LR-0074 · Plan A–B vom 15.12.2026

[Abhängigkeitskarte](DEPENDENCIES.md) und unveränderte Referenz zuerst.
Die Spezifikation ist ein Forschungsprogramm. E00 muss für CPU auf dem
Stand von LR-0073 alle Tabellen einschließlich der Episoden und der
Doppelreize exakt reproduzieren. Jede Abweichung wird vor Nutzung geprüft.

## Pilot und technische Grenzen

* Rasterfaktor p in 1, 2, 4 und 8 multipliziert 160 × 100 auf beiden
  Achsen. Gleiche 32 RGB-Orte in allen Bildern einer Serie, wahlweise als
  p × p Blöcke. Identische Formen pro Quelle. Erste Teilmatrix
  (p,N) = (1,256), (1,512), (2,512), (4,512), (4,1024), (8,1024),
  (8,2048). Fixe 16 Eingänge je Zelle, 64 Zielzellen, gleiche Ausdehnung.
  N = 768 und 3072 bleiben für Vorhersagen gesperrt.
* Kalibrierung mit den Quellen 11–13 und eigenen Netzstarts. Pro Bauart
  eine Dosis anhand des 16. Stroms bei 64 Zielen. Die externe
  Auswertung stellt während des Lernens keine Rückmeldungen bereit.
* Pilot mit Netzstarts 101–106 und Quellen 21,22. Vergleich von
  Aktivitätsmengen und 1, 2, 4, 8 Zeitabschnitten aus denselben
  Spikefolgen. Primär vier Abschnitte über die ersten zwölf Millisekunden
  ab Bild. Striktes Kosinusmaximum, Stille und Gleichstände sind falsch.
  Sechs Alternativen, vier gepaarte und zwei neue. Kein visuelles
  Vergleichsmuster darf vor der Messung als Ziel an das Netz gelangen.
* Die Paare mit der größten und kleinsten mittleren Übertragung erhalten
  zusätzliche Lern-, Layout- und Aktivitätskontrollen. Eine festgelegte
  Gleichstandsregel wählt in der Reihenfolge des Plans. Für die
  Anpassung der Aktivität zählt die Summe der Absolutabweichungen
  von Stille, Sättigung und mittlerem Aktivitätsanteil auf gesonderten
  Kalibrierläufen. Natürliche Kontrollen bleiben separat erhalten.
* Technische Grenze für einen Einzellauf 90 s und 2 GiB virtueller
  Adressraum. Zuerst 256 bis 2048 Zellen. Bei fehlerfreier Wiederholung
  und mindestens vierfacher Reserve gegen beide Grenzen werden 3072
  und 4096 freigegeben. Keine automatische Freigabe für Großversuche.
  Ressourcenabbrüche werden mit Parametern dokumentiert.
* Alle Vergleiche vor Festlegung der Bestätigungsregeln sind explorativ.
  Neue Bestätigungsquellen und die frischen Debian-Bildserien werden erst
  nach Verschluss der Auswertung gemessen. Keine Optimierung der Fenster
  anhand der späteren Testbilder. Reihenfolge und Ursache der Erweiterungen
  kommen in die folgenden Protokolle.
