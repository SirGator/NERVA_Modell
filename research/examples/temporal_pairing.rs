//! LR-0075 minimal temporal pairing. A four-cell assay with no task labels,
//! decisions, or success feedback. The host provides physical input schedules.
use nerva::{
    config::{LearningConfig, NeuronConfig, RuntimeConfig},
    core::{Network, Neuron, NeuronId, Polarity, SimTime, Synapse, SynapseId},
    framework::GraphBuilder,
    learning::PairStdp,
    math::Position3D,
    primitives::Weight,
    runtime::{ObservationEvent, Simulation},
};
use serde::Deserialize;
use serde_json::{Value, json};
use std::io;

type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;
const FRAME: u64 = 32_000;

#[derive(Clone, Deserialize)]
#[serde(deny_unknown_fields)]
struct Frame {
    probe: bool,
    learn: bool,
    pulses: Vec<(u64, u64, f32)>,
}
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Session {
    weights: [f32; 4],
    delays: [u64; 4],
    frames: Vec<Frame>,
}

fn build(s: &Session) -> Result<Simulation<PairStdp>> {
    let mut net = Network::new();
    for j in 0..4 {
        let config = NeuronConfig {
            threshold: 1.,
            reset_potential: 0.,
            resting_potential: 0.,
            membrane_tau_us: 4000.,
            refractory_period_us: 6000,
            activity_trace_tau_us: 12000.,
            ..Default::default()
        };
        net.add_neuron(Neuron::new(
            NeuronId(j),
            Position3D::ORIGIN,
            Polarity::Excitatory,
            None,
            config,
            SimTime(0),
        )?)?;
    }
    for (i, (&w, &d)) in s.weights.iter().zip(&s.delays).enumerate() {
        let j = i as u64;
        net.add_synapse(Synapse::new(
            SynapseId(j),
            NeuronId(j % 2),
            NeuronId(2 + j / 2),
            Weight::new(w)?,
            d,
            true,
        )?)?;
    }
    let rule = LearningConfig {
        enabled: true,
        a_plus: 0.005,
        a_minus: 0.0056,
        tau_plus_us: 2000.,
        tau_minus_us: 2000.,
        stdp_window_us: 3500,
        max_weight: 1.,
        ..Default::default()
    };
    rule.validate()?;
    Ok(GraphBuilder::new(net, PairStdp::new(&rule), RuntimeConfig::default(), 5.).build()?)
}

fn run_frame(sim: &mut Simulation<PairStdp>, at: u64, frame: Frame) -> Result<Value> {
    if frame.probe && frame.learn {
        return Err("diagnostic updates are forbidden".into());
    }
    sim.set_learning_enabled(frame.learn);
    for (t, j, dose) in frame.pulses {
        if t == 0 || t >= FRAME || j >= 4 {
            return Err("invalid pulse".into());
        }
        sim.schedule_external_input(SimTime(at + t), NeuronId(j), dose)?;
    }
    sim.run_until(SimTime(at + FRAME))?;
    let spikes = sim
        .drain_event_log()
        .into_events()
        .into_iter()
        .filter_map(|e| match e {
            ObservationEvent::SpikeEmitted(s) => Some((s.time.0 - at, s.neuron_id.0)),
            _ => None,
        })
        .collect::<Vec<_>>();
    let weights = (0..4)
        .map(|i| sim.network().synapse(SynapseId(i)).unwrap().weight().get())
        .collect::<Vec<_>>();
    Ok(json!({"at":at,"spikes":spikes,"weights":weights}))
}

fn execute(s: Session) -> Result<Vec<Value>> {
    let mut sim = build(&s)?;
    let mut at = 0;
    let mut log = vec![];
    for frame in s.frames {
        if frame.probe {
            log.push(run_frame(&mut sim.diagnostic_fork()?, at, frame)?);
        } else {
            log.push(run_frame(&mut sim, at, frame)?);
            at += FRAME;
        }
    }
    Ok(log)
}

fn main() -> Result<()> {
    let s = serde_json::from_reader(io::stdin().lock())?;
    serde_json::to_writer(io::stdout().lock(), &execute(s)?)?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn only_a_paired_arrival_changes_local_weights() -> Result<()> {
        let paired = Frame {
            probe: false,
            learn: true,
            pulses: vec![
                (1000, 0, 1.6),
                (3000, 1, 1.6),
                (4200, 2, 0.2),
                (4200, 3, 0.2),
            ],
        };
        let test = Frame {
            probe: true,
            learn: false,
            pulses: paired.pulses[..2].to_vec(),
        };
        let log = execute(Session {
            weights: [0.47; 4],
            delays: [3000, 1000, 1000, 3000],
            frames: vec![test.clone(), paired, test],
        })?;
        assert_eq!(log[0]["at"], log[1]["at"]);
        assert_eq!(log[0]["spikes"], json!([[1000, 0], [3000, 1]]));
        assert_eq!(log[1]["spikes"], json!([[1000, 0], [3000, 1], [4200, 2]]));
        for j in 0..4 {
            let w = |k: usize| log[k]["weights"][j].as_f64().unwrap();
            assert_eq!(w(2), w(1));
            assert_eq!(w(1) > w(0), j < 2);
        }
        Ok(())
    }
}
