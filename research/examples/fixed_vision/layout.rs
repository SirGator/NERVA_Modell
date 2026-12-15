//! Fixed starting geometry. The runtime has no access to the layer names.
use super::*;
use nerva::config::NeuronConfig;
use nerva::core::{Neuron, Polarity, Synapse};
use nerva::math::Position3D;
use nerva::primitives::Weight;

const S: usize = 0;
const I: usize = 1;
const T: usize = 2;
const C: usize = 3;

#[derive(Clone, Copy, PartialEq, Deserialize)]
#[serde(rename_all = "snake_case")]
pub(super) enum Layout {
    Flat,
    Chain,
    Relay,
    Feedback,
}

impl Layout {
    // The last two inputs per target always have unrestricted reach.
    fn prior(self, target: usize, k: usize) -> Option<usize> {
        if self == Self::Flat || k >= 6 {
            return None;
        }
        match target {
            I => Some(S),
            C if self == Self::Chain || k < 3 => Some(I),
            C => Some(T),
            T if self == Self::Chain => None,
            T if k < 2 => Some(S),
            T if k >= 4 && self == Self::Feedback => Some(C),
            T => Some(I),
            _ => None,
        }
    }
}

// SplitMix64. A slot-specific key keeps unrelated draws coupled across layouts.
fn mix(mut x: u64) -> u64 {
    x = x.wrapping_add(0x9e3779b97f4a7c15);
    x = (x ^ (x >> 30)).wrapping_mul(0xbf58476d1ce4e5b9);
    x = (x ^ (x >> 27)).wrapping_mul(0x94d049bb133111eb);
    x ^ (x >> 31)
}

fn source(seed: u64, slot: usize, region: Option<usize>, used: &[usize]) -> usize {
    let n = if region.is_some() { M } else { N };
    let mut x = seed ^ (0x10000 + slot as u64);
    loop {
        x = mix(x);
        let id = (x as usize % n) + region.unwrap_or(0) * M;
        if !used.contains(&id) {
            return id;
        }
    }
}

pub(super) fn build(seed: u64, layout: Layout) -> Result<Network> {
    let mut graph = Network::new();
    for j in 0..N {
        // I and C are mirror images about T, including their polarity draw.
        let side = j / M;
        let p = Position3D::new(
            side as f32 * 0.5,
            (j % 8) as f32 / 4.,
            ((j / 8) % 8) as f32 / 4.,
        );
        let key = if side == C { I * M + j % M } else { j };
        let sign = if mix(seed ^ (0x20000 + key as u64)) % 5 == 0 {
            Polarity::Inhibitory
        } else {
            Polarity::Excitatory
        };
        graph.add_neuron(Neuron::new(
            NeuronId(j as u64),
            p,
            sign,
            None,
            NeuronConfig {
                threshold: 1.,
                reset_potential: 0.,
                resting_potential: 0.,
                membrane_tau_us: 4000.,
                refractory_period_us: 6000,
                activity_trace_tau_us: 12000.,
                ..Default::default()
            },
            SimTime::ZERO,
        )?)?;
    }
    for post in 0..N {
        let mut used = vec![post];
        for k in 0..8 {
            let slot = post * 8 + k;
            let paired = post / M == T && (4..6).contains(&k);
            let pre = if paired && layout == Layout::Feedback {
                // Slots 4,5 are mirrors of 2,3 at this target.
                C * M + used[k - 1] % M
            } else {
                source(seed, slot, layout.prior(post / M, k), &used)
            };
            let clock = if paired { slot - 2 } else { slot };
            let delay = 1000 + 500 * (mix(seed ^ (0x30000 + clock as u64)) % 6);
            if used.contains(&pre) {
                return Err("self or duplicate contact".into());
            }
            used.push(pre);
            graph.add_synapse(Synapse::new(
                SynapseId(slot as u64),
                NeuronId(pre as u64),
                NeuronId(post as u64),
                Weight::new(0.48)?,
                delay,
                true,
            )?)?;
        }
    }
    Ok(graph)
}

pub(super) fn cut(from_c: bool) -> Vec<SynapseId> {
    let offset = if from_c { 4 } else { 2 };
    (T * M..(T + 1) * M)
        .flat_map(|post| [0, 1].map(move |k| SynapseId((8 * post + offset + k) as u64)))
        .collect()
}

pub(super) fn inspect(graph: &Network) -> Result<Value> {
    let sites: Vec<_> = graph
        .neurons()
        .map(|n| {
            let p = n.position();
            (
                n.id().0,
                p.x,
                p.y,
                p.z,
                n.polarity() == Polarity::Inhibitory,
            )
        })
        .collect();
    let mut edges = vec![];
    for e in graph.synapses() {
        edges.push((
            e.id().0,
            e.pre().0,
            e.post().0,
            e.delay_us(),
            e.weight().get(),
            graph.synaptic_attenuation(e.id(), 5.)?,
        ));
    }
    Ok(json!({"sites":sites,"contacts":edges}))
}
