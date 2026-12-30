# Darf ein ungeübtes Zeichen die Motorik auslösen?

Wir untersuchen eine zusätzliche Aufgabe für das
[kontinuierlich lernende Modell](continuous.md). Bei einem
angeforderten Zeichen mit demonstrierter Bewegung soll genau
diese Bewegung eindeutig gewinnen. Bei einem angeforderten
Zeichen ohne demonstrierte Bewegung soll die Motorik ganz still
bleiben. Bei einem leeren Ziel gilt weiterhin dieselbe Ruheforderung.
Die interne Bildauswahl wird getrennt geprüft. Das Ziel für
ungeübte Zeichen ist eine Festlegung für diesen Versuch.

## Was bereits bekannt ist

Die [Prüfung geladener Modelle](regulation_reload.md) zeigte bei
r und y häufig Motoraktivität trotz exakter innerer Auswahl.
Bei früher untersuchten Netzen kann ein ungeübtes r eine höhere
Anregung einzelner Motorzellen erzeugen als ein geübtes m in
anderer Größe. Eine offene Rechnung mit den bereits bekannten
Elektroden legte eine Begrenzung der ausgehenden Gewichte nahe.
Die vier Starts 30810 bis 30813 der [Vorserie](selectivity.py)
laufen bereits. Auf Start 30810 gelingt mit der gewählten Grenze
die richtige Bewegung bei allen geübten Zeichen. Acht der neun
Kombinationen aus ungeübtem Zeichen und neuer Ansicht bleiben
vollständig still. Bei y in der Ansicht joint tritt eine Bewegung auf.

## Vier Schaltungen je Start

Alle Netze lernen S zweimal mit je 48 Übungen. Die bekannte
[Begrenzung eingehender Gewichte](retention.md) gilt während der
Übung. Bei den beiden Eingriffen wird erst am Ende eine Kopie
für die Messung angelegt. In ihr gilt je Zelle ein zusätzliches
[lokales Limit][native]. Die 32 Motorzellen erhalten ihre
Schwellen in vier Gruppen mit je acht gleichmäßigen Stufen.

| Variante | Schwellen der Motorzellen | Zusätzliche Grenze beim Abruf |
|---|---|---|
| Bisheriges Modell | 0,105 bis 0,41 | Keine |
| Höhere Schwellen | 0,225 bis 0,37 | Keine |
| Ausgänge | 0,042 bis 0,09 | 0,05 je visueller Zelle für 32 Motorverbindungen |
| Eingänge | 0,042 bis 0,09 | 0,125 je Motorzelle für 128 Eingänge |

Das Eingangsbudget lässt höchstens 4,0 Gewichtseinheiten an den
4.096 Motorverbindungen zu. In den bisherigen Übungsbildern sind
78 der 128 visuellen Zellen vertreten. Mit je 0,05 an diesen
78 Zellen und den unveränderten Anfangsgewichten der übrigen 50
ergeben sich höchstens 4,06. Die tatsächlich verfügbare Summe
hängt von den Bildern und der Übung ab. Die beiden Grenzen
bewirken keine exakte Gleichheit der Endgewichte.

## Messung und Bewertung

Die beiden gegensätzlichen Fragebedeutungen werden auf denselben
Bildern geprüft. Die 336 Fragen je Bedeutung verwenden alle
geordneten Paare unterschiedlicher Inhalte aus i, m, c, x, h, r,
y und einem leeren Bild, beide Fragen und die drei ungeübten
Ansichten zoom2, joint und bold. Hinzu kommt eine Leerprobe.
Je Start und Variante ergeben sich 336 geforderte Bewegungen,
252 angeforderte ungeübte Zeichen und 84 leere Ziele. Ein
Gleichstand aktiver Motorgruppen gilt in allen drei Fällen
als Fehler.

Hauptgröße ist das Mittel aus dem Anteil richtiger Bewegungen
bei geübten Zeichen und dem Anteil vollständiger Ruhe bei
ungeübten Zeichen. Ein Netz, das immer still bleibt, erreicht
damit 50 %. Zusätzlich zählen wir die bisherigen 18 vollständigen
Fälle aus je 24 Entscheidungen, die innere Auswahl, die Motorik
bei leerem Ziel und die beiden Richtungen gemischter Paare.

## Festgelegte Hauptvergleiche

Die [erste Serie](selectivity_confirmation.py) verwendet 24 neue
Starts von 30816 bis 30839 mit demonstrierten Zuordnungen für
i, m, c und x. Wir verlangen für die Ausgangsbegrenzung folgende
Unterschiede.

1. Mehr als drei Prozentpunkte Vorteil im Mittel der beiden
   Anteile gegenüber den höheren Schwellen.
2. Mehr als drei Prozentpunkte Vorteil in derselben Größe
   gegenüber der Eingangsbegrenzung.
3. Bei geübten Zeichen weniger als zwei Prozentpunkte Verlust
   richtiger Bewegungen gegenüber dem bisherigen Modell.

Jeder Vergleich erfordert eine Untergrenze über der genannten
Grenze im zweiseitigen 98,33-%-Intervall aus 99.999 Ziehungen
ganzer Starts. Zusätzlich muss die obere einseitige Binomialsumme
für die Zahl der Starts oberhalb dieser Grenze unter 0,05 / 3
liegen. Ein Gleichstand beim dritten Vergleich liegt über der
Grenze von minus zwei Punkten.

## Alle 35 Gruppen geübter Zeichen

Eine zweite [Serie](selectivity_rotation.py) prüft 30840 bis
30909. Jede mögliche Gruppe aus vier der sieben Zeichen erhält
auf zwei Starts Motorübungen. Die übrigen drei Zeichen kommen
nur in der Prüfung vor. Welches Zeichen eine Bewegung auslösen
soll, wechselt damit systematisch. Die vier Varianten werden
unverändert übernommen. Wir berichten die getrennten Ergebnisse
jedes Zeichens in beiden Rollen und die mittleren Unterschiede
zwischen den Varianten. Dieser Teil ist beschreibend. Zwei Starts
je Gruppe reichen für sich allein kaum zur Schätzung der
Streuung. Veränderungen der Bildbasis außerhalb dieser sieben
Zeichen und der bisherigen Ansichten werden hier noch nicht geprüft.

[native]: https://github.com/SirGator/NERVA_Modell/blob/869997f9eeafddf4bad818996c2de1d24d7a542f/research/examples/sensory_organization/timed_visual/budget.rs
