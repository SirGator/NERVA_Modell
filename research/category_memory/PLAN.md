# Vergleich vor Erzeugung der Wortgruppen

13. Dezember 2026. Die bisherigen deutschen Testwerte sind bekannt.
Auf MTOP-Entwicklung führen bei korrekter Absicht 129-mal zu wenige
Angaben, 129-mal zu viele, 125-mal geänderte Grenzen bei derselben
Multimenge von Rollen, 41-mal andere Rollen bei gleichen Grenzen und
23-mal weitere Unterschiede zum Fehler. In 5 087 von 8 950 Worttypen
liegt nur ein Vorkommen vor. Auf MASSIVE sind es 4 051 von 7 274.

## Erste Stufe

Die beiden Trainingsmengen getrennt verwenden. Die erste Stufe sieht
ausschließlich die normalisierten Wörter der Trainingssätze. Jedes
Wort sammelt binäre Hinweise aus den beiden nächsten Positionen links
und rechts sowie dem unmittelbaren Paar um das Wort. Wiederholungen
durch gestufte Zähler abbilden. Hinweise müssen bei mindestens zwei
Worttypen vorkommen, je Wort höchstens 128 aktive Eingänge. Keine
Zielausgänge, Wortartlisten, vortrainierten Wortvektoren oder
Markierungen in dieser Stufe.

In zwei getrennten Populationen 32 und 128 Gruppen bilden. Ein
Worttyp aktiviert seine Eingänge gleichzeitig. Eine Zelle summiert
die Kontakte zu denen, die sie aus früheren Zuteilungen gespeichert
hat. Konkurrenz über den Strom geteilt durch die Länge des
Kontaktvektors. Der bisherige Gewinner bleibt bei Gleichstand.
Andernfalls der erste unter den besten. Die Zentren anschließend
aus den neu zugeteilten Mustern aufbauen. Höchstens 16 Schritte
nach der anfänglichen Zuordnung. Schritte, Gruppenbelegung und
Zielwert sichern. Nullprofile gesondert markieren.

## Kontrollvergleich

1. Bisherige Anwendung einschließlich der festgehaltenen Hauptabsicht.
2. Zusätzlicher Vorwärtsleser mit größerem Wortumfeld,
   Großschreibung, Zeichenform und Vorkommenshäufigkeit.
3. Derselbe Leser mit beiden gelernten Gruppen pro Wort und
   Kombinationen der Gruppen benachbarter Wörter.
4. Zum Vergleich die Gruppenpaare gemeinsam zwischen Wörtern
   derselben Trainingshäufigkeit vertauschen. Drei feste
   Permutationen mit Startwerten 17011, 17012, 17013. Damit bleiben
   Gruppengrößen und Vorkommenszahlen der Gruppen erhalten.
   Die tatsächlichen Eingänge und Kontakte zählen.

Alle neuen Leser verwenden dieselben vorhergesagten Trainingsabsichten
aus den acht getrennten Faltungen. Acht Durchgänge der Regel für
ganze Pfade, gleiche Satzreihenfolge und gleiche Begrenzung der
Eingangskanäle. Unbekannte Wörter erhalten eine eigene Kennzeichnung.
Betrachtet werden die zusätzlichen Vorwärtssignale gemeinsam mit den
bisherigen Anfangs- und Endsignalen über denselben Pfad. Gewichte
für das Zusatzsignal 0, 0,25, 0,5, 0,75, 1. Kanal ohne Markierung
im Zusatzsignal um −0,25, −0,125, 0 oder 0,125 verschieben.
Bei Gleichstand kleinerer Anteil, danach kleinere absolute
Verschiebung und dann die kleinere Verschiebung. Für den Einsatz
zwischen bisherigem, erweitertem und gruppiertem Leser auf Entwicklung
wählen. Die Vertauschungen bleiben Kontrollen. Gleichstand bevorzugt
den einfacheren Leser in angegebener Reihenfolge.

## Erfolgskriterien

Primär vollständige äußere Aufträge. Hauptkontrast auf beiden
Testmengen bei gleicher Gewichtung von Zusatzsignal und bisherigem
Signal mit Verschiebung −0,125. Gelernte Gruppen gegen die mittlere
Trefferquote der drei Vertauschungen und gegen die erweiterte
Wortsicht. Die Wahl auf Entwicklung zusätzlich gegen den bisherigen
Leser und die frühere GELECTRA-Referenz. Auf MTOP die ganze
Baumstruktur mit unverändertem innerem Leser vergleichen. Weitere
Teilmengen sind neue Wortgruppen, Anfragen mit Wörtern außerhalb
des Trainingsvokabulars und verschachtelte Anfragen. Unsicherheit
wie [zuvor](../segment_memory/PLAN.md) durch 4 000 paarweise
Wiederziehungen ganzer Wortgruppen. Testvorhersagen jeweils vor der
Bewertung sichern. Alle Aussagen gelten für bereits bekannte Tests.
