//! Shared physical preparation for the two follow-up experiments.
use super::{Result, graph};
use nerva::{
    config::{LearningConfig, RuntimeConfig},
    core::{NeuronId, SimTime},
    framework::{
        GraphBuilder,
        aesm::{Aesm, AesmConfig},
    },
    learning::PairStdp,
};
use std::collections::BTreeSet;

pub const FRAME: u64 = 32_000;
pub const N: u64 = 128;

pub fn build(seed: u64, ports: &[u64], mixed: bool, maximum: f32, cfg: AesmConfig) -> Result<Aesm> {
    if ports.len() != 32
        || ports.iter().copied().collect::<BTreeSet<_>>().len() != 32
        || ports.iter().any(|&p| p >= N)
    {
        return Err("invalid ports".into());
    }
    let rule = LearningConfig {
        enabled: true,
        a_plus: 0.005,
        a_minus: 0.0056,
        tau_plus_us: 2000.,
        tau_minus_us: 2000.,
        stdp_window_us: 3500,
        max_weight: maximum,
        ..Default::default()
    };
    let net = graph::build(N as usize, seed, mixed)?;
    Ok(GraphBuilder::new(
        net,
        PairStdp::try_from_config(&rule)?,
        RuntimeConfig::default(),
        5.,
    )
    .build_aesm(cfg)?)
}

pub fn stimuli(
    ports: &[u64],
    t: u64,
    reverse: bool,
    gap: u64,
) -> impl Iterator<Item = (SimTime, NeuronId, f32)> {
    ports.iter().enumerate().map(move |(k, &i)| {
        let late = (k >= 16) ^ reverse;
        (SimTime(t + 1000 + gap * u64::from(late)), NeuronId(i), 1.6)
    })
}

pub fn stimulate(sys: &mut Aesm, ports: &[u64], t: u64, reverse: bool, gap: u64) -> Result<()> {
    for (at, id, x) in stimuli(ports, t, reverse, gap) {
        sys.schedule_external_input(at, id, x)?;
    }
    for cell in 0..N {
        sys.schedule_external_input(SimTime(t + 4200), NeuronId(cell), 0.2)?;
    }
    Ok(())
}
