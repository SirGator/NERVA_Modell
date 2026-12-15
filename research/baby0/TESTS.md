# Baby-0 · Technische Abnahme

[Messbelege und Binärversion](technical/evidence.json) ·
[Versuchsplan](PLAN.md) · [Bedienung](README.md)

Diese Tests betreffen die Infrastruktur. Keine Sitzung zählt als
unabhängiger Vergleich von Lernarmen. Alle Rechnungen verwendeten
einen separaten Debian-KVM-Gast, die Entwicklungsfassung von NDM-1
mit Binärpräfix `85fca31c`, Netzwerkseed 86000 und Sensorseed 8600.
Die Laborvorprüfung verwendete die gleiche getestete Offline-ISO.
Der zuerst versuchte Ablauf wurde nach einer beobachteten Abweichung
einmal korrigiert.

## Bildschirm und gemeinsame Wiederaufnahme

**Vorversuch mit Abbruch.** Beim ersten Speicherpunkt in Schritt 70
änderte sich das Desktopbild noch zwischen der einzelnen Messung und
dem Anhalten des Gasts. Die Integritätsprüfung brach den Versuch ab.
Dieses [Journal](technical/live.jsonl.gz) enthält die 70 Schritte und
keinen behaupteten gültigen Speicherpunkt.

**Korrektur.** Nach der Aktion werden mindestens zwei aufeinanderfolgende
identische Vollbilder verlangt. Bei einer verspäteten Veränderung am
Checkpoint wird zusätzlich das tatsächlich angehaltene Bild übernommen
und der Unterschied als `settled` dokumentiert. Die Bestätigung zweier
Bilder ist eine zeitlich begrenzte Beobachtung.

**Wiederholung.** Das neue [Journal](technical/live2.jsonl.gz) enthält
140 Schritte bis zum Prozessende und 40 nach Wiederaufnahme. Die
Sicherungen zu Schritt 70, 140 und 180 belegen die Slotfolge a, b, a.
Der Prüfer bestätigte nach dem Neustart exakt das zuvor gesicherte
Vollbild, die Integrität der Gastdatei und die bytegleiche erneute
Serialisierung des Modells. Die vorherige Bildänderung ging als
nächster regulärer Reiz in den weiterlaufenden Zustand ein.

| Größe | Beobachtung |
| --- | ---: |
| Eingaben und abgeschlossene Modellschritte | 180 |
| Veränderte Folgebilder | 178 |
| Zusätzliche Abtastungen über je zwei hinaus | 29 |
| Spikes | 11.065 |
| Ereignisse synaptischer Gewichtsänderungen | 35.807 |
| Neue Kontakte | 210 |
| Tatsächlich betätigte Kacheln | 3 von 12 |
| Simulierte Dauer | 18 s |
| Summe der Zeiten der 180 Übergänge | 17,484 s |
| Einschließlich zweier Starts und dreier Sicherungen | 58,745 s |

Das erste Bild gegenüber Schwarz ist in diesen technischen Zählungen
enthalten. Die zwei unveränderten Folgebilder lagen bei Abwarten und
einem Sendeversuch mit leerem Entwurf. Die drei erstmals tatsächlich
genutzten Kacheln waren Bilderbuch bei Schritt 2, lokale Post bei
Schritt 130 und Anleitung bei Schritt 145. Der erste Sendetext
entstand aus den eigenen a/b-Tasten. Eine Interpretation dieses Texts
oder ein Erwerb der Bedienung ist nicht belegt.

Die reine Übergangsfrequenz betrug 10,295 Hz. Das ist kein
garantierter Dauerwert. Die längeren Hostzeiten umfassen auch
Vorbereitung, Booten und Sichern. Ein separater erster Export des
Gasts benötigte rund 1,54 GB. Bei 144 gleich großen Exporten wären
dies etwa 222 GB geschriebene Daten. Nur zwei Generationen bleiben
gleichzeitig im Zustandsordner. Die Größe hängt vom Gastzustand ab.

## Separater Übernahmetest

Der [Bedienversuch](technical/operator.jsonl.gz) nutzte einen neuen
Gast. Nach einer ausgegebenen Rechtsbewegung im 47. Modellschritt
wurde pausiert und die Steuerung manuell übernommen. Während der
12,906 s bis zur Freigabe wurde eine lokale Textzeile gesendet und
die Taste a ausgelöst. Beide Eingriffe bestätigten die Löschung der
vorherigen Kopie im Rust-Prozess. Die Gastuhr lief weiter.
Die Modelluhr blieb auf Schritt 47.

Schritt 48 verwendete exakt das zuletzt manuell erzeugte Bild und
zählte 2706 veränderte Pixel. Die zur ausstehenden Kopie gehörenden
Werte `response.current`, `missing` und `novel` waren jeweils null.
Es wurden insgesamt 69 Modellschritte und zwei getrennte manuelle
Eingriffe gemessen. Keine manuelle Handlung hat die Modellzählung
erhöht. Die Übergangsfrequenz von 9,04 Hz in dieser separaten
Sitzung zeigt, dass die erreichten 10 Hz lastabhängig sind.

## Prüfung ohne Gast

```bash
cd NERVA_Modell/research
PYTHON=python3 bash baby0/verify.sh
```

Die Prüfung benutzt die archivierten Journale und kontrolliert
deren SHA-256, Reihenfolge, Messgrößen, Neustart sowie die
Übergabe. Die unabhängigen kleinen Tests kontrollieren alle zwölf
Feldfunktionen, Leeroperationen, Randbegrenzungen, Bedienmodi,
Sitzungssperre und den Umgang mit abgebrochenen Journalen. Für
eine physisch neue Messung folgen die Kommandos in der
[Anleitung](README.md). Gastzustände und Modellabbilder bleiben
im privaten Labor. Die öffentlich enthaltenen Journale erlauben
die Auswertungsprüfung. Ein erneuter KVM-Lauf kann aufgrund der
zeitlichen Bildaufnahme andere Verläufe erzeugen.
