use super::alignment;
use super::{BANK, Brain, FIRST, Field, RESIDUAL, Result, Return, Settings, connect, neighbors};
use nerva::{
    config::{LearningConfig, NeuronConfig, RuntimeConfig},
    core::{Network, Neuron, NeuronId, Polarity, SimTime},
    framework::GraphBuilder,
    learning::PairStdp,
    math::Position3D,
};

pub(super) fn cell(
    net: &mut Network,
    field: &Field,
    p: usize,
    threshold: f32,
    negative: bool,
) -> Result<()> {
    let i = net.neuron_count();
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
    Ok(())
}

pub(super) fn build(field: &Field, cfg: &Settings) -> Result<Brain> {
    let mut net = Network::new();
    let tail = field.signed_inputs();
    for i in 0..tail + 2 * usize::from(cfg.onset.is_some()) {
        let (p, threshold, negative) = if i >= tail {
            let gate = cfg.onset.as_ref().ok_or("missing onset threshold")?;
            (0, f32::from(gate.minimum) - 0.5, false)
        } else if i < FIRST {
            let either = i == 0 && cfg.onset.as_ref().is_some_and(|c| !c.both);
            (0, if either { 0.5 } else { 1. }, i == 1)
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
        cell(&mut net, field, p, threshold, negative)?;
    }
    if let Some(regions) = &field.regions {
        regions.add(&mut net, field)?;
    }
    // A common visual onset precedes the measured signed change. These
    // two contacts per pixel learn from the onset and local prediction.
    for (&p, &base) in &field.offsets {
        let (origin, delay) = if let Some(regions) = &field.regions {
            (regions.relay(field, p), 70)
        } else {
            (0, if cfg.onset.is_some() { 80 } else { 100 })
        };
        for j in 0..2 {
            connect(
                &mut net,
                origin,
                base + j,
                super::INITIAL,
                delay,
                cfg.rate > 0.,
            )?;
        }
    }
    if cfg.onset.is_some() {
        connect(&mut net, tail, 0, 0.6, 20, false)?;
        connect(&mut net, tail + 1, 0, 0.6, 20, false)?;
    }
    let weight = if matches!(cfg.feedback, Return::Cut) {
        0.
    } else {
        1.
    };
    let reverse_sign = usize::from(matches!(cfg.feedback, Return::Add));
    if let Some(params) = &cfg.alignment {
        alignment::wire(&mut net, field, params, weight, reverse_sign)?;
    }
    if let Some(regions) = &field.regions {
        regions.wire(&mut net, field)?;
    }
    for (&pixel, &base) in &field.offsets {
        for sign in 0..2 {
            let pair = base + 2 + 2 * sign;
            if let Some(spread) = &cfg.spread {
                for p in neighbors(pixel, field.width, field.height) {
                    if let Some(&next) = field.offsets.get(&p) {
                        connect(
                            &mut net,
                            next + sign,
                            base + sign,
                            spread.strength,
                            spread.delay,
                            false,
                        )?;
                    }
                }
            }
            for dst in [pair, pair + 1] {
                if cfg.spread.is_some() {
                    // Weak early predictions need the common pulse at 201 us.
                    // This keeps the readout time equal across recurrent hops.
                    connect(&mut net, base + sign, dst, cfg.direct, 10, false)?;
                    connect(&mut net, 0, dst, 0.64, 180, false)?;
                } else {
                    connect(&mut net, base + sign, dst, cfg.direct, 100, false)?;
                }
                for p in neighbors(pixel, field.width, field.height) {
                    if let Some(&next) = field.offsets.get(&p) {
                        connect(&mut net, next + sign, dst, cfg.neighbor, 100, false)?;
                    }
                }
            }
            // One inhibitory and one excitatory copy shift the two signed
            // residual channels by exactly one contrast unit in opposite directions.
            if cfg.alignment.is_none() {
                let own = sign ^ reverse_sign;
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
            }
            // Close the response window before any late predictions arrive.
            let stop = if cfg.spread.is_some() { 301 } else { 400 };
            connect(&mut net, 1, base + RESIDUAL + sign, 3., stop, false)?;
        }
    }
    if let Some(cfg_support) = &cfg.support {
        cfg_support.wire(&mut net, field, cfg.rate > 0.)?;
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
