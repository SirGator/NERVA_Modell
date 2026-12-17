# Bewegungsgeschichte und die Übertragung auf ungesehene Ansichten

Der native Speichergraph behielt alle **12/12** vollständigen Vorhersagen am erlernten Mittelpunkt. Mit Bewegungsgeschichte gelang bei beiden Tests mit einer äußeren, im Erwerb nie vorgelegten Ansicht jeweils **0/12** vollständige Vorhersagen. Die teilweise Überlappung war bei der Fortsetzung in eine unbekannte Folgeansicht deutlich größer als bei der Rückkehr aus einer unbekannten aktuellen Ansicht. [Vorabplan](TRANSFER_PLAN.md) · [Anordnung der Probe-Forks](TRANSFER_LAYOUT.md) · [Auswertung je Lauf](results/history_transfer_summary.json)

| Chronologischer Erwerb und anschließende Probe | Exakte Ausgaben | Mittlere Überlappung der signierten Mengen |
| --- | ---: | ---: |
| Bekannter Mittelpunkt | 12/12 | 1,000 |
| Bekannte Richtung aus der inneren Stellung auf die ungesehene Folgeansicht | 0/12 | 0,616 |
| Umgekehrte Richtung aus einer ungesehenen aktuellen Stellung | 0/12 | 0,189 |

Beide Arrangements und beide Richtungen kommen im selben Gewebe vor. Drei Startzustände wurden mit chronologischer Bewegungsgeschichte, eingefrorenen Gewichten und zeitlich verschobenem Erwerb geprüft. Die beiden Kontrollarme erzeugten keine signierten Vorhersageausgaben. Die tatsächlichen nativen Erwerbsraster stimmten für jeden Lauf mit der archivierten Mittelpunktstudie überein. Alle isolierten Signalunterbrechungen in den Proben mit unbekannter Folgeansicht blieben stumm. Damit erklärt ein fehlender Erwerb der Mittelpunktfolgen den Transferverlust nicht. Die geprüfte Schaltung nutzt einen früheren Bildwechsel beim Wiederabruf. Für unbekannte Ansichten braucht das Gewebe eine stabilere Repräsentation der Beziehung zwischen eigener Bewegung und beobachteter Wirkung. [Originaler Bewegungsgeschichtsversuch](https://github.com/SirGator/NERVA_Modell/blob/aea6ec5c594234991ef5ebc13e5fb0d35bf4f6db/research/action_effect/active_blender/history_prediction/README.md) · [Probe-Raster](results/history_transfer.json.gz)

Die zweite native Messung verwendete eine unabhängig gerenderte Kopie aller 20 RGB-Bilder. Alle neun Fits und sämtliche Ausgaben, Kontrollraster und Prüfergebnisse waren exakt reproduzierbar.

## Reproduktion

Den verlinkten Verlaufshost in einem getrennten Checkout mit dem NERVA-Kern als Geschwisterrepository bauen. Sein Forschungsordner liefert die registrierten Versuchsparameter und unveränderten Archivdaten des Erwerbs. Im `research`-Verzeichnis dieses Checkouts den Verlaufshost in den Python-Pfad aufnehmen.

```bash
export PYTHONPATH="$HISTORY_REPO/research${PYTHONPATH:+:$PYTHONPATH}"
python3 -B -m action_effect.active_blender.transfer verify
python3 -B -m action_effect.active_blender.transfer replay \
  --binary "$HISTORY_REPO/research/target/release/nerva-active-blender-history" \
  --rendered /pfad/zur/Blender-Ausgabe
```
