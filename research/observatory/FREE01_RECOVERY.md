# Abbruch des siebten Debian-Abschnitts und getrennte Fortsetzungen

Am 31.12.2026 um 02:42:53 MEZ wies QEMU eine absolute Zeigerbewegung
mit `Input handler not found for event type abs` ab. Der Lauf brach vor
dem nächsten vollständigen Fenster ab. Die Ursache des fehlenden
Eingabehandlers ist offen. Der letzte gemeinsam gespeicherte Stand von Gast
und Modell gehört zu Fenster 62.853, also 3.142,65 s. Die ursprüngliche VM
wurde vom Aufzeichner beendet. Ihre Platte und `free01` bleiben unverändert.

## Was ließ sich sichern?

Zwei getrennte Replays mit dem **archivierten** Observer begannen am Ende
von Abschnitt 6. Sie verwendeten die 10.037 vollständigen Fenster aus
Abschnitt 7. Der zweite Lauf prüfte zusätzlich die Rohdateien mit einem
mitlaufenden Vergleichsmodell. Die 13.132 zugehörigen neuronalen
Geräteereignisse stimmten mit den erwarteten Aktionen überein. Zwei
weitere Tastaturereignisse nach der letzten vollständigen Zeile bleiben
ausgeschlossen. Ihr Einfluss auf den verlorenen Gast lässt sich hieraus
nicht bestimmen.

| Objekt | SHA-256 |
|---|---|
| Vollständige Journalzeilen | `505189ad650b6ed045704b31adb96c87d73bf27d9dcf28611224b12ea7415d1a` |
| Aktionen einschließlich des nicht verwendeten Endes | `5e94daf085bebdd5637922a58f540f26875ea30dd644f5a04b72d0d67d18efd7` |
| Beide Modellkopien und erneutes Laden/Speichern | `056f391fb90f8dd72e1b93d756155d5bfd38173b5e1556d4a6259232f186eb5c` |

Der letzte rekonstruierbare Zustand liegt bei Fenster **72.890**, also
3.644,50 s Modellzeit. Ein Modelltransfer fasst diesen ungleich langen
Abschnitt für den Leser als einen Block zusammen. Der Originalzeitplan
mit der Ruhephase bleibt in `recovery.original_schedule` gespeichert.
Die unveränderten Journalzeilen beschreiben die tatsächlichen Phasen.
`snapshot=null` und `recovery.model_only=true` sperren die gewöhnliche
Fortsetzung aus einem gekoppelten Schnappschuss.

## Zwei verschiedene Fragen

* **Wie entwickelt sich das zuletzt beobachtete Netz weiter?** Auf der
  getrennten Debian-Kopie `o02` läuft `free01-recovery` ab Fenster 72.890
  mit neuer Desktop-Umgebung. Das Modell übernimmt auch seine ausstehende
  Rückmeldung. Jede Interpretation der Folgefenster muss den Wechsel der
  Umgebung berücksichtigen. Das vorläufige Ziel von 432.000 Fenstern
  entspricht sechs Stunden Gesamtalter. Das Speicherbudget von 64 GiB
  einschließlich Gastplatte und die Reserve von 128 GiB können den Lauf
  früher beenden.
* **Wie bekommen alle Varianten eine vollständige weitere Bildfolge?**
  Die Kopie `o03` beginnt mit dem Paar aus Gast und Modell bei 62.853.
  `free01-paired` zeichnet genau einen neuen Abschnitt bis 74.853 auf.
  Für den Stundenvergleich werden die ersten fünf 600-s-Abschnitte ab
  Fenster 2.853 aus dem Archiv und der letzte von diesem Abzweig verwendet.
  Die 10.037 Fenster des abgebrochenen siebten Abschnitts gehen darin
  nicht ein. Beide Gäste sind vom Netz und von Hostfreigaben getrennt.
  Sie verwenden die bisherige Lernregel und keine experimentellen
  Gewichtsvarianten.

Die [Gerätesteuerung](rig.py) wiederholt ausschließlich die explizit
abgewiesene absolute Position für höchstens eine Sekunde und maximal
20 Wiederholungen. Bei unklarer Zustellung, anderen Fehlern oder
dauerhafter Ablehnung bleibt der Abbruch erhalten.

## Prüfung ohne Gast

Aus `research/` mit dem lokalen Archiv. `work` muss neu sein.

```sh
root=../../.nerva-runs/free01
work=../../.nerva-runs/free01-verify-copy
export NERVA_OBSERVER_BINARY="$root/bin/observe"
branch="$root/guarded/segment-0007"
python3 -B -m observatory.reconstruct "$root/guarded/segment-0006" "$branch" "$work/replayed" --windows 10037
python3 -B -m observatory.verify_open_prefix "$branch" "$work/verified" --windows 10037
python3 -B -m observatory.seal_open_prefix "$branch" "$work/replayed" "$work/verified" "$work/carried"
python3 -B -m unittest observatory.test_rig_pointer
```

## Erste vollständig gesicherte Fortsetzungen

Beide separaten Gäste haben jeweils weitere 12.000 Fenster ohne
neuronalen Reset abgeschlossen. Die Zeit vom Anlegen der Aufzeichnung
bis zur abgeschlossenen Sicherung umfasst auch das Speichern des Gasts.

| Linie | Start → Ende | Modellzeit zusätzlich | Real einschließlich Sicherung | SHA-256 des Endmodells |
|---|---:|---:|---:|---|
| paired | 62.853 → 74.853 | 600 s | 2.226,91 s | `088b06a9bd3fc3ec8396ac0fcd3b5e7a474ca01f5ccd7861968335741e9bfddd` |
| recovery | 72.890 → 84.890 | 600 s | 1.932,97 s | `c1672f00e56a43d405b453cf92c6e043f73804aaab1eda2d72bcc49f6be52407` |

Die erste Kopie erreichte ihr Ziel und wurde regulär beendet. Die
zweite begann die nächste Aufzeichnung. Der [Vergleich der Gäste](INTRINSIC_GUESTS.md)
zeigt, wie schnell schon zwei Fortsetzungen bei gleichem Start in
verschiedene Situationen gelangen. Die vor dem Abbruch gespeicherten
Rohdaten, die ursprüngliche Gastplatte und die neue Modellübertragung
bleiben getrennt.
