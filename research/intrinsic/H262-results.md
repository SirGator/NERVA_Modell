# H262 · Wenn zwei Zeichen die Plätze tauschen

[Versuchsplan](H262.md) · [Gastlauf](https://github.com/SirGator/NERVA_Modell/blob/3d075afc76ad9c394074d613d632e16694ed5723/research/intrinsic/edge_context_study.py) · [Prüfung](https://github.com/SirGator/NERVA_Modell/blob/fdeca9bffcc3c2c2fae5d387b08b8d0bbe68296c/research/intrinsic/edge_context_audit.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/b21902926debe1b51ac6307e33ad014c65b4539a/research/validation/CheckNeighbourRoles.lean)

**14 von 16 Doppelaufgaben gelangen.** Bei der entscheidenden
Frage nach dem letzten Zeichen von Brinaxy und Brinayx
antwortete NERVA viermal x. Zweimal war das richtig. Der
Bildvergleich unterschied die beiden Orte. Die Weiterleitung
der Treffer ließ ihre Reihenfolge weg.

## Geänderte Namenslänge in Debian 13

Jeder Versuch begann beim gleichen Lernstand von H248 mit
einer Million Kernzellen. Der extern konstruierte Bildvergleich
[H260](H260-results.md) suchte nach den im Unterricht gespeicherten
Mustern. Die Zuordnungen blieben fest. Das Labor richtete die
Ordner in Thunar ein. Aufgabe.txt und Terminal waren bereits
geöffnet. Das Netz erzeugte alle 16 Verzeichnisanzeigen mit
den Einzeltasten l, s und Enter. Anschließend ersetzte das
Labor die sichtbare Aufgabe. A fragt nach dem ersten Zeichen
des letzten Ordners, B nach dem letzten Zeichen des ersten
Ordners.

| Erster und letzter Ordner | A erwartet | A sichtbar | B erwartet | B sichtbar |
|---|---|---|---|---|
| Brnx und Ymint | y | y | x | x |
| Brny und Xmint | x | x | y | y |
| Brinaax und Ymint | y | y | x | x |
| Brinaay und Xmint | x | x | y | y |
| Brinaxy und Ymint | y | y | y | **x** |
| Brinayx und Ymint | y | y | x | x |
| Brinaxy und Xmint | x | x | y | **x** |
| Brinayx und Xmint | x | x | x | x |

In den ersten acht Fällen war nur einer der Buchstaben x
und y im ersten Namen vorhanden. Das letzte Zeichen lag
gegenüber dem Unterricht zehn Pixel links oder 20 Pixel
rechts. Alle acht Antworten waren richtig. Diese Beobachtung
ist mit dem Wiederfinden eines vertrauten Zeichens an einer
anderen Stelle vereinbar. Für das Erkennen des Namensendes
ist der zweite Block aussagekräftiger.

## Gleiche Vorschläge bei unterschiedlicher Anordnung

Bei gleichem letztem Ordner und gleicher Frage änderte der
Tausch nur die zwei benachbarten Terminalzellen. In jedem
der vier Vergleiche unterschieden sich im ersten Fragebild
164 Werte der gedämpften Farbsumme und 76 Binärwerte. Die
zwei passenden Vorlagen tauschten in der Gruppe des ersten
Namens ihre Versätze von +10 und +20 Pixeln. In jeder
anderen Gruppe blieb der Versatz null.

Die aktivierten Vorlagen blieben je Paar dieselben. Bei A
stimmten beide in einem Ausgang überein. Das war viermal
die richtige Antwort. Bei B lagen immer x und y am Relais.
Die Motorzellen für x und y erzeugten jeweils 19 und 18
Impulse. Alle vier Wahlen gingen an x. Die beiden Namen
stehen schon vor der zweiten Frage im Terminal. Der
Vergleich tauscht ihre sichtbaren Endzeichen bereits in der
Vorgeschichte ab Fenster 4.

Der [Lean-Beweis](H260-results.md) erklärt, weshalb ein
Leser allein der vereinigten Vorschläge die zwei geforderten
Antworten eines solchen Paars nicht zuverlässig trennen
kann. Er schließt andere Informationswege im Netz nicht aus.
Der Beitrag der übrigen Wege wird in [H263](H263.md)
untersucht. In keinem der 112 Fenster nach der ersten Taste
folgte ein weiterer Motorimpuls. Auch beide Fehler blieben
stehen.


## Aufzeichnung und unabhängige Prüfung

Die Aufnahme enthält 4 340 Bilder in 434 Sekunden, davon
138 Wiederholungen. Die Prüfung trennt alle 64 eigenen
Tasten von der Laboreinrichtung. Alle 272 verlustfreien
Eingaben enthielten den korrekten Auftrag. Der Nachlauf
reproduzierte sämtliche neuronalen Antworten und alle
16 Endzustände exakt.

Bei 1 296 geprüften Kamerabildern lagen 28 Pixel in drei
Bildern (440, 2318, 3118 ab null) über der Helligkeitstoleranz
24. Der größte Fehler war 37. Im Vergleich mit allen 47
Texten lag der Abstand zur nächsten Alternative in jedem
Kamerabild um mindestens 99 Stufen über dem doppelten
Fehler. Die Abweichung beschränkt sich auf die komprimierte
Kamera.

Ab research mit privaten Vorgängern, separatem Gast und freiem H262.

```sh
export OPENBLAS_NUM_THREADS=1
mkdir "$INTR/H262"
python -B -m intrinsic.edge_context_study "$INTR/H262" --guest "$GUEST"
python -B -m intrinsic.edge_context_audit "$INTR/H262"
```

| Privater Nachweis | SHA-256 |
|---|---|
| Versuch | `790d5d0deb451d189fd83db952aa9d2c5e8065f0d56d57b169f81df2f3d49923` |
| Gastfilm | `ec0165fbe40d350e832aec65e78295ca7a6bf8e0d71e89fb86e5c122dbfbb36c` |
| Messverlauf | `138bd92ecc1c7fc69c2aeaec95003568c1651f76a8c19527afe137f357c0001f` |
| Prüfung | `a764f9588fed64046ce78c45e3475a85892d9412bc81bf8952024227a7002628` |
