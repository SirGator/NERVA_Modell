# Vorabfestlegung · Alltagsanfragen auf Deutsch

Ziel ist die Auswahl einer von 60 Handlungsabsichten für kurze
deutsche Äußerungen. Die Ausführung einer Handlung bleibt gesperrt,
der Test liest ausschließlich die vorgeschlagene Kategorie.
Die Zahlen zur Größe, zur Länge, zu den Kennungen und zum Vorkommen
der Kategorien sind bekannt. Es gab noch keine Vorhersagen.

Wir verwenden die offiziellen deutschen Aufteilungen von
[MASSIVE](https://huggingface.co/datasets/AmazonScience/massive)
([FitzGerald et al.](https://arxiv.org/abs/2204.08582)). Die
anonymen Texte und Modelle bleiben im lokalen Messverzeichnis.
Das Lernsystem bekommt nur die Äußerung und im Unterricht die
später gemeldete Klasse. Kennungen, Domäne, Auszeichnungen von
Textteilen, annotierte Formulierungen und andere Sprachen sind
ausgeschlossen. Weitere neu erstellte Textvarianten müssen als
separate Tests erscheinen.

## Auswertung

* 11 514 Lern-, 2 033 Entwicklungs- und 2 974 Prüffälle.
  Auswertung auf allen offiziellen Prüffällen. Zusätzliche
  strenge Prüfung nur mit erster einzigartiger Äußerung je
  normalisierter Zeichenfolge, die weder im Lernen noch in der
  Entwicklung vorkommt. Normalisierung NFC, casefold und die
  Folge von Unicode-Wortgruppen ohne Unterstriche.
* Primär Anteil richtiger Kategorien unter allen offiziellen
  Prüffällen, daneben strenge Fälle und mittlere Trefferquote
  über tatsächlich vertretene Klassen. Fehlende Antworten
  zählen als Fehler. Wahl von Merkmalen, Parametern und
  Wiederholungen ausschließlich im Entwicklungssatz und vor
  Auswertung der Prüfung. Die Lernmenge bleibt unverändert.
  Eine getrennte Kontrolle vergleicht einfache Wortstatistiken
  und Zeichenmerkmale, motiviert durch
  [Joulin et al.](https://aclanthology.org/E17-2068/).
* Die ersten 512 strengen Prüffälle in Reihenfolge von
  SHA-256 über `12810:` plus Originalkennung bilden einen
  gemeinsamen Vergleich mit lokalem Qwen2.5-Coder 7B. Je einmal
  alle 60 Kategorienamen, einmal zusätzlich je Kategorie ein
  Lernbeispiel. Die erste Form ohne Beispiele und die zweite
  mit Beispielen werden beide berichtet. Die Beispiele stammen
  nur aus dem Lernen, per SHA-256 mit Präfix `12811:` unter
  Texten mit höchstens 80 Zeichen ausgewählt, sonst kürzester
  Text. Temperatur null, Start 71, höchstens 20 Ausgabetoken,
  CPU, keine Neuversuche wegen Formatfehlern. Exakte Kategorien
  nach Entfernen äußerer Leerzeichen und Kleinschreibung. Kein
  Abstimmen der Formulierung anhand von Testausgaben.
* Die Referenzausgaben werden vor der Auswertung versiegelt.
  Die Hauptmessung vergleicht die selbst trainierten Kontakte
  mit der Wortstatistik, getrennt davon beide Qwen-Aufträge auf
  der gemeinsamen Teilmenge. Gepaarte Intervalle mit 4 000
  Wiederziehungen ganzer Gruppen gleicher normalisierter Texte,
  Start 12812. Sie erfassen keine Unsicherheit über andere
  Trainingsmengen. Der Aufgabenvergleich ist durch verschieden
  viele Lernbeispiele, Vortraining und mögliche Korpusüberschneidung
  eingeschränkt. Keine Schlussfolgerung über freie Gesprächsfähigkeit.
* Gedächtnisbelegung nach neuen Korrekturen ist ein getrennter
  Eingriff. Keine Korrekturen, Nachfragen oder Testantworten
  vor dem Einfrieren der ersten Vorhersagen.
