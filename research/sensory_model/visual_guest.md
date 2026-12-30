# Wenn ein Lernsignal ankommt und das Gewicht gleich bleibt

Im regulären Modell auf der VGA-Testdiskette trafen Lernspuren
und lokale Lernsignale an 556 Kontakten zusammen. Das Netz
forderte **55.330.410** einzelne Änderungen an. Bei direkter
Speicherung war jeder Beitrag so klein, dass das Modell wieder
denselben Gewichtswert speicherte. Mit der bereits vorhandenen
Restbetragsrechnung veränderten sich die Gewichte **51.824 Mal**.
Am Schluss hatten **524 Kontakte** einen anderen Wert als zu Beginn.

Das änderte in diesem Lauf keine einzige Tastenauswahl. Auch die
Zahl der Impulse jeder Kernzelle und jedes Motorkanals blieb in
allen 40 Fenstern gleich. Wir können daraus keinen Vorteil beim
Lösen einer Aufgabe ableiten.

[Plan vor den Gegenproben](VISUAL_GUEST_PLAN.md) ·
[Anwendung](../../Modell/README.md#lernspuren-und-kleine-gewichtsänderungen-beobachten) ·
[Lernbeobachtung](../../Modell/src/learning.rs) ·
[Messdaten](results/visual-guest.json.xz) · [Ablauf](visual_guest.py) ·
[Nachrechnung](audit_visual_guest.py)

![Gewichtsänderungen und abweichende Tastenauswahlen im Verlauf von 40 Fenstern](../sensory_organization/figures/visual-guest.svg)

## Was der Gast zeigt

Die [VGA-Testdiskette](../../Modell/guest/visual.S) zeigt ein helles
Quadrat auf einer Strecke mit sechs Positionen. Mit D kann man es
nach rechts, mit A zurückbewegen. Der Gast startet für jede Sitzung
neu, ohne Netzwerk und ohne Zugriff auf bestehende virtuelle Maschinen.
Vor dem Modelllauf prüft `smoke` den Hin- und Rückweg über das Bild
und alle 105 Tastencodes. Im Modelllauf verwendet NERVA nur die
Helligkeit des Bildes. Bereits ausgeführte Tasten werden über die
vorhandene Rückmeldung eingespeist. Es gibt keine vorgegebene
Bewegungsrichtung.

Alle fünf Sitzungen verwenden Start 42 mit hippocampalem Profil,
vier Hemisphären und vier Zellgruppen je Teil. Die 1.024 inneren
Kontakte bleiben bestehen. Die Gewichte dürfen lernen. Homöostase
und Rückmeldung sind aktiv. Jede Sitzung dauert zwei Sekunden
Modellzeit. Die Bilder während der Modellschritte blieben gleich.
Die 4.096 Sensorkanäle lieferten in jeder Sitzung insgesamt 5.240
Impulse mit gleichen Anzahlen pro Fenster.

Wir vergleichen die automatische Regel mit und ohne Beobachtung,
die Dreifaktorregel mit Restbeträgen, eine Kontrolle ohne
Neuromodulation und die explizite Paarregel. Die erste Sitzung
ohne Beobachtung lieferte den Anlass für den Versuch. Der
[vorab festgelegte Vergleich](VISUAL_GUEST_PLAN.md) bezieht
sich auf die Gegenproben am selben Start.

## Was die Tasten verraten

| Bedingung | Kernimpulse | Motorimpulse | Einzelne Gewichtsänderungen | Fenster mit anderer Tastenauswahl als bei direkter Speicherung |
|---|---:|---:|---:|---:|
| Regulärer Lauf ohne Beobachtung | 1.754 | 1.272 | 0 | 0 |
| Direkte Speicherung mit Beobachtung | 1.754 | 1.272 | 0 | 0 |
| Mit Restbeträgen | 1.754 | 1.272 | 51.824 | 0 |
| Ohne Neuromodulation | 1.743 | 1.293 | 0 | 12 |
| Paarregel mit Neuromodulation | 1.749 | 1.271 | 33.309 | 4 |

Bei der Kontrolle ohne Neuromodulation gibt es im fünften Fenster
erstmals einen Unterschied. Das Modell wählt zusätzlich die rechte
Alt-Taste. Mit der Paarregel fehlt im zwölften Fenster die
Umschalttaste. Die Impulszahlen je Kernzelle weichen in 24
beziehungsweise acht Fenstern ab. Die Neuromodulation beeinflusst
auch die laufende Zelldynamik. Schon das Ausschalten kann also
das Verhalten ändern, selbst wenn in beiden Verläufen alle
Gewichte gleich bleiben. Die Impulszeitpunkte innerhalb eines
Fensters werden in diesen Gastprotokollen nicht aufgezeichnet.

## Wo die kleinen Beiträge bleiben

Bei direkter Speicherung und mit Restbeträgen stimmen in jedem
Fenster für jeden erfassten Kontakt die Zahl und die getrennten
Summen der positiven und negativen Anforderungen überein. Dabei
bezeichnet ein Beitrag einen einzelnen Integrationsschritt an
einem Kontakt. Viele solcher Schritte entstehen zwischen zwei
Bildern. Die größte einzelne Anforderung betrug rund
1,82 × 10⁻⁸. Die Gewichtsgrenzen schnitten nichts ab.

| Summe der Beträge über die Sitzung | Direkt | Mit Restbeträgen |
|---|---:|---:|
| Angeforderte Beiträge | 0,00293260 | 0,00293260 |
| Sichtbare Einzelschritte | 0 | 0,00292999 |
| Nettoänderung je Kontakt am Ende | 0 | 0,00272232 |
| Rest je Kontakt am Ende | 0 | 0,00000782 |
| Rundungsanteile aller Schritte | 0,00293260 | 2,78 × 10⁻¹⁷ |

Die Beträge lassen sich wegen gegenläufiger Beiträge nicht
einfach addieren. Mit Vorzeichen gilt für jeden Kontakt je
Fenster die Bilanz aus sichtbarer Änderung, Änderung des
Restbetrags, Begrenzung und Rundungsanteil. Die größte Abweichung
bei der Nachrechnung liegt unter 1,54 × 10⁻²⁰. Insgesamt änderten
sich bei 536 Kontakten zwischenzeitlich die Gewichte. Zwölf
davon kehrten zum Anfangswert zurück. Die [frühere
Präzisionsprüfung](../PRECISION_RESULTS_20261110.md) erläutert
das numerische Verfahren an anderen Schaltungen.

Am Ende trugen in beiden Verläufen 699 Kontakte Lernspuren.
Bei 556 hatte die Zielzelle zugleich ein Lernsignal. Ohne
Neuromodulation blieben 698 Kontakte markiert. Keiner erhielt
ein Lernsignal. Auch dann zeigt der gewöhnliche Zähler null
Gewichtsänderungen. Die beiden Ursachen lassen sich erst mit
der zusätzlichen Beobachtung trennen.

Die [Prüfung der speicherbaren Gewichtsschritte](visual_spacing.md)
zeigt, dass selbst bei ungedämpfter Addition jeder einzelne
Beitrag zu klein gewesen wäre. Der größte erreichte rund
90,05 Prozent der jeweiligen Rundungsschwelle.

## Auswerten oder wiederholen

Der erste Aufruf aus `NERVA_Modell/research` verwendet nur das
Archiv und die Python-Standardbibliothek. Er überprüft jede
Kontaktbilanz, den Übergang der Restbeträge zwischen Fenstern,
die Zählungen der Kernzellen und Motorkanäle sowie die Gleichheit
der Bilder anhand des gespeicherten Prüfwerts und der protokollierten
Bildwechsel. Das Archiv enthält weder Rechnerpfade noch Bildschirmfotos.
Die Grafik erfordert zusätzlich Matplotlib.

```sh
python3 -B -S -m sensory_model.visual_guest
python3 -B -m sensory_organization.visual_guest_figure
```

Für die erneute Simulation benötigt man QEMU für x86, GNU binutils,
lokale Unix-Sockets und einen neuen Ergebnisordner. Die
Lernbeobachtung kostet zusätzliche Zeit. Ohne `--jobs` laufen die
Gäste nacheinander. Ein vorhandenes Archiv wird auf Übereinstimmung
geprüft und bleibt unverändert. `--archive` erlaubt einen anderen
Dateinamen für eigene Messungen.

```sh
python3 -B -S -m sensory_model.build --offline --test --vm
python3 -B -S -m sensory_model.visual_guest --simulate target/guest-repeat --jobs 4
python3 -B -S -m sensory_model.visual_guest --sessions target/guest-repeat
```

Wir verwendeten QEMU 11.2.0 mit Standard-VGA. Bei einer erneuten
Ausführung aller fünf Sitzungen mit dem regulären Build stimmten
sämtliche archivierten Messwerte einschließlich der vier
Lernprotokolle überein. Das gilt für diese eine Bildfolge und
einen bereits bekannten Start.

Die [Wiederholung des ersten Fensters](visual_frame.md) prüft
24 weitere Starts in vier Schaltungen. Beim [Versuch mit anderen
Bildern](visual_rules.md) änderte auch die direkte Speicherung
zahlreiche Gewichte.
