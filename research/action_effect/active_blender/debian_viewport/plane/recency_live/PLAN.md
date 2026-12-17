# Gepaarter Live-Pilot zur motorischen Wiederholungshemmung

Ein vorab festgelegter neuer Netzstart 95821. Vier voneinander unabhängige
netzlose Debian-Live-Gäste, höchstens zwei gleichzeitig. Geometrie,
Kameramitte, Zuordnung der Pfeiltasten und schreibgeschützte Medien
stammen aus dem bestehenden [Vier-Port-Versuch](../live_choice/README.md).
Links, Rechts, Unten und Oben entsprechen Ports 0 bis 3. Der dauerhafte
Desktop ist an keiner Erfassung beteiligt.

Der vorab festgelegte Host stammt aus `872848d4cad1e78fc43fef24c581ce8a3416c8da`
und hat SHA-256 `0e543e0aa51b33ad4fc73c004cf7218316ca954e7c736af67601761c01ff906c`.
Die Vorlagen besitzen jeweils 13.135 Zellen und 1.222.040 Kontakte.

Die drei nativen Arme verwenden denselben Graphen, dieselbe
Initialisierung, die frühe Vorhersagebedingung und den intakten
Aktionswirkungspfad. Der einzige experimentelle Unterschied ist
die neue lokale Spur: intakt und lernend, unterbrochene
Ausgangskontakte und lernend, oder intakte Schaltung bei eingefrorenen
Gewichten. Der vierte Gast erhält gleichverteilt gezogene Pfeiltasten,
mit `Random(95821 ^ 0xD17E)`. Der Erwartungswert und die Auswertung
werden dem Gewebe nicht übergeben.

Jeder native Arm erhält vor der freien Wahl zwei Durchgänge über
dasselbe archivierte Achterpaket des bisherigen Versuchs, also 16
quittierte Erfahrungen und vier Bestätigungen pro Anschluss. Danach
32 freie Gelegenheiten je Gast. Jeder native Vorschlag wird anhand
seiner Quoren nachvollzogen. Ein Abstand von mindestens 50 µs im
43-ms-Lesefenster bestimmt die Wahl. Fehlendes eindeutiges Quorum
bedeutet Warten. Nach Druck und Freigabe mit Blender-Meldung oder
nach Warten werden nur die bestätigte Aktion und die tatsächlich
gemessenen Differenzimpulse zurückgeführt. Der Startzustand des Gasts
und die Eingaben werden durch Hashes und originale Bildmessungen
geprüft. Es gibt keinen Ersatz fehlerhafter oder wirkungsloser Schritte.

Technisches Kriterium sind vollständige 128 Gelegenheiten und ihre
physischen Quittungen, korrekte Bildbewegung bei allen Schritten,
phasische Aktivität ausschließlich bei physischer Bewegung und
exakte unabhängige Reproduktion aus den privaten Bildern und dem
festgelegten nativen Programm. Source-Commit, Binärhash und gleiche
Netzbudgets werden vor der Erfassung festgehalten. Bei der ersten
freien Bestätigung mit physischer Bewegung darf im intakten Arm
nur der bestätigte Motorport erstmalig ein positives Spurgewicht
erhalten. Der Vorlauf darf diese Spurgewichte noch nicht erhöhen. Ein Fehler oder
vorzeitiger Abbruch bleibt dokumentiert. Rohbilder bleiben privat.

Primär berichten wir je Arm die besuchten Stellungen einschließlich
der Mitte, neue gerichtete Übergänge außerhalb der acht Übungswege,
Bewegungen und Randanschläge. Das vorläufige Erkundungskriterium
verlangt für intakt strikt mehr Stellungen und neue Übergänge als
jede Kontrolle und mindestens so viele Bewegungen wie die
Gleichverteilung. Die Menge ausgeschlossener Übungswege gilt für
alle Arme. Ergänzend zählen wir horizontale Wahlen, Wartefälle,
direkte Wiederholungen wirkungsloser Tasten, vorhandene frühe
und späte Quoren je Port und lokale Hemmungs- und Lernereignisse.
Quoren vor 30 ms werden in dieser Auswertung als früh gezählt.
Ein einzelner gepaarter Netzstart trägt keine Aussage über die
Verteilung über weitere Initialisierungen. Die Vergleichsarme
erleben nach Beginn der freien Wahl unterschiedliche Folgen,
die aus ihren jeweiligen Entscheidungen entstehen.
