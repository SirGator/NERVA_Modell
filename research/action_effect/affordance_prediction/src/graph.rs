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
pub const MOTORS: usize = 2;
pub const COPY: usize = MOTORS;
pub const TONIC: usize = COPY + MOTORS;
pub const SENSORY: usize = TONIC + ADDRESSES;
pub const GATES: usize = SENSORY + ADDRESSES;
pub const MIRRORS: usize = GATES + MOTORS * ADDRESSES;
pub const PREDICT: usize = MIRRORS + MOTORS * ADDRESSES;
pub const OUTPUT: usize = PREDICT + ADDRESSES;
pub const CELLS: usize = OUTPUT + ADDRESSES;

const BASE: f32 = 0.125;
const STEP: f32 = 0.015625;
const FIRST_EFFECT: u64 = 2_000;
const LAST_EFFECT: u64 = 6_000;
const GATE_TO_CLOSE: u64 = 9_550;

pub type Tissue = Simulation<EffectPairing>;

#[derive(Clone, Copy, Default)]
struct LocalInput {
    sensory: Option<SimTime>,
    close: Option<SimTime>,
}

#[derive(Clone)]
pub struct EffectPairing {
    inputs: Vec<LocalInput>,
}

fn target(id: NeuronId) -> Option<usize> {
    (id.0 as usize)
        .checked_sub(PREDICT)
        .filter(|i| *i < ADDRESSES)
}

impl PlasticityRule for EffectPairing {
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
        } else if source == SENSORY + address {
            self.inputs[address].sensory = Some(time);
        } else if (COPY..TONIC).contains(&source) {
            self.inputs[address].close = Some(time);
        }
    }

    fn on_post_spike(&mut self, cell: &Neuron, incoming: &mut [Synapse], time: SimTime) {
        let Some(address) = target(cell.id()) else {
            return;
        };
        let local = &mut self.inputs[address];
        if local.close != Some(time) {
            return;
        }
        local.close = None;
        for edge in incoming.iter_mut().filter(|edge| edge.is_plastic()) {
            let Some(gate) = edge.pre_trace_updated_at() else {
                continue;
            };
            if time.duration_since(gate) != Some(GATE_TO_CLOSE) {
                continue;
            }
            let matched = local
                .sensory
                .and_then(|arrival| arrival.duration_since(gate))
                .is_some_and(|age| (FIRST_EFFECT..=LAST_EFFECT).contains(&age));
            let signed_step = if matched { STEP } else { -STEP };
            let bounded = (edge.weight().get() + signed_step).clamp(0., 2. * BASE);
            edge.set_weight(Weight::new(bounded).expect("bounded finite weight"))
                .expect("bounded local contact");
        }
    }

    fn on_learning_disabled(&mut self) {
        self.inputs.fill(LocalInput::default());
    }
}

fn draw(seed: &mut u64) -> f32 {
    // Same deterministic spread as the older native effect graph.
    *seed = seed.wrapping_add(0x9e3779b97f4a7c15);
    let z = (*seed ^ (*seed >> 30)).wrapping_mul(0xbf58476d1ce4e5b9);
    let z = (z ^ (z >> 27)).wrapping_mul(0x94d049bb133111eb);
    ((z ^ (z >> 31)) >> 40) as f32 / 16_777_216.
}

fn position(seed: &mut u64) -> Position3D {
    Position3D::new(0.25 * draw(seed), 0.25 * draw(seed), 0.25 * draw(seed))
}

pub fn build(mut seed: u64) -> Result<Tissue> {
    let mut net = Network::new();
    for cell in 0..CELLS {
        let (place, polarity) = if (MIRRORS..PREDICT).contains(&cell) {
            let counterpart = NeuronId((cell - MOTORS * ADDRESSES) as u64);
            (
                net.neuron(counterpart)
                    .expect("paired gate already built")
                    .position(),
                Polarity::Inhibitory,
            )
        } else {
            (position(&mut seed), Polarity::Excitatory)
        };
        let (tau, refractory) = match cell {
            TONIC..SENSORY => (500., 3_300),
            GATES..PREDICT => (30_000., 4_000),
            PREDICT..OUTPUT => (250., 200),
            _ => (500., 200),
        };
        net.add_neuron(Neuron::new(
            NeuronId(cell as u64),
            place,
            polarity,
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
    let mut add = |from: usize, to: usize, weight, delay, plastic| -> Result<()> {
        net.add_synapse(Synapse::new(
            SynapseId(next),
            NeuronId(from as u64),
            NeuronId(to as u64),
            Weight::new(weight)?,
            delay,
            plastic,
        )?)?;
        next += 1;
        Ok(())
    };
    for motor in 0..MOTORS {
        add(motor, COPY + motor, 1.15, 400, false)?;
    }
    for address in 0..ADDRESSES {
        add(SENSORY + address, PREDICT + address, 1.25, 200, false)?;
        add(PREDICT + address, OUTPUT + address, 1.15, 250, false)?;
        for motor in 0..MOTORS {
            add(COPY + motor, PREDICT + address, 1.25, 10_000, false)?;
            let excitatory = GATES + motor * ADDRESSES + address;
            let inhibitory = MIRRORS + motor * ADDRESSES + address;
            for gate in [excitatory, inhibitory] {
                add(TONIC + address, gate, 0.86, 200, false)?;
                add(COPY + motor, gate, 0.67, 200, false)?;
            }
            for channel in 0..ADDRESSES {
                add(excitatory, PREDICT + channel, BASE, 250, true)?;
                add(inhibitory, PREDICT + channel, BASE, 250, false)?;
            }
        }
    }
    Ok(GraphBuilder::new(
        net,
        EffectPairing {
            inputs: vec![LocalInput::default(); ADDRESSES],
        },
        RuntimeConfig::default(),
        5.,
    )
    .build()?)
}

pub fn interrupt_copy(tissue: &mut Tissue) -> Result<()> {
    tissue.disable_synapses_and_cancel_arrivals(
        &(0..MOTORS as u64).map(SynapseId).collect::<Vec<_>>(),
    )?;
    Ok(())
}
