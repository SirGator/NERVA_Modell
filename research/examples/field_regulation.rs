//! LR-0084. Fixed LR-0079 graph and native intrinsic regulation.
//! The field of each cell depends only on its physical coordinates.
#[allow(dead_code)]
#[path = "fixed_vision/layout.rs"]
mod layout;
use nerva::{
    config::{LearningConfig, NeuronConfig, RuntimeConfig},
    core::{Network, Neuron, NeuronId, SimTime, SynapseId},
    development::retina::{AfferentLayout, Change, RetinalProjection},
    framework::{GraphBuilder, aesm::AesmConfig},
    learning::PairStdp,
    math::Position3D,
    runtime::ObservationEvent,
};
use serde::Deserialize;
use serde_json::{Value, json};
type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;
const M: usize = 64;
const N: usize = 4 * M;
const WIDTH: u64 = 32000;

#[derive(Clone, Copy, Deserialize)]
#[serde(deny_unknown_fields)]
struct Field {
    nested: bool,
    gain: f32,
    lower: f32,
    offset: f32,
    slow: bool,
}

fn profile(p: Position3D) -> f32 {
    let r2 = (p.y - 0.875).powi(2) + (p.z - 0.875).powi(2);
    (-4. * p.x * p.x).exp() * (0.9 + 0.1 * (-r2).exp())
}

fn parameters(mut base: NeuronConfig, p: Position3D, f: Field) -> NeuronConfig {
    let s = profile(p);
    base.threshold = 1. - f.lower * (1. - s) + f.offset * s * s;
    base.intrinsic.threshold_adaptation_gain = f.gain * s * s;
    if f.gain > 0. {
        base.intrinsic.threshold_adaptation_tau_us = 1_280_000.;
    }
    if f.slow {
        base.membrane_tau_us += 6000. * (1. - s);
    }
    base
}

fn initialize(seed: u64, geometry: layout::Layout, field: Option<Field>) -> Result<Network> {
    let mut net = layout::build(seed, geometry)?;
    if let Some(f) = field {
        if !(0.0..=0.5).contains(&f.gain)
            || !(0.0..=0.5).contains(&f.lower)
            || !(0.0..=2.0).contains(&f.offset)
            || f.gain * f.offset != 0.
        {
            return Err("unsupported field".into());
        }
        // Only at birth, before the clock runs. Preserve topology and signs.
        for cell in net.neurons_mut() {
            let p = cell.position();
            let cfg = parameters(*cell.params(), p, f);
            *cell = Neuron::new(
                cell.id(),
                p,
                cell.polarity(),
                cell.role(),
                cfg,
                SimTime::ZERO,
            )?;
        }
    }
    Ok(net)
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Job {
    seed: u64,
    layout: layout::Layout,
    divisor: usize,
    dose: u8,
    images: Vec<Vec<Change>>,
    plastic: bool,
    frames: Vec<Frame>,
    field: Option<Field>,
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
    if job.divisor != 1 || !(1..=3).contains(&job.dose) {
        return Err("expected native pixels and known dose".into());
    }
    let mode = if job.field.is_some_and(|f| f.nested) {
        AfferentLayout::NestedBranches
    } else {
        AfferentLayout::TiledBranches
    };
    let mut eye = RetinalProjection::with_layout(
        1280,
        800,
        (0..M).map(|p| NeuronId(p as u64)).collect(),
        710000 + job.seed,
        mode,
    )?;
    let mut inputs = vec![];
    for (i, pixels) in job.images.iter().enumerate() {
        let mut row = [0f64; M];
        for (k, v) in eye.project(pixels, SimTime(1 + i as u64))? {
            row[k.0 as usize] += f64::from(v);
        }
        eye.finish(&[], 0, false);
        inputs.push(
            row.map(|x| (x * 0.3305686925982451 * f64::from(job.dose)) as f32)
                .to_vec(),
        );
    }
    Ok(inputs)
}

fn thresholds(net: &Network, at: u64) -> Result<Vec<f32>> {
    net.neurons()
        .map(|n| {
            let mut copy = n.clone();
            copy.advance_to(SimTime(at))?;
            Ok(copy.threshold())
        })
        .collect()
}

fn run(job: Job) -> Result<Value> {
    let inputs = currents(&job)?;
    let net = initialize(job.seed, job.layout, job.field)?;
    let initial = layout::inspect(&net)?;
    let settings = net
        .neurons()
        .map(|n| {
            let p = n.params();
            (
                profile(n.position()),
                p.threshold,
                p.intrinsic.threshold_adaptation_gain,
                p.membrane_tau_us,
            )
        })
        .collect::<Vec<_>>();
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
    let mut tissue = GraphBuilder::new(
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
    let mut samples = vec![];
    for frame in &job.frames {
        if (frame.omit || frame.cut.is_some()) && !frame.probe
            || frame.cut.is_some() && job.layout != layout::Layout::Feedback
        {
            return Err("invalid intervention".into());
        }
        let mut pulses = vec![];
        if let Some(i) = frame.input {
            for (p, &x) in inputs.get(i).ok_or("missing stimulus")?.iter().enumerate() {
                if x > 0. && !(frame.omit && p % 4 == 0) {
                    pulses.push((SimTime(at + 1000), NeuronId(p as u64), x));
                }
            }
        }
        let report = if frame.probe {
            let muted = frame.cut.map(layout::cut).unwrap_or_default();
            tissue.probe(SimTime(at + WIDTH), pulses, &muted)?
        } else {
            for (time, id, x) in pulses {
                tissue.schedule_external_input(time, id, x)?;
            }
            tissue.run_window(SimTime(at + WIDTH), true)?
        };
        let spikes = report
            .events
            .iter()
            .filter_map(|e| match e {
                ObservationEvent::SpikeEmitted(s) => Some((s.time.0 - at, s.neuron_id.0)),
                _ => None,
            })
            .collect::<Vec<_>>();
        rows.push(json!({"at":at,"spikes":spikes,"stats":report.stats}));
        if !frame.probe {
            at += WIDTH;
            if job.field.is_some() {
                samples.push(thresholds(tissue.network(), at)?);
            }
        }
    }
    tissue.validate_checkpoint()?;
    let end = layout::inspect(tissue.network())?;
    let mut out = json!({"initial":initial,"end":end,"currents":inputs,"rows":rows,"sim_us":at});
    if job.field.is_some() {
        out["parameters"] = json!(settings);
        out["thresholds"] = json!(samples);
    }
    Ok(out)
}

fn main() -> Result<()> {
    let job = serde_json::from_reader(std::io::stdin().lock())?;
    serde_json::to_writer(std::io::stdout().lock(), &run(job)?)?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    fn field() -> Field {
        Field {
            nested: true,
            gain: 0.1,
            lower: 0.28,
            offset: 0.,
            slow: true,
        }
    }
    #[test]
    fn only_birth_parameters_change() -> Result<()> {
        let baseline = initialize(84000, layout::Layout::Feedback, None)?;
        let regulated = initialize(84000, layout::Layout::Feedback, Some(field()))?;
        assert_eq!(layout::inspect(&baseline)?, layout::inspect(&regulated)?);
        let mut prev = None;
        for i in [0, 64, 128, 192] {
            let p = regulated.neuron(NeuronId(i)).unwrap().params();
            if let Some((threshold, gain, tau)) = prev {
                assert!(p.threshold < threshold);
                assert!(p.intrinsic.threshold_adaptation_gain < gain);
                assert!(p.membrane_tau_us > tau);
            }
            prev = Some((
                p.threshold,
                p.intrinsic.threshold_adaptation_gain,
                p.membrane_tau_us,
            ));
        }
        Ok(())
    }
    #[test]
    fn diagnostic_threshold_does_not_consume_history() -> Result<()> {
        let net = initialize(84000, layout::Layout::Feedback, Some(field()))?;
        let clone = net.clone();
        assert_eq!(thresholds(&net, 32000)?.len(), N);
        assert_eq!(clone, net);
        Ok(())
    }
}
