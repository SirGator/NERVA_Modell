# Lokale Habituation der kontextabhängigen Motorhemmung

Eine lokale Häufigkeitsspur verminderte den Einfluss wiederkehrender Merkmale auf frisch erworbene Hemmung. Die Netze erreichten in beiden Blender-Szenen mehr Positionen und Übergänge als mit der bisherigen Regel. Sie verloren gleichzeitig einen großen Teil der verzögerten Freigaben bereits bestätigter Bewegungen. Die vorab festgelegten Anforderungen an Spezifität und Exploration blieben in beiden Szenen bei **0/6** Netzstarts. [Nativer Graph und Vorabplan](https://github.com/SirGator/NERVA_Modell/blob/61d6d4edbcf9abd2b2c20b6c0a2009f365226a6c/research/action_effect/affordance_native_opponent/RECENCY_HABITUATION_PLAN.md)

## Kontrollierter Vergleich

Sechs Netzstarts pro Szene und Arm erhielten je 16 identische Ausgangserfahrungen aus der Originalszene. Danach wählten sie 64 Handlungen unter Verwendung einer vollständigen, physisch aufgenommenen Übergangstabelle. In der Spiegelbedingung änderte sich das Eingangsbild erstmals beim Wechsel in diese freie Phase. Positionen, Zustandsbezeichnungen und die experimentelle Bewertung waren nur der Auswertung zugänglich. Die nativen Arme besaßen je 13.107 Zellen und 1.221.984 Kontakte bei denselben Startgewichten, Laufzeiten und Ausgaberegeln. Die Habituationsspur benötigt 4 Byte pro betroffenen Kontakt. [Physischer Originalsatz](../transition_bank/README.md) · [Physischer Spiegelsatz](../transition_transfer/README.md)

| Szene und Arm | Besuchte Positionen | Neue gerichtete Wege | Wirksame Bewegung | Frühe Angebote für unversuchte Wege | Späte Angebote für bestätigte Wege |
| --- | ---: | ---: | ---: | ---: | ---: |
| Original · bisherige Regel | 42 | 73 | 224/384 | 104/535 | 590/625 |
| Original · Habituation | 83 | 143 | 277/384 | 525/763 | 129/353 |
| Original · feste Viertelung | 85 | 125 | 268/384 | 489/813 | 192/381 |
| Original · eingefroren | 18 | 12 | 12/384 | 0/1.164 | — |
| Original · Zufall | 102 | 200 | 310/384 | — | — |
| Spiegel · bisherige Regel | 44 | 80 | 224/384 | 107/534 | 591/624 |
| Spiegel · Habituation | 72 | 117 | 271/384 | 500/717 | 97/404 |
| Spiegel · feste Viertelung | 69 | 103 | 241/384 | 430/718 | 205/398 |
| Spiegel · eingefroren | 18 | 12 | 12/384 | 0/1.164 | — |
| Spiegel · Zufall | 102 | 200 | 310/384 | — | — |

Die Zahlen der Positionen und Wege sind Summen über sechs getrennte Netzstarts. Die Angebotsnenner hängen von den besuchten Zuständen ab. Ein Ausgang zählt als bestätigt erst nach der ersten wirksamen Ausführung an derselben Position in der freien Phase. Alle 3.840 Aktionsgelegenheiten gingen in die Auswertung ein. Keiner der Arme nutzte das Warten. In 144 gepaarten virtuellen Zustandskopien verglichen wir die intakte Antwort mit einer gezielten Unterbrechung der Hemmkontakte. Die übrigen Wege und die darauffolgende Vorschlagsantwort des autoritativen Zustands stimmten exakt überein. [Einzelsitzungen und Kriterien](results/summary.json)

Die Rekonstruktion aus den sensorischen und motorischen Quittungen bestätigte an allen 3.072 nativen Wahlfenstern die Zahl geänderter Kontakte, die Gewichtsmasse und die tatsächlich empfangene Hemmung. Bei bis dahin unversuchten, wirksamen Ausgängen stammten in der Originalszene **67,44 %** der Hemmung aus universell aktiven Merkmalen. Mit der bisherigen Regel waren es **74,96 %**, bei fester Viertelung **77,16 %**. In der Spiegelszene betrugen die Anteile **73,57 %**, **77,22 %** und **76,10 %**. Die feste Viertelung lieferte insgesamt schwächere Hemmung als die Habituation. Ihre Anteile erlauben daher keinen aktivitätsgematchten Vergleich. Die Messung belegt hier eine veränderte Zusammensetzung der Hemmung und weniger verzögerte Kandidaten. Zuverlässige Trennung von vertrauten und neuen Situationen und ein Vorteil gegenüber Zufall bleiben offen. [Unabhängige Kontaktprüfung](results/credit.json)

## Reproduktion

Aus dem verlinkten Commit den Rust-Host `nerva-affordance-opponent` im Release-Modus mit `--locked` bauen. Das Programm verarbeitet ausschließlich die aufgezeichneten neuronalen Eingänge. Keine neue VM wird gestartet. Die privaten Wiederholungen enthielten je 60 Sitzungen und stimmten in sämtlichen Reizen, Vorschlägen, Quittungen und Prüfsummen überein. Die optischen Archive und der Auswertungscode sind öffentlich.

```bash
cd research
m=action_effect.active_blender.debian_viewport.plane.recency_habituation
python3 -B -m "$m.study" --binary /pfad/zum/nerva-affordance-opponent \
  --sha256 6666f8a32f74d7a09121147366d425f204c93550e4655ec95bee9bc4d439110f \
  --output /pfad/zum/neuen/ersten-lauf
python3 -B -m "$m.credit" --private /pfad/zum/neuen/ersten-lauf \
  --output action_effect/active_blender/debian_viewport/plane/recency_habituation/results/credit.json
python3 -B -m "$m.study" --binary /pfad/zum/nerva-affordance-opponent \
  --sha256 6666f8a32f74d7a09121147366d425f204c93550e4655ec95bee9bc4d439110f \
  --output /pfad/zum/neuen/zweiten-lauf --verify-against /pfad/zum/neuen/ersten-lauf
```
