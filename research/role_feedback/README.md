# Wenn die Wortrollen die Absicht ändern

[Ergebnisse](RESULTS.md) · [Wiederholung](REPRODUCE.md) ·
[ursprünglicher Plan](PLAN.md) · [Stabilität](STABILITY.md)

Bei „Wo in Berlin arbeitet Jana?“ sind „Arbeitgeber erfragen“ und
„Ort erfragen“ plausible Lesarten. Die erste Stufe der geprüften
Anwendung bevorzugt den Arbeitgeber. Die erkannten Angaben „Berlin“
und „Jana“ gehen als Ort und Kontakt in eine zweite Bewertung ein.
Der Rückweg ändert die Wahl auf „Ort erfragen“.

Die Anwendung liefert eine strukturierte Interpretation eines
deutschen Auftrags. Sie kennt die Antwort auf die Frage nach Janas
Arbeitsort dadurch noch nicht. Sie führt keine Handlung aus und
speichert keine persönlichen Korrekturen. Für den bisherigen
persönlichen Lernspeicher gibt es das [separate Werkzeug](../role_memory/README.md).

## Ausprobieren

Nach dem [lokalen Aufbau](REPRODUCE.md) aus `NERVA_Modell/research`
mit gesetztem `NERVA_LAB` und dem Pfad zum jeweiligen Lauf.

```bash
bash role_feedback/ask.sh --erklaeren 'Wo in Berlin arbeitet Jana?'
bash role_feedback/ask.sh --json 'Wie wird das Wetter morgen in Berlin?'
bash role_feedback/ask.sh --tokenisiert 'Wer ist morgen im Büro ?'
bash role_feedback/ask.sh --massive 'Spiele Musik von Adele'
bash role_feedback/ask.sh --liste
```

Der erste Aufruf liefert mit dem geprüften MTOP-Leser

```text
Ort erfragen
  Ort  Berlin
  Kontakt  Jana
Erste Wahl war „Arbeitgeber erfragen“, die Alternative „Ort erfragen“.
Der Rückweg hat die Wahl geändert.
```

Mit `--json` bezeichnen `start` und `end` nullbasierte Zeichenpositionen
nach NFC-Normalisierung, mit exklusivem Ende. Mit `--erklaeren` kommen
die konkurrierenden Absichten, der erste Abstand in Einheiten von
1/1 024, die verwendeten Leser und die tatsächliche Entscheidung hinzu.
`--tokenisiert` übernimmt die vorgegebenen Trennungen zwischen
MTOP-Wörtern. Standardmäßig trennt die Anwendung Satzzeichen selbst.

MTOP bietet 113 gelernte Absichten und 74 Arten von Angaben.
`--massive` schaltet auf einen getrennten Leser mit 60 Absichten und
55 Rollen um. Die deutschen Anzeigenamen dienen der Ausgabe.
Bei einem Gleichstand kann die Absicht offen bleiben. Unpassende,
mehrdeutige oder fachfremde Eingaben können trotz klarer numerischer
Wahl falsch eingeordnet werden.

## Wie die Entscheidung entsteht

1. Zwei Absichten kommen aus einem [gelernten Wettbewerb](../allocation/README.md)
   über Wörter, Wortpaare und Zeichenfolgen. Der Leser nutzt die
   neuronalen und synaptischen Bausteine von NERVA.
2. Unter jeder Absicht markieren weitere Leser Beginn und Fortsetzung
   der Argumente. Sie verarbeiten Wörter, Nachbarn und den vorherigen
   Rollenkanal. Eine explizite Suche findet die beste zulässige Folge.
3. Der Rückleser bewertet die Absichten erneut. Bei MTOP ersetzt
   er markierte Angaben durch Symbole für ihre Rollen. Ein Wechsel
   benötigt hier Zustimmung unter beiden Lesarten. Bei MASSIVE
   erhält der ausgewählte Rückleser ausschließlich die Rollenfolge.
4. Eine [NERVA-Zelle](../examples/fast_memory/feedback.rs) prüft
   den Widerspruch zwischen den beiden Sichten. Beim Wechsel liefert
   die andere Lesart auch ihre eigenen Argumente. Danach endet die
   Verarbeitung. Beide Bewertungen können vom selben Fehler abhängen.

Auf MTOP sind **2 473 von 3 549** Aufträgen mit der vorab festgelegten
Rückmeldung vollständig richtig. Ohne Rückmeldung sind es 2 461.
Die [spätere Sequenzregel](PATHS.md) führt im gewählten Werkzeug zu
2 494 mit vorgegebenen Wortgrenzen und 2 492 bei freiem Text.
Die auf derselben Aufgabe angepasste deutsche GELECTRA-Referenz
erreicht mit vorgegebenen Wortgrenzen 2 622. Die
[Suche nach weiteren Angeboten](OFFERS.md) und die
[zweite Rollenwahl](CHOICE.md) erklären, warum zusätzliche richtige
Möglichkeiten allein die Ausgabe noch nicht verbessern.

## Was Lean absichert

Im Schwesterprojekt `NERVA_Math` behandeln
[RoleFeedback](../../../NERVA_Math/research/investigations/RoleFeedback.md)
und [PathUpdate](../../../NERVA_Math/research/investigations/PathUpdate.md)
35 Sätze zu Schwellen, Rückkopplung, erreichbaren Korrekturen
und der Änderung von Kontaktgewichten. Die ausführbare Nachrechnung
beginnt bei gemessenen Potenzialdifferenzen und Trefferbits.
Die Bewertungen der natürlichen Sprache und die Fließkommarechnung
des gesamten Programms bleiben empirisch zu prüfen.

## Bezug zur Forschung

[E et al.](https://aclanthology.org/P19-1544/) untersuchen den Austausch
zwischen Absicht und Rollen in beiden Richtungen. Hier beschränken wir
den Rückweg auf eine messbare Entscheidung zwischen zwei Hypothesen.
[Collins](https://aclanthology.org/W02-1001/) behandelt diskriminatives
Lernen von Folgen. Die begrenzte Änderung nach einem konkurrierenden Pfad
orientiert sich an [Crammer et al.](https://www.jmlr.org/papers/v7/crammer06a.html).
Merkmale, Lehrer, Suche, Kontaktänderung und zeitliche Mittelung sind
explizit programmiert. Es gibt keinen externen globalen Reward.
Die Unterrichtsbeispiele tragen Zielmarkierungen. Die Kopplung der
Leser ist vorgegeben. Ob eine solche Arbeitsteilung von selbst entsteht,
bleibt offen.
