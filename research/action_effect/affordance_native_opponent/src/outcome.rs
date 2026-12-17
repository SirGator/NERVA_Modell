use crate::{
    Pulse, Result,
    graph::{ADDRESSES, Layout},
};
use nerva::{
    config::NeuronConfig,
    core::{Network, Neuron, NeuronId, Polarity, SimTime, Synapse, SynapseId},
    math::Position3D,
    primitives::Weight,
};
use serde::{Deserialize, Serialize};

const REST: f32 = 0.69;
const STEP: f32 = 0.34;
const MAX_WEIGHT: f32 = 1.37;
const OPEN_DELAY: u64 = 10;
const CLOSE_DELAY: u64 = 9_000;

#[derive(Clone, Copy, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum Mode {
    Intact,
    Cut,
    Blind,
}

#[derive(Clone)]
pub struct Pathway {
    base: usize,
    pub contacts: Vec<SynapseId>,
    pub observations: Vec<SynapseId>,
    pub outputs: Vec<SynapseId>,
}

#[derive(Default, Serialize)]
pub struct Readout {
    pub brake: Vec<Pulse>,
    pub weights: Vec<f32>,
}

impl Pathway {
    pub fn append(net: &mut Network, layout: Layout) -> Result<Self> {
        let base = net.neuron_count();
        let end = base + 1 + 3 * layout.ports;
        for id in base..end {
            let inhibitory = id > base && (id - base) % 3 == 0;
            net.add_neuron(Neuron::new(
                NeuronId(id as u64),
                Position3D::new(0.021, 0.002 * (id - base) as f32, 0.021),
                if inhibitory {
                    Polarity::Inhibitory
                } else {
                    Polarity::Excitatory
                },
                None,
                NeuronConfig {
                    threshold: 1.,
                    resting_potential: 0.,
                    reset_potential: 0.,
                    membrane_tau_us: 500.,
                    refractory_period_us: if id == base { 4_000 } else { 1_000 },
                    ..Default::default()
                },
                SimTime::ZERO,
            )?)?;
        }
        Ok(Self {
            base,
            contacts: Vec::new(),
            observations: Vec::new(),
            outputs: Vec::new(),
        })
    }

    fn token(&self, port: usize) -> usize {
        self.base + 1 + 3 * port
    }

    fn memory(&self, port: usize) -> usize {
        self.token(port) + 1
    }

    fn brake(&self, port: usize) -> usize {
        self.token(port) + 2
    }

    pub fn memory_port(&self, cell: usize, layout: Layout) -> Option<usize> {
        (0..layout.ports).find(|&port| self.memory(port) == cell)
    }

    pub fn brake_port(&self, cell: usize, layout: Layout) -> Option<usize> {
        (0..layout.ports).find(|&port| self.brake(port) == cell)
    }

    pub fn connect(
        &mut self,
        layout: Layout,
        add: &mut impl FnMut(usize, usize, f32, u64, bool) -> Result<SynapseId>,
    ) -> Result<()> {
        for address in 0..ADDRESSES {
            add(layout.effect + address, self.base, 1.2, 100, false)?;
        }
        for port in 0..layout.ports {
            let token = self.token(port);
            let memory = self.memory(port);
            let brake = self.brake(port);
            let copy = layout.copy + port;
            add(layout.trace_copy + port, token, 1.2, 100, false)?;
            add(copy, token, 1.2, 100, false)?;
            self.contacts.push(add(token, memory, REST, 100, true)?);
            add(copy, memory, 0.001, OPEN_DELAY, false)?;
            add(copy, memory, 1.25, CLOSE_DELAY, false)?;
            self.observations
                .push(add(self.base, memory, 0.001, 200, false)?);
            // Training spikes occur well outside the window opened by the read clock.
            add(0, brake, 0.72, 420, false)?;
            add(memory, brake, 0.72, 220, false)?;
            self.outputs
                .push(add(brake, layout.vote + port, 1.7, 18_050, false)?);
            self.outputs
                .push(add(brake, layout.vote + port, 1.7, 34_050, false)?);
        }
        Ok(())
    }

    pub fn weights(&self, network: &Network) -> Vec<f32> {
        self.contacts
            .iter()
            .map(|&id| {
                network
                    .synapse(id)
                    .expect("registered motor trace")
                    .weight()
                    .get()
            })
            .collect()
    }
}

#[derive(Clone, Default)]
struct Local {
    opened: Option<SimTime>,
    closed: Option<SimTime>,
    observed: bool,
    traced: bool,
}

#[derive(Clone)]
pub struct Rule {
    pub path: Pathway,
    local: Vec<Local>,
}

impl Rule {
    pub fn new(path: Pathway, ports: usize) -> Self {
        Self {
            path,
            local: vec![Local::default(); ports],
        }
    }

    pub fn arrive(&mut self, port: usize, edge: &Synapse, layout: Layout, time: SimTime) {
        let local = &mut self.local[port];
        if edge.pre().0 as usize == layout.copy + port {
            if local.opened.and_then(|t| time.duration_since(t)) == Some(CLOSE_DELAY - OPEN_DELAY) {
                local.closed = Some(time);
            } else {
                *local = Local {
                    opened: Some(time),
                    ..Default::default()
                };
            }
            return;
        }
        let age = local.opened.and_then(|t| time.duration_since(t));
        if edge.id() == self.path.contacts[port] && age == Some(200 - OPEN_DELAY) {
            local.traced = true;
        } else if edge.id() == self.path.observations[port]
            && age.is_some_and(|age| (3_000..=6_500).contains(&age))
        {
            local.observed = true;
        }
    }

    pub fn spike(&mut self, port: usize, incoming: &mut [Synapse], time: SimTime) {
        let local = &mut self.local[port];
        if local.closed != Some(time) {
            return;
        }
        if local.traced {
            let contact = incoming
                .iter_mut()
                .find(|edge| edge.id() == self.path.contacts[port])
                .expect("registered motor trace");
            let next = if local.observed {
                REST
            } else {
                (contact.weight().get() + STEP).min(MAX_WEIGHT)
            };
            contact
                .set_weight(Weight::new(next).expect("bounded weight"))
                .expect("bounded motor trace");
        }
        *local = Local::default();
    }

    pub fn clear(&mut self) {
        self.local.fill(Local::default());
    }
}
