# Ein einzelner ferner Pixel verändert die räumliche Messung

Nach der gelernten Korrektur der Cursorbewegung bleiben in
allen fünf Messverfahren **63 von 63 Elektrodenmustern exakt**.
Ein Zusatzreiz an einem weit entfernten Pixel verändert bei
allen vier räumlichen Verfahren jedes Muster. Die bisherige
Messung hält in 49 Fällen bei negativem und in 31 Fällen bei
positivem Zusatzreiz das ursprüngliche Muster.

[Versuch](retinal_field.py) · [Rust-Schaltung][native] ·
[Archiv](results/retinal-field.jsonl.xz) · [Ergebnisse](results/retinal-field-estimates.json.gz) ·
[Nachrechnung](audit_retinal_field.py)

## Welche Information vor der Auswahl ankommt

Für sieben Ansichten der Debian-Aufnahmen lernt das
[Vorhersagefeld](../sensory_organization/alignment.md) mit
je einem h und bewegtem Cursor. Es erhält dann neun Zeichen
einschließlich h in vier Darbietungen. Die Referenz verwendet
den ruhenden Cursor. Alle weiteren Darbietungen enthalten eine
Cursorbewegung und sind einen Pixel nach rechts und einen Pixel
nach oben verschoben. Dazu kommt wahlweise ein einzelner
negativer oder positiver Kontrast von 255 Stufen auf allen
drei Kanälen an Position (16, 16).

Wir messen alle fünf Varianten auf denselben vorzeichenbehafteten
Restimpulsen nach der Vorhersage. Die örtlichen Zellen, alle
gelernten Gewichte und sämtliche Impulse stimmen zwischen den
fünf Varianten überein. Alle 63 Referenzen pro Variante aktivieren
je 24 von 128 Elektroden. Kein Verfahren erhält den Zeichennamen
oder eine Bewegungsanweisung.

| Messung | Ohne zusätzlichen Pixel / 63 | Mit negativem Pixel / 63 | Mit positivem Pixel / 63 | Ursprüngliche Elektroden bei negativem Pixel / 1.512 |
|---|---:|---:|---:|---:|
| Bisherige lokale Nachbarschaften | 63 | 49 | 31 | 1.495 |
| Eine räumliche Karte | 63 | 0 | 0 | 225 |
| Zwei breite Karten | 63 | 0 | 0 | 0 |
| Zwei schmale Karten | 63 | 0 | 0 | 262 |
| Breite und schmale Karte | 63 | 0 | 0 | 131 |

Die ersten drei Zahlenspalten verlangen jeweils das gesamte
identische Elektrodenmuster. Die letzte Spalte zählt jede
einzelne wiederkehrende Elektrode.

## Wie die vier räumlichen Messungen arbeiten

Die einzelne Karte hat acht Spalten und sechzehn Zeilen.
Sie zentriert den räumlichen Umfang der Restimpulse und passt
den Maßstab an die längere Seite an. Die getrennten Karten
haben jeweils acht Spalten und acht Zeilen. Beide Achsen nutzen
je zwei Gitterabstände pro Standardabweichung der aktiven Orte.
Die breite Karte zentriert den Umfang und gewichtet die Abstände
gaußförmig. Die schmale Karte verwendet den Schwerpunkt und
verteilt jeden Impuls bilinear auf die nächsten Orte.
Bei negativem Kontrast läuft die Adressfolge innerhalb einer
Karte umgekehrt. Bei zwei Karten kommen bis zu zwölf Impulse
aus jeder Hälfte.

Die räumliche Messung ist ein festes Verfahren zur Abbildung
der Restimpulse. Die gelernten Verbindungen der Vorstufe
bleiben unverändert. Schon ein einzelner Ausreißer kann die
Ausdehnung, den Schwerpunkt und die Streuung der aktiven Orte
stark verändern. Dadurch verschieben sich die Beiträge vieler
anderer Pixel gleichzeitig. Beispielsweise kommen in der
gemischten Messung bei einem negativen Störpixel insgesamt nur
425 Elektrodenimpulse an. Davon gehören 131 zum ursprünglichen
Muster.

Die [unabhängige Prüfung](spatial.py) rekonstruiert die
Messung aus den Restimpulsen. Die vollständige Nachrechnung
umfasst 1.365 Bilddarbietungen, 4.071.305 Impulse und 16.920
Gewichtsänderungen. Die Auswertung betrifft die Messung der
Bilder. Die spätere Bewegungswahl wird separat geprüft.

~~~sh
export OPENBLAS_NUM_THREADS=1
p=sensory_model/results/retinal-field
python3 -B -m sensory_model.retinal_field "$p.jsonl.xz" --estimates "$p-estimates.json.gz"
python3 -B -m sensory_model.audit_retinal_field "$p.jsonl.xz" "$p-estimates.json.gz"
~~~

Mit diesen Befehlen lässt sich im Verzeichnis `research`
eine eigene Messung starten.

~~~sh
cargo build --release --locked --example sensory_organization
d=$(mktemp -d)
python3 -B -m sensory_model.retinal_field "$d/data.jsonl.xz" --estimates "$d/totals.json.gz" \
    --binary target/release/examples/sensory_organization --folder "$d/cases" --jobs 2
~~~

[native]: https://github.com/SirGator/NERVA_Modell/blob/9d07bae14dca271ba5a866632fbb16c6c6b3be9f/research/examples/sensory_organization/foreground/spatial.rs
