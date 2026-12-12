# H105 · Sichtbare Terminalvorführungen und eigene Tastendrücke

[Vorabplan](H105.md) · [Labor](terminal_study.py) · [Prüfung](terminal_audit.py) ·
[Gewichte](H105-weights.md) · [Tasten](terminal_ranks.py) · [Quellverteilung](H105-bias.md) ·
[Zeilentausch](terminal_intervention.py) · [Skalierung](H106.md)

**Kein richtiger Befehl in 36 Übungsphasen und 16 unabhängigen Tests.**
Schon vor der Übung reagierte die Wahl auf die Schrift. In keinem der 16 Tests war die erste eigene Taste für die
jeweilige Aufgabe richtig. Die lokale Plastizität veränderte die Entscheidungen. Ein Vorteil beim Lösen der
Aufträge war nicht erkennbar.

## Was im Gast geschah

Der Versuchsleiter stellte sechs gewöhnliche Dateien nacheinander unter
demselben Namen in getrennten Gastzuständen bereit. Er tippte den
jeweiligen Satz in Mousepad, speicherte mit Strg+S und wechselte zum
Terminal. Aufgabe und leere Eingabe waren bei der Übergabe bereits
sichtbar. Diese Studie prüft keine Navigation. Der isolierte Gast
hatte keinen Zugang zum Gesprächspartner. Die Versuchsleitung lud die
jeweilige Ansicht vor jeder Phase neu.

Das Labor führte in zwei der drei Bedingungen `ls` und `pwd` sichtbar
vor. Ein Beispiel aus der zweiten Übung mit Vorführung zeigt nach
`pwd` den Ordner `/home/user`. Bei der anschließenden Eigenaktivität
tippte NERVA `xfeksek`, drückte Eingabe, sah die Fehlermeldung
`command not found` und tippte `xz`. Kein Korrekturerfolg.
Die Sichtprüfung aller eigenen Eingabetasten ergab in der Übung
22 Fehlermeldungen und zwei leere Eingaben. In den Tests wurden
vier Zeilen abgeschickt, alle vier mit Fehlermeldung. Die übrigen
Tests endeten mit Text in der Eingabezeile.

## Vorführungen, Übungszeit und Kontrollen

Ein verbundenes Netz mit einer Million Kernzellen, 256 sensorischen
Zellen und 58 Motor- und Kopiezellen wurde aus demselben H103-Zustand
in drei Bedingungen fortgesetzt. Jeweils 6 144 Takte zu 10 ms,
eine Speicherung mit Wiederanlauf nach 3 072 Takten. Die Vorführungen
umfassten je Arm 42 externe Tasten in 72 Beobachtungsfenstern.
Währenddessen erreichten die Motorimpulse des Netzes den Gast nicht.
Eine Handlungskopie gab es nur für eigene gesendete Tasten.

| Bedingung | Eigene Fenster | Eigene Tasten | Tasten in den je letzten 10 Fenstern | Kernimpulse | Signale zwischen Regionen | Gewichtsänderungen |
|---|---:|---:|---:|---:|---:|---:|
| Freie Übung | 192 | 190 | 118 | 589 707 107 | 1 019 036 329 | 1 994 283 328 |
| Vorführung | 120 | 119 | 119 | 589 925 861 | 1 019 420 690 | 1 996 065 789 |
| Vorführung mit festen Gewichten | 120 | 119 | 119 | 587 875 076 | 1 015 876 501 | 0 |

Nur die letzten zehn Fenster je Episode hatten in allen Bedingungen
denselben leeren Terminalstart. Die freie Übung bot mehr eigene
Handlungen. Die Impuls- und Änderungszahlen umfassen auch das Zuschauen.
Wiederholte Änderungen derselben Verbindung zählen mehrfach.

Die beiden Bedingungen mit Vorführung hatten bis einschließlich
Fenster 57 exakt dieselben Sensorbilder, Eigenkopien und externen Tasten.
Erstmals verschieden waren die regionalen Impulszahlen in Takt 4,
die Motorankünfte in Takt 48 und die Motorimpulse in Takt 62.
Die unterschiedliche interne Wahl in Fenster 20 blieb während der
Vorführung gesperrt. In Fenster 57 tippte der plastische Zweig E und
der andere X. Insgesamt unterschieden sich 22 von 120 ausgeführten
Entscheidungen einschließlich Pausen. Nach der Trennung wirkten auch
die eigenen unterschiedlichen Eingaben auf den weiteren Verlauf.

## Wo die Ausgabe scheitert

Alle 29 Motoren feuerten in jedem der 432 eigenen Übungsfenster.
Nur 16 verschiedene Tasten wurden gesendet. Die Impulszahl allein
entschied 172-mal, der erste Impuls weitere 117-mal und der externe
Vergleich der Eingangsimpulse weitere 139-mal. Vier Gleichstände
führten zu Pausen. Dieser letzte Vergleich ist ein wesentlicher
externer Teil der Auswahl.

| Taste | Impulse | Mindestens geteilter erster Platz nach Impulszahl | Nach Zeitvergleich noch vorn | Gesendet |
|---|---:|---:|---:|---:|
| P | 2 643 | 6 | 4 | 0 |
| W | 1 984 | 0 | 0 | 0 |
| D | 2 503 | 5 | 4 | 0 |
| L | 2 935 | 39 | 26 | 13 |
| S | 3 065 | 58 | 45 | 26 |
| Eingabe | 3 076 | 61 | 35 | 24 |
| X | 3 369 | 169 | 103 | 82 |
| E | 3 302 | 143 | 88 | 62 |

Auch in den 128 Testfenstern erzeugten alle 29 Motoren Impulse.
P, W und D erreichten dabei nie die höchste Impulszahl. Das blockierte
`pwd` bereits bei der Auswahl der ersten Taste. Der Befund gilt für
diese Messung und belegt keine prinzipielle Unmöglichkeit. Gleiche
Kontaktzahlen garantieren keine gleichen tatsächlichen Ankünfte.

## Wirkt die Aufgabenzeile?

Alle vier neuen Sätze wurden pro Bedingung unabhängig vom selben
Zustand mit festen Gewichten geprüft. Die noch ausstehende eigene
Taste war vor der Übung leer, nach freier Übung Z, nach Vorführung
Leerzeichen und im festen Kontrollarm Z. Vergleiche zwischen diesen
Zweigen isolieren deshalb kein reines Gewichtsgedächtnis. Innerhalb
eines Paars stimmten Bilder außerhalb der Zeile und Eigenkopien bis
einschließlich der ersten unterschiedlichen Wahl exakt überein.

Die Tabelle zeigt das erste unterschiedliche Fenster ab eins.
Beim Zeilentausch erhält jede Aufnahme nur die Schrift des jeweils
anderen Satzes, bei der Leerprobe die leere Zeile aus der Einrichtung.
Alle übrigen Pixel bleiben original. Der Nachlauf endet mit der ersten
geänderten Ausgabe. Ab dort fehlt ein real beobachtetes Folgebild
für diese alternative Handlung.

| Ausgangspunkt | Tausch 2 ↔ 3 | Tausch 4 ↔ 5 | Leere Zeile statt 2 / 3 / 4 / 5 |
|---|---:|---:|---|
| Vor Übung | 3 | 3 | 1 / 1 / 1 / 1 |
| Frei | 3 | 2 | 8 / 3 / 2 / 2 |
| Vorführung | 2 | 5 | 2 / 2 / 2 / 2 |
| Vorführung mit festen Gewichten | 6 | 2 | 2 / 2 / 2 / 2 |

Alle 16 Tauschrichtungen lieferten an der Trennung die Wahl der
jeweiligen Gegenseite. Die beiden Sätze eines Paars unterschieden
sich unter anderem in Länge und Helligkeitsverteilung. Der Effekt
zeigt eine Reaktion auf die Bildzeile. Er belegt weder das Lesen
von Wörtern noch die Zuordnung zum richtigen Befehl.

Die im Plan enthaltene zufällige Umbenennung von Tasten ergibt für
jede beobachtete Übungs- und Testfolge Trefferwahrscheinlichkeit null.
Jede bewertete Folge hat schon eine unpassende Länge oder
Wiederholungsstruktur. Diese Kontrolle ist für die Unterscheidung von
Zufall und Lernen hier wenig aussagekräftig.

## Prüfung und Wiederholung

[Lean](https://github.com/SirGator/NERVA_Math/blob/4941c8304dca7f73e65c4985de6e4ad27ca2b72b/research/validation/CheckTerminalKeys.lean)
prüft die Kontaktgeometrie und Grenzen der Tastenwertung.
Die Vorprüfung gegen H103 ergab identische Messungen über 96 Takte
und 44 Millionen gleiche Bytes des gespeicherten Kerns. Die spätere
Wiedergabe reproduzierte 704 Fenster, 22 528 Takte und alle 22
gespeicherten Zwischen- und Endzustände einschließlich der Kontrollen.
Der Modellprozess benötigte in der Übung maximal 64 712 704 Byte RSS.
Diese Zahl enthält weder die Kamera noch den Linux-Gast.

Aus `NERVA_Modell/research` mit privatem H103-Archiv, einem
separaten isolierten Gast mit [sentenceReady](../observatory/FILECHOICE.md)
und einem neuen Verzeichnis H105 neben H103. Auf der ersten Plattenkopie brauchte die Einrichtung
über 210 Sekunden je Sicherung. Diese
technische Vorprobe wurde während der zweiten Sicherung beendet und
lokal erhalten. Die vollständige Einrichtung auf einer eigenen
RAM-Kopie brauchte 68,6 Sekunden. Für jede Bedingung gilt das gleiche
Gerät. Die Aufnahmen der Übung und der Tests umfassen 407,0 und
141,4 Sekunden einschließlich der dokumentierten Kamerawiederholungen.

```bash
umask 077
python3 -B -m intrinsic.terminal_desk "$GUEST" "$T/setup"
python3 -B -m intrinsic.terminal_build "$H" "$T"
python3 -B -m intrinsic.terminal_reference "$H" "$T"
for phase in train tests
do
  python3 -B -m intrinsic.terminal_study "$GUEST" "$T" "$phase"
  python3 -B -m intrinsic.terminal_audit "$T" "$phase"
done
python3 -B -m intrinsic.terminal_intervention "$T" "$D/control.json"
python3 -B -m intrinsic.terminal_ranks "$(dirname "$T")" > "$D/ranks.json"
python3 -B -m intrinsic.terminal_weights "$T" > "$D/weights.json"
```

Die Aufnahmen, Checkpoints, Bilddaten und Journale bleiben lokal.
