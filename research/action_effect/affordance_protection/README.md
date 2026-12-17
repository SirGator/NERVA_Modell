# LR-0090-I · Schutz beobachteter Wirkungen

Zwei optionale Regeln veränderten ausschließlich die Lernschritte an bestehenden Merkmalskontakten auf die motorischen Bremszellen. Beide gaben beobachteten Effekten mehr Gewicht. Eine Regel schwächte die Bremse nach einem bestätigten Effekt stärker ab. Die andere reservierte an demselben Kontakt bis zu drei zeitlich begrenzte Bestätigungen gegen nachfolgend ausbleibende Antworten. Die Reserve benötigte zusätzlichen lokalen Zustand. Zell- und Kontaktbudgets blieben gleich. [Mechanismus und technische Prüfungen](https://github.com/SirGator/NERVA_Modell/blob/00eec6400235d52a4acf1d14261aacce9bcb6518/research/action_effect/debian_goal_choice/adaptive_motor/EFFECT_PROTECTION.md)

## Selbst gewählte Erfahrungen

Je zwölf unabhängige Netzstarts trafen 64 fortlaufende Entscheidungen. Die nächste Ansicht und die sensorische Differenz entsprachen dem im Debian-Leseraum physisch vermessenen Übergang für die gewählte Taste. Die Auswertung zählt Ansichten je Netzstart separat. Diese Serie verwendet das gemessene Umweltmodell im Replay.

| Arm | Sichtbare Wirkungen / 768 | Ansichten | Gehemmte wirksame Wege | Alle wirksamen Wege gehemmt |
| --- | ---: | ---: | ---: | ---: |
| Standardregel | 400 | 103 | 625/1.795 | 173 |
| Stärkere Abschwächung | 424 | 105 | 585/1.810 | 152 |
| Lokale Reserve | 477 | 107 | 496/1.852 | 85 |
| Eingefroren | 399 | 117 | 0/1.856 | 0 |
| Gleichverteilte Wahl | 477 | 131 | 0/1.892 | 0 |

Die Reserve senkte den Anteil gehemmter wirksamer Kandidaten relativ zur Standardregel um rund 23 Prozent und erfüllte das vorab festgelegte Schutzkriterium. Beide Varianten verfehlten das Erkundungskriterium. In jeweils null von zwölf Starts übertraf eine Variante beide Kontrollen bei der Zahl besuchter Ansichten. Die Reserve lag im Median um eine Ansicht hinter eingefroren und um 1,5 Ansichten hinter der gleichverteilten Wahl. [Ergebnis je Netzstart](results/policy_summary.json) · [Entscheidungstraces](results/policy.json.gz)

## Nachträgliche Diagnose der Zustandswege

Nach **253/477** sichtbaren Änderungen mit Reserve kehrte die Ansicht zum Ausgangspunkt der vorherigen sichtbaren Änderung zurück. Davon folgten **196** auf die unmittelbar nächste Gelegenheit. Bei gleichverteilter Wahl waren es **172/477** Rückkehrbewegungen, davon **115** unmittelbar. Die Reserve nutzte **170** verschiedene gerichtete Übergänge, je Netzstart getrennt gezählt. Bei Zufall waren es **234**. In **63** Rückkehrsituationen war eine ungehemmte Route zu einer bisher ungesehenen Ansicht verfügbar. In **117** Situationen gab es keine andere ungehemmte wirksame Route. Der Befund spricht für eine Prüfung zustandsabhängiger Rückkehr und verlangt eine Kontrolle, die notwendige Rückkehr auf einem Sackgassenweg zulässt.

Die Rezeptorpulse jedes der **40** im Archiv in beiden Richtungen vermessenen gerichteten Übergänge stimmen beim Rückweg bis auf umgekehrtes Vorzeichen mit denselben Adressen und Zeiten überein. Bei **58** sichtbaren Fortsetzungen in eine dritte Ansicht betrug der mediane Jaccard-Überlapp mit dem umgepolten Vorgängersignal **0,116**, maximal **0,5**. Das ist eine Beobachtung auf Sensorebene. Ein späterer Test muss erst zeigen, dass der native Graph die gerichtete Wirkung vor der Motoraktion vorhersagen und nachgelagert verwenden kann. [Begrenzte Schutzdauer und Mehrdeutigkeit an einem lokalen Kontakt in Lean](https://github.com/SirGator/NERVA_Math/blob/190dd1587b72a54ca505fbe4fd85c677ac090551/research/investigations/Baby1EffectProtection.md)

In beiden unabhängig aufgenommenen Bildschirmdarstellungen blieben je **40/40** zeitgenaue Umkehrmuster erhalten. Der größte Überlapp unter den 58 Fortsetzungen in eine dritte Ansicht lag nach Schrift- und Farbwechsel bei **0,429** und nach Verschiebung des Inhalts bei **0,582**. Die Analyse vergleicht Übergänge innerhalb jeder Darstellung. Repräsentationen eines bereits gelernten Übergangs über mehrere Darstellungen hinweg bleiben damit offen. [Bildschirmaufnahmen und Reproduktion](../affordance_transfer/README.md)

## Kontrollierte Änderung der Tastenwirkung

Vier separate Netzstarts je Regel erlebten dieselben 336 Bild-Tasten-Kombinationen. Die mittlere Prüfphase verwendete die aufgezeichneten Wirkungen von Hoch und Runter vertauscht. Danach galt wieder die ursprüngliche Zuordnung. Beide Varianten ließen mehr tatsächlich wirksame umgestellte Wege frei als die Standardregel. Nach der Vertauschung entstanden Bremsereignisse auf je **71/80** der nun wirkungslosen Wege. Die Standardregel traf **80/80**. Beide verfehlten die vorab erlaubte Abweichung von acht Fällen. Die unveränderten Eingabe- und Escape-Wege erfüllten die Interferenztoleranz. Gemessen wurden Bremsereignisse an Probe-Forks mit festgelegter Exposition. Die Fähigkeit, geänderte Effekte selbstständig zu entdecken und nachher situationsgerecht zu nutzen, bleibt unbestätigt. [Ergebnis je Phase und Netzstart](results/turnover_summary.json) · [Verläufe und Probeantworten](results/turnover.json.gz)

## Reproduktion

Den Host aus dem verlinkten Mechanismusversuch separat bauen. Im `research`-Verzeichnis dieses Checkouts die gespeicherte Auswertung und danach den nativen Replay ausführen. [Versuchsfestlegung und Entscheidungskriterien](PLAN.md)

```bash
python3 -B -m action_effect.affordance_protection.study verify policy
python3 -B -m action_effect.affordance_protection.study verify turnover
python3 -B -m action_effect.affordance_protection.paths
python3 -B -m action_effect.affordance_protection.study replay policy --binary /pfad/zum/nerva-contextual-motor
python3 -B -m action_effect.affordance_protection.study replay turnover --binary /pfad/zum/nerva-contextual-motor
```
