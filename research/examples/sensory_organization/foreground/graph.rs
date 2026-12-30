use super::{BANK, Brain, FIRST, Field, RESIDUAL, Result, Return, Settings, connect, neighbors};
use nerva::{
    config::{LearningConfig, NeuronConfig, RuntimeConfig},
    core::{Network, Neuron, NeuronId, Polarity, SimTime},
    framework::GraphBuilder,
    learning::PairStdp,
    math::Position3D,
};

pub(super) fn build(field: &Field, cfg: &Settings) -> Result<Brain> {
    let mut net = Network::new();
    for i in 0..FIRST + field.pixels.len() * BANK {
        let (p, threshold, negative) = if i < FIRST {
            (0, 1.0, i == 1)
        } else {
            let k = (i - FIRST) % BANK;
            let threshold = match k {
                0 | 1 => 0.1875,
                2..=5 => 1.,
                _ => 47.5 / 255.,
            };
            (
                field.pixels[(i - FIRST) / BANK],
                threshold,
                k == 3 || k == 5,
            )
        };
        net.add_neuron(Neuron::new(
            NeuronId(i as u64),
            Position3D::new(
                (p % field.width) as f32 / field.width as f32 * 0.25,
                (p / field.width) as f32 / field.height as f32 * 0.25,
                0.,
            ),
            if negative {
                Polarity::Inhibitory
            } else {
                Polarity::Excitatory
            },
            None,
            NeuronConfig {
                threshold,
                reset_potential: 0.,
                resting_potential: 0.,
                membrane_tau_us: 1000.,
                refractory_period_us: 32000,
                ..Default::default()
            },
            SimTime::ZERO,
        )?)?;
    }
    // A common visual onset precedes the measured signed change. Only
    // these two contacts per pixel can learn from the temporal pairing.
    for &base in field.offsets.values() {
        for j in 0..2 {
            connect(&mut net, 0, base + j, 0.0001, 100, cfg.rate > 0.)?;
        }
    }
    for (&pixel, &base) in &field.offsets {
        for sign in 0..2 {
            let pair = base + 2 + 2 * sign;
            for dst in [pair, pair + 1] {
                connect(&mut net, base + sign, dst, cfg.direct, 100, false)?;
                for p in neighbors(pixel, field.width, field.height) {
                    if let Some(&next) = field.offsets.get(&p) {
                        connect(&mut net, next + sign, dst, cfg.neighbor, 100, false)?;
                    }
                }
            }
            // One inhibitory and one excitatory copy shift the two signed
            // residual channels by exactly one contrast unit in opposite directions.
            let weight = if matches!(cfg.feedback, Return::Cut) {
                0.
            } else {
                1.
            };
            let own = sign ^ usize::from(matches!(cfg.feedback, Return::Add));
            connect(
                &mut net,
                pair,
                base + RESIDUAL + 1 - own,
                weight,
                100,
                false,
            )?;
            connect(
                &mut net,
                pair + 1,
                base + RESIDUAL + own,
                weight,
                100,
                false,
            )?;
            // Predictions recruited by the image itself arrive only at 501 us.
            // Close the response window at 401 us with a common inhibitory spike.
            connect(&mut net, 1, base + RESIDUAL + sign, 3., 400, false)?;
        }
    }
    let learn = LearningConfig {
        enabled: true,
        a_plus: cfg.rate,
        a_minus: 0.,
        tau_plus_us: 1200.,
        tau_minus_us: 1200.,
        stdp_window_us: 600,
        ..Default::default()
    };
    Ok(GraphBuilder::new(
        net,
        PairStdp::try_from_config(&learn)?,
        RuntimeConfig::default(),
        5.,
    )
    .build()?)
}
