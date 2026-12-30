# Vorabfestlegung des Sensory-Vergleichs auf 48 neuen Starts

Diese Festlegung samt [Bedingungen](confirm.py) und
[Auswertung](estimates.py) gilt ab ihrer ersten veröffentlichten
Git-Revision vor dem Start der neuen Serie. Die [native Schaltung][net]
und die beiden [Eingangsarchive](inputs.py) bleiben gegenüber der
[offenen Suche](survey.md) gleich. Die Starts 29001 bis 29033 gehören
zur Entwicklung. Für die Prüfung verwenden wir ausschließlich
**29100 bis 29147**. Es gibt keine Auswahl oder Verlängerung nach
der beobachteten Richtung.

## Vorhersagen

1. **Aufteilung.** Im Ring mit 16 Teilen und drei Kontakten aus
   der vorigen Hemisphäre pro Zelle bleiben mehr zunächst gelernte
   Zuordnungen erhalten als im zusammenhängenden Kern.
2. **Schichtung.** Vier Teile mit je sechs benachbarten Schichten
   und drei Eingängen pro Zelle aus der Vorgängergruppe bewahren
   mehr Zuordnungen als vier innerlich gemischte Teile. Alle
   äußeren Kontakte dieser beiden Graphen sind identisch.

Beide Kandidaten wurden aus der Entwicklung ausgewählt. Im ersten
Vergleich ändern sich die vorgegebenen Lokalitätsgrenzen, die
tatsächlichen Quellen und die Häufigkeit wechselseitiger Kontakte.
Im zweiten ändern sich die inneren Quellen bei gleicher Teilung.
Das sind Aussagen über jeweils die ausgeführte Schaltung. Eine
Wirkung der bloßen Anzahl unabhängig von allen Begleitänderungen
lässt sich damit nicht identifizieren.

## Messung

Jeder Start liefert dieselben Bilder, Kontakte zu den Elektroden
und motorischen Gruppen, die vier möglichen unabhängigen
Zuordnungswechsel sowie beide Reihenfolgen `im → cx` und `cx → im`.
Die Übung umfasst pro Paar sechs Durchgänge durch drei Ansichten
je Zeichen. Sie verwendet die unveränderte Einstellung
[decay140](recruitment.md). Nur das Bild wirkt bei der Prüfung.
Kopien für die Probe lernen nicht. Gleichstände und Stille sind
Fehler. Ein Wechsel erfordert zwei richtige Antworten auf dasselbe
Bild bei vertauschter Zuordnung. Es zählen `zoom2`, `joint`, `bold`
aus der Aufnahme mit ruhendem Cursor. Keine dieser Eingaben ist
mit einer Übungseingabe identisch.

Das Hauptmaß `kept` zählt für das zuerst geübte Paar die unmittelbar
nach seiner Übung **und** nach der zweiten Übung gelungenen Wechsel
geteilt durch alle 24 möglichen Fälle pro Start. Die beiden
Reihenfolgen gehen mit je zwölf Fällen ein. Durch diese
Normierung senkt geringer Erwerb die erreichbare Punktzahl.
Zusätzlich berichten wir die Quote unter den zuvor gelungenen
Wechseln, alle vier Übergänge, Treffer auf bereits gezeigten
Ansichten, Neubindung des zweiten Paars, Schweigen, Gleichstände,
gemeinsam richtige Zeichen und späte innere Spikes.

Je Start wird eine Differenz je Hauptvergleich berechnet. Ziehe
99.999-mal ganze Startfamilien mit Zurücklegen, aufsteigend geordnet,
mit NumPy `default_rng(20261230)`. Die zwei Hauptwerte erhalten
je ein zweiseitiges 97,5-%-Perzentilintervall. Die übrigen
Vergleiche erhalten deskriptive 95-%-Intervalle. Bei einer
Streuung um 15 Prozentpunkte, oberhalb der 9,7 und 12,5 Punkte
der Entwicklung, ergibt `2,24 × 15 / √48` ungefähr 4,85 Punkte
halbe Breite. Die gleiche Bildauswahl begrenzt die Aussage auf
Variationen des Netzes und der Lernfolge.

## Entscheidung und Gegenproben

- Ein nützlicher Vorteil verlangt eine Untergrenze über **fünf
  Prozentpunkten** für `kept`. Das entspricht etwas mehr als einem
  zusätzlichen erhaltenen Wechsel je Start. Die deskriptiven
  Untergrenzen für Ersterwerb und zweites Paar müssen jeweils über
  −5 Punkten liegen. Ein Verlust an Neulernen begrenzt die Deutung.
- Bei einer Obergrenze unter −5 Punkten liegt eine relevante
  Verschlechterung vor. Liegt das ganze Hauptintervall zwischen
  −5 und +5 Punkten, sind größere Effekte hier nicht gestützt.
  Andernfalls bleibt die praktische Relevanz offen. Berichte die
  Richtung gegenüber null getrennt.
- Vergleiche die Schichten im ungeteilten Kern ebenfalls mit seiner
  gemischten Form. Berechne die Differenz der Schichtwirkungen
  zwischen vier Teilen und einem Teil. Sie bleibt beschreibend.
- Führe für den ungeteilten Kern einen zweiten Lauf mit inneren
  Gewichten null und einen mit festgehaltenen anfänglichen
  inneren Gewichten aus. Stelle beide auch dem 16er-Ring gegenüber.
  Übertrifft der Ring nur den schwächeren lernenden Kern, rechtfertigt
  das keine generelle Empfehlung für zusätzliche Teile.
- Eine bloße Beschriftung des ungeteilten Graphen mit 16 Teilen
  muss jede motorische Zeit, aggregierte innere Spikezahl, die
  Messwerte der Gewichtsänderungen und den Übungsverlauf reproduzieren.
  Jede der acht Schaltungen bekommt ein vollständig eingefrorenes
  Gegenstück. Dort muss bei jeder Probe die Eingangsleistung
  erhalten bleiben und es darf kein gelungener Wechsel auftreten.
- Kein Ausschluss schwacher Starts. Technische Abweichungen werden
  mit denselben Adressen, Graphen und Einstellungen wiederholt und
  dokumentiert. Ein nicht reparierbarer Ausfall ist getrennt mit
  Nenner auszuweisen.

## Nachrechnen

Die Prüfung enthält 48 × 8 × 2 Lernzustände × 2 Reihenfolgen ×
4 Zuordnungen, insgesamt 6.144 Netzläufe. Der Prüfer liest auch ein
bereits vorliegendes Archiv ohne `--binary` und `--folder`. Die
Zeitmessung je Versuchsgruppe und die Kennung der Binärdatei sind
maschinenabhängig. Verwende für die genaue neu berechnete Reihe
die Schaltung [fd93745][net] mit [NERVA 7ebd5c2][core].

~~~sh
export OPENBLAS_NUM_THREADS=1
python3 -B -m sensory_organization.confirm /tmp/nerva-confirm.json.gz \
  --binary target/release/examples/sensory_organization \
  --folder /tmp/nerva-confirm --jobs 6
python3 -B -m sensory_organization.estimates /tmp/nerva-confirm.json.gz
~~~

[net]: https://github.com/SirGator/NERVA_Modell/tree/fd937458df55cf91198e53bcee73e04622809cbb/research/examples/sensory_organization
[core]: https://github.com/SirGator/NERVA/tree/7ebd5c2f057e6d7df9a0ef130cb4947011e74bf3
