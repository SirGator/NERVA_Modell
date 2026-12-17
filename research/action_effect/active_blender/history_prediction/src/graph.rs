use crate::Result;
use nerva::{
    config::{NeuronConfig, RuntimeConfig},
    core::{Network, Neuron, NeuronId, Polarity, SimTime, Synapse, SynapseId},
    framework::GraphBuilder,
    learning::PlasticityRule,
    math::Position3D,
    primitives::Weight,
    runtime::Simulation,
};

pub const ADDRESSES: usize = 384;
pub const PORTS: usize = 2;
pub const MOTOR: usize = 0;
pub const PRIOR_MOTOR: usize = MOTOR + PORTS;
pub const PRIOR_COPY: usize = PRIOR_MOTOR + PORTS;
pub const COPY: usize = PRIOR_COPY + PORTS;
pub const TONIC: usize = COPY + PORTS;
pub const TONIC_POOL: usize = TONIC + ADDRESSES;
pub const PRIOR: usize = TONIC_POOL + 1;
pub const LATCH: usize = PRIOR + ADDRESSES;
pub const EFFECT: usize = LATCH + ADDRESSES;
pub const GATES: usize = EFFECT + ADDRESSES;
pub const MIRRORS: usize = GATES + PORTS * ADDRESSES;
pub const PREDICT: usize = MIRRORS + PORTS * ADDRESSES;
pub const OUTPUT: usize = PREDICT + ADDRESSES;
pub const CELLS: usize = OUTPUT + ADDRESSES;

const BALANCED_WEIGHT: f32 = 0.75;
const STEP: f32 = 0.09375;
const GATE_TO_CLOSE: u64 = 9_550;

pub type Tissue = Simulation<PairEffect>;

#[derive(Clone, Copy, Default)]
struct LocalEvidence {
    received: Option<SimTime>,
    closing: Option<SimTime>,
}

#[derive(Clone)]
pub struct PairEffect {
    inputs: Vec<LocalEvidence>,
}

fn target(cell: NeuronId) -> Option<usize> {
    let cell = cell.0 as usize;
    (PREDICT..OUTPUT).contains(&cell).then(|| cell - PREDICT)
}

impl PlasticityRule for PairEffect {
    fn accepts(&self, edge: &Synapse, polarity: Polarity) -> bool {
        edge.is_enabled() && polarity == Polarity::Excitatory && target(edge.post()).is_some()
    }

    fn on_pre_arrival(&mut self, edge: &mut Synapse, _: &Neuron, time: SimTime) {
        let Some(address) = target(edge.post()) else {
            return;
        };
        let source = edge.pre().0 as usize;
        if edge.is_plastic() {
            edge.record_pre_arrival(time, 12_000.)
                .expect("monotone native arrival");
        } else if source == EFFECT + address {
            self.inputs[address].received = Some(time);
        } else if (COPY..TONIC).contains(&source) {
            self.inputs[address].closing = Some(time);
        }
    }

    fn on_post_spike(&mut self, cell: &Neuron, incoming: &mut [Synapse], time: SimTime) {
        let Some(address) = target(cell.id()) else {
            return;
        };
        let local = &mut self.inputs[address];
        if local.closing != Some(time) {
            return;
        }
        local.closing = None;
        for edge in incoming.iter_mut().filter(|edge| edge.is_plastic()) {
            let Some(gate) = edge.pre_trace_updated_at() else {
                continue;
            };
            if time.duration_since(gate) != Some(GATE_TO_CLOSE) {
                continue;
            }
            let present = local
                .received
                .and_then(|arrival| arrival.duration_since(gate))
                .is_some_and(|age| (2_000..=6_000).contains(&age));
            let delta = if present { STEP } else { -STEP };
            let weight = (edge.weight().get() + delta).clamp(0., 2. * BALANCED_WEIGHT);
            edge.set_weight(Weight::new(weight).expect("bounded weight"))
                .expect("bounded local contact");
        }
    }

    fn on_learning_disabled(&mut self) {
        self.inputs.fill(LocalEvidence::default());
    }
}

fn draw(seed: &mut u64) -> f32 {
    *seed = seed.wrapping_add(0x9e3779b97f4a7c15);
    let z = (*seed ^ (*seed >> 30)).wrapping_mul(0xbf58476d1ce4e5b9);
    let z = (z ^ (z >> 27)).wrapping_mul(0x94d049bb133111eb);
    ((z ^ (z >> 31)) >> 40) as f32 * (0.02 / 16_777_216.)
}

pub struct Native {
    pub tissue: Tissue,
    pub cut_history: Vec<SynapseId>,
    pub cut_current_copy: Vec<SynapseId>,
}

impl Native {
    pub fn build(mut seed: u64) -> Result<Self> {
        let mut graph = Network::new();
        for cell in 0..CELLS {
            let mirrored = (MIRRORS..PREDICT).contains(&cell);
            let position = if mirrored {
                graph
                    .neuron(NeuronId((cell - PORTS * ADDRESSES) as u64))
                    .expect("matched gate exists")
                    .position()
            } else {
                Position3D::new(draw(&mut seed), draw(&mut seed), draw(&mut seed))
            };
            let (tau, refractory) = match cell {
                TONIC..TONIC_POOL | PRIOR..LATCH => (500., 3_300),
                TONIC_POOL => (2_500., 6_000),
                LATCH..EFFECT => (8_000., 4_000),
                GATES..PREDICT => (9_500., 4_000),
                PREDICT..OUTPUT => (250., 200),
                _ => (500., 200),
            };
            graph.add_neuron(Neuron::new(
                NeuronId(cell as u64),
                position,
                if mirrored {
                    Polarity::Inhibitory
                } else {
                    Polarity::Excitatory
                },
                None,
                NeuronConfig {
                    threshold: 1.,
                    resting_potential: 0.,
                    reset_potential: 0.,
                    membrane_tau_us: tau,
                    refractory_period_us: refractory,
                    ..Default::default()
                },
                SimTime::ZERO,
            )?)?;
        }
        let mut next = 0;
        let mut add = |from: usize, to: usize, weight, delay, plastic| -> Result<SynapseId> {
            let id = SynapseId(next);
            graph.add_synapse(Synapse::new(
                id,
                NeuronId(from as u64),
                NeuronId(to as u64),
                Weight::new(weight)?,
                delay,
                plastic,
            )?)?;
            next += 1;
            Ok(id)
        };
        let mut cut_history = Vec::new();
        let mut cut_current_copy = Vec::new();
        for port in 0..PORTS {
            add(PRIOR_MOTOR + port, PRIOR_COPY + port, 1.15, 400, false)?;
            cut_current_copy.push(add(MOTOR + port, COPY + port, 1.15, 400, false)?);
        }
        for address in 0..ADDRESSES {
            add(TONIC + address, TONIC_POOL, 0.075, 200, false)?;
            cut_history.push(add(PRIOR + address, LATCH + address, 0.72, 100, false)?);
            add(EFFECT + address, PREDICT + address, 1.25, 200, false)?;
            add(PREDICT + address, OUTPUT + address, 1.15, 250, false)?;
            for port in 0..PORTS {
                add(PRIOR_COPY + port, LATCH + address, 0.74, 6_100, false)?;
                add(COPY + port, PREDICT + address, 1.25, 10_000, false)?;
                let slot = port * ADDRESSES + address;
                for gate in [GATES + slot, MIRRORS + slot] {
                    add(LATCH + address, gate, 0.44, 12_500, false)?;
                    add(TONIC_POOL, gate, 0.44, 8_000, false)?;
                    add(COPY + port, gate, 0.49, 200, false)?;
                }
                for target in PREDICT..OUTPUT {
                    add(GATES + slot, target, BALANCED_WEIGHT, 250, true)?;
                    add(MIRRORS + slot, target, BALANCED_WEIGHT, 250, false)?;
                }
            }
        }
        let tissue = GraphBuilder::new(
            graph,
            PairEffect {
                inputs: vec![LocalEvidence::default(); ADDRESSES],
            },
            RuntimeConfig::default(),
            5.,
        )
        .build()?;
        Ok(Self {
            tissue,
            cut_history,
            cut_current_copy,
        })
    }

    pub fn inventory(&self) -> (usize, usize, u64) {
        let network = self.tissue.network();
        let mut hash = 0xcbf29ce484222325_u64;
        for cell in network.neurons() {
            let p = cell.position();
            for bits in [p.x.to_bits(), p.y.to_bits(), p.z.to_bits()] {
                hash = (hash ^ u64::from(bits)).wrapping_mul(0x100000001b3);
            }
        }
        for edge in network.synapses() {
            for value in [
                edge.pre().0,
                edge.post().0,
                edge.delay_us(),
                u64::from(edge.weight().get().to_bits()),
                u64::from(edge.is_plastic()),
            ] {
                hash = (hash ^ value).wrapping_mul(0x100000001b3);
            }
        }
        (network.neuron_count(), network.synapse_count(), hash)
    }
}
