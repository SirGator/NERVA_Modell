# Eingefrorene Ergebnisse vor der unabhängigen Prüfung

* [Ausgangszustand](initial.json) mit einzelnen Reihen und Einzellisten.
* [Korrekturen](revised.json) aus demselben Ausgangszustand mit zwei
  Mengenwelten und zwei Scanrichtungen.
* [Kombination](extension.json) für mehrlagige Stapel und Bedingungen
  für alle sechs gerichteten Beziehungen.
* [Vermutung](law.json) über den Zusammenhang der Reihenformen.

Die ersten beiden Dateien werden mit den Befehlen aus dem [Labor](../README.md)
erzeugt, die weiteren mit diesen Aufrufen aus `NERVA_Modell/research`

```bash
python3 -m discovery.lab.combine "$out/revised.json" "$out/extension.json"
python3 -m discovery.lab.conjectures "$out/revised.json" "$out/law.json"
(cd "$out" && sha256sum -c "$OLDPWD/discovery/lab/frozen/SHA256SUMS")
```

Vor der Transferrunde wurde der gesamte Lernlauf unabhängig wiederholt.
Alle vier Dateien stimmen byteweise überein. Das Auswertungsprogramm
soll die Zufallsfolge aus den [vier Hashes](SHA256SUMS) ableiten.
Geprüft werden getrennt die Zahlenpaare bis 31 außerhalb des Trainings,
je 512 längere Listen und Stapelaufgaben, die 4.096 gerichteten Graphen
ohne Schleifen auf vier Knoten und die vorgeschlagenen Gleichungen.
Außerdem wird jeweils eine der tatsächlich verwendeten Teilregeln vor
der Kombinationsaufgabe entfernt.
