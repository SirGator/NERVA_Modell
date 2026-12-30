//! Same sensory and motor weights, additional native cells downstream of actual movements.
use super::*;
use crate::{
    engine::{connect, network, weights},
    layout::{Draw, OUTPUT, POOL},
};
use nerva::{
    config::{LearningConfig, NeuronConfig, RuntimeConfig},
    core::{Neuron, Polarity, SynapseId},
    framework::GraphBuilder,
    learning::PairStdp,
    math::Position3D,
    primitives::Weight,
};

pub(super) const TRIGGER: usize = CELLS;
pub(super) const SCENE: usize = TRIGGER + ACTIONS;
pub(super) const COPY: usize = SCENE + EYE;
pub(super) const RELAY: usize = COPY + 16;
pub(super) const SENSE: usize = RELAY + 128;
pub(super) const TOTAL: usize = SENSE + 32;
const COPY_START: usize = CONTACTS + OUTPUT;
pub(super) const SIDE_START: usize = COPY_START + 16;
pub(super) const PREDICT_START: usize = SIDE_START + (16 + 6) * 128;
pub(super) const EDGES: usize = PREDICT_START + 32 * 128;

fn id(i: usize) -> NeuronId {
    NeuronId(i as u64)
}

/// Exactly 16 visual inputs and six movement inputs per relay. The second option
/// bundles the six sources within one movement. Both plans use the same visual draws.
fn wiring(seed: u64, bundle: bool, exchange: usize) -> Vec<[usize; 22]> {
    let mut eye = Draw(seed ^ 0x9acf_4ad5);
    let mut movement = Draw(seed ^ 0x367b_9aed);
    let mut sides = [0; 128];
    sides[64..].fill(1);
    movement.shuffle(&mut sides);
    let mut images: Vec<_> = (SCENE..COPY).collect();
    let mut rows: Vec<_> = sides
        .into_iter()
        .map(|side| {
            eye.shuffle(&mut images);
            let mut sources = [0; 22];
            sources[..16].copy_from_slice(&images[..16]);
            let mut copy: Vec<_> = (COPY..RELAY)
                .filter(|i| !bundle || (i - COPY) / POOL == side)
                .collect();
            movement.shuffle(&mut copy);
            sources[16..].copy_from_slice(&copy[..6]);
            sources
        })
        .collect();
    if exchange > 0 {
        let mut pair = Draw(seed ^ 0x699f_a1e6);
        let (mut a, mut b): (Vec<_>, Vec<_>) = (0..128).partition(|&i| sides[i] == 0);
        pair.shuffle(&mut a);
        pair.shuffle(&mut b);
        for (x, y) in a.into_iter().zip(b) {
            // Each row has distinct sources drawn in random order. The two
            // source pools are disjoint, so no duplicate edge is possible.
            for j in 16..16 + exchange {
                let temp = rows[x][j];
                rows[x][j] = rows[y][j];
                rows[y][j] = temp;
            }
        }
    }
    rows
}

pub(super) fn expanded(job: &Job, rows: &[Row], trained: &Brain, p: &Plan) -> Result<Brain> {
    let mut frozen = job.settings.clone();
    frozen.eye_plastic = false;
    frozen.inner_plastic = false;
    frozen.motor_plastic = false;
    let mut net = network(job.seed, rows, &frozen, &job.layout)?;
    for i in TRIGGER..TOTAL {
        let tau = match i {
            TRIGGER..SCENE => 4000.,
            RELAY..SENSE => p.integration,
            SENSE..TOTAL => 3500.,
            _ => 500.,
        };
        net.add_neuron(Neuron::new(
            id(i),
            Position3D::new(
                (i % 10) as f32 * 0.1,
                ((i / 10) % 8) as f32 * 0.1,
                (i / 80) as f32 * 0.1,
            ),
            Polarity::Excitatory,
            None,
            NeuronConfig {
                threshold: 1.,
                reset_potential: 0.,
                resting_potential: 0.,
                membrane_tau_us: tau,
                refractory_period_us: match i {
                    TRIGGER..SCENE => p
                        .reply
                        .as_ref()
                        .map_or(32000, |r| r.trigger_period(i - TRIGGER)),
                    SENSE..TOTAL => 2500,
                    _ => 32000,
                },
                ..Default::default()
            },
            SimTime::ZERO,
        )?)?;
    }
    for i in 0..OUTPUT {
        connect(
            &mut net,
            CELLS - OUTPUT + i,
            TRIGGER + i / POOL,
            p.actuation,
            200,
            false,
        )?;
    }
    for i in 0..16 {
        connect(
            &mut net,
            TRIGGER + p.outputs[i / POOL],
            COPY + i,
            1.6,
            p.copy_delay,
            false,
        )?;
    }
    for (j, sources) in wiring(job.seed, p.bundle, p.exchange).iter().enumerate() {
        for &s in sources {
            let (strength, delay) = if s < COPY {
                (p.vision, p.context_delay)
            } else {
                (p.movement, 400)
            };
            connect(&mut net, s, RELAY + j, strength, delay, p.learn_inputs)?;
        }
    }
    for target in SENSE..TOTAL {
        for src in RELAY..SENSE {
            connect(&mut net, src, target, p.mass / 128., 350, true)?;
        }
    }
    if net.synapse_count() != EDGES {
        return Err("unexpected forecast contact budget".into());
    }
    if let Some(reply) = &p.reply {
        reply.wire(&mut net)?;
        if net.synapse_count() != EDGES + return_path::N {
            return Err("unexpected motor return budget".into());
        }
    }
    let learning = LearningConfig {
        enabled: true,
        a_plus: p.rate,
        a_minus: p.depression,
        tau_plus_us: 3000.,
        tau_minus_us: 3000.,
        stdp_window_us: 2200,
        max_weight: 1.,
        ..Default::default()
    };
    let mut sim = GraphBuilder::new(
        net,
        PairStdp::try_from_config(&learning)?,
        RuntimeConfig::default(),
        5.,
    )
    .build()?;
    // The existing competition rule considers edges with both endpoints in this set.
    let population: Vec<_> = (RELAY..TOTAL).map(id).collect();
    sim = sim.with_incoming_competition(&population)?;
    let learned = weights(trained);
    let initial = weights(&sim);
    let edits = learned
        .iter()
        .enumerate()
        .filter(|(i, w)| initial[*i] != **w)
        .map(|(i, &w)| Ok((SynapseId(i as u64), Weight::new(w)?)))
        .collect::<Result<Vec<_>>>()?;
    sim.set_synapse_weights(&edits)?;
    if weights(&sim) != learned || sim.current_time() != SimTime::ZERO {
        return Err("failed to restore the motor policy".into());
    }
    sim.set_learning_enabled(!p.frozen);
    Ok(sim)
}

pub(super) fn shift(sim: &mut Brain, delay: u64) -> Result<()> {
    for i in COPY_START..SIDE_START {
        let id = SynapseId(i as u64);
        if sim.has_pending_arrival(id) {
            return Err("movement already in flight".into());
        }
        sim.update_synapse(id, |s| s.set_delay_us(delay))?;
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn same_scene_and_matched_relay_budget() {
        for (i, (x, y)) in wiring(5, true, 0)
            .iter()
            .zip(wiring(5, false, 0))
            .enumerate()
        {
            assert_eq!(x[..16], y[..16]);
            for row in [*x, y] {
                assert_eq!(
                    row.into_iter()
                        .collect::<std::collections::BTreeSet<_>>()
                        .len(),
                    22
                );
                assert!(row[..16].iter().all(|s| (SCENE..COPY).contains(s)));
                assert!(row[16..].iter().all(|s| (COPY..RELAY).contains(s)));
            }
            assert!(
                x[16..].iter().all(|s| (s - COPY) / 8 == (x[16] - COPY) / 8),
                "{i}"
            );
        }
    }

    #[test]
    fn mixing_keeps_all_input_and_output_counts() {
        let census = |rows: &[[usize; 22]]| {
            let mut degrees = [0; 16];
            for row in rows {
                for &i in &row[16..] {
                    degrees[i - COPY] += 1;
                }
            }
            degrees
        };
        for seed in 0..10 {
            let base = wiring(seed, true, 0);
            for n in 1..=3 {
                let mixed = wiring(seed, true, n);
                assert_eq!(census(&base), census(&mixed));
                for (a, b) in base.iter().zip(mixed.iter()) {
                    assert_eq!(a[..16], b[..16]);
                    assert_eq!(a.iter().zip(b).filter(|(x, y)| x != y).count(), n);
                    assert_eq!(b.iter().collect::<BTreeSet<_>>().len(), 22);
                    let left = b[16..].iter().filter(|&&id| id < COPY + POOL).count();
                    assert_eq!(left.min(6 - left), n);
                }
            }
        }
    }
}
