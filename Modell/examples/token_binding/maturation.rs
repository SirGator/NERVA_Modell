//! Delayed insertion and renewed selection use the same picture stream.
//! New evidence is counted from the live trajectory after each insertion.
use super::*;
use nerva::development::AfferentMass;

impl Series {
    fn insert(&mut self, edges: &[Contact], factor: f32) -> Result<()> {
        // Keep nominal amounts in the common contact list. The timing
        // archive supplies the factor used at each subsequent insertion.
        let scaled = edges
            .iter()
            .map(|&(i, j, w)| (i, j, w * factor))
            .collect::<Vec<_>>();
        let ids = self
            .graph
            .diagnostic_insert_formed_synapses_within(&scaled, RADIUS)?;
        assert_eq!(ids.len(), edges.len());
        let index = |id| self.field.ids.iter().position(|&i| i == id).unwrap();
        for (edge, &(i, j, _)) in ids.into_iter().zip(edges) {
            self.paths.push(Path {
                edge,
                x: index(i),
                y: index(j),
                sign: self.graph.network().neuron(i).unwrap().polarity(),
            });
        }
        self.edges.extend_from_slice(edges);
        let mut masses = vec![AfferentMass::default(); self.field.ids.len()];
        let weight = |p: &Path| self.graph.network().synapse(p.edge).unwrap().weight();
        for p in &self.paths {
            masses[p.y].observe(p.sign, weight(p));
        }
        let mut updates = vec![];
        for p in &self.paths {
            let k = masses[p.y].limit(Weight::new(1.5)?, Weight::new(0.25)?);
            if k < 1. {
                updates.push((
                    p.edge,
                    Weight::new((k * f64::from(weight(p).get())) as f32)?,
                ));
            }
        }
        self.graph.diagnostic_contact_weights(&updates)
    }

    fn accumulate(&mut self, samples: &[Sample]) -> Result<()> {
        for site in &mut self.field.sites {
            for src in &mut site.sources {
                for (early, late) in samples {
                    src.centered
                        .observe(early[src.row], early[site.row], late[site.row])?;
                }
            }
        }
        Ok(())
    }

    fn read_and_clear(&mut self, samples: usize, slots: usize) -> Result<Vec<Contact>> {
        let edges = self
            .field
            .select_missing("centered", samples, slots, &self.edges)?;
        for site in &mut self.field.sites {
            for src in &mut site.sources {
                src.centered = CenteredPairing::default();
            }
        }
        Ok(edges)
    }
}

/// Preserve per-receiver rank in the initial graph.
fn portion(edges: &[Contact], offset: usize, count: usize) -> Vec<Contact> {
    let mut rank = std::collections::BTreeMap::new();
    edges
        .iter()
        .copied()
        .filter(|&(_, j, _)| {
            let k = rank.entry(j).or_insert(0);
            *k += 1;
            *k > offset && *k <= offset + count
        })
        .collect()
}

fn shuffled(f: &Field, g: &Model, batches: &[Vec<Contact>], seed: u64) -> Vec<Vec<Contact>> {
    let all = batches.iter().flatten().copied().collect::<Vec<_>>();
    let mut by_target = std::collections::BTreeMap::<_, std::collections::VecDeque<_>>::new();
    for e in f.randomized(g, &all, seed) {
        by_target.entry(e.1).or_default().push_back(e);
    }
    let random = batches
        .iter()
        .map(|stage| {
            stage
                .iter()
                .map(|e| {
                    let other = by_target.get_mut(&e.1).unwrap().pop_front().unwrap();
                    let polarity = |id| g.network().neuron(id).unwrap().polarity();
                    assert_eq!(polarity(other.0), polarity(e.0));
                    other
                })
                .collect()
        })
        .collect();
    assert!(by_target.values().all(|q| q.is_empty()));
    random
}

fn develop(
    t: Trial,
    g: &Model,
    ports: &TokenPorts,
    first: &[Contact],
    name: &str,
    replay: &[Vec<Contact>],
    later: f32,
) -> Result<(Series, Vec<Vec<Contact>>)> {
    let stages = match name {
        "fixed" | "base" => 1,
        "two" => 2,
        "eight" => 8,
        "local" | "deferred" | "independent" | "random" => 4,
        _ => return Err("unknown growth schedule".into()),
    };
    let (cycles, slots) = (16 / stages, ROUNDS / stages);
    let mut s = Series::new(g, &[], ports)?;
    let mut batches = vec![];
    for stage in 0..stages {
        let edges = match name {
            "random" => replay[stage].clone(),
            "deferred" => portion(first, stage * slots, slots),
            _ if stage == 0 => portion(first, 0, slots),
            _ => s.read_and_clear(16 * cycles, slots)?,
        };
        s.insert(&edges, if stage == 0 { 1. } else { later })?;
        batches.push(edges);
        for k in 0..cycles {
            let shift = if name == "independent" {
                (stage * cycles + k) % 4
            } else {
                0
            };
            let samples = s.present(t, ports, shift)?;
            if stage + 1 < stages && !matches!(name, "random" | "deferred") {
                s.accumulate(&samples)?;
            }
            s.update(&samples, "centered", 10, None)?;
        }
    }
    Ok((s, batches))
}

fn learn(
    t: Trial,
    g: &Model,
    ports: &TokenPorts,
    first: &[Contact],
    name: &str,
    replay: &[Vec<Contact>],
) -> Result<Vec<Vec<Contact>>> {
    let (s, batches) = develop(t, g, ports, first, name, replay, 1.)?;
    let counts = batches
        .iter()
        .map(|b| b.len().to_string())
        .collect::<Vec<_>>()
        .join(",");
    let check = |arm: &str| s.measure_with(t, ports, arm, 16, |_| Ok(format!("\t{counts}")));
    check(name)?;
    if name == "local" {
        check("block-e")?;
        check("block-i")?;
    }
    Ok(batches)
}

pub(super) fn run(args: &[String]) -> Result<()> {
    let [seed] = args else {
        return Err("expected maturation SEED".into());
    };
    let seed = seed.parse::<u64>()?;
    if !(15401..=15420).contains(&seed) {
        return Err("invalid maturation seed".into());
    }
    print_header(false);
    eprintln!("seed\tswap\tarm\tports\tweight\tcontacts\tcycles\tcancelled\tweights\tstages");
    let mut cycle = CYCLE;
    cycle.reverse();
    for swap in 0..4 {
        let t = trial(cycle, swap, seed);
        let (g, p, f, first) = acquire(t, Exposure::Paired)?;
        for arm in ["fixed", "deferred", "two", "eight"] {
            learn(t, &g, &p, &first, arm, &[])?;
        }
        let stages = learn(t, &g, &p, &first, "local", &[])?;
        let random = shuffled(&f, &g, &stages, seed ^ ((swap as u64) << 32));
        learn(t, &g, &p, &[], "random", &random)?;
        learn(t, &g, &p, &[], "base", &[])?;
        let (other, ports, _, initial) = acquire(t, Exposure::Independent)?;
        learn(t, &other, &ports, &initial, "independent", &[])?;
    }
    Ok(())
}

#[test]
fn staggered_candidates_respect_existing_contacts_and_budget() -> Result<()> {
    let t = trial(CYCLE, 0, 15401);
    let (g, p, _, first) = acquire(t, Exposure::Paired)?;
    let mut s = Series::new(&g, &[], &p)?;
    let batch = portion(&first, 0, 8);
    s.insert(&batch, 1.)?;
    let xs = s.present(t, &p, 0)?;
    s.accumulate(&xs)?;
    let next = s.read_and_clear(16, 8)?;
    assert!(!next.is_empty());
    assert!(next.iter().all(|e| !batch.contains(e)));
    assert!(
        s.field
            .sites
            .iter()
            .flat_map(|x| &x.sources)
            .all(|c| c.centered.evidence().samples() == 0)
    );
    let now = s.graph.next_observation_us();
    s.insert(&next, 0.)?;
    assert!(
        s.paths[batch.len()..]
            .iter()
            .all(|p| s.graph.network().synapse(p.edge).unwrap().weight() == Weight::ZERO)
    );
    assert_eq!(s.graph.next_observation_us(), now);
    assert_eq!(s.paths.len(), batch.len() + next.len());
    Ok(())
}

fn continue_training(
    t: Trial,
    g: &Model,
    p: &TokenPorts,
    first: &[Contact],
    arm: &str,
    replay: &[Vec<Contact>],
) -> Result<Vec<Vec<Contact>>> {
    let (plan, factor) = match arm {
        "fixed" | "full" => (if arm == "fixed" { "fixed" } else { "local" }, 1.),
        "half" => ("local", 0.5),
        "deferred-full" => ("deferred", 1.),
        "deferred-half" => ("deferred", 0.5),
        "deferred-zero" => ("deferred", 0.),
        "base" => ("base", 1.),
        "independent" | "local" | "random" => (arm, 0.),
        _ => return Err("unknown consolidation arm".into()),
    };
    let (mut s, batches) = develop(t, g, p, first, plan, replay, factor)?;
    let counts = batches
        .iter()
        .map(|b| b.len().to_string())
        .collect::<Vec<_>>()
        .join(",");
    for step in 16..=64 {
        if step != 16 {
            let shift = if arm == "independent" {
                (step - 1) % 4
            } else {
                0
            };
            s.cycle(t, p, shift, "centered", 10)?;
        }
        let check = |label: &str| {
            s.measure_with(t, p, label, step, |_| Ok(format!("\t{counts}\t{factor}")))
        };
        if step == 64 {
            check(arm)?;
            if arm == "local" {
                check("block-e")?;
                check("block-i")?;
            }
        } else if (step == 16 || step == 32) && !matches!(arm, "independent" | "base" | "random") {
            check(&format!("{arm}-{step}"))?;
        }
    }
    Ok(batches)
}

pub(super) fn consolidate(args: &[String]) -> Result<()> {
    let [seed] = args else {
        return Err("expected consolidation SEED".into());
    };
    let seed = seed.parse::<u64>()?;
    if !(15421..=15440).contains(&seed) {
        return Err("invalid consolidation seed".into());
    }
    print_header(false);
    eprintln!(
        "seed\tswap\tarm\tports\tweight\tcontacts\tcycles\tcancelled\tweights\tstages\tlater_factor"
    );
    let mut cycle = CYCLE;
    cycle.reverse();
    for swap in 0..4 {
        let t = trial(cycle, swap, seed);
        let (g, p, f, first) = acquire(t, Exposure::Paired)?;
        for arm in [
            "fixed",
            "full",
            "half",
            "deferred-full",
            "deferred-half",
            "deferred-zero",
        ] {
            continue_training(t, &g, &p, &first, arm, &[])?;
        }
        let stages = continue_training(t, &g, &p, &first, "local", &[])?;
        let random = shuffled(&f, &g, &stages, seed ^ ((swap as u64) << 32));
        continue_training(t, &g, &p, &[], "random", &random)?;
        continue_training(t, &g, &p, &[], "base", &[])?;
        let (other, ports, _, initial) = acquire(t, Exposure::Independent)?;
        continue_training(t, &other, &ports, &initial, "independent", &[])?;
    }
    Ok(())
}
