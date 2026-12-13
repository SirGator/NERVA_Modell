# H193 · Welches Bild gehört zum letzten Tastendruck?

[H135](H135-results.md) · [Vorlagen H136](H136-results.md) · [Gegenrechnung](boundary_feedback.py) · [Tests](test_boundary_feedback.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/9c426428a432df566d80b874b8a30ecd82d8bdf6/research/validation/CheckBoundaryFeedback.lean)

**Wenn die letzte Taste einer Lektion mit ihrem tatsächlichen
Folgebild zusammentraf, reagierte die passende lokale Zelle in C
auf fünf weitere Buchstaben und in M auf zwei weitere.** Kein
bisheriger Treffer ging verloren. Eine höhere Schwelle für die
Leitung eines Kontakts kostete dagegen mehrere Treffer.

## Ein Tastendruck, zwei mögliche Folgebilder

Im ursprünglichen H135 erreichte die Kopie der eigenen Taste das
Netz mit dem nächsten Sensorbild. Am Lektionsende hatte das Labor
inzwischen die nächste Aufgabe geladen. Die lokale Lernregel konnte
dadurch auch Veränderungen des Aufgabentexts und des Terminals mit
dem letzten Tastendruck verbinden. Dieses Risiko war bereits im
[Plan von H135](H135.md) benannt.

Für die Gegenrechnung verwendeten wir das verlustfrei gespeicherte
Desktopbild unmittelbar nach der Taste (`after`), gedämpft wie ein
reguläres Sensorbild. An jedem der sieben Lektionswechsel pro Verlauf
erhielten die Kontakte die ausstehende Kopie bei diesem Bild. Beim
anschließenden Wechsel zur neuen Aufgabe kam keine weitere Kopie.
Über beide Verläufe betraf das 13 Buchstaben und einmal die Rücktaste.
Bei allen 13 Buchstaben stimmten die so ermittelten Änderungsmuster
exakt mit der jeweiligen Vorlage aus H136 überein.

| Vergleich mit dem nächsten regulären Eingangsbild | C gekoppelt | M stumm |
|---|---:|---:|
| Identisches Bild innerhalb der Lektion | 112/120 | 112/120 |
| Davon nach eigener Taste | 63/63 | 59/59 |
| Identisches Bild beim Lektionswechsel | 0/7 | 0/7 |

Die Zahlen gelten sowohl für das RGB-Bild als auch für die gedämpfte
Helligkeit. Alle acht Abweichungen innerhalb der Lektionen je Verlauf
lagen beim [Zurücksetzen vor der freien Eingabe](local_study.py)
in Fenster 6, gezählt ab null. Hier stand keine eigene Taste aus.

Wir begannen in beiden Verläufen mit leeren visuellen Kontakten.
Der ursprüngliche Nachlauf reproduzierte sämtliche lokalen Antworten
und die vollständigen Gewichte nach vier und acht Lektionen.
Anzahl, Reihenfolge und Art der tatsächlich zum Lernen angelieferten
Tastenkopien blieben gleich. C erhielt 71, M erhielt 67. Die am
Anfang anstehende Kopie von r blieb erhalten. Die nach der achten
Lektion noch ausstehende Taste k in C bzw. e in M blieb in beiden
Rechnungen ausgenommen.

## Prüfung an allen 26 Kleinbuchstaben

Ein Treffer verlangt, dass allein die zum Zeichen gehörige Zelle
feuert. Alle vier Vorführungen je Zeichen aus H136 ergaben dieselbe
Menge aktiver Muster, deshalb zählt jeder Buchstabe nur einmal.
Die strengere Schwelle gilt allein für die Auslese der eingefrorenen
Kontakte. Ein Kontakt leitet dabei erst ab Gewicht 2 statt ab 1.

| Zuordnung beim Lernen | Leitend ab | C | M |
|---|---:|---:|---:|
| Nächstes reguläres Bild | 1 | 9/26 | 21/26 |
| Tatsächliches Folgebild der Taste | 1 | **14/26** | **23/26** |
| Nächstes reguläres Bild | 2 | 7/26 | 13/26 |
| Tatsächliches Folgebild der Taste | 2 | 9/26 | 15/26 |

Bei sämtlichen Fehlschlägen blieb die lokale Antwort aus. Es gab
keine falschen oder mehrdeutigen Zellmeldungen. Die folgenden
Änderungen beziehen sich jeweils auf die erste Tabellenzeile.

| Variante | C hinzu | C verloren | M hinzu | M verloren |
|---|---|---|---|---|
| Nur Bildzeitpunkt | g i l u v | – | b f | – |
| Nur höhere Schwelle | g i l v | h n p w x z | b | d h k l o p v x y |
| Beides | g i l u v | h n p w x | b f | d h k l o v x y |

### Was mit l und s geschah

In C waren für l alle 78 passenden Kontakte vorhanden. Der letzte
Lektionswechsel mit einer l-Rückmeldung fügte 97 andere hinzu.
Die [lokale Regel](local_pattern.py) zieht für jedes abweichende
Muster 16 Einheiten ab. Dadurch lag der Antrieb bei −1 474.
Mit dem früheren Bild blieben nur die 78 passenden Kontakte und
der Antrieb stieg auf 78. Zum Feuern genügen 8. Für s hatte C nie
eine eigene Rückmeldung erhalten. Der Antrieb blieb bei −1 455.

M hatte l einmal und s zweimal passend erlebt. Die Antriebe lagen
bei 78 und 97. Mit der höheren Schwelle gingen die erst einmal
bestätigten Kontakte für l verloren, der Antrieb sank auf −1 170.
Die Antwort auf s blieb erhalten.

## Mathematische Grenze

Lean zeigt bei 78 vorhandenen passenden Kontakten, dass ab fünf
zusätzlichen unpassenden Kontakten die Schwelle verfehlt wird.
Die beobachteten 97 liegen weit darüber. Nach mindestens drei
gleichen Zuordnungen und einem abweichenden Bild leiten bei
Schwelle eins die Kontakte der Vereinigung, bei Schwelle zwei
die des alten Musters. Das erklärt den Unterschied zur einzelnen
Erfahrung mit l in M. Die Bildmengen sind Messvoraussetzungen.

## Was der Versuch zeigt

Die Zuordnung des Bildes allein beeinflusste die spätere lokale
Erkennung bei exakt denselben eigenen Tasten. Die Folgen für
Motorik, weitere Erfahrungen und ganze Befehle sind offen. Die
Rechnung verwendet nachträglich das Wissen über die vom Labor
gesetzten Wechsel. Sie zeigt keine selbst gelernte Erkennung der
eigenen Wirkung. Die Live-Studie H192 blieb unverändert.

## Nachrechnung

`INTR` bezeichnet den privaten Archivordner. Die Ausgabedatei
muss neu sein.

```bash
python -B -m unittest intrinsic.test_boundary_feedback
python -B -m intrinsic.boundary_feedback "$INTR" "$INTR/setup-H193/feedback.json"
```

SHA-256 von `feedback.json`
`0232480ea4c614a6f94763e0870b19ec3cb19b153de2eac88d747d3e4c31b3c5`
