# H268 · Beide Tauschfehler in Debian vermieden

[Plan](H268.md) · [Gastlauf](https://github.com/SirGator/NERVA_Modell/blob/42bc17f2c2435b0cba74ac8069286107987a4154/research/intrinsic/margin_study.py) · [Prüfung](https://github.com/SirGator/NERVA_Modell/blob/d2a41c4ac3194bf88a0035d1314ef94bc60d7ccd/research/intrinsic/margin_audit.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/6ffdbddaaa67d4e895cb8c42c7c9ec997c202b32/research/validation/CheckFollowingInk.lean)

**16 von 16 Doppelaufgaben gelangen.** In [H262](H262-results.md)
waren es bei denselben Namen und Fragen 14 von 16 gewesen.
Die beiden Fehler hatten die Entwicklung der neuen Auslese
angeregt. Diese Wiederholung prüft die Verbesserung unter
bekannten Bedingungen.

| Erster und letzter Ordner | A sichtbar | B sichtbar |
|---|---|---|
| Brnx und Ymint | y | x |
| Brny und Xmint | x | y |
| Brinaax und Ymint | y | x |
| Brinaay und Xmint | x | y |
| Brinaxy und Ymint | y | y |
| Brinayx und Ymint | y | x |
| Brinaxy und Xmint | x | y |
| Brinayx und Xmint | x | x |

Das Labor stellte im isolierten Debian-13-Gast je zwei Ordner
über Thunar her. Aufgabe.txt und Terminal waren geöffnet.
Nach der gesperrten Vorschau erzeugte NERVA die Liste selbst
mit l, s und Enter. Anschließend wechselte das Labor die
Aufgabe. A fragt nach dem ersten Zeichen des letzten Ordners,
B nach dem letzten Zeichen des ersten Ordners. Nur das
Sensorbild und die Kopien eigener Tasten erreichten das Netz.
Es begann jeden Durchgang mit demselben eingefrorenen
[H267-Zustand](H267-results.md) mit einer Million Kernzellen.

## Was sich beim Tausch änderte

Bei gleicher Frage und identischem letztem Namen unterschieden
sich die beiden ersten Fragebilder von Brinaxy und Brinayx
jeweils an 164 Stellen, davon 76 nach der Binarisierung.
Alle Änderungen lagen in den beiden vertauschten Zeichenzellen.
Die bewegliche Auslese fand die passende Gruppe des ersten
Namens nur noch bei Versatz +20 Pixel. Unter A blieb die Taste
jeweils gleich. Unter B wechselte sie beide Male von y nach x.
In den Durchgängen 9 und 12 gewann damit erstmals y.
[H270](H270.md) trennt diese Beobachtung von der Kausalprüfung.

Alle 16 Antworten erschienen im ersten freien Antwortfenster
und blieben als einzelner, ungesendeter Buchstabe stehen.
Es gab keine zusätzlichen Tasten. Der Abstand zum nachfolgenden
Schriftbild kann die Auswahl erklären. Der Abruf wurde extern
entworfen und auf früheren Bildern kalibriert. Eine erworbene
allgemeine Regel zum Wortende ist damit offen.

## Aufzeichnung und Kontrolle

272 Fenster, 64 eigene Tasten, 16 vollständig reproduzierte
Endzustände. Die Kamera hielt 469,1 Sekunden mit 4 691 Bildern
einschließlich 269 Wiederholungen fest. Die Prüfung von
1 491 Aufgabenbildern ergab eine maximale Helligkeitsabweichung
von 9 bei erlaubten 24 Stufen. Die Sensorbilder wurden
verlustfrei geprüft. Prüfprotokoll SHA-256
`9656a5b8edf43c3ceefb8d71a51f081c69d5728ad624a055c27cbfe314cb9e36`.
Die durchgehenden Filme und die Kalibrierschritte bleiben lokal.

Ein Vergleich der Wiederholung mit H262 muss die Rohbilder
berücksichtigen. In Durchgang 6 weichen in Fenster 9 bereits
262 Pixel der oberen Leiste ab. Die binäre Maske bleibt gleich,
die Zahl der Motorimpulse im Fragefenster sinkt von 398 auf 390.
Beide Male erscheint x. Für die isolierte Wirkung des Randes
vergleicht H270 die Programme auf jeweils identischen Bildern.
