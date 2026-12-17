# Gelernte Richtung und teilweise gelernte Versatzordnung vor Bild C

In einer neuen Blender-Bildfamilie sagte der native Graph die Richtung der nächsten Kameraaktion vor Bild C bei **8/8** Fortsetzungen und **8/8** Gegenwahlen richtig voraus. Bei der Gegenwahl blieben die ersten beiden Bilder gleich und die zweite Motorkopie änderte sich. Die relative Versatzordnung gelang bei **3/8** Fortsetzungen und **6/8** Gegenwahlen. Das gemeinsame Vorabkriterium blieb verfehlt. [Vorabplan](FORECAST_PLAN.md) · [Native Einzelmessungen](results/forecast.json)

## Kontrollierter Erwerb

Jeder Arm erhielt 96 Trainingsepisoden aus zwei Tiefenanordnungen der Originalszene. Die eingefrorene Kontrolle besaß dieselbe Verschaltung. In der zweiten Kontrolle erreichte die tatsächlich beobachtete Bewegung die zu prüfenden Kontaktstellen während des Erwerbs ohne lokal quittierenden Impuls. In beiden Kontrollen blieben alle frühen Vorhersagen stumm. Beim intakten Graphen unterdrückte in allen acht Proben jeweils der Schnitt der Vorgängerspur, des mittleren Bildankers oder der Motorkopie die ganze frühe Antwort. Die späten Messungen blieben bei allen drei Schnitten in **8/8** Fällen korrekt. In allen acht Paaren ließ das vollständig ausgelassene Bild C sowohl die vorhergesagten lokalen Ereignisse als auch die frühen Feldspikes exakt unverändert.

| Blinde Prüfung | Richtung des lernenden Netzes | Relative Ordnung des lernenden Netzes | Fortsetzung der früheren Bewegung |
| --- | ---: | ---: | ---: |
| Physisch zusammenhängende Fortsetzung | 8/8 | 3/8 | 8/8 |
| Physisch belegte Gegenwahl aus demselben B | 8/8 | 6/8 | 0/8 |

Die Gegenwahl wurde aus einer separat beobachteten Kante bei identischer B-Tonik zusammengesetzt. Wegen des gleichen Schrittabstands führt sie geometrisch zur vorigen Kameraposition zurück. Die Fortsetzungen bewegen die Kamera an eine weitere Position. Die Persistenzkontrolle führt im Beobachter den bereits gemessenen lokalen Versatz unverändert fort. Bei allen 16 Paaren lieferte das Gewebe nach dem Eintreffen von C die korrekte relative Reihenfolge. Die relative Ordnung wird anhand des bekannten Bewegungszeichens und externer Flächenpositionen gemessen.

## Lokal erkannte Engstelle

Von **1.261** tatsächlichen lokalen Versatzereignissen der Fortsetzungen hatten **1.006** einen passenden B-Anker aus der Vorgängerbewegung. Für **285** davon war bei derselben Motorkopie mindestens ein entsprechender Kontakt im Training lokal bestätigt worden. Der Graph reproduzierte **214** der tatsächlichen Einzelereignisse. Bei den Gegenwahlen lagen die entsprechenden Werte bei **1.248**, **1.248**, **522** und **500**. Das zeigt, wie stark die Verfügbarkeit passender Verknüpfungen am genauen Rezeptorort vom vorausgegangenen Schritt abhängt. Der Test beruht auf einer neuen Erscheinungsfamilie mit zwei physischen Belegungen. Ein gelernter Gewinn in der Bewegungsrichtung ist damit nachgewiesen. Die Rangfolge bei fortgesetzter Bewegung und die Anpassung an neue Schrittweiten bleiben offen. [Nachträgliches Beobachteraudit](results/forecast_coverage.json)

## Reproduktion

Der Host hat **132.650 Zellen, 422.276 Kontakte und 40 Feldorte** je Arm. Rust bestätigte den zeitlichen Ablauf, die gerichteten Schnitte und den lokalen Erwerb zunächst an synthetischen Testreizen. Bei den physischen Eingaben wurden die vollständigen 288 Trainingsepisoden und 156 Prüfzweige beider Läufe exakt reproduziert. Die Fallzahlen bezeichnen aufgezeichnete oder aus diesen zusammengesetzte Bildfolgen. [Nativer Graph und Rust-Prüfungen](https://github.com/SirGator/NERVA_Modell/blob/b3ba88666a5e0c1f4d12d3b30fa7d1ec7c559d9c/research/action_effect/active_blender/local_motion/parallax_forecast/README.md) · [Originale physische Serie](README.md) · [Geänderte physische Familie](family_transfer/README.md)

Den verlinkten Host mit `cargo build --release --locked` in `research/action_effect/active_blender/local_motion/parallax_forecast` bauen. Ab `research` im Hauptzweig lassen sich Auswertung und unabhängige Kontaktprüfung erneut ausführen.

```bash
m=action_effect.active_blender.debian_viewport.parallax
python3 -B -m "$m.forecast" --binary /pfad/zum/nerva-active-blender-parallax-forecast \
  --output /pfad/zur/neuen/forecast.json --raw-output /pfad/zur/neuen/forecast-raw.json.gz \
  --verify-against action_effect/active_blender/debian_viewport/parallax/results/forecast.json
python3 -B -m "$m.forecast_coverage" --raw /pfad/zur/neuen/forecast-raw.json.gz \
  --summary /pfad/zur/neuen/forecast.json --output /pfad/zur/neuen/forecast-coverage.json
```
