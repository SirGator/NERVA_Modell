# H122 · Veränderte Rückmeldung kommt selten bis zum Motor

**In 30 von 42 Prüfungen wurde mindestens eine Taste zurückgemeldet.
In allen 30 änderte sich bei beiden Eingriffen der Kern im ersten
betroffenen Takt. In keiner der Prüfungen änderte sich ein Motorimpuls
oder eine Tastenwahl.** Auch später bis zum Ende der jeweils acht
freien Entscheidungen blieb die Wahl gleich.

[Vorabplan](H122.md) · [Untersuchung](route_contrast.py) ·
[Versuch im Gast](H120-results.md) · [Lokale Eingriffe](H121.md)

Die erste rückgemeldete Taste war 16-mal B und 14-mal T. In den
übrigen zwölf Prüfungen blieb das Netz durchgehend still. Wir
unterbrachen einmalig die Zustellung der ersten Kopie an alle
256 Empfänger oder schickten sie an die nächste Empfängergruppe.
Der ursprüngliche Kopieimpuls selbst blieb in beiden Fällen
unverändert, ebenso die gesamte Helligkeits- und Änderungssensorik.
Es gab keine neue Eingabe in Debian.

### Was veränderte sich noch?

Die Werte zählen Prüfungen mit wenigstens einer Änderung der
jeweiligen Messgröße. Die beiden Interventionen liefen getrennt
an denselben 30 Vorgeschichten.

| Messgröße | Zustellung fällt aus | Gruppe zyklisch verschoben |
|---|---:|---:|
| Regionale Impulszahlen im Kern | 30 | 30 |
| Ankünfte an den 29 Motorzellen | 8 | 10 |
| Impulse der Motorzellen | 0 | 0 |
| Geänderte Wahl im nächsten Fenster | 0 | 0 |
| Geänderte Wahl bis zum Ende | 0 | 0 |

Ab dem Zustelltakt als Takt null änderten sich die ersten
Motorankünfte beim Wegfall zweimal in Takt 1, zweimal in Takt 5
und viermal in Takt 11. Die Umleitung ergab zusätzlich zweimal
einen Unterschied in Takt 11. Bei shift und frozen gab es in
beiden Eingriffen keine veränderte Motorankunft. Bei strong nach
Unterricht änderte für das neue Auftragspaar nach leerer Vorschau
nur die Umleitung die Ankünfte. Weder die Zahl der erreichbaren
Empfänger noch die Größe der eigenen Kopie allein beschreiben
diese Wirkung.

Der [Lean-Nachweis](https://github.com/SirGator/NERVA_Math/blob/b93876591c57b2e1c97c6f9cf2825dc5c35bb75f/research/validation/CheckTerminalCopyContrast.lean)
behandelt die gleiche Anzahl und Stärke pro Region bei Umleitung
sowie die Grenzen der Zuordnung zu einem Ort. Bei direktem Ausschluss
der Motorquellen kann im Zustelltakt selbst noch kein Unterschied
durch diesen Weg ankommen. Die Abwesenheit eines beobachteten
Ausgangseffekts schließt einen inneren Unterschied nicht aus.

Der Vergleich umfasst 126 Nachläufe zu je neun Fenstern einschließlich
Vorschau. Alle 42 unveränderten Referenzen und alle 24 Gegenläufe
ohne Kopie reproduzierten die Messungen und vollständigen Endstände
exakt. Die 60 tatsächlich wirksamen Eingriffe erlaubten die ganze
Beobachtung bis zum Ende, weil die Eingaben und Ausgaben gleich
blieben. Die Untersuchung gilt für diese kurzen Zustandsfolgen mit
nur zwei verschiedenen ersten Tasten. Ob später eine veränderte
Handlung folgte, wurde nicht gemessen.

### Reproduktion

Aus `NERVA_Modell/research` mit der abgeschlossenen H120-Aufnahme
A und einem neuen privaten Verzeichnis J. Der Variantenparameter
ist nur im lokalen Prüfprogramm vorhanden.

```bash
umask 077
python3 -B -m intrinsic.route_contrast "$A" "$J/programs"
python3 -B -m intrinsic.route_contrast "$A" "$J/programs" "$J/result.json"
```
