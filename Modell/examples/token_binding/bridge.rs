//! Separate transmission by old token contacts during the three
//! phases from the formation of new visual afferents.
use super::*;

fn bridges(g: &Model, p: &TokenPorts) -> Vec<SynapseId> {
    let net = g.network();
    let mut ids = vec![];
    for (&x, &y) in p.inputs().iter().zip(p.outputs()) {
        let start = ids.len();
        for &id in net.incoming_synapse_ids(y) {
            let c = net.synapse(id).unwrap();
            if c.pre() == x && c.is_enabled() {
                ids.push(id);
            }
        }
        assert!(
            ids[start..]
                .iter()
                .any(|&id| net.synapse(id).unwrap().weight().get() >= 0.25)
        );
    }
    ids
}

fn state(
    out: &mut impl Write,
    t: Trial,
    g: &Model,
    ids: &[SynapseId],
    arm: &str,
    cancelled: usize,
) -> Result<()> {
    for &id in ids {
        let edge = g.network().synapse(id).unwrap();
        writeln!(
            out,
            "{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}",
            t.seed,
            t.swap,
            arm,
            id.0,
            edge.pre().0,
            edge.post().0,
            edge.weight().get(),
            u8::from(edge.is_enabled()),
            cancelled
        )?;
    }
    Ok(())
}

pub(crate) fn run(args: &[String]) -> Result<()> {
    let [s, states, choices, disabled] = args else {
        return Err("expected bridge SEED STATES CHOICES SILENT".into());
    };
    let seed = s.parse::<u64>()?;
    if !(22581..=22620).contains(&seed) {
        return Err("unexpected port intervention split".into());
    }
    let create = |path: &str| std::fs::File::create_new(path).map(std::io::BufWriter::new);
    let mut log = create(states)?;
    let mut logs = [create(choices)?, create(disabled)?];
    writeln!(
        log,
        "seed\tswap\tarm\tedge\tsource\ttarget\tweight\tenabled\tcancelled"
    )?;
    for out in &mut logs {
        writeln!(
            out,
            "seed\tswap\ttarget\tsource\tselected\tscore\tgain\tx\ty"
        )?;
    }
    print_header(false);
    eprintln!("seed\tswap\tarm\tports\tweight\tcontacts\tweights\tcancelled");
    let mut cycle = CYCLE;
    cycle.reverse();
    for shift in 0..4 {
        let t = trial(cycle, shift, seed);
        let probe = Trial {
            cycle: repeat::permutation(seed),
            ..t
        };
        let (mut origin, p) = with_visual_parameters(seed, true, true, 4, t.visual)?;
        origin.enable_visual_exposure()?;
        activate(&mut origin, Some(6))?;
        let ids = bridges(&origin, &p);
        state(&mut log, t, &origin, &ids, "start", 0)?;
        for off in [false, true] {
            let mut initial = origin.diagnostic_fork()?;
            if off {
                for &edge in &ids {
                    initial.diagnostic_synapse_weight(edge, 0.)?;
                }
                state(&mut log, t, &initial, &ids, "silent", 0)?;
            }
            let (g, p, mut f, _) = acquire_from(
                t,
                initial,
                p.clone(),
                Exposure::Paired,
                true,
                |class, visit, _| t.appearance.frame(class, visit),
            )?;
            Response::verify(&g, &p, &f);
            let mut local = f.sites[4..]
                .iter()
                .map(|site| discover(&g, &f, site.row))
                .collect::<Result<Vec<_>>>()?;
            current::select(
                &mut local,
                &f.ids,
                &current::Strength::new(),
                &current::Strength::new(),
                "cov",
            );
            for choice in &local {
                choice.log(&mut logs[off as usize], &f, t)?;
            }
            let original = f.record.take().unwrap();
            let arms: &[&str] = if off {
                &["early", "paired", "own", "random"]
            } else {
                &["full", "practice"]
            };
            for &arm in arms {
                let mut selected = local.clone();
                if matches!(arm, "paired" | "random") {
                    for (c, site) in selected.iter_mut().zip(&f.sites) {
                        c.selected = Some(site.row);
                    }
                }
                calibrate(&mut selected, &original, "rms");
                let mut series = form(t, &g, &p, &mut f, &original, &selected, arm)?;
                let cancelled = if arm == "practice" {
                    series.graph.diagnostic_block_synapses(&ids)?
                } else {
                    0
                };
                practise(&mut series, t, &p, &selected, arm)?;
                state(&mut log, t, &series.graph, &ids, arm, cancelled)?;
                evaluate(probe, &series, &p, arm, arm == "paired")?;
                if arm == "full" {
                    let count = series.graph.diagnostic_block_synapses(&ids)?;
                    state(&mut log, t, &series.graph, &ids, "test", count)?;
                    evaluate(probe, &series, &p, "test", false)?;
                }
            }
        }
    }
    log.flush()?;
    for f in &mut logs {
        f.flush()?;
    }
    Ok(())
}

#[test]
fn silent_bridges_preserve_sites_clocks_and_all_other_synapses() -> Result<()> {
    let (g, p) = with_visual_parameters(22581, true, true, 4, trial(CYCLE, 0, 22581).visual)?;
    let ids = bridges(&g, &p);
    let mut silent = g.diagnostic_fork()?;
    for &id in &ids {
        silent.diagnostic_synapse_weight(id, 0.)?;
    }
    assert_eq!(silent.next_observation_us(), g.next_observation_us());
    let f = Field::new(&silent, &p)?;
    Response::verify(&silent, &p, &f);
    for edge in silent.network().synapses() {
        let id = edge.id();
        if ids.contains(&id) {
            assert_eq!(edge.weight(), Weight::ZERO);
        } else {
            assert_eq!(edge, g.network().synapse(id).unwrap());
        }
    }
    Ok(())
}
