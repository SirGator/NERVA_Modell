# Beobachtete Umkehr der Anfangspräferenz

Zusatzdiagnose vor der fachlichen Auswertung, nach dem ersten
numerischen Nachlauf auf XQuAD. Können wir für die tatsächlich
gewählten Anfangspositionen das im
[Lean-Modul](../../../NERVA_Math/research/lean/Research/Model/BindingReader.lean)
behandelte Verhaltensmuster unmittelbar nachweisen?

Für die Hauptmessung mit 1 190 Fragen betrachten wir jeweils das
vom gekoppelten Leser gewählte Fenster und das gewählte Ende.
Wir bestimmen innerhalb aller dort zulässigen Anfänge den besten
Grundstrom. Ist der unter zeitlicher Kopplung gewählte Anfang
verschieden, prüfen wir, ob sich die Reihenfolge der beiden
Kandidaten an einem anderen zulässigen Ende strikt umkehrt.
Der umgekehrte Vergleich muss dieselben Texteingaben und exakt
dieselben Anfangspositionen verwenden. Bei mehreren Gegenbeispielen
wird die stärkste Umkehr gewählt, bei Gleichstand die früheste.

Gemessen werden die Zahl der unterschiedlichen Anfänge,
die Zahl der strikten Umkehrungen und die Untergrenze des
gleichmäßigen Fehlers einer additiven Annäherung an genau diese
vier Zahlen. Wir berichten den Median dieser Grenzen für die
Fälle mit Umkehr. Das zweite Ende kann ein schlechtes Zitat
ergeben. Die Diagnose beschreibt die Kopplung der Bewertung,
keinen inhaltlichen Vorteil. Keine Auswahl nach Referenzantworten.
