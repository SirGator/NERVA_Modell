use std::collections::BTreeMap;

use nerva::{
    core::{Neuron, Polarity, SimTime, Synapse, SynapseId},
    learning::PlasticityRule,
    primitives::Weight,
};

pub const REST: f32 = 1. / 64.;
pub const STEP: f32 = 1. / 512.;
const MAX: f32 = 2. * REST;
const ELIGIBILITY_US: u64 = 13_000;

// Each state belongs to one postsynaptic neuron. The only confirmation is an
// arrival on that neuron's physical observation contact, never its own spike.
#[derive(Clone, Default)]
struct Local {
    arrived: BTreeMap<SynapseId, SimTime>,
    observed: Option<SimTime>,
    closing: Option<SimTime>,
}

#[derive(Clone)]
pub struct Confirmation {
    target: u64,
    observations: [SynapseId; 2],
    closures: [[SynapseId; 2]; 2],
    state: [Local; 2],
}

impl Confirmation {
    pub fn new(target: u64, observations: [SynapseId; 2], closures: [[SynapseId; 2]; 2]) -> Self {
        Self {
            target,
            observations,
            closures,
            state: Default::default(),
        }
    }

    fn site(&self, id: u64) -> Option<usize> {
        (self.target..self.target + 2)
            .contains(&id)
            .then(|| (id - self.target) as usize)
    }
}

impl PlasticityRule for Confirmation {
    fn accepts(&self, edge: &Synapse, polarity: Polarity) -> bool {
        polarity == Polarity::Excitatory
            && self.site(edge.post().0).is_some_and(|target| {
                edge.is_plastic()
                    || edge.id() == self.observations[target]
                    || self.closures[target].contains(&edge.id())
            })
    }

    fn on_pre_arrival(&mut self, edge: &mut Synapse, _: &Neuron, time: SimTime) {
        let Some(target) = self.site(edge.post().0) else {
            return;
        };
        let local = &mut self.state[target];
        if edge.is_plastic() {
            local.arrived.insert(edge.id(), time);
        } else if edge.id() == self.observations[target] {
            local.observed = Some(time);
        } else if self.closures[target].contains(&edge.id()) {
            local.closing = Some(time);
        }
    }

    fn on_post_spike(&mut self, neuron: &Neuron, incoming: &mut [Synapse], time: SimTime) {
        let Some(target) = self.site(neuron.id().0) else {
            return;
        };
        let local = &mut self.state[target];
        if local.closing != Some(time) {
            return;
        }
        for edge in incoming {
            let Some(arrived) = local.arrived.get(&edge.id()).copied() else {
                continue;
            };
            let age = time.0.saturating_sub(arrived.0);
            if !(1..=ELIGIBILITY_US).contains(&age) {
                continue;
            }
            let confirmed = local
                .observed
                .is_some_and(|observed| arrived < observed && observed < time);
            let step = if confirmed { STEP } else { -STEP };
            let weight = (edge.weight().get() + step).clamp(0., MAX);
            edge.set_weight(Weight::new(weight).expect("bounded weight"))
                .expect("validated local weight");
        }
        *local = Local::default();
    }

    fn on_learning_disabled(&mut self) {
        self.state = Default::default();
    }
}
