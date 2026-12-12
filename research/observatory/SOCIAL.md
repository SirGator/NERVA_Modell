# Lernen mit und ohne Gesprächspartner in Debian 13

## Plan vor dem ersten neuronalen Versuch

Wir prüfen zunächst, ob sich die sichtbare Reaktion eines externen,
lokalen Sprachmodells in einen echten Lernversuch einbinden lässt. Kann
der anschließende Test einen Unterschied zwischen Übungsbedingungen
zeigen? Vier neue Starts mit Seed 71, identischen Modellparametern und
demselben Desktop-Snapshot. Die Lernphase ist freie Erkundung ohne
zu lösenden Auftrag. Es gibt weder Texteingang noch Bewertung am Netz.
Die beiden physischen Tasten A und D sind die einzigen Ausgänge dieses
Piloten. Die Erkundung bietet 64 Schritte mit mindestens 680 ms Abstand
und 50 ms Modellzeit je Schritt. Wie im [zweiten Tastaturversuch](DELAY.md)
verwenden wir 256 Kernzellen, 64² Helligkeitskanäle, Poisson-Eingang,
verteilte Projektionen, Anfangsfaktor 8/102 und lokale Ratenkorrektur.

| Bedingung | Fenster 1 bis 32 | Fenster 33 bis 64 |
|---|---|---|
| F | Frei schreiben | Frei schreiben |
| S | Frei schreiben mit statischer Bildtafel | Dieselbe Bildtafel |
| I | Bildtafel und lokaler Dialog | Dialog läuft weiter |
| M | Bildtafel und lokaler Dialog | Frei schreiben nach Abschaltung |

Ein externes F1, F2 oder F3 wählt das sichtbare Lernangebot vor Beginn.
In M verwendet die Versuchsleitung zuerst dieselbe F3-Ansicht wie in I.
Nach Fenster 32 wechselt sie mit F1 sichtbar zu einer leeren Seite und
trennt die Brücke. Dabei bleiben neuronaler Zustand und letzte Aktionskopie
erhalten. Alle Bedingungen haben dort eine etwa dreisekündige Pause.
Der Wechsel ändert auch Verlauf und Darstellung. Die Bildtafel zeigt
Buchstaben, Ziffern, Formen und Wörter. Alle vier Bedingungen zeigen die
eigenen Beiträge mit letztem Zeichen und Länge. Die App sendet im
Pilotmodus nach jeweils vier Zeichen automatisch. Sie bestätigt damit
keine richtige Antwort. Das Modell hat das Senden nicht selbst erlernt.

**Externe Hilfe.** Für kurze A/D-Folgen berechnet die Brücke aus der
sichtbaren Nachricht vier mögliche Beobachtungen. Qwen wählt eine aus.
Die Auswahl, der Wortlaut und etwaige Fehler werden protokolliert.
Diese Lernhilfe entstand nach einem Geräteversuch, in dem das kleine
Modell für die von der Versuchsleitung eingegebene Folge „aadd“ frei
eine unzutreffende Bedeutung erfand. Die freie Unterhaltung bleibt
für längere oder andere Texte verfügbar. Im Pilot haben die Tasten
keine semantische Bedeutung für NERVA. Weder Antworttexte noch
Mengenwerte werden als Ziel, Belohnung oder motorische Anweisung
an das Netzwerk weitergegeben.

### Prüfungen ohne Gesprächspartner

Zwei getrennte Verzweigungen pro Endzustand, insgesamt acht Versuche
in einer zweiten Debian-VM ohne Chat-Anwendung und ohne seriellen
Dialogkanal. Die Prüfung erhält keine früheren Gespräche. Der Operator
tippt in Mousepad über die GUI jeweils einen neuen Auftrag und speichert
ihn als `~/Desktop/Aufgabe.txt`. Die Datei bleibt in dieser frühen Phase
offen. Die in der Übung nicht vorgekommenen Sätze sind
„Type just the first letter of aim“ und „Type just the first letter of dim“.
Nur das Anfangszeichen des letzten Wortes ändert sich. Die beiden
Verzweigungen haben denselben plastischen Ausgangszustand einschließlich
der letzten ausstehenden Aktionskopie. Der externe Zeitfilter lässt
in Fenster 8, 16 und 24 eine Taste zu. Mindestabstand der Bilder 800 ms.

Primär zählt genau ein korrektes Zeichen im ganzen Lauf, sekundär die
erste Antwort im achten Fenster. Keine Antwort ist falsch. Wir berichten
alle acht Abläufe, auch bei Bildabweichungen, und vergleichen die ersten
acht Eingabebilder sowie die beiden Ziele innerhalb jeder Bedingung.
Wir vergleichen S−F, I−S und M−I. Zwei fast gleichlautende Aufträge und
ein Seed erlauben keine Aussage über allgemeinen Spracherwerb. Ein
Differenzsignal rechtfertigt weitere kontrollierte Studien. Insbesondere
fehlen für einen Nachweis des Nutzens echter Interaktion eine zeitgleich
abgespielte Gesprächskontrolle, weitere Seeds und neue Aufgabenfamilien.

### Zusatzkontrolle nach der ersten Auswertung, vor Wiederholung

Die ursprünglichen acht Tests ergaben null vollständige Antworten.
Für die erste Taste erreichte F zwei, S einen, I einen und M keinen
Treffer. Bei F mit „dim“ und M mit „aim“ war im Panel das Datum stehen
geblieben. Gegenüber den jeweiligen S-Bildern differierten in allen acht
Fenstern je 3.934 Pixel in [874, 1165) × [0, 26). Dieser Fehler der
externen Einrichtung betrifft genau die beiden scheinbaren Extremfälle.
Alle acht Originale bleiben im Bericht.

Wir wiederholen ausschließlich diese beiden Zellen ab den unveränderten
Übungszuständen. Die Versuchsleitung verlangt vor dem ersten Modellbild
vollständige RGB-Übereinstimmung mit dem Startbild des S-Laufs zum
gleichen Auftrag. Das Programm bricht andernfalls vor der Übergabe ab.
Kein Zuschneiden, kein Ersatzbild am Modell und keine Auswahl anhand
des Antwortverhaltens. Für jede Zelle zählt der erste erfolgreich
eingerichtete Lauf. Wir vergleichen die acht realen Modellbilder erneut.
Der Vergleich ist eine nachträgliche technische Kontrolle.

## Messungen vom 12. Dezember 2026

**Die Kommunikation funktioniert. In keiner der acht ursprünglichen
Dateiprüfungen schrieb NERVA genau das eine geforderte Zeichen.**
Der lokale Partner bekam kurze Buchstabenfolgen. Es wurden weder
eigenständig formulierte Fragen noch erworbene Rechenfähigkeiten
beobachtet.

| Übung | A | D | Ohne Taste | Vom Gast bestätigte Antworten | Davon mit späterem Sensorbild im Dialog | Impulse im Netz | Summe absoluter Gewichtsänderungen |
|---|---:|---:|---:|---:|---:|---:|---:|
| F | 25 | 38 | 1 | 0 | 0 | 996.407 | 428,776 |
| S | 25 | 38 | 1 | 0 | 0 | 992.763 | 427,505 |
| I | 35 | 28 | 1 | 15 | 15 | 980.621 | 427,073 |
| M | 35 | 29 | 0 | 8 | 7 | 993.749 | 428,361 |

Alle vier ersten Netzwerkbeschreibungen hatten dieselbe Prüfsumme.
In jeder Übung kamen 512 Verbindungen hinzu, keine wurde entfernt.
Die 64 Fenster entsprechen je 3,2 simulierten Sekunden. Der Zeitbedarf
mit Vorbereitung und Nachlauf lag bei 52,4 bis 52,8 Sekunden. Die
Kamera musste kein Bild wiederholen. Gewichtssummen, Wachstum und
Impulse messen Aktivität. Sie bewerten keine Wissensqualität.

In beiden Dialogen tippte das Netz zunächst D, D, D und A. Die erste
sichtbare externe Antwort lautete „Counting A and D gives 1 and 3.
1 + 3 = 4.“ Das Zählen und die Gleichung stammen aus der Brücke.
Insgesamt wählte Qwen 23-mal aus den extern berechneten Möglichkeiten,
ohne Ersatztext. Die [nachträgliche Prüfung](social_train.py) ordnet
jeden Beitrag vier echten Tastendrücken zu. Der Gast bestätigte jeweils
die Annahme der Antwort zur Anzeige. Die letzte Antwort in M traf
während der Pause ein, nach der letzten Beobachtung im Dialog. Eine
Bestätigung allein garantiert weder, dass ein bestimmtes Folgebild
die Antwort schon enthält, noch dass das Netz sie verstanden hat.

**Zeitlicher Störfaktor.** I und M sahen die ersten vier Bilder
pixelgleich. Im fünften Bild unterschieden sich bereits 6.798 Pixel im
Bereich des Sendeknopfs. Die erste Anzeigebestätigung traf in I nach
6,70 und in M nach 6,00 Sekunden ein. Im sechsten Eingabebild unterschieden
sich 45.953 Pixel im Nachrichtenbereich. Das siebte Bild war wieder
identisch, die siebte Taste bereits verschieden. Ein Effekt von M
gegenüber I lässt sich daher nicht allein dem Umschalten nach Schritt
32 zuschreiben. Der [Lean-Beweis](https://github.com/SirGator/NERVA_Math/blob/eb820de36a76fb3b4be5e3eb08f8e1e34d854947/research/validation/CheckSocialTransfer.lean)
zeigt unter anderem, dass bei identischem Start und identischer
zeitlicher Bildfolge auch eine passende Aufzeichnung denselben
Verlauf erzeugt. Er prüft das mathematische Schnittstellenmodell.
Die tatsächlichen Bilder und Gerätedaten sind empirische Prüfungen.

### Ergebnisse der acht ursprünglichen Tests

| Vorherige Übung | Tatsächliche Tasten bei „aim“ | Bei „dim“ | Erste Taste korrekt | Vollständig korrekt |
|---|---|---|---:|---:|
| F | A D A | D A A | 2/2 | 0/2 |
| S | D A A | D D D | 1/2 | 0/2 |
| I | D A D | D A D | 1/2 | 0/2 |
| M | D A A | A A D | 0/2 | 0/2 |

Alle zwölf Vergleiche zwischen Bedingungen und beide Worte innerhalb
jeder Bedingung sind in der [Prüfung](social_test.py) enthalten.
Bei S und I sind die Bilder für den gleichen Auftrag bis zur ersten
Freigabe identisch. Dort unterscheiden sich „aim“ und „dim“ jeweils in
genau 70 Pixeln des ersten Buchstabens. Beide Zustände beginnen in
beiden Aufgaben mit D. Der Unterschied I−S ist null, für die erste
Taste ebenso wie für die gesamte Antwort. Die primären Vergleiche
S−F und M−I sind ebenfalls null. Eine Rangfolge der Lernformen lässt
sich aus diesen wenigen Versuchen nicht ableiten.

### Betrieb und Datenschutz

[GTK-Anwendung](social/guest.py), [Gerätewahl](classroom.py) und
[Textbrücke](partner.py) sind externe Umgebung. Die unveränderte Live-ISO
bekommt nur im Klassenraum ein initramfs-Zusatzarchiv mit der App, der
Autostartdatei und einer Zugriffsregel für den virtio-Port. Das geprüfte
Startskript ist auf die verwendete Debian-13.8-Xfce-ISO abgestimmt.
Kein Gast hat eine Netzwerkkarte, eine Hostfreigabe oder Anmeldedaten.
Ein enges Textprotokoll trägt die Beiträge, Antworten und nummerierten
Empfangsbestätigungen. Die Brücke verwendet einen lokalen HTTP-Endpunkt
ohne Weiterleitungen, überträgt keinen Bildschirminhalt und hat keine
Schnittstelle zum Modellprozess, zum QMP-Gerät oder zu den neuronalen
Messwerten. Sie läuft als eigener Hostprozess unter demselben lokalen
Benutzer. Das ist keine zusätzliche Betriebssystem-Sandbox. Sie gibt
keine Werkzeuge an das Sprachmodell. Freie Antworten sind fehlbar.
Der Prüfcomputer besitzt weder App noch Dialoggerät. Präsenz und
Abwesenheit prüft die Versuchsleitung vor der Übergabe.

Die App lässt sich auch mit der Maus bedienen. Nach Ausschalten des
Vierer-Schalters sendet erst die Eingabetaste oder der Sendeknopf.
Bei einer getrennten, aufgenommenen **externen Bedienprobe** beantwortete
Qwen „What is a triangle?“ mit einer zutreffenden Beschreibung der drei
Seiten und Winkel. Bei „How many circles?“ fragte es nach Kontext.
NERVA war während dieser technischen Probe nicht angeschlossen. Der
freie Modus kann Begriffe besprechen, Fragen oder Versuche vorschlagen.
Wie zuverlässig die Antworten und ihre Anpassung an den Kenntnisstand
sind, ist offen. Der Partner erhält nur den aktuellen Beitrag und bis
zu vier bestätigte Gesprächspaare. Der derzeitige Pilot erlaubt NERVA
durch die A/D-Beschränkung keine allgemeinen Fragen.

Die privaten Ordner enthalten vollständige Aufnahmen, Anwendungsbeiträge,
Antwortmöglichkeiten, tatsächlich gesendete Nachrichten und
Bestätigungen. Das Observatorium zeigt im Tab **Dialog** den Stand zum
jeweiligen Eingabebild. Beim Zurückspulen bleiben spätere Nachrichten
verborgen. Der Nachlauf wird gesondert bezeichnet. Die Rohdaten der
Geräte, neuronalen Fenster, Verbindungsänderungen und der Kamera
verwenden dieselbe monotone Hostuhr in Mikrosekunden.

### Zusatzkontrolle mit angeglichenen Bildern

Bei F mit „dim“ stimmte der erste Start. Bei M mit „aim“ war der erste
Einrichtungsversuch wieder um 3.934 Pixel im Panel verschieden und wurde
vor der ersten Modellabfrage abgebrochen. Beim zweiten Start stimmte
das ganze Bild. Alle Fehlstarts und Filme bleiben lokal erhalten.

| Vergleich | F mit „dim“ | M mit „aim“ |
|---|---|---|
| Ursprüngliche Tasten | D A A | D A A |
| Nach erfolgreicher Bildprüfung | D D A | A A D |

In dieser Auswertung mit zwei ersetzten Zellen stimmten alle acht
Bilder vor der ersten Freigabe über alle Bedingungen für denselben
Auftrag pixelgenau überein. Innerhalb jedes Paares unterschieden sich
nur 70 Pixel im Rechteck [278, 287) × [86, 104). Die erste Taste traf
in F zweimal, in S, I und M jeweils einmal. Das sind zusammen fünf von
acht. Die vier gepaarten Anfangszustände erlauben keine Interpretation
als acht unabhängige Stichproben. Wieder gelang **keine einzige vollständige
Antwort**. Für den Dialog ist hier kein Vorteil gegenüber der Bildtafel
nachgewiesen. Die zwei Wiederholungen messen auch keine neue Lernzeit.

Im Nachlauf wurden alle vier Übungen sowie die acht Originaltests und
die beiden gültigen Zusatzkontrollen nochmals aus den aufgezeichneten
Bildfolgen berechnet. Der durchgängige Nachlauf und der Neustart nach
32 beziehungsweise sieben Fenstern reproduzierten für alle 14 Sitzungen
die neuronalen Messwerte bis auf die Laufzeit und denselben binären
Endzustand wie im Gastversuch.

### Reproduktion

Vorausgesetzt sind der [Aufbau des Labors](README.md#reproduktion),
GNU cpio, NumPy und ein eigenes lokales Ollama. Geprüft wurde Ollama
0.40.21 mit dem CPU-Modell `qwen2.5:0.5b`, Manifest v2
`a8b0c51577010a279d933d14c2a8ab4b268079d44c5c8830c0a93900f1827c67`.
Die Gewichte werden vorab auf dem Host beschafft. Bei der Messung
erfolgt nur lokale Inferenz. Die folgende Auswahl betrifft weder den
vorhandenen Systemdienst noch einen Cloud-Dienst. Shell-Beispiele
beginnen in `NERVA_Modell/research`. In allen Terminals dieselben
absoluten Pfade setzen. CLASS bezeichnet ein neues, separates Labor.
STATE enthält den normalen Testgast ohne Dialoggerät.

```bash
umask 077
export OUT="$PWD/../../Messungen/Beobachtung/versuch"
export STATE="$PWD/../../VM/debian13/beobachtung"
export CLASS="$PWD/../../VM/debian13/klassenraum"
export DISK="$PWD/../../VM/debian13/debian-live-13.8.0-amd64-xfce.iso"
export OLLAMA_HOST=127.0.0.1:19872 OLLAMA_MODELS="$OUT/Dialog/Modelle"
export OLLAMA_NO_CLOUD=1 CUDA_VISIBLE_DEVICES=-1 OLLAMA_NUM_PARALLEL=1
mkdir -p "$OUT/Dialog/Modelle"
cargo build --locked --release --example observe
export NERVA_OBSERVER_BINARY="$PWD/target/release/examples/observe"
# Jeweils in einem eigenen Terminal
ollama serve
bash observatory/guest.sh "$DISK" "$CLASS" --social
bash observatory/guest.sh "$DISK" "$STATE"
```

Wenn die lokalen Gewichte fehlen, einmalig vor dem Versuch auf dem Host
`ollama pull qwen2.5:0.5b` ausführen und die Version prüfen.
Nach dem vollständigen Start des Klassenraums muss die Willkommensseite
in 1280 × 800 sichtbar sein. In diesem Gast einmalig den Snapshot vor
der Moduswahl anlegen. Der Testgast verwendet seinen eigenen
`desktop`-Snapshot ohne laufende Anwendung wie in der Hauptanleitung.

```bash
python3 - <<'PY'
from observatory import instruction
from observatory.rig import session, Device, snapshot
from pathlib import Path
import os, time
with session(Path(os.environ["CLASS"])/"qmp.sock", timeout=900) as stream:
    dev = Device(stream, print)
    instruction.stationary_clock(dev)
    dev.move(32400,31900,"extern",True)
    time.sleep(.45)
    snapshot(stream, True, "desktop")
PY
set -e
for arm in free static interactive mixed;do
  name="social${arm}71"
  python3 -m observatory.live "$CLASS" "$OUT/$name" --name "$name" --social "$arm" \
    --partner-port 19872 --seed 71 --resolution 64 --cells 256 --keyboard ad --mode tap \
    --distributed --verify --steps 64 --delay 0.68 --motor-scale 0.0784313725490196 --rate-correction \
    > "$OUT/Dialog/$name.log" 2>&1 || { tail -28 "$OUT/Dialog/$name.log";exit 1; }
  tail -4 "$OUT/Dialog/$name.log"; if test -f "$OUT/$name/dialogue.jsonl";then tail -3 "$OUT/$name/dialogue.jsonl";fi
done
for arm in free static interactive mixed;do
  for word in aim dim; do
    name="blind${arm}${word}71"
    python3 -m observatory.live "$STATE" "$OUT/$name" --name "$name" \
      --task "Type just the first letter of $word" --fixed-clock --preopened \
      --carry-model "$OUT/social${arm}71" --mode tap --act-every 8 --steps 24 --delay 0.8 \
      >"$OUT/Dialog/$name.log" 2>&1 || { tail -30 "$OUT/Dialog/$name.log";exit 1; }
    python3 -m observatory.audit_task "$OUT/$name"
  done
done
python3 -m observatory.social_train "$OUT"/social{free,static,interactive,mixed}71 > "$OUT/Dialog/training.json"
python3 -m observatory.social_test "$OUT"/blind{free,static,interactive,mixed}{aim,dim}71 > "$OUT/Dialog/transfer.json"
```

Für die Zusatzprüfung die betroffenen beiden Aufrufe in neuen
Ausgabeordnern mit `--match-start "$OUT/blindstatic${word}71/start.png"`
wiederholen. Nur bei Abbruch vor der ersten Beobachtung neu einrichten.
In `social_test` die zweite und siebte Position durch diese Laufordner
ersetzen. Ein Neustarttest erfolgt pro Lauf in einem neuen Ordner mit
`python3 -m observatory.native_check "$lauf" "$ziel" --split 7`,
bei der Übung mit `--split 32`. Der Dialog wird bei diesem Nachlauf
nicht neu berechnet. Das Observatorium lässt sich nach dem Frontend-Build
mit `python3 -m observatory.serve "$OUT/socialinteractive71" --port 8791`
öffnen.

Alle 14 neuronalen Läufe verwendeten dasselbe archivierte Programm
mit SHA-256 `9404fa6aab31e721a02e1bacbbd68497e7cba6ef2e3a4536ab9d46791cfd817f`
aus NERVA_Modell b46ddfb und NERVA 6af3a0e. Die Erfassung der vier
Lernbedingungen wurde mit be2591a eingeführt, die Zusatzkontrolle mit
e339ee1. Der während der Messungen ausgecheckte Kernstand 7edd71b ist
gesondert im jeweiligen Manifest vermerkt. Die Auswertung nutzt die
gespeicherten Messungen. Eine neue Live-Wiederholung kann wegen der
Reaktionszeiten andere Erfahrungen erzeugen.

### Freier Versand mit vollständiger Tastatur

Für weitere Entwicklungssitzungen unterstützt der Lernraum auch das
vollständige physische Tastenlayout. Im folgenden Beispiel schaltet
die Versuchsleitung **vor der Übergabe** über den sichtbaren GTK-Schalter
den automatischen Versand aus. Dieser Einrichtungsschritt ist auf die
geprüfte 1280 × 800-Anordnung ausgelegt und wird aufgezeichnet. Danach
muss der Lernende selbst senden, etwa mit Enter oder per Maus. Er kann
auch den Fokus verlieren, die Betriebsart verändern oder das Fenster
schließen. Das vorab gewählte Angebot im Protokoll ist in diesem Modus
keine Garantie, dass es für die ganze Dauer sichtbar bleibt. Vor
Vergleichen den Film und die tatsächlichen Geräteereignisse prüfen.

```bash
python3 -m observatory.live "$CLASS" "$OUT/open" --social interactive \
  --partner-port 19872 --seed 72 --resolution 16 --cells 256 --keyboard full \
  --mode desktop-peak --distributed --verify --steps 10 --delay 0.6 --rate-correction
python3 -m observatory.live "$CLASS" "$OUT/continued" --social interactive \
  --partner-port 19872 --carry-model "$OUT/open" --mode desktop-peak --steps 10 --delay 0.6
```

Die Fortsetzung startet mit einer leeren Chatoberfläche und einem neuen
Partnerprozess. Sie erhält den neuronalen Zustand einschließlich der
letzten ausstehenden Aktionskopie. Der vorhandene externe Gerätefilter
`desktop-peak` ordnet den Ziffernblock der Maus zu und unterdrückt
mehrdeutige Modifikatortasten. Das System wählt die Zeichen selbst.
Im getrennten technischen Versuch blieben beide Chatprotokolle ohne
abgeschickte Nachricht. Auf dem Bildschirm erschienen einzelne Zeichen
und kein erkennbarer Fragesatz. Ein zusätzlicher Neustart nach fünf
Fenstern der zweiten Sitzung ergab denselben binären Endzustand. Diese
kurze Geräteprüfung mit anderer Sensorik und anderem Tastenlayout gehört
nicht zu den vier Vergleichsbedingungen.
