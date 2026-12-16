# Baby-0 · Gesicherte erste Stunde

Die private Referenz enthält die 36.000 abgeschlossenen Schritte eines
einzigen fortlaufenden Gasts mit NDM-1 im Modus `joint`, Netzseed 86010
und Sensorseed 8610. Sie umfasst genau 3.600 s Modellzeit und sechs
Sicherungspunkte. Die [Auswertung in Sechstausenderblöcken](blocks.csv)
ist explorativ. Ein zweiter Messpunkt bei 864.000 Schritten ist
vorgesehen. Ein Abschluss des Langlaufs ist hier noch nicht belegt.

## Beobachtungen

* 10.358 von 18.961 Bewegungsbefehlen wurden vollständig am Rand
  begrenzt. Nach 932 von 10.358 solchen Befehlen folgte unmittelbar
  dieselbe Richtung, gegenüber 290 von 8.603 nach tatsächlich
  verschobenem Sollpunkt. Position, Richtung, Häufigkeit und
  Vorgeschichte variieren gemeinsam. Das ist kein isolierter Einfluss
  der Randbegrenzung.
* Bei 8.750 von 36.000 Schritten änderte sich das folgende Bild.
  Die ersten 6.000 Schritte lieferten 153 verschiedene Folgebilder.
  Danach kamen vier neue hinzu, in den letzten 18.000 keines.
  Das Maß vergleicht exakte RGB-Hashes und erkennt keine Bedeutung.
* Die erste Auslösung betraf das Bilderbuch in Schritt 2, die lokale
  Post in Schritt 21 und Speichern in Schritt 62. Von 8.048
  bestätigten Schreibvorgängen gingen nur 41 mit einem anderen
  Folgebild einher. Auch nach 21 vollständig blockierten Bewegungen
  änderte sich das Bild. Zeitliche Nachbarschaft allein identifiziert
  keine Wirkung.
* 174 neue Kontakte entstanden im ersten Block. An allen sechs
  Blockenden lagen 16.222 Kontakte vor. Die 5.304.885 protokollierten
  Gewichtsereignisse beweisen keinen anhaltenden Erwerb weiterer
  Bedienfähigkeiten.

Die Spalten `new` und `distinct` zählen erstmals im gesamten Lauf
sichtbare bzw. innerhalb eines Blocks verschiedene Folgebilder.
`writes_visible` zählt Schreibereignisse mit zeitlich folgendem
Bildwechsel. `after_blocked` und `after_moved` zählen die verfügbaren
Folgeschritte. `repeat_blocked` und `repeat_moved` zählen daraus
Richtungswiederholungen. Bei einem Blockwechsel gilt der Block der
zweiten Handlung. Weder Bedienhäufigkeit noch Aktivität wird an das
Modell übermittelt.

## Private Daten

`Messungen/Baby-0-Referenz/36000` liegt außerhalb der Repositories.
Der Archivordner enthält die passende NDM-1-Binärdatei, die unveränderte
Konfiguration, den aktiven Zeiger, Slot b mit Gastzustand, Modell,
Bildschirm und Paar-Metadaten sowie das bestätigte Journalpräfix von
23.804.292 Bytes und das Ergebnis von [baby0.audit](../baby0/audit.py).
Die Integritätsprüfung liest den vollständigen lokalen Stand. Sie
prüft keine erneute physische Wiederaufnahme. Der Verweis auf die
geprüfte Debian-ISO bleibt Teil der Umgebung. Das Archiv selbst wird
nicht als Fortsetzungsverzeichnis benutzt.

Der Kopierer öffnet den veröffentlichten Zeiger und hält die
Dateideskriptoren dieser Generation fest. Bei einer Rotation bleiben
bereits geöffnete Dateien lesbar. Ein Wechsel während des Öffnens führt
bei abweichendem Paar oder Hash zum Abbruch. Das Journal endet am
angegebenen Byteoffset. Erst nach positivem Audit und Synchronisierung
wird der unabhängige Ordner atomar unter der Schrittzahl sichtbar.
Vorhandene Referenzen bleiben unangetastet.

## Reproduktion

Ab `NERVA_Modell/research` im Offline-Labor. Die Tests benötigen
keinen Gast. Die zweite Prüfung vergleicht das existierende private
Archiv mit der veröffentlichten Aggregation.

```bash
export PYTHONDONTWRITEBYTECODE=1
D="$(realpath ../../Messungen/Baby-0/desktop/joint)"
R="$(realpath ../../Messungen/Baby-0-Referenz)"
python3 -m unittest -v baby_reference.test_archive
python3 -m baby_reference.summary "$R/36000" --check baby_reference/blocks.csv
```

Der einmalige Kopierbefehl
`python3 -m baby_reference.archive "$D" "$R" 36000` ist für den
Zeitpunkt gedacht, an dem genau diese Generation als aktuell
veröffentlicht ist. Eine anderslautende Generation wird abgelehnt.

Der separate lokale Benutzerdienst
`nerva-baby0-lr0087-reference.service` liest etwa alle 20 s die
Sitzungskennung, den aktiven Zeiger und den Inhaber der exklusiven
Dateisperre aus dem Linux-Prozessdateisystem. Er nimmt selbst
keine Sperre am Gast. Bei Sitzungswechsel, Ende oder Verlust des
schreibenden Prozesses vor Zielerreichung endet er. Bei erreichtem
Ziel prüft er das frühere Journalpräfix und erstellt genau einmal
`$R/864000` mit demselben Kopier- und Auditverfahren. Status und
letzter beobachteter Speicherpunkt stehen in `$R/watch.json`.
Der Status `archived` setzt ein erfolgreiches Audit voraus. Bei
einem technischen Fehler zusätzlich den Dienststatus prüfen.

```bash
cat "$R/watch.json"
systemctl --user status nerva-baby0-lr0087-reference.service
```

Einmaliger Start des Wächters nach Vorliegen der ersten Referenz
mit `bash baby_reference/start_watch.sh "$D" "$R"`. Ein neuer
Wächter nach Unterbrechung wird nicht automatisch angelegt.
Die Dienste verwenden weder Gaststeuerung noch einen Modellkanal.
