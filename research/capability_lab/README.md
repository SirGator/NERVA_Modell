# NERVA · Welche Fähigkeiten hängen von welcher Voraussetzung ab?

**In einem Netz mit 322 Zellen stieg der Anteil richtiger alter
Antworten nach neuem Unterricht von 49,71 auf 63,09 Prozent, als
zwei Merkmale gemeinsam wirken konnten.** Bei gleicher Schaltung
und adaptiver Lernregel waren es 77,69 Prozent. Die erste Korrektur
einer alten Zuordnung gelang damit deutlich seltener. Eine
stabilere Verbindung hat einen Preis.

[Programm für 20 Fähigkeiten](PROGRAMM.md) ·
[Resultate und Grenzen](RESULTS.md) ·
[Alle Läufe wiederholen](REPRODUCE.md)

## Ausprobieren

Ab dem gemeinsamen Projektordner, mit den lokalen Messpaketen.

```bash
./Messungen/Lernspeicher/lernlabor.sh --reiz 12
./Messungen/Lernspeicher/lernlabor.sh --reiz 12 --ausgabe summe --ohne-satz
./Messungen/Lernspeicher/lernlabor.sh --reiz 1 --json
./Messungen/Lernspeicher/schreiben.sh --details
```

Der erste Aufruf erzeugt zwei frische Netze. Es gibt je 32
unbeschriftete Paare und danach 128 Kombinationen mit je zwei
zeitlich angeordneten Lehrerimpulsen pro Ausgangspaar. Zwei
Ausgabebits wählen je aus zwei Namen und zwei Jahreszahlen.
Die Personen und Ereignisse sind erfunden. Der separate
[Satzschreiber](../answer_memory/README.md) erhält die beiden
gewählten Werte und die Fragen. Bei den voreingestellten Losen
entstand für Reiz 12 der Satz „Die Feuerwache in Brunnfeld wurde
1967 von Fiona Amsel gesichert.“ Die Person entspricht einer
abweichenden Lehrantwort. Das Programm zeigt auch das Ziel,
falls der Unterricht an dieser Stelle falsch war.

Reize 0 bis 255 bezeichnen ein Gitter aus 16 Objekten und 16 Orten.
Die Verknüpfung zwischen Zellen und den dafür verwendeten Wörtern
ist vorgegeben. `--startwert` ändert die Welt, `--ausgabe` wählt
`unten`, `oben`, `summe`, `hemmung` oder `getrennt` für
abgetrennte Hemmung. Mit `--ohne-satz` werden keine Sprachgewichte
geladen. Die Programme senden keine Tastendrücke und starten keinen Gast.

## Was tatsächlich lernt

* [Kapazität](../examples/fast_memory/capacity.rs) variiert
  vorgegebene Verbindungen. Nur die Ausgänge lernen. Die
  adaptive Variante verwendet dieselbe lokale Vorgeschichte wie
  [plastic.rs](../examples/fast_memory/plastic.rs).
* [Hierarchie](../examples/fast_memory/hierarchy.rs) startet
  beide inneren Stufen mit schweigenden Kontakten. Welche Zelle
  welches Paar speichert, entsteht aus den ankommenden Impulsen,
  der Konkurrenz innerhalb der Gruppe und der Paarplastizität.
* [Auswahl](../examples/fast_memory/relay.rs) verbindet die
  gemessenen Potenziale über sieben weitere Zellen. Die
  hemmende Schaltung ist vorgegeben und erhält keine Zielwerte.
  Eine Aufzeichnung trennt diese Messung vom Lernlauf.

Alle Lernversuche laufen über `nerva::runtime::Simulation`. Das
rückgekoppelte große Ringmodell bleibt unverändert. Zwischen den
Reihen werden keine gelernten Zustände übertragen. Der erzeugte
Satz liefert keinen Nachweis für das eigenständige Erlernen von
Sprache aus den vier Reizkanälen.
