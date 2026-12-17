# Räumlich fremde Aktivität im Fenster der Motorkopie

Das [Diagnosekriterium](PLAN.md) wurde erfüllt. Bei unveränderten Motorankünften lösten die räumlich getrennten Zusatzpulse in **144/144** eigentlich wirkungslosen Tastenerfahrungen native Aktivität am Beobachtungseingang aus. Ohne Zusatzpulse war dieser Eingang in allen 144 Fällen stumm. Nach der Störung gingen die nützlichen Vorschläge in beiden Prüfhintergründen von **15/16** auf **8/16** zurück. Die gelernte ortsübergreifende Hemmung der wirkungslosen Taste erschien in **0/16** statt **16/16** Proben. In beiden Armen trat bei diesen Proben keine Hemmung der nützlichen Taste auf.

Die Umgebungsspur enthielt in jedem fortgesetzten Lernfenster dieselbe Störfolge, unabhängig vom quittierten Motorport und vom tatsächlich aufgetretenen Tasteneffekt. Die künstlich verschobene Folge stammte von sechs zuvor physisch aufgenommenen Pulsen. Beide Arme behielten dieselben Startzustände, Kontexte, motorischen Abfolgen und Kontaktbudgets. Die Probe auf dem jeweiligen verworfenen Zustandsfork verwendete die ungestörten tonischen Bilder. Der Befund lokalisiert eine Quellenverwechslung im breit konvergierenden Beobachtungspfad. Die Lernregel kann aus gleich ankommenden Beobachtungspulsen deren physische Herkunft nicht ableiten. [Formale Bedingung](https://github.com/SirGator/NERVA_Math/blob/4d37dcc36ed3604f49527fef5dfc25be7b51661e/research/investigations/Baby1SensoryTimeout.md)

Die **16** gepaarten kontinuierlichen Verläufe waren exakt wiederholbar. [Beobachtungen](results/observations.json.gz) · [Rohzählungen](results/summary.json)

```bash
CARGO_TARGET_DIR="$PWD/target" cargo build --offline --locked --release --manifest-path action_effect/debian_goal_choice/adaptive_motor/Cargo.toml
python3 -B -m action_effect.debian_goal_choice.adaptive_distraction.study replay
```
