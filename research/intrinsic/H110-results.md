# H110 · Die Vorführung verändert spätere eigene Tasten

[Vorabplan](H110.md) · [Berechnung](contrast.py) ·
[Sensorprüfung](H109-results.md) ·
[Lean](https://github.com/SirGator/NERVA_Math/blob/38e7a0bbf58aee233fe95fd5c442c1580746da5c/research/validation/CheckTerminalContrast.lean)

**Bei 4 von 16 Starts änderten allein die vorgeführten Buchstaben
die erste eigene Wahl.** In den Originalen und allen drei Gegenproben
begann keine dieser 16 Übungen mit dem passenden Buchstaben. Auch bei
festen Gewichten beeinflusste der frühere Bildinhalt spätere Wahlen.

## Was bis zur eigenen Handlung bestehen bleibt

Die Messung verwendet in jeder Bedingung die Episoden 0, 6, 12 und
18 aus [H105](H105-results.md) und [H108](H108.md), jeweils ab
gespeichertem Gruppenstart. Es sind vier Verläufe aus derselben
Initialisierung. Jede Zelle zählt zuerst eine andere Wahl im ersten
eigenen Fenster und dann eine andere Wahl **bis einschließlich** des
zehnten eigenen Fensters. Bei der ersten Abweichung endet der Vergleich.

| Nur in der Vorführung verdeckt | Alt, plastisch | Alt, fest | Neu, plastisch | Neu, fest | Gesamt von 16 |
|---|---:|---:|---:|---:|---:|
| Befehlsbuchstaben | 0 / 3 | 1 / 3 | 2 / 4 | 1 / 4 | **4 / 14** |
| Erste Ergebniszeile | 2 / 3 | 1 / 4 | 3 / 4 | 4 / 4 | **10 / 15** |
| Aufgabenzeile | 3 / 4 | 3 / 4 | 4 / 4 | 4 / 4 | **14 / 16** |

Alle Varianten sahen ab Freigabe wieder das gleiche unveränderte
Eingabebild und dieselbe eigene Tastenkopie. Der vorherige Bildschirm
und sein Zustand im Modell sind für die Folgewirkung entscheidend.
Die Gegenproben haben die Debian-VM nie gesteuert. Aufträge,
Ergebniszeilen und Befehle unterscheiden sich in Dauer, Größe,
Position und Kontrast. Aus der Rangfolge folgt keine gezielte
Aufmerksamkeit für die Aufgabe.

| Erste Eigenwahl bei sichtbarer bzw. verdeckter Eingabe | Übung ab 0 | Benötigt | Sichtbar | Verdeckt |
|---|---:|---:|---:|---:|
| Alt, fest | 18 | P | X | K |
| Neu, plastisch | 6 | P | H | S |
| Neu, plastisch | 18 | P | Z | N |
| Neu, fest | 6 | P | Pause | Eingabe |

Alle vier Fälle betreffen die längere Vorführung von `pwd`. Die
Prüfung wurde auf die Gesamtheit beider Befehle festgelegt. Eine
stärkere Wirkung dieses bestimmten Befehls ist eine nachträgliche
Beobachtung, die unabhängige Wiederholung erfordert.

## Ursache und Grenzen

* Bereits vor der Freigabe änderten sich in allen 48 Kontrasten
  mindestens einmal die regionalen Impulssummen, die Ankünfte an den
  Motoren und deren Impulszahlen. Die unterdrückte Entscheidung
  während der Vorführung änderte sich bei Buchstaben in 8 Fällen,
  bei der Ergebniszeile in 10 und bei der Aufgabe in 15.
* Beim ersten eigenen Bild waren die tatsächlichen Eingangsimpulse
  in 15/16, 16/16 und 16/16 Fällen verschieden. Das Bild war
  identisch. Frühere Ereignisse ändern die Restwartezeiten des
  Rezeptors. In **jedem** Fall einer anderen ersten Wahl bestand auch
  eine sensorische Differenz in diesem Fenster. Ein alleiniger
  Beitrag des rekurrenten Gedächtnisses ist damit nicht isoliert.
* Ausnahme mit gleichen Eingangsimpulsen im ersten eigenen Fenster
  war die Abdeckung der Buchstaben in der neuen festen Variante,
  Episode 12. Beide gaben zunächst Z aus. Im folgenden Fenster
  wählte das Original Z und die Vergleichsvariante eine Pause.
* Die Lean-Beispiele trennen ein kurzfristiges Gedächtnis ohne
  Gewichtsänderung und eine bloße Verzögerung im Rezeptor. Eine
  geänderte erste Taste erfordert bei gleichen aktuellen Bildern
  und Eingangskopien einen weitergetragenen Zustandsunterschied.
  Sie belegt keine dauerhafte Erinnerung.

## Reproduktion

Die vollständige Originalwiedergabe ist Voraussetzung. Aus
`NERVA_Modell/research` mit gemeinsamem Archiv `I`, H109-Daten in
`D` und leerem privatem Verzeichnis `Q`. Der Studienauswerter prüft
die Modell- und Startzustandsprüfsummen, den Bezug zur Sensorprüfung,
die Taktfolge und die bisherigen eigenen Handlungen. Alle
Modellprozesse blieben unter 78 MB residentem Speicher je Prozess.

```bash
umask 077
for phase in prior classic balance; do
    python3 -B -m intrinsic.contrast "$I" "$phase" "$D/$phase.json" "$Q/$phase.json"
done
```
