# Erreicht das lokale Lernsignal die Kontakte im VGA-Gast?

Ein erster Lauf im [regulären Modell](../../Modell/README.md)
erzeugte 1.754 Kernimpulse, 1.272 Motorimpulse und in allen
40 Fenstern eine Tastenausgabe. Im letzten Fenster waren noch
313 chemische Impulse aktiv. Das Protokoll meldete über die
gesamte Sitzung null Gewichtsänderungen. Die Bildpunkte blieben
nach dem Tastaturtest in allen 40 Fenstern gleich.

Es war Start 42 mit hippocampalem Profil, vier gleich großen
Teilen und vier Zellgruppen je Teil. Wir verwendeten die feste
Topologie, die voreingestellte Auflösung von 64 mal 64 und die
automatische Regel. Rückmeldung und Homöostase waren an. Der
[Versuch zur Bildpause](visual_rules.md) verwendete andere
Bilder und eine andere Kodierung. In einem
[früheren Präzisionsversuch](../PRECISION_RESULTS_20261110.md)
waren manche einzelnen Beiträge zu klein für eine sofortige
Änderung des Gewichts.

## Geplanter Vergleich auf demselben Start

Wir prüfen denselben kurzen Verlauf auf einer eigenen VGA-
Testdiskette in QEMU. Die Diskette erhält keinen Netzwerkzugang.
Das Modell sieht die gerasterten Helligkeiten. Wir verwenden die
vorhandene Lernbeobachtung des Frameworks. Nur vollständige
Fenster mit übereinstimmenden Zählungen der tatsächlich
geänderten Gewichte werden verwendet.

1. Wir wiederholen die automatische Regel mit Beobachtung.
   Die neuen Bild-, Kern- und Motorzählungen, Tasten,
   Strukturänderungen und die Gewichtsereignisse je Fenster
   müssen mit dem vorherigen Lauf ohne Beobachtung übereinstimmen.
2. Wir prüfen, wie viele Kontakte eine Lernspur tragen und an
   wie vielen davon ein lokales Lernsignal der Zielzelle vorliegt.
   Zusätzlich prüfen wir innerhalb jedes Fensters die Anzahl
   der tatsächlich angeforderten Änderungen vor der Rundung.
   Diese kann sich von der Momentaufnahme am Fensterende unterscheiden.
3. Wir verwenden dann bei sonst gleichen Einstellungen die bereits
   vorhandene Dreifaktorregel mit Akkumulation. Diese behält an
   jeder Synapse den noch nicht im Gewicht angekommenen Restbetrag.
   Wir bilanzieren angeforderte, sichtbare und begrenzte Änderung,
   Restbetrag und Rundungsanteil getrennt. Wir prüfen erneut die
   gleichen Bilddaten und vergleichen die beobachteten Reaktionen.
4. Eine Gegenprobe schaltet nur die Neuromodulation aus. Eine
   weitere wählt ausdrücklich die Paarregel bei aktiver Modulation.

Falls es beim direkten Verfahren Aufträge ohne Gewichtsänderung
gibt, prüfen wir, ob sich diese vollständig durch Rundung und
Begrenzung erklären lassen. Bei einer Abweichung der
Impulszählungen oder Tasten zwischen den beiden Verfahren
vergleichen wir zuerst den Zeitpunkt und den bis dahin gemeinsamen
Verlauf. Das ist eine Diagnose an einem bereits bekannten Start.
Der Versuch prüft weder eine Zielbewegung noch einen
Lernvorteil für neue Bilder.
