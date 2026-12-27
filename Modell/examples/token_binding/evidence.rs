//! Re-evaluate the exact balanced-control identity with an independent pair
//! of branches from each pre-symbol state, including all rejected candidates.
use super::{
    Exposure, Model, NeuronId, Presentation, Result, SimTime, TokenPorts, observe, picture,
    present_symbol, read_spike_traces, tissue,
};
use std::collections::BTreeMap;

type Observations = BTreeMap<NeuronId, Vec<f64>>;

fn record(
    model: &Model,
    ports: &TokenPorts,
    config: Presentation,
) -> Result<(Observations, Observations)> {
    let sources = model.processing_ids();
    let targets: Vec<_> = ports
        .inputs()
        .iter()
        .chain(ports.outputs())
        .copied()
        .collect();
    let mut images = Observations::new();
    let mut effects = Observations::new();
    let blank = picture(0, 0, 0)?;
    for side in 0..2 {
        for omitted in 0..2 {
            for light in [210, 255] {
                let mut pre = model.diagnostic_fork()?;
                let start = pre.step_for(&picture(side, omitted, light)?, config.picture_us)?;
                let xs = read_spike_traces(pre.network(), sources, SimTime(start.end_us))?;
                for (&id, x) in sources.iter().zip(xs) {
                    images.entry(id).or_default().push(f64::from(x));
                }
                let branch = |token| -> Result<Vec<f32>> {
                    let mut post = pre.diagnostic_fork()?;
                    let now = present_symbol(&mut post, &blank, ports, Some(token), config)?;
                    Ok(read_spike_traces(post.network(), &targets, now)?)
                };
                let (left, right) = (branch(side)?, branch(side ^ 1)?);
                for (j, &id) in targets.iter().enumerate() {
                    effects
                        .entry(id)
                        .or_default()
                        .push(f64::from(left[j]) - f64::from(right[j]));
                }
            }
        }
    }
    Ok((images, effects))
}

pub(super) fn run() -> Result<()> {
    let config = Presentation {
        picture_us: 48000,
        pulses: 9,
        rounds: 8,
    };
    println!(
        "seed\tsource\ttarget\tsamples\tpaired\treversed\tbalanced\teffect\tpasses_paired\tpasses_reversed\tpasses_balanced"
    );
    for seed in 15021..=15040 {
        let (model, ports) = tissue(seed, true, true)?;
        let paired = observe(&model, &ports, 0, Exposure::Paired, config)?;
        let reverse = observe(&model, &ports, 1, Exposure::Paired, config)?;
        let balanced = observe(&model, &ports, 0, Exposure::Independent, config)?;
        let (images, effects) = record(&model, &ports, config)?;
        assert_eq!(paired.evidence().count(), reverse.evidence().count());
        assert_eq!(paired.evidence().count(), balanced.evidence().count());
        for ((a, b), c) in paired
            .evidence()
            .zip(reverse.evidence())
            .zip(balanced.evidence())
        {
            for other in [b, c] {
                assert_eq!(
                    (a.source, a.target, a.samples),
                    (other.source, other.target, other.samples)
                );
            }
            let xs = &images[&a.source];
            let dy = &effects[&a.target];
            assert_eq!(a.samples, 2 * xs.len());
            assert_eq!(xs.len(), dy.len());
            // Center only the first coordinate, independently from the online
            // update and without taking the absolute value of the effect.
            let mean = xs.iter().sum::<f64>() / xs.len() as f64;
            let effect = xs
                .iter()
                .zip(dy)
                .map(|(&x, &d)| (x - mean) * d)
                .sum::<f64>();
            let (p, r, n) = (a.co_moment, b.co_moment, c.co_moment);
            assert!((p - n - effect).abs() < 1e-10 && (n - r - effect).abs() < 1e-10);
            println!(
                "{seed}\t{}\t{}\t{}\t{p:.17e}\t{r:.17e}\t{n:.17e}\t{effect:.17e}\t{}\t{}\t{}",
                a.source.0,
                a.target.0,
                a.samples,
                a.passes_threshold,
                b.passes_threshold,
                c.passes_threshold
            );
        }
    }
    Ok(())
}
