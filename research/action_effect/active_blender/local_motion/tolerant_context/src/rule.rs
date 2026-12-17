use std::collections::BTreeMap;

use nerva::{
    core::{Neuron, Polarity, SimTime, Synapse, SynapseId},
    learning::PlasticityRule,
    primitives::Weight,
};

pub const REST: f32 = 1. / 64.;
const WINDOW: u64 = 13_000;

#[derive(Clone, Copy)]
pub enum Response {
    PredictMotion,
    PredictStillness,
}

#[derive(Clone)]
pub struct Site {
    pub neuron: u64,
    pub observation: Vec<SynapseId>,
    pub close: Vec<SynapseId>,
    pub response: Response,
}

#[derive(Clone, Default)]
struct Local {
    active: BTreeMap<SynapseId, SimTime>,
    observed: Option<SimTime>,
    closing: Option<SimTime>,
}

#[derive(Clone)]
pub struct Confirmation {
    sites: Vec<Site>,
    state: Vec<Local>,
}

impl Confirmation {
    pub fn new(sites: Vec<Site>) -> Self {
        Self {
            state: vec![Local::default(); sites.len()],
            sites,
        }
    }

    fn site(&self, cell: u64) -> Option<usize> {
        self.sites.iter().position(|site| site.neuron == cell)
    }
}

impl PlasticityRule for Confirmation {
    fn accepts(&self, edge: &Synapse, polarity: Polarity) -> bool {
        polarity == Polarity::Excitatory
            && self.site(edge.post().0).is_some_and(|id| {
                let site = &self.sites[id];
                edge.is_plastic()
                    || site.observation.contains(&edge.id())
                    || site.close.contains(&edge.id())
            })
    }

    fn on_pre_arrival(&mut self, edge: &mut Synapse, _: &Neuron, time: SimTime) {
        let Some(id) = self.site(edge.post().0) else {
            return;
        };
        let site = &self.sites[id];
        let state = &mut self.state[id];
        if edge.is_plastic() {
            state.active.insert(edge.id(), time);
        } else if site.observation.contains(&edge.id()) {
            state.observed = Some(time);
        } else if site.close.contains(&edge.id()) {
            state.closing = Some(time);
        }
    }

    fn on_post_spike(&mut self, neuron: &Neuron, incoming: &mut [Synapse], time: SimTime) {
        let Some(id) = self.site(neuron.id().0) else {
            return;
        };
        let state = &mut self.state[id];
        if state.closing != Some(time) {
            return;
        }
        for edge in incoming {
            let Some(arrived) = state.active.get(&edge.id()) else {
                continue;
            };
            if !(1..=WINDOW).contains(&(time.0 - arrived.0)) {
                continue;
            }
            let confirmed = state
                .observed
                .is_some_and(|observed| *arrived < observed && observed < time);
            let (step, upper_bound) = match (self.sites[id].response, confirmed) {
                (Response::PredictMotion, true) => (1. / 32., 0.5),
                (Response::PredictMotion, false) => (-1. / 128., 0.5),
                (Response::PredictStillness, true) => (-1. / 512., 2. * REST),
                (Response::PredictStillness, false) => (1. / 512., 2. * REST),
            };
            let weight = (edge.weight().get() + step).clamp(0., upper_bound);
            edge.set_weight(Weight::new(weight).expect("bounded weight"))
                .expect("validated local weight");
        }
        *state = Local::default();
    }

    fn on_learning_disabled(&mut self) {
        self.state.fill(Local::default());
    }
}
