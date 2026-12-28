//! Causal probes after maturation. Keep the whole live state and training
//! history. Newly inserted substitute synapses start at rest.
use super::*;

const SINGLE: [&str; 5] = ["fixed", "block-e", "block-i", "block-in", "block-out"];
const DRAWS: [&str; 6] = [
    "replace-i",
    "replace-in",
    "replace-out",
    "replace-e",
    "matched",
    "shuffle",
];

struct Trained {
    run: Series,
    means: Vec<f64>,
    cycles: usize,
}

fn learn(t: Trial, ports: &TokenPorts, mut s: Series, complementary: bool) -> Result<Trained> {
    let pictures = Pictures {
        light: LIGHTS[3].1,
        varied: true,
    };
    let mut means = vec![0.; s.field.ids.len()];
    let cycles = if complementary { 16 } else { 32 };
    for k in 0..cycles {
        let samples = if complementary {
            s.present(t, ports, 0)?
        } else {
            s.present_with(t, ports, 0, |class, visit| pictures.frame(class, visit, k))?
        };
        for (x, _) in &samples {
            for (m, &v) in means.iter_mut().zip(x) {
                *m += f64::from(v) / (16 * cycles) as f64;
            }
        }
        s.update(&samples, "centered", 10, None)?;
    }
    Ok(Trained {
        run: s,
        means,
        cycles,
    })
}

impl Trained {
    // All candidates in this field were identified *after* original formation.
    fn metadata(&self) -> String {
        let f = &self.run.field;
        let rates = f
            .ids
            .iter()
            .zip(&self.means)
            .map(|(&id, x)| {
                let code = if self.run.graph.network().neuron(id).unwrap().polarity()
                    == Polarity::Excitatory
                {
                    'E'
                } else {
                    'I'
                };
                format!("{}:{code}:{x}", id.0)
            })
            .collect::<Vec<_>>()
            .join(",");
        let pools = f
            .sites
            .iter()
            .map(|site| {
                site.sources
                    .iter()
                    .map(|src| f.ids[src.row].0.to_string())
                    .collect::<Vec<_>>()
                    .join(",")
            })
            .collect::<Vec<_>>()
            .join("|");
        format!("{rates}\t{pools}")
    }

    fn probe(&self, t: Trial, ports: &TokenPorts, name: &str, draw: u64) -> Result<()> {
        let s = &self.run;
        let f = &s.field;
        let arm = if SINGLE.contains(&name) {
            name.to_owned()
        } else {
            format!("{name}-{draw}")
        };
        let mut state = t.seed ^ ((t.swap as u64) << 32) ^ (draw << 48);
        let mut fork = s.graph.diagnostic_fork()?;
        let mut edges = s.edges.clone();
        let mut weights = s
            .paths
            .iter()
            .map(|p| s.graph.network().synapse(p.edge).unwrap().weight().get())
            .collect::<Vec<_>>();
        let mut replaced = vec![];
        let mut disabled = vec![];
        let sign = if name.ends_with("-e") {
            Polarity::Excitatory
        } else {
            Polarity::Inhibitory
        };
        for site in &f.sites {
            let post = f.ids[site.row];
            if name == "fixed"
                || (name.ends_with("-in") && !ports.inputs().contains(&post))
                || (name.ends_with("-out") && !ports.outputs().contains(&post))
            {
                continue;
            }
            let mut ids: Vec<_> = (0..s.paths.len())
                .filter(|&i| s.paths[i].y == site.row && s.paths[i].sign == sign)
                .collect();
            if name == "shuffle" {
                for k in (1..ids.len()).rev() {
                    let j = (next(&mut state) % (k as u64 + 1)) as usize;
                    weights.swap(ids[k], ids[j]);
                }
                continue;
            }
            if name == "matched" {
                ids.sort_by(|&a, &b| weights[b].total_cmp(&weights[a]));
            }
            let mut pool = site
                .sources
                .iter()
                .filter(|x| x.polarity == sign)
                .map(|x| x.row)
                .collect::<Vec<_>>();
            for i in ids {
                let p = &s.paths[i];
                disabled.push(i);
                if name.starts_with("block-") {
                    continue;
                }
                let n = if name == "matched" {
                    let dist = |r: usize| (self.means[p.x] - self.means[r]).abs();
                    pool.sort_by(|&a, &b| dist(a).total_cmp(&dist(b)).then(a.cmp(&b)));
                    pool.len().min(5)
                } else {
                    pool.len()
                };
                if n == 0 {
                    return Err("not enough unused same-polarity sources".into());
                }
                let row = pool.swap_remove((next(&mut state) % n as u64) as usize);
                edges[i].0 = f.ids[row];
                replaced.push((i, (f.ids[row], post, weights[i])));
            }
        }
        let mut ids = s.paths.iter().map(|p| p.edge).collect::<Vec<_>>();
        if name == "shuffle" {
            let batch = ids
                .iter()
                .zip(&weights)
                .map(|(&id, &w)| Ok((id, Weight::new(w)?)))
                .collect::<Result<Vec<_>>>()?;
            fork.diagnostic_contact_weights(&batch)?;
        }
        let blocked = disabled.iter().map(|&i| ids[i]).collect::<Vec<_>>();
        let cancelled = if blocked.is_empty() {
            0
        } else {
            fork.diagnostic_block_synapses(&blocked)?
        };
        let contacts: Vec<_> = replaced.iter().map(|(_, x)| *x).collect();
        let inserted = fork.diagnostic_insert_formed_synapses_within(&contacts, RADIUS)?;
        assert_eq!(inserted.len(), replaced.len());
        for ((i, _), id) in replaced.iter().zip(inserted) {
            ids[*i] = id;
        }
        for (i, &id) in ids.iter().enumerate() {
            let syn = fork.network().synapse(id).unwrap();
            assert_eq!(
                (syn.pre(), syn.post(), syn.weight().get()),
                (edges[i].0, edges[i].1, weights[i])
            );
            assert_eq!(syn.is_enabled(), !blocked.contains(&id));
        }
        for id in &blocked {
            assert!(!fork.network().synapse(*id).unwrap().is_enabled());
        }
        assert_eq!(
            fork.next_observation_us(),
            1 + (64 + 16 * self.cycles as u64) * 98_000
        );
        assert_eq!(
            fork.token_activities(ports)?,
            s.graph.token_activities(ports)?
        );
        let w = weights
            .iter()
            .map(ToString::to_string)
            .collect::<Vec<_>>()
            .join(",");
        let off = disabled
            .iter()
            .map(ToString::to_string)
            .collect::<Vec<_>>()
            .join(",");
        let meta = if name == "fixed" {
            self.metadata()
        } else {
            "\t".into()
        };
        describe(
            &fork,
            ports,
            t,
            &arm,
            &edges,
            &format!("\t{}\t{cancelled}\t{w}\t{off}\t{meta}", self.cycles),
        );
        t.evaluate(&mut fork, ports, &arm, None)
    }
}

pub(in super::super) fn run(args: &[String]) -> Result<()> {
    let (seed, complementary) = match args {
        [s] => (s, false),
        [cmd, s] if cmd == "residual" => (s, true),
        _ => return Err("expected sources [residual] SEED".into()),
    };
    let seed = seed.parse::<u64>()?;
    let range = if complementary {
        15541..=15560
    } else {
        15461..=15480
    };
    if !range.contains(&seed) {
        return Err("invalid sources seed".into());
    }
    print_header(false);
    eprintln!(
        "seed\tswap\tarm\tports\tweight\tcontacts\tcycles\tcancelled\tweights\tblocked\tactivity\tpool"
    );
    let mut cycle = CYCLE;
    cycle.reverse();
    for swap in 0..4 {
        let t = trial(cycle, swap, seed);
        let (g, p, edges) = if complementary {
            residual::selected(t)?
        } else {
            let (g, p, _, edges) = acquire(t, Exposure::Paired)?;
            (g, p, edges)
        };
        let trained = learn(t, &p, Series::new(&g, &edges, &p)?, complementary)?;
        for name in SINGLE {
            trained.probe(t, &p, name, 0)?;
        }
        for name in DRAWS {
            for n in 0..4 {
                trained.probe(t, &p, name, n)?;
            }
        }
    }
    Ok(())
}

#[test]
fn replacements_do_not_mutate_training_or_existing_port_connections() -> Result<()> {
    let t = trial(CYCLE, 0, 15461);
    let (model, ports, _, edges) = acquire(t, Exposure::Paired)?;
    let s = Series::new(&model, &edges, &ports)?;
    let old = s.graph.diagnostic_fork()?;
    for site in &s.field.sites {
        let j = s.field.ids[site.row];
        for source in &site.sources {
            let i = s.field.ids[source.row];
            assert!(!edges.iter().any(|e| e.0 == i && e.1 == j));
            assert!(!ports.inputs().contains(&i) && !ports.outputs().contains(&i));
        }
    }
    let trained = learn(t, &ports, s, false)?;
    let baseline = trained.run.graph.diagnostic_fork()?;
    assert!(!old.same_replay_state(&baseline));
    for name in ["matched", "shuffle", "replace-e", "block-in", "block-out"] {
        trained.probe(t, &ports, name, 0)?;
        assert!(baseline.same_replay_state(&trained.run.graph));
    }
    Ok(())
}
