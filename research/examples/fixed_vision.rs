//! LR-0079. Replay physical signed RGB changes, never an identity, target or score.
#[path = "fixed_vision/layout.rs"]
mod layout;
use nerva::{
    config::{LearningConfig, RuntimeConfig},
    core::{Network, NeuronId, SimTime, SynapseId},
    development::retina::{AfferentLayout, Change, RetinalProjection},
    framework::{GraphBuilder, aesm::AesmConfig},
    learning::PairStdp,
    runtime::ObservationEvent,
};
use serde::Deserialize;
use serde_json::{Value, json};

type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;
const M: usize = 64;
const N: usize = M * 4;
const WINDOW: u64 = 32_000;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Job {
    seed: u64,
    layout: layout::Layout,
    divisor: usize,
    dose: Option<u8>,
    images: Vec<Vec<Change>>,
    plastic: bool,
    frames: Vec<Frame>,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Frame {
    probe: bool,
    input: Option<usize>,
    omit: bool,
    cut: Option<bool>,
}

fn currents(job: &Job) -> Result<Vec<Vec<f32>>> {
    let dose = job.dose.unwrap_or(1);
    if !(1..=3).contains(&dose) {
        return Err("invalid dose".into());
    }
    let d = job.divisor;
    if d != 1 && d != 2 {
        return Err("invalid scale".into());
    }
    let mut eye = RetinalProjection::with_layout(
        1280 / d,
        800 / d,
        (0..M).map(|p| NeuronId(p as u64)).collect(),
        710000 + job.seed,
        AfferentLayout::TiledBranches,
    )?;
    let mut inputs = vec![];
    for (i, pixels) in job.images.iter().enumerate() {
        let mut row = [0f64; M];
        for (k, v) in eye.project(pixels, SimTime(1 + i as u64))? {
            row[k.0 as usize] += f64::from(v);
        }
        eye.finish(&[], 0, false);
        inputs.push(
            row.map(|x| (x * 0.3305686925982451 * (d * d) as f64 * f64::from(dose)) as f32)
                .to_vec(),
        );
    }
    Ok(inputs)
}

fn run(job: Job) -> Result<Value> {
    let inputs = currents(&job)?;
    let graph = layout::build(job.seed, job.layout)?;
    let initial = layout::inspect(&graph)?;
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
        graph,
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
    for frame in &job.frames {
        if (frame.omit || frame.cut.is_some()) && !frame.probe
            || (frame.cut.is_some() && job.layout != layout::Layout::Feedback)
        {
            return Err("invalid intervention".into());
        }
        let mut pulses = vec![];
        if let Some(i) = frame.input {
            let row = inputs.get(i).ok_or("missing stimulus")?;
            for (p, &x) in row.iter().enumerate() {
                if x > 0. && !(frame.omit && p % 4 == 0) {
                    pulses.push((SimTime(at + 1000), NeuronId(p as u64), x));
                }
            }
        }
        let report = if frame.probe {
            let cut = frame.cut.map(layout::cut).unwrap_or_default();
            sys.probe(SimTime(at + WINDOW), pulses, &cut)?
        } else {
            for (t, p, x) in pulses {
                sys.schedule_external_input(t, p, x)?;
            }
            sys.run_window(SimTime(at + WINDOW), true)?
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
        if !frame.probe {
            at += WINDOW;
        }
    }
    sys.validate_checkpoint()?;
    let end = layout::inspect(sys.network())?;
    Ok(json!({"initial":initial,"end":end,"currents":inputs,"rows":rows,"sim_us":at}))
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
    fn paired_incoming_contacts_and_geometry() -> Result<()> {
        for seed in 79001..=79006 {
            let g = layout::build(seed, layout::Layout::Feedback)?;
            assert_eq!(g.synapse_count(), 2048);
            for (a, b) in layout::cut(false).into_iter().zip(layout::cut(true)) {
                let x = g.synapse(a).unwrap();
                let y = g.synapse(b).unwrap();
                assert_eq!(x.post(), y.post());
                assert_eq!(x.delay_us(), y.delay_us());
                assert_eq!(x.pre().0 + 128, y.pre().0);
                assert_eq!(
                    g.neuron(x.pre()).unwrap().polarity(),
                    g.neuron(y.pre()).unwrap().polarity()
                );
                assert_eq!(
                    g.synaptic_attenuation(a, 5.)?,
                    g.synaptic_attenuation(b, 5.)?
                );
            }
        }
        Ok(())
    }
}
