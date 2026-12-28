//! Only the unaltered branch advances the main trajectory. An independent
//! ordinary evaluation is recorded to audit every step of that branch.
use super::*;
use crate::four::{Portrait, image};

fn inhibition(s: &Series, p: &TokenPorts) -> [Vec<SynapseId>; 4] {
    let mut inputs = Vec::new();
    let mut outputs = Vec::new();
    for path in &s.paths {
        if path.sign != Polarity::Inhibitory {
            continue;
        }
        let receiver = s.field.ids[path.y];
        if p.inputs().contains(&receiver) {
            inputs.push(path.edge);
        } else {
            assert!(p.outputs().contains(&receiver));
            outputs.push(path.edge);
        }
    }
    let all = inputs.iter().chain(&outputs).copied().collect();
    [Vec::new(), inputs, outputs, all]
}

fn paired(t: Trial, s: &Series, p: &TokenPorts) -> Result<()> {
    let [none, input, output, both] = inhibition(s, p);
    measure(
        t,
        s,
        p,
        "trained",
        "reference",
        &[
            ("on", none),
            ("input", input),
            ("output", output),
            ("both", both),
        ],
        true,
    )
}

/// Each image starts from the same unaltered history across interventions.
/// The first group must be the intact trajectory.
pub(super) fn measure(
    t: Trial,
    s: &Series,
    p: &TokenPorts,
    description: &str,
    reference: &str,
    groups: &[(&str, Vec<SynapseId>)],
    skip_extreme_singles: bool,
) -> Result<()> {
    assert!(!groups.is_empty() && groups[0].1.is_empty());
    let mut main = s.graph.diagnostic_fork()?;
    let mut visits = [0; 4];
    let mut cancelled = vec![];
    let blank = image(0, 0, 0)?;
    for (index, class) in t.cycle.into_iter().cycle().take(48).enumerate() {
        let ordinal = visits[class];
        visits[class] += 1;
        let omit = 2 + ordinal / 2;
        let ordinary = [190, 235][ordinal % 2];
        main.step_for(&blank, 50_000)?;
        let mut keep = None;
        for light in [160, 190, 235, 255] {
            let view = Portrait {
                index,
                class,
                omit,
                light,
            };
            for (g, &(arm, ref group)) in groups.iter().enumerate() {
                if skip_extreme_singles
                    && matches!(light, 160 | 255)
                    && matches!(arm, "input" | "output")
                {
                    continue;
                }
                let mut fork = main.diagnostic_fork()?;
                let count = if group.is_empty() {
                    0
                } else {
                    fork.diagnostic_block_synapses(group)?
                };
                if count > 0 {
                    cancelled.push(format!("{index}:{light}:{arm}:{count}"));
                }
                let line = t.response(&mut fork, p, arm, view, None)?;
                println!("{line}");
                if light == ordinary && g == 0 {
                    assert!(keep.replace(fork).is_none());
                }
            }
        }
        main = keep.ok_or("missing unchanged sensory branch")?;
    }
    assert_eq!(visits, [12; 4]);
    let mut ordinary = s.graph.diagnostic_fork()?;
    t.evaluate(&mut ordinary, p, reference, None)?;
    assert!(postcard::to_stdvec(&main)? == postcard::to_stdvec(&ordinary)?);
    let weights = s
        .paths
        .iter()
        .map(|u| {
            s.graph
                .network()
                .synapse(u.edge)
                .unwrap()
                .weight()
                .get()
                .to_string()
        })
        .collect::<Vec<_>>()
        .join(",");
    describe(
        &s.graph,
        p,
        t,
        description,
        &s.edges,
        &format!("\t{weights}\t{}", cancelled.join(",")),
    );
    Ok(())
}

pub(in super::super::super) fn run(seed: u64) -> Result<()> {
    if !(22181..=22220).contains(&seed) {
        return Err("unexpected light seed".into());
    }
    print_header(false);
    eprintln!("seed\tswap\tarm\tports\tweight\tcontacts\tweights\tcancelled");
    let mut cycle = CYCLE;
    cycle.reverse();
    for shift in 0..4 {
        let t = trial(cycle, shift, seed);
        let (g, p, mut f, _) = acquire_observed(t, Exposure::Paired, true)?;
        Response::verify(&g, &p, &f);
        let links = Response::Neighbor.recruit(&mut f)?;
        let s = train_with(t, &g, &p, &links, "local", [0.; 2], |xs, field| {
            Response::Neighbor.apply(xs, &field.sites)
        })?;
        paired(
            Trial {
                cycle: repeat::permutation(seed),
                ..t
            },
            &s,
            &p,
        )?;
    }
    Ok(())
}
