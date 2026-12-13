# Befunde · Masse, Verbindung und lokale Geschichte

Alle Trefferquoten sind Prozentwerte. Die Intervalle stammen aus
2 000 gepaarten Ziehungen ganzer Zufallswelten. Sie erfassen die
Streuung über die 16 erzeugten Welten unter diesem Protokoll.
Die Welt ist die Einheit der Wiederholung. Tausende Abrufe in
derselben Welt sind keine unabhängigen Wiederholungen. Die
Hauptvergleiche stehen in den vorab abgelegten Einzelplänen.
Alle weiteren Kontraste sind diagnostisch.

## 1. Was nach neuem Unterricht bleibt

[Plan](PLAN.md) · [Schaltung](../examples/fast_memory/capacity.rs)
· [Vollprüfung](verify.py)

Die vier Ecken jedes kleinen Quadrats haben wechselnde binäre
Zielwerte. 128 alte Kombinationen A werden hier viermal gezeigt.
Dann kommen 128 andere Kombinationen B je einmal. Beide Ausgänge
erhalten von außen geordnete Lehrerimpulse. Die Paarregel verstärkt
den Kontakt zum späteren Impuls und schwächt den zum früheren.
Der Versuch benutzt kein globales Belohnungssignal. Die 32 logischen
Sinneskanäle liegen doppelt vor. Mit 256 Zwischenzellen und zwei
Ausgängen hat das Netz 322 Zellen. Bei acht festen Eingängen je
Zwischenzelle ergeben sich einschließlich der Ausgänge 2 560
Kontakte. Pro Reiz sprechen 16 Zwischenzellen an.

| Verarbeitung | Zwischenzellen | Feste Eingänge je Zelle | Alt vor B | Alt nach B | Neu nach B |
|---|---:|---:|---:|---:|---:|
| Getrennt | 256 | 8 | 49,85 | 49,71 | 50,78 |
| Gemeinsam | 32 | 8 | 64,99 | 56,01 | 61,28 |
| Gemeinsam | 64 | 8 | 69,29 | 57,03 | 67,48 |
| Gemeinsam | 256 | 8 | 80,76 | 63,09 | 77,34 |
| Gemeinsam, adaptiv | 256 | 8 | 84,42 | 77,69 | 71,48 |
| Gemeinsam | 256 | 16 | 53,27 | 49,71 | 52,05 |
| Gemeinsam | 256 | 4 | 92,92 | 87,26 | 74,37 |
| Eigene Adresse pro Paar | 256 | 2 | 100 | 100 | 100 |
| Zweites Signal konstant | 256 | 8 | 50 | 50 | 50 |

**Hauptvergleich.** Bei gleicher Zellzahl, gleicher Kontaktzahl,
gleicher Aktivitätszahl und gleicher Paarregel waren nach B
13,38 Prozentpunkte mehr alte Antworten richtig, wenn die
Zwischenzellen beide Reize kombinierten. Das 95-Prozent-Intervall
reicht von +11,38 bis +15,38. Die Differenz war in allen 16
Welten positiv. Der Effekt beinhaltet den besseren Ersterwerb.
Die getrennte Variante lag schon vor B nahe 50 Prozent.

**Skalierung.** Bei acht Eingängen und gemeinsamer Verarbeitung
brachten 256 gegenüber 32 Zwischenzellen +7,08 Punkte nach B
[+4,69, +9,62]. Dabei stieg auch die Zahl aktiver Parallelwege
von zwei auf 16. Bei konstanter Zellzahl veränderte die Variation
der Eingänge zugleich die Selektivität und die Zahl der Wege.
Die eigene Adresse vermeidet Überschneidungen durch Konstruktion.
Diese Messung bestimmt weder die optimale Dichte noch das
Leistungsniveau des Rings mit hundert Millionen Zellen. Dessen
vier rekurrente Quellen in [hundred.rs](../examples/hundred.rs)
haben eine andere Funktion als die hier getesteten Eingänge.

**Unterricht.** Vier gegenüber einem A-Durchgang ergaben bei
256 gemeinsamen Zwischenzellen und acht Eingängen nach B
+0,20 Punkte [−0,93, +1,37]. Wurden die 128 B-Beispiele über
128 verschiedene statt 32 viermal gezeigte Reize verteilt,
änderten sich alte Treffer um +1,61 Punkte [−0,39, +3,96].
Auf den 32 gemeinsamen neuen Reizen kostete dies 19,14 Punkte
[−20,70, −17,58]. Dies variiert Übung und Verschiedenheit.
Eine lange selbstständige Entwicklungsphase wurde nicht erprobt.

**Metaplastizität.** Jeder plastische Kontakt führt in der
adaptiven Variante einen Richtungszähler zwischen −3 und 3.
Gegenläufige Änderungen werden ab zwei früheren gleichgerichteten
Schritten auf ein Viertel abgeschwächt. Die Grundregel bleibt
`PairStdp`. Bei der Hauptarchitektur betrug der Nettoverlust auf
A 17,68 Punkte mit der gewöhnlichen Regel und 6,74 mit der
adaptiven. Der Unterschied im Verlust betrug 10,94 Punkte
[8,45, 13,18]. Von allen A-Fällen gingen zuvor richtige Antworten
in 24,22 bzw. 11,47 Prozent verloren. Daneben wurden vormals
falsche Fälle richtig. Der höhere Endwert von 77,69 statt 63,09
enthält deshalb mehr als den reinen Schutz vor Verlust.
Für B kostete die Regulierung 5,86 Punkte [4,10, 7,57].

Das Forschungsprinzip, die Änderbarkeit von Synapsen als
eigene Größe zu modellieren, findet sich auch bei
[Laborieux et al.](https://www.nature.com/articles/s41467-021-22768-y).
Dort untersuchte binäre Netze und die hiesige lokale Änderung
haben unterschiedliche Lernregeln. Den Einfluss der Zahl von
Eingängen untersuchen [Litwin-Kumar et al.](https://pubmed.ncbi.nlm.nih.gov/28215558/)
unter eigenen Annahmen an Expansion und Ressourcen. Unsere
Messung lässt sich nicht unmittelbar auf diese Modellklasse übertragen.

### Gleichzeitiger Erfolg im selben Zustand

Nach B wird für 32 Fälle aus A das Ziel umgekehrt. Bei der
[nachträglichen gemeinsamen Prüfung](simultaneous.py) gelten
die übrigen 96 A, alle unterrichteten B und die 32 geänderten
C gleichzeitig. Jedes Minimum wird **zuerst je Netz und Los**
gebildet und anschließend gemittelt.

| Regel und Zahl der Korrekturdurchgänge | A unverändert | B erhalten | C richtig | Mittleres Minimum |
|---|---:|---:|---:|---:|
| Paarregel, 1 | 62,24 | 73,54 | 85,16 | 61,95 |
| Adaptiv, 1 | 75,78 | 73,93 | 50,78 | 50,78 |
| Paarregel, 4 | 52,28 | 58,64 | 98,63 | 52,08 |
| Adaptiv, 4 | 62,76 | 64,36 | 94,92 | 60,84 |
| Paarregel, 8 | 50,00 | 54,98 | 98,44 | 49,33 |
| Adaptiv, 8 | 58,46 | 58,59 | 95,70 | 56,79 |

Nach acht Durchgängen gab es unter 114 Bedingungen genau acht
mit mindestens einem in allen drei Teilmengen fehlerfreien Netz.
Sämtliche acht nutzen einen eigenen Speicherplatz je Reizpaar.
Bei vier A-Durchgängen und breitem B erfüllte diese Konstruktion
mit der Paarregel alle Ziele nach vier Korrekturdurchgängen in
allen 16 Welten. Die adaptive Variante lag zu diesem Zeitpunkt
bei null richtigen Korrekturen und nach acht bei allen.
Die Prüfung deckt fünf Zeitpunkte ab. Die Lean-Definition
`JointPersistent` verlangt Erfolg nach jeder möglichen Fortsetzung.
Diese stärkere Forderung bleibt offen.

### Messkontrolle und formale Grenzen

Die exakte Auslese summiert die gleichzeitig ankommenden
Kontaktwerte in doppelter Genauigkeit. Zunächst ergab eine
Stichprobe von 36 480 Ablesungen einen abweichenden Sieger.
Darum wurden **alle 2 334 720** Vergleiche mit der Ereignissimulation
wiederholt. Der größte Spannungsunterschied war 0,00000191.
302 Entscheidungen unterschieden sich, alle bei gemeinsamer
Verarbeitung. Alle isolierten Stichproben waren in der vollständigen
Simulation identisch. Oben stehen die direkt simulierten Werte.
Der Hauptunterschied blieb unverändert. Eine vollständige
Wiederholung mit dem abschließenden Rust-Programm reproduzierte
die gespeicherten Zustände und Berichte bytegleich.

`Research.CapabilityLab` in NERVA_Math beweist zwei Grenzen.
Bei identischen Vorgeschichten und gegensätzlichen Sollantworten
ist pro Paar genau ein Treffer erreichbar, sofern eine binäre
Entscheidung verlangt wird. Bei getrennten Beiträgen zu einem
exakt addierten Abstand sind auf einem Schachbrett höchstens
drei von vier Antworten möglich. Die Sensorstörung ergab genau
50 Prozent und die exakten getrennten Auslesen hielten die
Schranke auf jedem Quadrat ein. Eine eigene Adresse pro Paar
beseitigt diese Darstellungsgrenze. Daraus folgt keine Lernregel.

## 2. Welche Repräsentationen sich selbst bilden

[Plan und Auslesekorrektur](HIERARCHY.md) ·
[Rust](../examples/fast_memory/hierarchy.rs) ·
[Auswertung](hierarchy.py) · [Umkehrtest](order.py)

Jedes neue Netz hat 182 Zellen und 5 248 Kontakte. Von den
16 Sinneszellen führen anfangs schweigende Kontakte zu 32
Zwischenzellen und von dort zu 128 weiteren. Sechs Ausgänge
beobachten die beiden Stufen einzeln und gemeinsam. Die
vorhandene Konkurrenzregel `ContinualPoolCover` wählt bei
gemeinsam auftretenden Reizen Zellen aus und kann später zuvor
gebildete Gruppen gemeinsam aktivieren. Die Schaltung legt
zwei Stufen und alle möglichen Verbindungen fest.

Jeder Versuch beginnt mit 64 sensorischen Impulsen ohne
Ausgangsvorgabe. Es gibt vier Merkmalskanäle. Die ersten
beiden bestimmen x, die letzten beiden y. Bei passender
Vorerfahrung werden die zwei Bestandteile jedes x und y
gemeinsam gezeigt. In der gekreuzten Kontrolle tritt je ein
Bestandteil von x mit einem von y auf. Danach werden ganze
Viererreize gezeigt. In der Regelaufgabe hängt die Antwort nur
von der Kombination beider x-Bestandteile ab. Die Prüfung
variiert y. In der Zufallsaufgabe hat jede Kombination ein
einzeln ausgelostes Ziel. Nur die Ausgänge hören die zeitliche
Lehrfolge. Die inneren Kontakte waren bei beiden Zielarten
nach der Vorphase, nach 64 Beispielen A und nach 64 weiteren B
pro Los und Vorerfahrung identisch.

| Aufgabe und Auslese nach B | 128 bekannte Reize | 128 neue Kombinationen |
|---|---:|---:|
| Regel, passende Erfahrung, erste Stufe | 100 | 100 |
| Regel, gekreuzte Erfahrung, erste Stufe | 50,44 | 50 |
| Regel, passende Erfahrung, zweite Stufe | 100 | 50 |
| Regel, passende Erfahrung, gemeinsame Summe | 100 | 100 |
| Zufällige Ziele, erste Stufe | 68,70 | 51,42 |
| Zufällige Ziele, zweite Stufe | 100 | 49,80 |
| Zufällige Ziele, gemeinsame Summe | 80,86 | 51,42 |

Der Transferunterschied der ersten Stufe betrug in jeder der
16 Welten genau 50 Punkte. Das punktförmige Bootstrap-Intervall
folgt aus der gleichbleibenden Differenz dieser Konstruktion.
Es erlaubt keine Verallgemeinerung auf andere Reizverteilungen.
Mit passender Erfahrung bildete die erste Gruppe 32 Paare,
die zweite 128 Kombinationen. Über die Lose bildete die erste
Zelle zehn verschiedene Paare. Ohne gemeinsame Vorimpulse
blieben die Stufen in dieser Aufgabe stumm.

**Entscheidend war die Auswahl der zu ändernden Synapsen.**
Im ersten Regressionstest lernten beide ursprünglich getrennten
Zellen auch zusätzliche Eingänge des gemeinsam gezeigten Reizes.
Im unmittelbaren Modus waren nach B bei allen 32 frühen Zellen
die Kontaktmengen verändert. Für die spätere Prüfung blieb die
erste Stufe stumm. Mit einem Fenster von einer Mikrosekunde
berücksichtigt die Bibliothek beim Feuern nur die zum jeweiligen
Gewinner gehörenden Kontakte. Die 32 Paare blieben erhalten.
Die Bibliotheksoption verändert zugleich den Zeitabstand der
Ereignisse. Eine reine Wirkung der Fensterdauer ist damit offen.

**Messfehler behoben.** Bei stummen Eingängen wurde zunächst
der zuletzt gespeicherte Spannungswert gelesen. Die obere Stufe
schien damit 93,75 Prozent Übertragung in der Regelaufgabe
zu erreichen. Die korrigierte Ablesung ruft auf einer Zellkopie
`advance_to` für den Messzeitpunkt auf. Bei ungesehenen
Kombinationen zeigt die obere Stufe dann zwei Nullen, sodass
Ausgang null gewinnt. 23 010 von 65 536 Spannungsvektoren
änderten sich. Die inneren Gewichte und aktiven Zellen blieben
gleich. Alle 65 536 korrigierten Vektoren waren bei umgekehrter
Prüfreihenfolge identisch.

Die Unterscheidung zwischen schneller Speicherung einzelner
Ereignisse und übertragbarer Struktur ist von
[McClelland, McNaughton und O’Reilly](https://pubmed.ncbi.nlm.nih.gov/7624455/)
angeregt. Hier sind beide Stufen gleichzeitig plastisch. Die
Untersuchung belegt eine Arbeitsteilung innerhalb einer gewählten
Architektur. Ihre Entstehung aus einem ungegliederten Netz und
die autonome Wahl des Unterrichts bleiben offen.

## 3. Ein gemeinsamer motorischer Ausgang

[Plan](CHOICE.md) · [Sieben Zellen](../examples/fast_memory/relay.rs)
· [Gegenprobe](choice.py)

Für 16 neue Welten wurden je 16 von 128 Lehrantworten umgekehrt.
Die übrigen 128 Reize blieben neu. Die Schaltung bekam nur vier
gemessene Spannungen. Eine hemmende Zelle unterdrückt die Relais
der ersten Stufe, sobald die zweite ein gespeichertes Paar aktiviert.
Die beiden Relaispaare münden in dieselben zwei Motorzellen.
Das Verfahren setzt auf eine vorgegebene Vorrangregel. Bei keiner
oder doppelter Motorreaktion zählt der Versuch als falsch.
Die drei ursprünglichen Leser verwenden die bisherige binäre
Gleichstandsregel. Der direkte Vergleich mit abgetrennter Hemmung
verwendet dieselbe Behandlung fehlender Antworten.

| Ausgabe | Gültige Ausnahmen, insgesamt | Nur Ausnahmen | Neue Kombinationen | Insgesamt, falls Lehrfehler |
|---|---:|---:|---:|---:|
| Erste Stufe | 92,85 | 9,38 | 97,90 | 97,92 |
| Zweite Stufe | 75,00 | 100 | 50,00 | 68,75 |
| Gelernte Summe | 94,73 | 32,42 | 97,90 | 96,92 |
| Hemmung abgetrennt | 92,82 | 9,77 | 97,75 | 92,21 |
| Hemmung verbunden | 98,88 | 100 | 97,75 | 92,63 |

Bei gültigen Ausnahmen gewann die Hemmung gegenüber der Summe
4,15 Punkte [3,66, 4,64]. 4 050 von 4 096 Antworten waren richtig.
Die Motorentscheidung war in zehn Fällen nicht eindeutig.
Bei identischen Erlebnissen, aber Wertung der Abweichungen als
Lehrfehler, verlor sie 4,30 Punkte [−4,79, −3,78].
Alle abweichenden Lehraussagen wurden übernommen. Ein
deterministischer Leser derselben Geschichte trifft auf jedem
strittigen Fall höchstens eines der beiden entgegengesetzten Ziele.
Eine zweite unabhängige Beobachtung könnte diese Grenze aufheben.

## 4. Von zwei gelernten Werten zum Satz

[Plan](INTEGRATION.md) · [Versuch](joint.py) ·
[Sprachprüfung](../answer_memory/RESULTS.md)

Die folgenden Ergebnisse stammen aus der ersten Reihe mit festen
Merkmalsverbindungen. Je zwei unabhängige Welten entscheiden über
eine Person und ein Jahr. Bei acht Paaren mit jeweils 256 Eingaben
gibt es 2 048 Prüfungen je Zustand. Die vollständige Ausgabe
wurde vor dem Abgleich für alle vier möglichen Wertepaare
gespeichert. Nur die beiden simulierten Entscheidungen bestimmen,
welcher Entwurf gewählt wird. Die Ereignisse sind fiktiv.

| Schaltung | Beide Fakten richtig nach B | Nach acht Korrekturdurchgängen |
|---|---:|---:|
| Getrennt, acht Eingänge | 523 | 503 |
| Gemeinsam, acht Eingänge | 1 006 | 679 |
| Gemeinsam, acht Eingänge, adaptiv | 1 139 | 817 |
| Eigene Adresse pro Paar, beide Regeln | 2 048 | 2 048 |

Der Schreiber übernahm jede Wahl einschließlich falscher Fakten.
Vor der zusätzlichen Korrektur der Großschreibung entsprach kein
Satz exakt dem Ziel. Nach ihr entsprach genau dann der gesamte
Satz dem Ziel, wenn beide Fakten richtig waren. Dies gilt für
die hier verwendete enge Satzfamilie. Die direkte Bedienprobe
in `lernlabor.sh` verbindet zusätzlich die Schaltung aus
Abschnitt 3 mit dem Schreiber. Dieser Einzeltest ersetzt keine
erneute statistische Prüfung des gesamten Sprachpfades.
