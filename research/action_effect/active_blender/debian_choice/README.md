# NERVA wählt Kameraschritte im Debian-Gast

**Der technische Versuch gelang. Der geforderte Verhaltensvorteil
blieb aus.** Alle 64 nativen Vorschläge führten über die emulierte
Tastatur zum quittierten Gastzustand und zurück zur nächsten neuronalen
Verarbeitung. Bei aktiver Plastizität wechselte das Bild 22-mal in
32 freien Schritten, bei eingefrorenen Gewichten viermal. Die
gleichverteilte Zufallswahl erreichte 24 Wechsel.

Die [fünf Kamerabilder](../debian/README.md) stammen aus Blender.
In jedem der sechs neuen Debian-Live-Gäste zeigte GTK die gerenderten
Ansichten an. Links und Rechts bewegen die Ansicht um eine Aufnahme.
Am jeweiligen Rand hat eine weitere gleichgerichtete Taste keine
sichtbare Wirkung. Der Versuch umfasst keine Steuerung des
Blender-Programms und keinen Nachweis von Tiefenwahrnehmung.

## Ablauf

Der [vorab festgelegte Versuch](PLAN.md) verwendet den nativen
Zweianschlussgraphen mit 6.543 Zellen und 604.430 Kontakten.
Die ersten 16 Bewegungen pendelten achtmal zwischen der Mitte
und einer einzigen Nachbaransicht. Dies waren tatsächlich ausgeführte
Tasten. Pro Ausgangsbild war nur eine Tastenrichtung im Vorlauf
enthalten. Anschließend traf derselbe Graph 16 Entscheidungen
ohne Rücksetzen, nachträgliche Tastenkorrektur oder vorgegebene Route.
Zufall erhielt denselben physischen Vorlauf und jeweils eine eigene
Folge von 16 Entscheidungen.

1. Der Host misst die tonischen Rezeptorimpulse aus dem vollständigen
   aktuellen RGB-Bild. Nur diese Impulse gehen an `propose`.
2. Der früheste native Motorentscheid bestimmt Links oder Rechts.
   Bei ausbleibender oder zeitlich unentschiedener Antwort wäre Warten
   möglich. Vor dem Tastendruck muss die gesamte Ansicht unverändert
   bleiben und zur freigegebenen Bildserie gehören.
3. Der Host prüft Druck, Loslassen, die Hardwarequittung im GTK-Gast
   und ein stabiles Folgebild. Ein zusätzlicher Bereitschaftsdialog
   schützt vor veralteten oder mehrfachen Tastaturquittungen.
4. Die bestätigte Motornummer und die am frischen Bildpaar gemessenen
   signierten Impulse gehen an `feedback`. Auch ein wirkungsloser
   Tastendruck erhält seine Motorkopie. Die später überprüfte Spur
   verwendet die tatsächlich eingegangenen Impulse. Der Graph erhält
   weder Kamerastufen und Bildprüfsummen noch Bewegungsziele.

Alle 192 Tasten einschließlich Vorlauf wurden bestätigt. Es gab
keinen Wartefall und keinen Abbruch. Die privaten RGB-Abzüge entsprachen
den dekodierten PNGs bytegenau. Sämtliche Rezeptorfolgen sowie alle
Antworten der vier nativen Sitzungen ließen sich aus den protokollierten
Eingaben exakt reproduzieren. Die beiden aktiven Graphen änderten
Gewichte während der freien Auswahl und im Vorlauf. Die eingefrorenen
Graphen blieben in beiden Phasen ohne Gewichtsänderungen.

## Freie Schritte

| Start | Bedingung | Links / Rechts | Bildwechsel / 16 | Ansichten | Neue gerichtete Übergänge | Randanschläge |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 95601 | aktiv | 11 / 5 | 11 | 3 | 3 | 5 |
| 95601 | eingefroren | 16 / 0 | 2 | 3 | 2 | 14 |
| 95601 | Zufall | 9 / 7 | 12 | 5 | 6 | 4 |
| 95602 | aktiv | 5 / 11 | 11 | 3 | 3 | 5 |
| 95602 | eingefroren | 0 / 16 | 2 | 3 | 2 | 14 |
| 95602 | Zufall | 5 / 11 | 12 | 3 | 4 | 4 |

Gezählt werden die unterschiedlichen Ansichten je freiem Verlauf
einschließlich der Mitte sowie die verschiedenen sichtbaren,
gerichteten Übergänge, die im Vorlauf noch fehlten.
[Einzelentscheidungen](results/steps.csv) ·
[Sitzungen](results/sessions.csv) ·
[Entscheidung](results/summary.json)

Die aktiven Netze wählten zunächst dieselbe Richtung wie ihre
eingefrorenen Kontrollen. Beide erreichten den gegenüber dem Vorlauf
neuen Rand und wechselten später mehrmals zwischen diesem Rand und
der benachbarten Ansicht. Sie kehrten nach dem ersten Schritt nie
in die Mitte zurück. In beiden Starts blieben die strengen Anforderungen
an Abdeckung, neue Übergänge und sichtbare Wirkung unerfüllt.

## Nachträgliche Diagnose

Bei der ersten freien Entscheidung sagte der jeweils gewählte
Anschluss alle 51 signierten Adressen seiner bisherigen Wirkung
voraus. Der wirkliche Schritt von der Mitte aus regte ebenfalls
51 Adressen an. Nur 32 davon stimmten überein. Bis zum Ende
aller 32 aktiven Entscheidungen blieb die vor dem Motorentscheid
vorhergesagte Adressmenge des Gewinners eine Teilmenge seiner
im Vorlauf erlebten Adressen. Keine der 22 sichtbaren Folgen wurde
dabei auf der Ebene der Adressmenge exakt vorhergesagt.

Beim ersten Verlassen des Rands in Schritt 21 lag in beiden Starts
keine Vorhersage des bisher bevorzugten Anschlusses vor. Dessen
Motorantwort erschien bei 35.001 µs, die der Gegenrichtung bei
19.081 µs. Das Abschalten des motorischen Hemmwegs und das Entfernen
des Vorgängers änderten in der nativen Kausalprobe weder diesen
Randwechsel noch die Wahl an den übrigen aufgezeichneten Zuständen.
Der reine Vorzeichentausch des Vorgängers kehrte die erste freie
Wahl beider Lernarme um. [Gepaarte native Kausaleingriffe](causal/README.md)

Die [Diagnose](diagnostic.py) zählt jede signierte Adresse höchstens
einmal und betrachtet nur Vorhersagen des gewählten Anschlusses
vor seinem Motorquorum. Der Vergleich von Adressmengen ignoriert
die genaue Impulszeit. Alle sechs Gäste nutzen dieselben Bilder.
Übungsrichtung und Netzstart ändern sich gemeinsam. Die beiden
Starts liefern keinen allgemeinen Nachweis für eine verbesserte
Explorationsfähigkeit.

In einer getrennten Auswertung der gespeicherten Vollbilder erkannte der
32×20-Bewegungspfad alle 50 sichtbaren Wechsel und blieb bei allen 46
Randanschlägen stumm. Diese wiederholten Ereignisse umfassen acht
unterschiedliche geordnete Bewegungspaare und zwei unveränderte Paare.
Das 32×20-Replay fand nach den ursprünglichen Motorentscheidungen statt.
[Neuronal berechnete Bewegung aus den physischen Aufnahmen](retina32/README.md)

## Prüfung und Wiederholung

Ab `NERVA_Modell/research` prüfen die folgenden Befehle die
[Archivdaten](results/observations.json.gz), ihre Zuordnung zu den
veröffentlichten Messungen und neun Fehler- und Regressionstests.
Das Archiv enthält Rezeptorfolgen, Quittungen und vollständige
Modellantworten. Bilddateien bleiben im privaten Labor.

```bash
m=action_effect.active_blender.debian_choice
python3 -B -m unittest "$m.test_live"
python3 -B -m "$m.verify" verify
python3 -B -m "$m.diagnostic"
```

Den [nativen Host](https://github.com/SirGator/NERVA_Modell/tree/bf030fbbcb9d91f125b99e190829f0f50b05f0cc/research/action_effect/affordance_native_opponent)
in einem separaten Checkout des angegebenen Commits bauen.
Der Modellvergleich benötigt weder Gast noch private Bilder.

```bash
host="$OPPONENT_REPO/research"
cargo build --offline --locked --release --target-dir "$host/target" \
    --manifest-path "$host/action_effect/affordance_native_opponent/Cargo.toml"
binary="$host/target/release/nerva-affordance-opponent"
python3 -B -m "$m.verify" verify --binary "$binary"
```

Mit dem ursprünglichen [Debian-Labor](../debian/README.md) und den
privaten Bildarchiven kommt die vollständige Pixelprüfung hinzu.

```bash
root=../../Messungen/LR-0090-I-active-vision
python3 -B -m "$m.verify" verify --private "$root/debian-choice" \
    --rendered "$root/rendered" --binary "$binary"
```

Für eine neue Serie eine separate Arbeitskopie ohne den bisherigen
Ergebnisordner dieser Teilstudie, das im Plan genannte Programm und
einen frischen privaten Pfad verwenden. Die sechs Gäste werden
nacheinander in maximal zwei parallelen Prozessen gestartet. Das
schreibgeschützte Live-ISO und die persönlichen Gastsysteme bleiben
unverändert.

```bash
lab="$root/debian-choice-repeat"
python3 -B -m "$m.live" --binary "$binary" --private "$lab" --rendered "$root/rendered"
python3 -B -m "$m.verify" write --binary "$binary" --private "$lab" --rendered "$root/rendered"
```
