//! Two delay lines on one visual field. Every electrode travels down both lines.
//! Motor demonstration reaches the temporal cells symmetrically across all groups.

use super::{BELL, BURST, CODE, GATE, MOTOR, RELAY, Settings, Timing, dual};
use crate::{
    Result,
    engine::{Brain, connect},
    layout::{CELLS, Draw, EYE, POOL},
};
use nerva::{
    config::{LearningConfig, NeuronConfig, RuntimeConfig},
    core::{Network, Neuron, NeuronId, Polarity, SimTime},
    framework::GraphBuilder,
    learning::{PairStdp, PlasticityScale, WeightContribution},
    math::Position3D,
};

pub(super) const CONTACTS: usize = 15904;
pub(super) const QUESTION: std::ops::Range<usize> = 1024..5120;
pub(super) const RESPONSE: std::ops::Range<usize> = 11776..15872;

fn properties(i: usize, cfg: &Settings) -> (f32, f32, u64) {
    match i {
        0..EYE | BURST..GATE => (1., 200., 300),
        GATE..RELAY => {
            let offset = cfg
                .competition
                .as_ref()
                .map_or(0., |c| c.span * ((i - GATE) % 8) as f32 / 7. - 0.5 * c.span);
            (cfg.threshold + offset, cfg.integration, 32000)
        }
        RELAY..CODE => (1., 220., 32000),
        MOTOR..CELLS => {
            let fraction = ((i - MOTOR) % POOL) as f32 / (POOL - 1) as f32;
            (cfg.low + (cfg.high - cfg.low) * fraction, 600., 10600)
        }
        _ => (1., 300., 32000),
    }
}

fn neurons(seed: u64, cfg: &Settings) -> Result<Network> {
    let mut net = Network::new();
    let mut positions: Vec<_> = (0..CELLS).collect();
    Draw(seed ^ 0x2a97_5b62).shuffle(&mut positions);
    for (i, p) in positions.into_iter().enumerate() {
        let (threshold, tau, refractory) = properties(i, cfg);
        net.add_neuron(Neuron::new(
            NeuronId(i as u64),
            Position3D::new(
                (p % 10) as f32 * 0.1,
                ((p / 10) % 8) as f32 * 0.1,
                (p / 80) as f32 * 0.1,
            ),
            if cfg.competition.is_some() && (GATE..RELAY).contains(&i) && (i - GATE) % 16 >= 8 {
                Polarity::Inhibitory
            } else {
                Polarity::Excitatory
            },
            cfg.slow.and_then(|s| {
                if (GATE..RELAY).contains(&i) {
                    super::Slow::role(s.gate, i - GATE)
                } else {
                    None
                }
            }),
            NeuronConfig {
                threshold,
                reset_potential: 0.,
                resting_potential: 0.,
                membrane_tau_us: tau,
                refractory_period_us: refractory,
                ..Default::default()
            },
            SimTime::ZERO,
        )?)?;
    }
    Ok(net)
}

fn gate(net: &mut Network, seed: u64, cfg: &Settings, first: usize) -> Result<()> {
    // Each electrode excites eight burst detectors. A detector has 32 distinct
    // visual contacts. They respond to any sufficiently occupied field.
    let mut rng = Draw(seed ^ 0x1030_043a);
    let mut eyes: Vec<_> = (0..EYE).collect();
    for block in 0..8 {
        rng.shuffle(&mut eyes);
        for (j, &i) in eyes.iter().enumerate() {
            connect(net, i, BURST + 4 * block + j / 32, 1.6, 150, false)?;
        }
    }
    if net.synapse_count() != QUESTION.start {
        return Err("wrong burst budget".into());
    }
    let rows = cfg.dual.and_then(|d| d.inputs(seed, first, false));
    questions(net, GATE, cfg.learn_gate, rows.as_ref())?;
    if net.synapse_count() != QUESTION.end {
        return Err("wrong question budget".into());
    }
    for dst in GATE..RELAY {
        let side = (dst - GATE) / 16;
        for src in BURST..GATE {
            let path = match cfg.timing {
                Timing::Paired => side,
                Timing::Mixed => (dst - GATE + src - BURST) % 2,
                Timing::Cross => 1 - side,
                Timing::Short => 1,
                Timing::Long => 0,
            };
            // 150 us from field to burst, then through the temporal line.
            let delay = 7250 - cfg.paths[path];
            connect(net, src, dst, cfg.presence / 32., delay, false)?;
        }
        for src in BELL..BURST {
            // All 32 demonstration cells have the same weight. There is no
            // direct contact specifying an early or late movement.
            connect(net, src, dst, cfg.support / 8., 1200, false)?;
        }
    }
    Ok(())
}

pub(super) fn questions(
    net: &mut Network,
    start: usize,
    plastic: bool,
    rows: Option<&dual::Sources>,
) -> Result<()> {
    for dst in start..start + 32 {
        for i in 0..EYE {
            let src = rows.map_or(i, |r| r[(dst - start) % POOL][i]);
            connect(net, src, dst, 0.0001, 7300, plastic)?;
        }
    }
    Ok(())
}

fn transmit(
    net: &mut Network,
    cfg: &Settings,
    eye: usize,
    relay: usize,
    code: usize,
) -> Result<()> {
    for side in 0..2 {
        let delay = 7700 - cfg.paths[side];
        for i in 0..EYE {
            let dst = relay + side * EYE + i;
            connect(net, eye + i, dst, cfg.image, delay, false)?;
            for k in 0..16 {
                let (from, weight) = match &cfg.competition {
                    Some(c) if k >= 8 => (side ^ usize::from(c.opposite), c.inhibition / 8.),
                    Some(_) => (side, cfg.drive / 8.),
                    None => (side, cfg.drive / 16.),
                };
                connect(net, GATE + 16 * from + k, dst, weight, 300, false)?;
            }
        }
    }
    // The two temporal copies of each electrode converge on the same cell.
    // The final motor bank has no contact carrying a temporal label.
    for i in 0..EYE {
        for layer in 0..2 {
            connect(net, relay + layer * EYE + i, code + i, 1.6, 200, false)?;
        }
    }
    Ok(())
}

fn relay(net: &mut Network, cfg: &Settings, seed: u64, first: usize) -> Result<()> {
    transmit(net, cfg, 0, RELAY, CODE)?;
    if net.synapse_count() != RESPONSE.start {
        return Err("wrong relay budget".into());
    }
    let rows = cfg.dual.map(|d| d.sources(seed, first));
    for dst in MOTOR..CELLS {
        for i in 0..EYE {
            let src = rows
                .as_ref()
                .map_or(CODE + i, |r| r[(dst - MOTOR) % POOL][i]);
            connect(net, src, dst, 0.0001, 200, cfg.learn_response)?;
        }
    }
    if net.synapse_count() != RESPONSE.end {
        return Err("wrong choice budget".into());
    }
    for dst in MOTOR..CELLS {
        connect(net, BELL + dst - MOTOR, dst, 1.6, 2100, false)?;
    }
    Ok(())
}

pub(super) fn build(seed: u64, cfg: &Settings) -> Result<Brain> {
    cfg.validate()?;
    let mut net = neurons(seed, cfg)?;
    if let Some(region) = &cfg.regulator {
        region.add_cells(&mut net, cfg.slow.map_or(0, |s| s.prediction))?;
    }
    if let Some(c) = &cfg.clock {
        c.add_cells(&mut net)?;
    }
    let first = net.neuron_count();
    if cfg.dual.is_some() {
        dual::append(&mut net)?;
    }
    gate(&mut net, seed, cfg, first)?;
    relay(&mut net, cfg, seed, first)?;
    if net.synapse_count() != CONTACTS {
        return Err("unexpected timing budget".into());
    }
    if let Some(region) = &cfg.regulator {
        let rows = cfg.dual.and_then(|d| d.inputs(seed, first, true));
        region.wire(&mut net, rows.as_ref())?;
    }
    if cfg.dual.is_some() {
        transmit(&mut net, cfg, first, first + EYE, first + 3 * EYE)?;
        if let Some(c) = &cfg.clock {
            c.follow(&mut net, cfg.paths, first, first + dual::EXTRA)?;
        }
    }
    if let Some(c) = &cfg.clock {
        c.wire(&mut net, cfg.paths, seed)?;
    }
    if (net.neuron_count(), net.synapse_count()) != cfg.budget() {
        return Err("wrong visual circuit budget".into());
    }
    let learning = LearningConfig {
        enabled: true,
        a_plus: cfg.rate,
        a_minus: cfg.depression,
        tau_plus_us: 1200.,
        tau_minus_us: 1200.,
        stdp_window_us: 600,
        ..Default::default()
    };
    let mut rule = PairStdp::try_from_config(&learning)?;
    if let Some(s) = cfg.slow {
        rule = rule.with_contribution_filter(WeightContribution::PostsynapticRole {
            role: nerva::core::NeuronRole::Processing,
            scale: PlasticityScale::new(s.scale, s.scale)?,
        });
    }
    Ok(GraphBuilder::new(net, rule, RuntimeConfig::default(), 5.).build()?)
}
