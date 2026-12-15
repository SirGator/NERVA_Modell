# LR-0078 · Kontrollierte Debian-Aufnahmen

Zwei Aufnahmereihen zeigen dieselben zwölf Tasten in sechs Paaren.
Die zweite Reihe ist ein zusätzlicher Darstellungstest für **bereits
gebildete Zustände**. In der stärksten Vergrößerung stimmt keines ihrer
zwölf RGB-Muster selbst nach Verschiebung mit einem Muster der geprüften
Archive aus LR-0071, LR-0073 und LR-0074 überein. Alle Buchstaben und
Ziffern selbst wurden im Labor schon früher gezeigt.

## Eingänge und Reihenfolge

[Erste Bank](results/bank.json.gz) · [Zusatzbank](results/novel.json.gz) ·
[Archivvergleich](results/overlap.csv) · [Vergleich nach Ansicht](results/novel_by_view.csv)

Beide gzip-Dateien enthalten je ein JSON-Objekt. Seine Schlüssel
`"81"` bis `"86"` kennzeichnen Aufnahmegruppen. In jeder Liste steht
zuerst X in den drei Darstellungen, dann Y in derselben Reihenfolge.
Das ergibt die Indizes (0, 3) für die jeweilige Basis, (1, 4) für die
Vergrößerung und (2, 5) für das verschobene Fenster.

| Gruppe | X | Y |
| --- | --- | --- |
| 81 | c | x |
| 82 | g | y |
| 83 | h | m |
| 84 | i | r |
| 85 | w | 0 |
| 86 | 1 | 9 |

Die Rollen X und Y sind äußere Versuchsbezeichnungen. Die Eingabepakete
haben nur die Felder `changes` und `compact` wie in LR-0074.
`changes` besteht aus geordneten Einträgen
`[y*1280+x,[ΔR,ΔG,ΔB]]` für alle veränderten Orte des 1280 × 800
großen RGB-Bildes. Differenzen haben ein Vorzeichen und beziehen sich
auf die jeweilige leere Anzeige mit identischer Cursorposition.
`compact` bleibt für den alten Vergleichsbeobachter verfügbar.
Die neuronale Projektion erhält die vollständigen Änderungen.
Die Tasten, Sollantworten und Messwerte gehören nicht in die Eingabe.

| Reihe | Ansicht | Fensterversatz in Pixeln | Zoom-Tastendrücke | Geänderte Orte pro Motiv | Summe über 12 |
| --- | --- | --- | ---: | ---: | ---: |
| Erste | Basis | (0, 0) | 0 | 38–79 | 704 |
| Erste | Zoom | (0, 0) | 1 | 47–112 | 916 |
| Erste | Bewegung | (−63, −32) | 0 | 38–79 | 704 |
| Zusatz | Basis | (−7, +11) | 2 | 58–144 | 1222 |
| Zusatz | Zoom | (−7, +11) | 3 | 92–198 | 1731 |
| Zusatz | Bewegung | (−70, −21) | 2 | 58–144 | 1222 |

Die Angaben beziehen sich auf den Fensterrahmen und die Zahl der
physischen Xfce-Zoomaktionen. Die tatsächlichen Glyphengrenzen sind in
[der ersten Prüfung](results/audit.csv) und [der Zusatzprüfung](results/novel_audit.csv)
pro Motiv mit inklusiven Randkoordinaten hinterlegt. In beiden Reihen
ist die Differenz zwischen Basis und Bewegung für jedes der zwölf
Motive eine exakte Translation um (−63, −32) mit unveränderten
Kanalwerten. Zoom verändert auch die aktive Adresszahl und den
Bildort des Zeichens. Ein isolierter Effekt der Schriftgröße lässt
sich daraus allein nicht bestimmen.

## Was ist an den Aufnahmen neu?

Jede Reihe wurde neu im Debian-Labor aufgenommen. Je Gruppe wurden
eigene Tasteneingaben, Rohbilder, Video und Zeitprotokoll erfasst.
Gemeinsame Vorlage, Terminal, feste Uhr, Schrift und Tastensätze
begrenzen die Unabhängigkeit. Pro Bildpaar wurde geprüft, ob es in
mindestens einem historischen Datensatz bereits vorkommt. Die Tabelle
enthält Treffer unter den jeweils 36 aktuellen Fällen.

| Archiv | Historische Paare | Erste Reihe, identisches Vollbildpaar / ΔRGB | Zusatz, identisches Vollbildpaar / ΔRGB | Zusatz, ΔRGB nach Translation |
| --- | ---: | ---: | ---: | ---: |
| LR-0071 Optik | 324 | 36 / 36 | 0 / 0 | 24 |
| LR-0073 ruhende, bewegte, kombinierte und Live-Reize | 290 | 27 / 27 | 0 / 0 | 18 |
| LR-0074 vier Debian-Familien | 144 | 0 / 0 | 0 / 0 | 0 |
| Erste LR-0078-Bank | 36 | — | 0 / 0 | 0 |

Für den letzten Vergleich werden ausschließlich im externen Prüfprogramm
die kleinsten x- und y-Koordinaten jeder Änderungsmenge abgezogen.
Die vorzeichenbehafteten RGB-Werte bleiben erhalten. Bei zweifachem
Zoom passen Basis und Bewegung der zweiten Reihe damit noch für 12/12
Motive zu LR-0071 und 9/12 zu LR-0073. Bei dreifachem Zoom sind es
jeweils 0/12. Diese Unterschiede gelten nur für die hier verglichenen
Archive. Der Test untersucht Änderungen der Darstellung bekannter
Zeichen. Eine semantische Erkennungsleistung ergibt sich aus der
Eingangsprüfung allein nicht.

## Technische Kontrolle

Die Aufnahme verwendete zwei frische temporäre Reflink-Kopien der
ruhenden Vorlage `VM/debian13/beobachtung-h277-ready`. Der Laborgast
lief mit KVM, `-nic none`, ohne Dialogkanal und auf eigenen lokalen
QMP-Sockets. Vor der ersten Aufzeichnung musste die leere Ansicht
pixelgenau zur freigegebenen Referenz von LR-0074 passen. Jede
Darstellung begann aus dem Snapshot `terminalH120x8`. Tasteneingaben
wurden nur dargestellt, keine Befehle ausgeführt. Die kurzlebigen
Kopien wurden nach dem Beenden der eigenen Gastprozesse entfernt.
Der dauerhafte Lernzustand und die übrigen laufenden Gäste blieben
unberührt.

Die native Kodierung `sensory_field encode` rekonstruiert aus jedem
Leerbild und der erzeugten Differenz das zweite Bild. Eine unabhängige
Prüfung hat für alle 72 Paare die vorzeichenbehaftete Differenz über
sämtliche Pixel und Kanäle erneut gebildet und die geordneten Einträge
verglichen. Das Wiederholen aus den archivierten PNG-Dateien ergab bei
allen 72 Paaren wieder dieselben Pakete. Die 10-Hz-Videos dienen der
Kontrolle. Das Netz erhält keine Videoframes oder Hostzeitstempel.
Simulierte Expositionszeiten und Fenster definiert der getrennte
Netzversuch.

Die Manifestdateien [erste Reihe](results/manifest.json) und
[Zusatzreihe](results/novel_manifest.json) enthalten Datei- und
Nutzdatenprüfsummen. [Erste Aufnahmebelege](results/evidence.json.gz)
und [Zusatzbelege](results/novel_evidence.json.gz) koppeln die
Vollbildhashes an Tastenreihenfolge und tatsächliche Ansichten.
[history.json.gz](results/history.json.gz) enthält die passenden
LR-0071-Bildpaare, [previous.json.gz](results/previous.json.gz) je
Archiv die Prüfsummen von Leerbild, Zeichenbild, Änderung und
verschiebungsbereinigter Änderung. Vollständige Rohbilder, lokale
Aktionen und Video bleiben außerhalb des Repositories.

## Wiederholung

Ab `NERVA_Modell/research` mit der vorhandenen Python-Umgebung aus
LR-0074. Die erste Prüfung benötigt nur die eingecheckten Daten und
keine laufende VM. Mit lokalem Roharchiv wiederholt die zweite Prüfung
zusätzlich die Kodierung und den direkten RGB-Vergleich.

```bash
PYTHON=python3 bash selective_vm/verify.sh
D="$(realpath ../../Messungen/Beobachtung/20261212/DebianEntwicklung/Selectivity-VM)"
PYTHON=python3 bash selective_vm/verify.sh --raw "$D"
```

Für physisch neue Aufnahmen werden zusätzlich das private Offline-Labor
mit der ruhenden H277-Vorlage, ein Dateisystem mit Reflinks, QEMU/KVM,
FFmpeg und die vorhandene lokale Debian-Live-ISO benötigt.
Nur ein neuer Ausgabeordner wird akzeptiert. Der ursprüngliche
Archivvergleich lässt sich bei lokalem Zugriff auf die alten Journale
mit `python3 -m selective_vm.history NEUE_DATEI.json.gz` neu erzeugen.

```bash
set -e
umask 077
export PYTHONDONTWRITEBYTECODE=1
D="$(realpath ../../Messungen/Beobachtung/20261212/DebianEntwicklung)/Selectivity-VM-neu"
mkdir "$D"
cargo build --offline --locked --release --example sensory_field
python3 -m selective_vm.capture "$D/first"
python3 -m selective_vm.extract "$D/first" "$D/results"
python3 -m selective_vm.novel "$D/novel"
python3 -m selective_vm.supplement "$D/novel" "$D/results"
```

Die Zusatzprüfung verwendet die eingangs festgeschriebene erste
Bank als Vergleichsreferenz. Bei einem neuen Durchlauf ändern sich
Zeitprotokolle und Video-Prüfsummen zwangsläufig.
