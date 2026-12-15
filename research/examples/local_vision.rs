//! LR-0080. A fixed graph under optional local depression or stronger inhibition.
#[path = "fixed_vision/layout.rs"]
#[allow(dead_code)]
mod layout;
use nerva::{
    config::{LearningConfig, RuntimeConfig},
    core::{Network, NeuronId, Polarity, ShortTermConfig, SimTime, SynapseId},
    development::retina::{AfferentLayout, Change, RetinalProjection},
    framework::{GraphBuilder, aesm::AesmConfig},
    learning::PairStdp,
    primitives::Weight,
    runtime::ObservationEvent,
};
use serde::Deserialize;
use serde_json::{Value, json};

type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;
const M: usize = 64;
const N: usize = 4 * M;
const WIDTH: u64 = 32_000;

#[derive(Clone, Copy, PartialEq, Deserialize)]
#[serde(rename_all = "snake_case")]
enum Dynamics {
    Plain,
    Depress,
    Inhibit,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Job {
    seed: u64,
    dynamics: Dynamics,
    plastic: bool,
    #[serde(default)]
    split: bool,
    images: Vec<Vec<Change>>,
    frames: Vec<(bool, Option<usize>)>,
}

fn initialize(seed: u64, mode: Dynamics) -> Result<Network> {
    let mut net = layout::build(seed, layout::Layout::Chain)?;
    let inhibition: Vec<_> = net
        .neurons()
        .map(|n| n.polarity() == Polarity::Inhibitory)
        .collect();
    for edge in net.synapses_mut() {
        let inhib = inhibition[edge.pre().0 as usize];
        if mode == Dynamics::Depress && !inhib {
            edge.set_short_term(Some(ShortTermConfig {
                utilization: 1.,
                facilitation_increment: 0.,
                recovery_tau_us: 20000.,
                facilitation_tau_us: 20000.,
            }))?;
        }
        if mode == Dynamics::Inhibit && inhib {
            edge.set_weight(Weight::new(0.64)?)?;
        }
    }
    Ok(net)
}

fn currents(job: &Job) -> Result<Vec<Vec<f32>>> {
    let mut projection = RetinalProjection::with_layout(
        1280,
        800,
        (0..M).map(|p| NeuronId(p as u64)).collect(),
        710000 + job.seed,
        AfferentLayout::TiledBranches,
    )?;
    let mut inputs = vec![];
    for (i, pixels) in job.images.iter().enumerate() {
        let mut row = [0f64; M];
        for (k, v) in projection.project(pixels, SimTime(1 + i as u64))? {
            row[k.0 as usize] += f64::from(v);
        }
        projection.finish(&[], 0, false);
        inputs.push(row.map(|x| (x * 0.3305686925982451 * 3.) as f32).to_vec());
    }
    Ok(inputs)
}

fn run(job: Job) -> Result<Value> {
    let inputs = currents(&job)?;
    let net = initialize(job.seed, job.dynamics)?;
    let initial = layout::inspect(&net)?;
    let local_count = net.synapses().filter(|e| e.short_term().is_some()).count();
    let cfg = LearningConfig {
        enabled: true,
        a_plus: 0.005,
        a_minus: 0.0056,
        tau_plus_us: 2000.,
        tau_minus_us: 2000.,
        stdp_window_us: 3500,
        max_weight: 1.,
        ..Default::default()
    };
    let mut sys = GraphBuilder::new(
        net,
        PairStdp::try_from_config(&cfg)?,
        RuntimeConfig::default(),
        5.,
    )
    .build_aesm(AesmConfig {
        weight_plasticity: job.plastic,
        ..Default::default()
    })?;
    let mut at = 0;
    let mut rows = vec![];
    let mut levels = vec![];
    let mut measured = None;
    for (probe, index) in job.frames {
        let mut pulses = vec![];
        if let Some(i) = index {
            for (p, &x) in inputs.get(i).ok_or("missing stimulus")?.iter().enumerate() {
                if x > 0. {
                    if job.split {
                        if (x * 0.5) * 2. != x {
                            return Err("inexact dose split".into());
                        }
                        for delay in [1000, 9000] {
                            pulses.push((SimTime(at + delay), NeuronId(p as u64), x * 0.5));
                        }
                    } else {
                        pulses.push((SimTime(at + 1000), NeuronId(p as u64), x));
                    }
                }
            }
        }
        let report = if probe {
            if measured != Some(at) {
                // Counterfactual availability at pulse time without consuming resources.
                let mut low = 1f32;
                let mut depleted = 0usize;
                for syn in sys.network().synapses() {
                    let gain = syn.predicted_release_gain(SimTime(at + 1000))?;
                    low = low.min(gain);
                    depleted += usize::from(gain < 1.);
                }
                levels.push((at, low, depleted));
                measured = Some(at);
            }
            sys.probe(SimTime(at + WIDTH), pulses, &[])?
        } else {
            for (t, p, x) in pulses {
                sys.schedule_external_input(t, p, x)?;
            }
            sys.run_window(SimTime(at + WIDTH), true)?
        };
        let spikes: Vec<_> = report
            .events
            .iter()
            .filter_map(|e| match e {
                ObservationEvent::SpikeEmitted(s) => Some((s.time.0 - at, s.neuron_id.0)),
                _ => None,
            })
            .collect();
        rows.push(json!({"at":at,"spikes":spikes,"stats":report.stats}));
        if !probe {
            at += WIDTH;
        }
    }
    sys.validate_checkpoint()?;
    Ok(
        json!({"initial":initial,"end":layout::inspect(sys.network())?,"currents":inputs,
              "rows":rows,"sim_us":at,"release":levels,"short_term_edges":local_count}),
    )
}

fn main() -> Result<()> {
    let job = serde_json::from_reader(std::io::stdin().lock())?;
    serde_json::to_writer(std::io::stdout().lock(), &run(job)?)?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn only_excitatory_contacts_depress_and_recover() -> Result<()> {
        let normal = initialize(80000, Dynamics::Plain)?;
        let mut net = initialize(80000, Dynamics::Depress)?;
        let inhibitory = initialize(80000, Dynamics::Inhibit)?;
        assert_eq!(layout::inspect(&net)?, layout::inspect(&normal)?);
        for syn in net.synapses_mut() {
            let excite = normal.neuron(syn.pre()).unwrap().polarity() == Polarity::Excitatory;
            assert_eq!(syn.short_term().is_some(), excite);
            assert_eq!(
                inhibitory.synapse(syn.id()).unwrap().weight().get(),
                if excite { 0.48 } else { 0.64 }
            );
            assert_eq!(syn.release_gain(SimTime(1000))?, 1.);
            assert_eq!(syn.predicted_release_gain(SimTime(33000))? < 1., excite);
            assert_eq!(syn.predicted_release_gain(SimTime(385000))?, 1.);
        }
        Ok(())
    }
}
