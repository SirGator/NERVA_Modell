# Zusatzversuch · Information und Speicherplätze

Die [Kontextprüfung](CONTEXT.md) hat die Konfliktzahlen und den
Abruf bei 256 Plätzen bereits gezeigt. Die folgende Abstufung
wird vor dem ersten Lauf über die Kapazitäten festgehalten.
Sie dient der Erklärung der bekannten Ergebnisse.

## Kontrollierter Vergleich

* Dieselben 27 Lernzeilen mit Original und eindeutiger zweiter
  Formulierung sowie getrennt die 28 künstlichen Paare mit
  bestätigter Bedeutung aus der Kontextprüfung. Weder weitere
  Beispiele noch neue Zielwerte ergänzen.
* Bei gleicher Unterrichtsfolge einmal nur den ersten Text,
  einmal denselben Text auf beiden Eingängen und einmal beide
  unterschiedlichen Rollen mit je eigener Formulierung zeigen.
  In allen Bedingungen ist der Grundausgang stumm. Dadurch zählt
  nur der Abruf aus der Schaltung mit begrenzten Plätzen.
* Ansonsten dieselbe Regel `always`, dieselben Zielklassen und
  dieselbe exakte Konjunktion wie im persönlichen Lernspeicher.
  Ein unbesetzter Platz gibt keine Antwort. Bei widersprüchlichem
  Unterricht ersetzt der letzte Zielwert eines noch belegten
  Schlüssels den vorherigen. Volle Belegung verdrängt den
  am seltensten bestätigten und bei Gleichstand ältesten Eintrag.
* Kapazitäten 0, 1, 2, 4, 8, 12, 13, 14, 16, 20, 23, 24, 25, 27,
  28, 32, 64, 256. Bei null Plätzen dient die eingefrorene Regel
  als Kontrolle. Reihenfolge des Materials und ihre Umkehrung
  sowie 32 zufällige Reihenfolgen nach SHA-256 von Präfix 13101
  bis 13132 und laufender Zeilennummer. Bei jeder Belegung ein
  vollständiger Durchgang, dann alle Abfragen ohne weiteres Lernen.
  Die Reihenfolge der Testfragen bleibt konstant.

## Messung

Je Bedingung tatsächliche Treffer, Abdeckung, belegte Plätze,
Verdrängungen, Mittelwert und Spannweite über die 32
Permutationen. Die Kontrollreihenfolgen getrennt ausweisen.
Im Idealfall zählt für jeden unterscheidbaren Code die häufigste
dazugehörige Klasse. Die Summe der k größten dieser Werte ist
die erreichbare Obergrenze bei k Plätzen, einschließlich einer
Null für nicht benötigte Plätze. Diese Grenze kennt die Ziele
und wird separat von der Lernregel berechnet. Den tatsächlichen
Abruf und die optimale Trefferzahl für beide Kopierbedingungen
auf Gleichheit prüfen. Verbleibende Verluste durch Mehrdeutigkeit,
zu wenig Platz und die Belegungsregel getrennt angeben.

Die Zahl der Plätze misst hier die verfügbare Zahl von
Koinzidenzzellen. Die Zahl der aktiven Kontakte, die Zahl der
Eingangssignale und die Rechenkosten sind dadurch nicht
festgelegt. Ergebnisse gelten für wiederholte Beobachtungen
dieser kleinen Konfliktmengen. Der Transfer auf andere Texte
wird separat gemessen.
