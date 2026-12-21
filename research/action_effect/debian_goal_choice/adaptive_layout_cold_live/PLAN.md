# Sensory-Kaltstart bei zunächst unwirksamer Taste

Die native Vorprüfung verwendet das Bildmuster mit Buchstabe A
für die Netzstarts 94600–94663 in beiden A/B-Belegungen. Sie endet
nach dem ersten nativen Effekt oder spätestens nach 16 Vorschlägen.
Der Versuch prüft, ob vor jedem Erfolg fünf gleiche unwirksame
Tastenanforderungen aufeinanderfolgen. Die Vorprüfung verwendet
archivierte physische Effekte, ohne neue VM-Bilder aufzunehmen.

Für die Live-Prüfung werden die kleinsten Seeds je Belegung mit
vier anfänglich gleichen unwirksamen Anforderungen und anschließend
einem wirksamen nativen Vorschlag verwendet. Je Netzstart läuft ein
frischer Offline-Gast. Er verarbeitet zwölf Gelegenheiten für vier
parallel initialisierte Motorhosts mit identischem Netzstart:
Kontrolle, globaler Regler und fehlversuchsbasierter Regler mit
Schwelle vier beziehungsweise drei. Ein stabiler Bildkontext und
eine feste physische Belegung gelten innerhalb jedes Gastes.
Die Hosts erhalten nur ihre eigenen physischen Rückmeldungen.
Gezählt werden der Zeitpunkt des ersten Effekts, Interventionen und
wirksame eigene Vorschläge in der zweiten Hälfte. Die gezielt
gewählten Seeds dienen der Prüfung des Auslösers.
