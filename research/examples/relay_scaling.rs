//! LR-0079. Fixed graph. The four counts describe construction and observation only.
use nerva::{
    config::{LearningConfig, NeuronConfig, RuntimeConfig},
    core::{Network, Neuron, NeuronId, Polarity, SimTime, Synapse, SynapseId},
    framework::{GraphBuilder, aesm::AesmConfig},
    learning::PairStdp,
    math::Position3D,
    primitives::Weight,
    runtime::ObservationEvent,
};
use serde::Deserialize;
use serde_json::{Value, json};

type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Job {
    seed: u64,
    integration: usize,
    relay: usize,
    currents: Vec<Vec<f32>>,
}

// SplitMix64. Draws for positions, polarities and each slot stay coupled.
fn mix(mut x: u64) -> u64 {
    x = x.wrapping_add(0x9e3779b97f4a7c15);
    x = (x ^ (x >> 30)).wrapping_mul(0xbf58476d1ce4e5b9);
    x = (x ^ (x >> 27)).wrapping_mul(0x94d049bb133111eb);
    x ^ (x >> 31)
}

fn unit(seed: u64) -> f32 {
    (mix(seed) >> 40) as f32 / 16_777_216.
}

fn graph(j: &Job) -> Result<(Network, Value)> {
    if !(16..=176).contains(&j.integration) || !(16..=96).contains(&j.relay) {
        return Err("unsupported shape".into());
    }
    let h = j.integration + j.relay;
    let n = 128 + h;
    let split = 128 + j.integration;
    let seed = mix(j.seed + 7_900_000);
    let mut net = Network::new();
    let mut sites = vec![];
    let mut edges = vec![];
    for i in 0..n {
        let key = seed.wrapping_add(i as u64 * 8);
        // Increasing x orders the two initial preferences in the shared interior.
        let x = if i < 64 {
            0.
        } else if i < 128 {
            1.5
        } else {
            0.25 + ((i - 128) as f32 + unit(key)) / h as f32
        };
        let p = Position3D::new(x, 2. * unit(key ^ 1), 2. * unit(key ^ 2));
        let inhibitory = unit(key ^ 3) < 0.2;
        let sign = if inhibitory {
            Polarity::Inhibitory
        } else {
            Polarity::Excitatory
        };
        let cfg = NeuronConfig {
            threshold: 1.,
            reset_potential: 0.,
            resting_potential: 0.,
            membrane_tau_us: 4000.,
            refractory_period_us: 6000,
            activity_trace_tau_us: 12000.,
            ..Default::default()
        };
        net.add_neuron(Neuron::new(
            NeuronId(i as u64),
            p,
            sign,
            None,
            cfg,
            SimTime::ZERO,
        )?)?;
        sites.push((p.x, p.y, p.z, inhibitory));
    }
    for post in 0..n {
        let mut used = vec![post];
        for k in 0..8 {
            let slot = (8 * post + k) as u64;
            let (lo, len) = if k >= 6 || post < 64 {
                (0, n)
            } else if post < 128 && k < 3 {
                (128, j.integration)
            } else if post < 128 {
                (split, j.relay)
            } else if post < split || k < 2 {
                (0, 64)
            } else {
                (128, j.integration)
            };
            let mut draw = seed.wrapping_add(10000 + slot);
            let pre = loop {
                draw = mix(draw);
                let id = lo + draw as usize % len;
                if !used.contains(&id) {
                    break id;
                }
            };
            used.push(pre);
            let delay = 1000 + 500 * (mix(seed.wrapping_add(20000 + slot)) % 6);
            net.add_synapse(Synapse::new(
                SynapseId(slot),
                NeuronId(pre as u64),
                NeuronId(post as u64),
                Weight::new(0.48)?,
                delay,
                true,
            )?)?;
            edges.push((pre, post, delay));
        }
    }
    Ok((net, json!({"sites":sites,"edges":edges})))
}

fn run(j: Job) -> Result<Value> {
    let (net, anatomy) = graph(&j)?;
    let rule = PairStdp::try_from_config(&LearningConfig::default())?;
    let sys =
        GraphBuilder::new(net, rule, RuntimeConfig::default(), 5.).build_aesm(AesmConfig {
            weight_plasticity: false,
            ..Default::default()
        })?;
    let mut rows = vec![];
    for row in j.currents {
        if row.len() != 64 || row.iter().any(|x| !x.is_finite() || *x < 0.) {
            return Err("invalid current".into());
        }
        let input = row
            .into_iter()
            .enumerate()
            .filter(|(_, x)| *x > 0.)
            .map(|(i, x)| (SimTime(1000), NeuronId(i as u64), x));
        let trial = sys.probe(SimTime(32_000), input, &[])?;
        let spikes: Vec<_> = trial
            .events
            .iter()
            .filter_map(|e| match e {
                ObservationEvent::SpikeEmitted(s) => Some((s.time.0, s.neuron_id.0)),
                _ => None,
            })
            .collect();
        rows.push(json!({"spikes":spikes,"stats":trial.stats}));
    }
    sys.validate_checkpoint()?;
    Ok(json!({"anatomy":anatomy,"rows":rows}))
}

fn main() -> Result<()> {
    let job = serde_json::from_reader(std::io::stdin().lock())?;
    serde_json::to_writer(std::io::stdout().lock(), &run(job)?)?;
    Ok(())
}
