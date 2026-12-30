//! Freeze the trained visual policy and grow a feed-forward lamp predictor.
//! The actuator is a neuron, so simultaneous motor pools can both send copies.
use super::super::*;
use crate::{engine::connect, forecast::bundled_relays};
use nerva::{
    config::{LearningConfig, NeuronConfig, RuntimeConfig},
    core::{Network, Neuron, Polarity},
    framework::GraphBuilder,
    learning::PairStdp,
    math::Position3D,
};

pub(super) const TRIGGER: usize = regulator::SIZE;
pub(super) const SCENE: usize = TRIGGER + ACTIONS;
pub(super) const COPY: usize = SCENE + EYE;
pub(super) const RELAY: usize = COPY + 2 * POOL;
pub(super) const SENSE: usize = RELAY + 128;
pub(super) const TOTAL: usize = SENSE + 32;
pub(super) const COPY_START: usize = regulator::CONTACTS + OUTPUT;
pub(super) const PREDICT_START: usize = COPY_START + 2 * POOL + 128 * 22;
pub(super) const EDGES: usize = PREDICT_START + 128 * 32;
const _: () = assert!(TRIGGER == 675 && TOTAL == 983 && EDGES == 27120);

fn policy(seed: u64, settings: &Settings, learned: &Brain) -> Result<Network> {
    let source = learned.network();
    let budget = (TRIGGER, regulator::CONTACTS);
    if settings.budget() != budget
        || (source.neuron_count(), source.synapse_count()) != budget
        || learned.pending_event_count() != 0
    {
        return Err("expected a settled 675-cell visual circuit".into());
    }
    // Fresh dynamics at time zero. Only the learned weights cross this boundary.
    let mut net = graph::build(seed, settings)?.network().clone();
    for edge in net.synapses_mut() {
        let old = source.synapse(edge.id()).ok_or("lost visual contact")?;
        if !old.is_enabled()
            || old.pre() != edge.pre()
            || old.post() != edge.post()
            || old.delay_us() != edge.delay_us()
        {
            return Err("mismatched visual projection".into());
        }
        edge.set_weight(old.weight())?;
        edge.set_plastic(false);
    }
    Ok(net)
}

fn add_cells(net: &mut Network) -> Result<()> {
    for i in TRIGGER..TOTAL {
        let (tau, refractory) = match i {
            TRIGGER..SCENE => (4000., 32000),
            RELAY..SENSE => (3600., 32000),
            SENSE..TOTAL => (3500., 2500),
            _ => (500., 32000),
        };
        // Keep the original lamp coordinates (and thus distance attenuation)
        // despite the 35 additional visual cells before the actuators.
        let p = CELLS + i - TRIGGER;
        net.add_neuron(Neuron::new(
            NeuronId(i as u64),
            Position3D::new(
                (p % 10) as f32 * 0.1,
                ((p / 10) % 8) as f32 * 0.1,
                (p / 80) as f32 * 0.1,
            ),
            Polarity::Excitatory,
            None,
            NeuronConfig {
                threshold: 1.,
                reset_potential: 0.,
                resting_potential: 0.,
                membrane_tau_us: tau,
                refractory_period_us: refractory,
                ..Default::default()
            },
            SimTime::ZERO,
        )?)?;
    }
    Ok(())
}

pub(super) fn build(
    seed: u64,
    settings: &Settings,
    learned: &Brain,
    outputs: [usize; 2],
    split: bool,
) -> Result<Brain> {
    if outputs[0] == outputs[1] || outputs.iter().any(|&i| i >= ACTIONS) {
        return Err("expected two distinct physical motor groups".into());
    }
    let mut net = policy(seed, settings, learned)?;
    add_cells(&mut net)?;
    // Require a population response. Three inputs sum to at most 0.996.
    // Even at the largest distance, 4 * 0.332 * exp(-sqrt(1.94) / 5) > 1.
    for i in 0..OUTPUT {
        connect(&mut net, MOTOR + i, TRIGGER + i / POOL, 0.332, 200, false)?;
    }
    for i in 0..2 * POOL {
        connect(
            &mut net,
            TRIGGER + outputs[i / POOL],
            COPY + i,
            1.6,
            400,
            false,
        )?;
    }
    for (j, (row, times)) in bundled_relays(seed, SCENE, split).enumerate() {
        for (k, src) in row.into_iter().enumerate() {
            let (strength, delay) = if src < COPY {
                (0.13, 1790)
            } else {
                (0.115, times[k - 16])
            };
            connect(&mut net, src, RELAY + j, strength, delay, false)?;
        }
    }
    for dst in SENSE..TOTAL {
        for src in RELAY..SENSE {
            connect(&mut net, src, dst, 5.2 / 128., 350, true)?;
        }
    }
    if (net.neuron_count(), net.synapse_count()) != (TOTAL, EDGES) {
        return Err("unexpected coupled forecast budget".into());
    }
    let learning = LearningConfig {
        enabled: true,
        a_plus: 0.03,
        a_minus: 0.012,
        tau_plus_us: 3000.,
        tau_minus_us: 3000.,
        stdp_window_us: 2200,
        max_weight: 1.,
        ..Default::default()
    };
    let sim = GraphBuilder::new(
        net,
        PairStdp::try_from_config(&learning)?,
        RuntimeConfig::default(),
        5.,
    )
    .build()?;
    let population: Vec<_> = (RELAY..TOTAL).map(|i| NeuronId(i as u64)).collect();
    Ok(sim.with_incoming_competition(&population)?)
}

#[cfg(test)]
mod tests {
    use super::*;
    use nerva::primitives::Weight;

    fn settings() -> Result<Settings> {
        Ok(serde_json::from_value(json!({
            "competition":{"span":0.08,"inhibition":0.75,"opposite":true},
            "regulator":{"low":0.26,"high":0.54,"threshold":0.5,
                "veto":1.2,"primer":2.4,"collateral":4.5,"delay":50,
                "opposite":true,"learn":true}
        }))?)
    }

    #[test]
    fn only_lamp_outputs_learn_and_only_relay_delays_differ() -> Result<()> {
        let cfg = settings()?;
        let mut source = graph::build(41, &cfg)?;
        for slot in [
            graph::QUESTION.start,
            graph::RESPONSE.start,
            regulator::WEIGHTS.start,
        ] {
            source.set_synapse_weights(&[(SynapseId(slot as u64), Weight::new(0.33)?)])?;
        }
        let mixed = build(41, &cfg, &source, [3, 1], false)?;
        let split = build(41, &cfg, &source, [3, 1], true)?;
        let mut changes = 0;
        let mut counts = [[[0; 2]; 2]; 2];
        for a in mixed.network().synapses() {
            let b = split.network().synapse(a.id()).unwrap();
            let id = a.id().0 as usize;
            assert_eq!(a.is_plastic(), id >= PREDICT_START);
            assert_eq!(b.is_plastic(), a.is_plastic());
            assert_eq!(
                (a.pre(), a.post(), a.weight()),
                (b.pre(), b.post(), b.weight())
            );
            if id < regulator::CONTACTS {
                assert_eq!(
                    source.network().synapse(a.id()).unwrap().weight(),
                    a.weight()
                );
            }
            let src = a.pre().0 as usize;
            if (COPY..RELAY).contains(&src) {
                for (variant, edge) in [a, b].into_iter().enumerate() {
                    let delay = edge.delay_us();
                    assert!(matches!(delay, 100 | 700));
                    counts[variant][(src - COPY) / POOL][usize::from(delay == 700)] += 1;
                }
                changes += usize::from(a.delay_us() != b.delay_us());
            } else {
                assert_eq!(a.delay_us(), b.delay_us());
            }
        }
        assert_eq!(counts, [[[192; 2]; 2]; 2]);
        assert_eq!(changes, 3 * 128);
        assert_eq!(EDGES - PREDICT_START, 4096);
        Ok(())
    }

    #[test]
    fn four_motor_spikes_trigger_their_pool_and_only_wired_pools_send_copies() -> Result<()> {
        let cfg = settings()?;
        let source = graph::build(42, &cfg)?;
        let outputs = [3, 1];
        assert!(build(42, &cfg, &source, [1, 1], true).is_err());
        assert!(build(42, &cfg, &source, [1, ACTIONS], true).is_err());
        let mut sim = build(42, &cfg, &source, outputs, true)?;
        sim.freeze_learning();
        for step in 0..2 * OUTPUT {
            let j = step / 2;
            let t = WINDOW * step as u64 + 8101;
            let count = 3 + step % 2;
            for k in 0..count {
                let cell = MOTOR + j / POOL * POOL + (j + k) % POOL;
                sim.schedule_external_input(SimTime(t), NeuronId(cell as u64), 1.6)?;
            }
            sim.run_until(SimTime(WINDOW * (step + 1) as u64))?;
            let mut spikes = Vec::new();
            for event in sim.drain_event_log().into_events() {
                if let ObservationEvent::SpikeEmitted(s) = event
                    && s.neuron_id.0 >= TRIGGER as u64
                {
                    spikes.push((s.neuron_id.0 as usize, s.time.0 - t));
                }
            }
            spikes.sort_unstable();
            if count == 3 {
                assert!(spikes.is_empty());
                continue;
            }
            let mut expected = vec![(TRIGGER + j / POOL, 200)];
            if let Some(k) = outputs.iter().position(|&i| i == j / POOL) {
                expected.extend((0..POOL).map(|p| (COPY + k * POOL + p, 600)));
            }
            assert_eq!(spikes, expected);
        }
        Ok(())
    }
}
