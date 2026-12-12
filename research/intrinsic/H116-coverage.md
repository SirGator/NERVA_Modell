# H116 · Wie viele Kopieempfänger erreichen alle Änderungskanäle?

**256 Empfänger pro Taste genügen im vorhandenen H114-Netz für
vollständigen direkten Zugang zu beiden Änderungsebenen.** Das ist
auch die Untergrenze. Jedes Feld umfasst pro Ebene 16 der 4.096
Positionen. Mit 128 Zellen fehlen selbst ohne Überlappungen mindestens
2.048. Die [Geometrieprüfung](pool_coverage.py) wählt vorhandene
Kernzellen ausschließlich nach deren festen Anschlüssen aus.

## Auswahl vor dem Einlesen der Messungen

Für Port k setzen wir q = k modulo 16. In jedem der 256 groben
4 × 4-Blöcke wählen wir genau eine Zelle, deren ON-Feld gegenüber
der Blockecke um (q modulo 4, ganzzahliger Quotient q / 4) versetzt
ist. Das zyklische Raster schließt am Bildrand. Die OFF-Ebene
verwendet entweder dieselbe Phase oder q XOR 10. Das verschiebt
sie gegenüber ON in beiden Achsen um jeweils zwei Felder nach
links oder rechts bzw. oben oder unten.

* Nach Ausschluss der 7.424 Motorquellen und der 3.712 bisherigen
  Kopieempfänger verbleiben 988.864 Zellen. Für gleiche Phasen
  kommen 62.022 infrage, für versetzte 61.752. Pro Block und Phase
  sind es vor der Auswahl 3–34 bzw. 4–32.
* Ein Matching ordnet die Blöcke den Regionen und Zellpolaritäten
  zu. Jeder Port erhält 32 Zellen je Region und je doppelt so viele
  erregende und hemmende Empfänger wie bisher. Die Kopie selbst
  bleibt ein positiver Eingang. Jede neue Tabelle enthält 7.424
  verschiedene Zielzellen, davon 1.488 mit hemmenden Ausgängen.
  Keine der drei Alternativen überschneidet sich mit den alten
  Empfängern oder Motorquellen. Verschiedene Alternativen dürfen
  dieselbe Zielzelle verwenden.
* Die unstrukturierte Kontrolle zieht ohne Zurücklegen aus denselben
  16 Gruppen aus Region und Polarität mit identischen Kontingenten.
  Es gibt keine Auswahl anhand der Aufgaben, Eingaben oder Treffer.

| Empfänger je Taste | Erreichte ON-Kanäle je Port | OFF | Helligkeit |
|---|---:|---:|---:|
| 128 bisher | 1.566–1.688 | 1.564–1.681 | 1.551–1.721 |
| 256 Zufall | 2.482–2.699 | 2.440–2.694 | 2.477–2.694 |
| 256 gleiche Phase | 4.096 | 4.096 | 3.064–3.196 |
| 256 versetzt | 4.096 | 4.096 | 3.023–3.177 |

Die Lean-Datei
[`CheckTerminalCoverage.lean`](https://github.com/SirGator/NERVA_Math/blob/main/research/validation/CheckTerminalCoverage.lean)
beweist unter `Research.TerminalCoverage` die Untergrenze
(`minimum`), eindeutige Abdeckung je Ebene (`exactly_once`) und die
Impulssumme vor Verstärkung (`per_port`). Die tatsächliche Existenz
passender IDs und die Überlappung beider Ebenen prüft Python.

## Gleiche 17 reale Bildfolgen wie in H114

Wir projizieren die [protokollierten Impulse](H114-actions.md) im
Mischarm auf die vier Tabellen. Eine Zeile zählt jeweils, ob eine
der Empfängerzellen der gedrückten Taste einen ON- oder OFF-Impuls
erhält. Die Kopie selbst liegt nur im ersten 10-ms-Takt vor.
Die Folgespalte umfasst alle 32 Takte einschließlich des ersten.
Für die drei neuen Tabellen bleibt dies ein rechnerischer Vergleich.

| Auswahl | Erster Takt | Ganzes Fenster | Erreichte Zellen im ersten Takt, je Handlung gezählt | Ankünfte im ersten Takt |
|---|---:|---:|---:|---:|
| Bisher | 6/17 | 7/17 | 7 | 16 |
| Zufall | 15/17 | 16/17 | 39 | 82 |
| Gleiche Phase | 17/17 | 17/17 | 22 | 58 |
| Versetzt | 17/17 | 17/17 | 23 | 58 |

Für eine zufällige Gruppe beträgt die erwartete Trefferzahl 12,83
bzw. 13,82. Dazu werden pro Handlung und Schicht die verfügbaren
Zellen N, erreichbaren Zellen M und gezogenen Zellen r gezählt.
Das Produkt von C(N−M,r) / C(N,r) über alle Schichten ist die
Wahrscheinlichkeit, keine erreichbare Zelle zu ziehen. Die Summe
der Gegenwahrscheinlichkeiten setzt keine unabhängigen Tastenfolgen
voraus. Allein `b` kommt achtmal vor.

**Auch die jeweils 28 anderen Ports erhalten in beiden vollständigen
Tabellen alle 58 Impulse im ersten Takt und alle 1.599 über die
Folgefenster.** Daher belegt 17/17 keinerlei Tastenpräferenz.
Die örtliche Verteilung innerhalb eines Ports kann sich unterscheiden.
Die ungegewichtete Summe ist für alle Ports identisch.

## Grenzen der Geometrie

H114 summiert ON und OFF positiv mit demselben Zellfaktor. Bei
gleicher Phase liegen alle 16 Positionen auf beiden Feldern der
jeweiligen Zelle. Eine Umkehr der Polarität bei gleicher Impulszahl
an derselben Position ist in dieser direkten Summe unsichtbar.
Bei versetzten Feldern teilen sich nur 2 × 2 = 4 Positionen
denselben Empfänger. Für 3.072 von 4.096 Orten je Port unterscheiden
sich die Empfänger je nach Richtung. Trotzdem erhalten über die
17 ersten Takte in der jeweils eigenen Gruppe bei beiden Konstruktionen
vier Zell-Handlungs-Paare Impulse beider Richtungen. Über alle 29
Gruppen zusammen sind es 112 bzw. 46.

Ein unsichtbarer oder unbewegter Cursor ohne Helligkeitsänderung
erzeugt selbst kein Änderungssignal. Auch eine im Raster wegfallende
Schriftänderung oder ein fehlender Rezeptorimpuls bleibt ohne
entsprechende Ankunft. Bei den beobachteten Buchstaben berührten alle
geänderten Felder die alte oder neue Cursorzelle. Bessere Abdeckung
trennt diese Beiträge nicht. Eine gemeinsame Ankunft garantiert
weder einen Zellimpuls noch einen Lerneffekt.

## Kosten einer möglichen Umverdrahtung

Beim Ersatz von 128 durch 256 Empfänger steigen die Kopiekontakte
um 29 × 128 = 3.712 auf 7.424. H114 hätte dann 52.014.848 logische
Kontakte. Die Million Kernzellen, ihre vier lokalen Gewichte pro
Zelle und die 29 Kopieneuronen bleiben gleich. Die [kompakte
Implementierung](pool_build.py) berechnet die bisherigen Ziele
arithmetisch. Eine feste ID-Tabelle für alle neuen Kontakte benötigt
29.696 Byte. Gegenüber einer ebenfalls expliziten Ursprungstabelle
sind das 14.848 Byte zusätzlich. Weitere dynamische Zellzustände
oder veränderbare Kopiegewichte wären für diese feste Zuordnung
entbehrlich. Bei gleichem Einzelgewicht 0,9 verdoppeln sich aber
Zustellungen und nominale Eingangssumme pro Kopie.

In einer Implementierung mit einem vollständigen
[`Synapse`-Objekt](https://github.com/SirGator/NERVA/blob/73c3e57c15924f7a71c0700c280e4bcb33578ba0/src/core/synapse.rs)
je Kontakt ergeben sich bei der im H114-Bau gemessenen Größe
von 200 Byte zusätzlich 742.400 Byte (725 KiB), ohne Indizes,
Allokationskosten und Ereignisspeicher. Dies ist eine Größenrechnung.
Hier wurde kein Netz verändert oder gestartet.

## Reproduktion

Aus `NERVA_Modell/research` mit H114 als `ARC`, den Geschwisterarchiven
`H108`, `setup-H107`, `setup-H114/actions.json` und freiem Zielordner.

```bash
python3 -B -m intrinsic.pool_coverage "$ARC" "$ARC/../setup-H116"
```

`coverage.json` enthält die SHA-256-Prüfsummen und alle 17 Vergleiche.
Alle Tabellen sind headerlos, Little-Endian-u32, zeilenweise in der
Portreihenfolge aus [terminal.rs](../examples/hundred/terminal.rs).
Werte sind nullbasierte Kern-IDs. `original.bin` enthält 29 × 128
IDs nach Region und lokalem Index. `random.bin` enthält 29 × 256
nach Region und darin zuerst erregend, dann hemmend, mit NumPy
2.5.5 und `default_rng(71)`. `aligned.bin` und `shifted.bin` enthalten
je 29 × 256 in Reihenfolge der groben Blöcke von links nach rechts
und oben nach unten.
