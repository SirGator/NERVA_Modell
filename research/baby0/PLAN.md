# Baby-0 · Technischer Aufbau und Abnahmekriterien

Die Entwicklungsprobe verwendet Netzseed 86000 und Rezeptorseed 8600.
Sie steht außerhalb der unabhängigen Vergleiche. Ziel sind ein echter
abgeschirmter Debian-Xfce-Desktop, überprüfbare Aktionsgrenzen und die
gemeinsame Wiederaufnahme des Gasts mit NDM-1. Die Oberfläche kennt den
Modellprozess nicht. Geplante Wissenschaftsarme sind joint, frozen und
random. Ein 24-Stunden-Äquivalent im Modell umfasst 864.000 Takte
zu je 100 ms. Die Wanduhr läuft unabhängig davon.

* Bildschirm und Antwort in jedem Modellschritt. An den Prozess gehen
  ausschließlich Größe und lokaler Pfad des Rohbilds. Status über
  Kachelbetätigung oder Bedienfortschritt ist nur Diagnose.
* Ausgegebene Befehle, Bildschirmwechsel, Randbegrenzung,
  Neuronenaktivität und erstmals tatsächlich betätigte Kacheln zählen.
  Eine Bewegung auf ein Feld zählt nicht als Benutzung.
* Bei einem Gerätefehler oder einer nicht bestätigten Tasteneingabe
  Versuch abbrechen und nur ab der letzten bestätigten Kopie fortsetzen.
  Keine Ersatzhandlung wählen.
* Alle 6000 Takte und beim geordneten Ende Modell- und Gastzustand
  gemeinsam sichern. Beim Wiederstart Integrität der Daten einschließlich
  der zuletzt sichtbaren Oberfläche kontrollieren.
* Pausen und manuelle Übernahme nur zwischen vollständigen Schritten.
  Nach äußerem Eingriff die beabsichtigte motorische Kopie entfernen.
  Bedienereingriffe separat protokollieren. Kein Nutzungszuwachs des
  Modells durch eine manuell aufgerufene Funktion.
* Das Erreichen zusätzlicher Funktionen kann durch zufällige Bedienung
  entstehen. Daraus allein folgen weder Erwerb noch Verständnis.
