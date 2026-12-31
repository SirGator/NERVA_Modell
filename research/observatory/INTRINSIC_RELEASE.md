# Was ändert die kurzfristige Freisetzung beim Sehen?

**Das Profil senkt die Kernaktivität deutlich. Sein Einfluss auf die
auslesbare Helligkeit hängt vom Ausleser und vom Bildsatz ab.** Bei Cplain
nach einer Stunde sank die Trefferzahl nach Einschalten des Profils schon
vor den Hintergrundbildern von 37 auf 26 von 48. Auf den neuen Bildern
sank sie von 37 auf 28. Allein eine Verschiebung der Entscheidungsschwelle
brachte beide Werte auf 34. Mit neu bestimmten Klassenmitteln waren es wieder
37. Die drei Ausleseverfahren verwenden dieselben gespeicherten
Impulszahlen.

## Was änderte sich auf denselben Bildern?

Wir wählten C und Cplain nach dem [Stundenvergleich](INTRINSIC_HOUR.md).
Beide haben dieselben festen Kontaktgewichte. C entwickelte sich mit
kurzfristiger Freisetzung auf allen 1.024 Sehkontakten, Cplain ohne sie.
Die Tabelle zeigt jeweils **C / Cplain** in Treffern von 48. Die
Klassenmittel wurden je Bedingung auf denselben 24 Kalibrierpaaren aus
Abschnitt 2 geschätzt. Jede Entscheidung verwendet nur das erste
50-ms-Fenster. Es gibt keinen Lernschritt am Testbild.

| Lernzeit und Bildsatz | Unverändert | Akut an | Akut aus | Vor Hintergrund an | Vor Hintergrund aus |
|---|---:|---:|---:|---:|---:|
| 10 min, Abschnitt 4 | 35 / 32 | 32 / 33 | 32 / 32 | 35 / 32 | 31 / 32 |
| 10 min, neuer Gast | 39 / 41 | 38 / 39 | 42 / 41 | 40 / 41 | 42 / 41 |
| 60 min, Abschnitt 4 | 31 / 37 | 33 / 33 | 34 / 37 | 31 / 37 | 30 / 37 |
| 60 min, neuer Gast | 37 / 37 | 35 / 36 | 34 / 37 | 37 / 37 | 36 / 37 |

Nach 60 Minuten auf Abschnitt 4 erhöhte das akute Abschalten in C die
Trefferzahl von 31 auf 34. Das Einschalten in Cplain senkte sie von 37 auf
33. Die zweiseitigen Tauschwerte betragen 0,549 und 0,289. Die getrennte
Kontrolle des Startzustands ist wichtig. Allein das Auffüllen des
Ressourcenvorrats in C brachte schon zwei Treffer mehr.

Bei Umschaltung vor den Hintergrundbildern lag Cplain nach einer Stunde
auf Abschnitt 4 mit aktiviertem Profil sechs, mit deaktiviertem Profil sieben
Treffer vor C. Addiert man beide Unterschiede je Bildpaar, lag Cplain
elfmal vorn und zweimal zurück. Der Tauschwert beträgt 0,0166. Dieses
Ergebnis hängt von der Auslese ab. Mit einem einzigen gemeinsamen Ausleser
aus den unbehandelten C- und Cplain-Kalibrierantworten desselben Alters
betrugen die Abstände −1 und +4 (Tauschwert 0,633). Auf den Bildern des
neuen Gasts waren es nach eigener Kalibrierung 0 und +1 (Tauschwert 1).
Damit ist kein allgemeiner Vorteil eines der Entwicklungsverläufe belegt.

## Kann eine andere Schwelle den Auslesefehler beheben?

Die folgende Zusatzprüfung entstand nach Sichtung der Ergebnisse. Der
ursprüngliche Ausleser verwendet für jeden Zweig die Klassenmittel
seiner unbehandelten Kopie **im gleichen Alter**. Die Entscheidung für
links erfolgt bei positivem Abstand von der Schwelle, Gleichstand zählt
als rechts. Bei Cplain nach 60 Minuten und Einschalten vor dem Hintergrund
antwortete dieser Ausleser auf 22 von 24 ursprünglichen Bildpaaren beide
Male rechts. Auf dem neuen Gast betraf das 20 von 24 Paaren.

| Cplain mit eingeschaltetem Profil, 60 min | Abschnitt 4 | Neuer Gast |
|---|---:|---:|
| Eigener ursprünglicher Ausleser | 26/48 | 28/48 |
| Nur Schwelle neu bestimmt | 34/48 | 34/48 |
| Beide Klassenmittel neu bestimmt | 37/48 | 37/48 |
| Rangfolge beider Orientierungen mit ursprünglicher Richtung | 21/24 | 21/24 |

Sei $w$ die Differenz der ursprünglichen Klassenmittel für links und rechts.
Die neue Schwelle ist $w^\top\bar x$, wobei $\bar x$ der Mittelwert **aller**
48 Kalibrierantworten nach dem Eingriff ist. Die Entscheidung
$w^\top x > w^\top\bar x$ ändert damit nur einen Skalar. Sie braucht keine
neuen Seitenangaben. Der Zuwachs von acht bzw. sechs Treffern hat die
Tauschwerte 0,0215 und 0,0703. Der Rangvergleich prüft separat
$w^\top(x_L-x_R)>0$. Er sieht beide Orientierungen gemeinsam und hat
daher eine andere Aufgabe. Ohne Eingriff lag seine Trefferzahl ebenfalls
bei 21 von 24 auf beiden Bildsätzen. Ein Teil der schlechteren Einzelauslese
lässt sich also durch die Lage der Entscheidungsgrenze erklären.

## Wie die Kontrolle funktioniert

- Jede eingefrorene Kopie bei Fenster 14.853 und 74.853 erhielt 96
  Hintergrundbilder, jeweils zwei vor einem Bildpaar. Jede Orientierung
  und jeder Test gingen von einer separaten Kopie aus. Die Lernregeln,
  Homöostase und Strukturentwicklung blieben aus. Die unbehandelten
  Entscheidungen stimmen einzeln mit der [Wiederholungsmessung](INTRINSIC_RETENTION.md)
  und dem [Transfervergleich](intrinsic-transfer-60.json.gz) überein.
- **Akut** bedeutet einmaliges Umschalten unmittelbar vor dem Bild auf der
  verworfenen Testkopie. Das Einschalten beginnt in beiden Verläufen bei
  vollen Ressourcen, Nutzung 0,9 und Erholung über 8 ms ohne Fazilitation.
  Ohne Profil beträgt der Faktor 1. In der zweiten Kontrolle wurde einmal
  vor dem ersten Hintergrundbild umgeschaltet. Vor jedem Bildpaar waren
  die Ressourcen und Zeitstempel aller Sehkontakte der so aktivierten
  Kopien exakt gleich.
- Die [native Prüfung](../examples/intrinsic_release.rs) vergleicht die
  Kanalraten und die geordneten Zeitreihen der äußeren Pulse, Ankünfte,
  Rezeptorimpulse und Kontaktzeitpunkte. Sie stimmen zwischen den Zweigen
  für denselben Reiz und Zeitpunkt überein. Alle 48 Testfenster je Bildsatz
  enthalten auch noch Ereignisse aus dem vorigen Fenster. Nach 60 Minuten
  waren das zusammen 1.544 Kontaktankünfte je Bildsatz. Ihre Amplituden
  unterscheiden sich zwischen den ursprünglichen Verläufen. Akute Eingriffe
  lassen sie unverändert. Nach gleicher Umschaltung vor dem Hintergrund
  stimmen auch diese Amplituden zwischen beiden Verläufen bitweise überein.
- Auf Abschnitt 4 nach 60 Minuten unterschieden sich bei allen 145.292
  neu ausgelösten und noch im Fenster eingetroffenen visuellen Ankünften die
  Amplituden zwischen akut an und aus. Ihre Summe sank um 35,6 Prozent.
  Die Zahl der Kernimpulse sank in C von 47.117 auf 35.405, in Cplain von
  46.696 auf 35.253. Auf den neuen Bildern sank sie um 27,5 bzw. 27,7
  Prozent. Ein Rückgang der Aktivität allein misst keinen Informationsverlust.

Alle Vergleiche sind explorativ. Ein gemeinsamer Vorzeichenwechsel je
Ursprungsbild hält beide Orientierungen und die betrachteten Varianten
zusammen. Die Tauschwerte sind unbereinigt. Es gibt nur eine gemeinsame
Entwicklungsgeschichte. Nach 60 Minuten gehören die Originale aus
Abschnitt 4 zur Erfahrung. Auch die neuen Szenen sind teils sehr ähnlich.
Der Versuch isoliert keine einzelne dauerhafte Zelländerung.

## Nachvollziehen

Die [kompakten Entscheidungen](intrinsic-release.json.gz) enthalten
Prüfsummen und Messwerte für beide Altersstufen. Die [Auswertung](intrinsic_release.py)
berichtet je Zeile die eigene Neukalibrierung, die ursprüngliche Auslese,
die gemeinsame Auslese, die neue Schwelle, die Rangfolge, die Kernimpulse,
die neue visuelle Amplitudensumme und den mittleren vorhergesagten
Freisetzungsfaktor bei Fensterbeginn. Die Summenkontraste addieren
beide Profilbedingungen oder beide Entwicklungsverläufe je Bildpaar.
Aus dem Verzeichnis `research` lassen sich die Daten ohne Gast prüfen.

```sh
OPENBLAS_NUM_THREADS=1 python3 -B -m unittest observatory.test_intrinsic_release
OPENBLAS_NUM_THREADS=1 python3 -B -m observatory.intrinsic_release
```

Die vollständige Messung erfordert die versiegelten lokalen Eingaben und
`target/intrinsic-pilot`. Sie dauerte mit zwei Arbeitern 70,25 s ohne Bauzeit.
Der isolierte Bau verwendet NERVA `4f2a8de` in `target/intrinsic-release`.

```sh
OPENBLAS_NUM_THREADS=1 python3 -B -m observatory.intrinsic_release --build --collect \
  ../../.nerva-runs/free01 \
  ../../.nerva-runs/free01-paired/guarded/segment-0001 \
  ../../.nerva-runs/free01-recovery/guarded/segment-0001
```
