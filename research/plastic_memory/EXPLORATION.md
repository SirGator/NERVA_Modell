# Ein Feld pro Beobachtung, auch beim Lernen

Nach den Versuchen mit vollständiger Sicht während des Einprägens
prüfen wir erstmals in dieser Reihe einen geschlossenen Ablauf.
Das Netz bestimmt selbst, welche Lernerfahrungen es sehen kann.
Die Frage nach selten besuchten Zuständen ist durch Arbeiten zur
[zählbasierten Exploration](https://arxiv.org/abs/1606.01868)
motiviert. Wir verwenden die Besuchszahl als zusätzlichen sensorischen
Antrieb bei der Blickwahl. Es gibt keine Belohnungsfunktion und kein
Anlernen eines Werts für erfolgreiche Handlungen.

## Plan vor dem Versuch

* 32 weitere Umgebungen mit Startwerten 6631 bis 6662. Wie in der
  [Blickaufgabe](FOCUS.md) gibt es acht Kontexte und drei Felder.
  Neun Lerndurchgänge mit je acht Beobachtungen pro Kontext. Jede
  Kombination aus Kontext und Wert tritt pro Feld genau einmal im
  Durchgang auf. Ein zehnter Durchgang mit neuen vollständigen
  Szenen dient zur Prüfung. Schnelle Paare ohne zusätzlichen Schutz.
* Zu Beginn jedes Durchgangs wählt das Netz einmal je Kontext einen
  Ort. Die Umgebung sendet ihm bei jeder der 64 folgenden Erfahrungen
  nur das Kontextsymbol, den ausgewählten Wert und die beiden
  zeitlich geordneten Ausgangsimpulse. Die beiden verdeckten Werte
  und der richtige Ort werden nie übertragen. Der nächste Durchgang
  beginnt mit dem Stand desselben Simulators.
* Drei Regeln, gleicher Zugang. Der erste Antrieb S ist die Summe
  der acht absoluten Kontaktdifferenzen. Der zweite Antrieb U beträgt
  8/(1 + n), wobei n die Zahl bisheriger Besuche dieses Feldes in
  diesem Kontext in ganzen Durchgängen ist. Das Maximum von S, U
  oder S + U entscheidet. Bei Gleichstand gewinnt der erste Ort.
  U allein führt zu regelmäßigem Wechsel. Angegeben werden auch
  die Abdeckung der Orte und der Anteil der Durchgänge, in denen
  das tatsächlich relevante Feld gewählt wurde.
* Nach einem, drei, sechs und neun Durchgängen wird die Verknüpfung
  ohne weiteren Erkundungsantrieb ausgelesen. Zuerst wird allein
  anhand von S gewählt und dann genau ein Feld geöffnet. Das
  Antwortpotenzial wird getrennt und ohne Lernen gemessen.
  Antworten und Prüfszenen gelangen nie zurück in den Lernprozess.
* Hauptvergleich ist der Anteil richtiger Antworten nach neun
  Durchgängen für S + U gegenüber S. Zweiter Vergleich ist S + U
  gegenüber U. Jeweils 2 000 paarweise Ziehungen ganzer Folgen
  mit Zurücklegen und Startwert 6663. Kein Anspruch auf optimale
  Erkundung. Die Vergleiche mit dem früheren Versuch verwenden
  verschiedene Mengen sichtbarer Lerninformation.
