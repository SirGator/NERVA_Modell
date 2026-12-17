use crate::{
    Result,
    graph::{ADDRESSES, COPY_US, Layout, draw},
};
use nerva::{
    config::NeuronConfig,
    core::{Network, Neuron, NeuronId, Polarity, SimTime, Synapse, SynapseId},
    math::Position3D,
    primitives::Weight,
};
use serde::{Deserialize, Serialize};

const WIDTH: usize = 8;
const CHANNELS: usize = 6;
const PER_TILE: usize = 24;
const FEATURES: usize = WIDTH * WIDTH * PER_TILE;
const CONTROL_FEATURES: usize = 112;
const RAMP: usize = 9;
const ARRIVAL: u64 = 18_450;
const CLOSE: u64 = 60_000;
const COPY_DELAY: u64 = 10;
const STEP: f32 = 0.0018;
const MAX_WEIGHT: f32 = 0.0054;
const FREQUENCY_RATE: f32 = 0.125;
const UNIFORM_CREDIT: f32 = 0.25;

#[derive(Clone, Copy, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum Mode {
    Intact,
    Cut,
    MotorOnly,
}

#[derive(Clone, Copy, Default, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum Credit {
    #[default]
    Standard,
    Habituating,
    Attenuated,
}

#[derive(Clone)]
pub struct Pathway {
    base: usize,
    release: bool,
    contacts: Vec<SynapseId>,
    clock: Vec<SynapseId>,
    copy: Vec<SynapseId>,
    seen: Vec<SynapseId>,
}

#[derive(Serialize)]
pub struct Readout {
    pub features: usize,
    pub inhibition: Vec<f32>,
}

#[derive(Serialize)]
pub struct Receipt {
    pub changes: Vec<usize>,
    pub weight: Vec<f32>,
}

impl Pathway {
    pub fn append(net: &mut Network, layout: Layout, release: bool) -> Result<Self> {
        let base = net.neuron_count();
        let path = Self {
            base,
            release,
            contacts: Vec::new(),
            clock: Vec::new(),
            copy: Vec::new(),
            seen: Vec::new(),
        };
        let relays_per_port = if release { 2 } else { RAMP };
        for id in base..path.ramp() + layout.ports * relays_per_port {
            let feature = path.is_feature(id);
            let latch = (path.latch()..path.feature()).contains(&id);
            let site = if feature {
                (id - path.feature()) / PER_TILE
            } else if latch {
                (id - path.latch()) / CHANNELS
            } else {
                0
            };
            let position = Position3D::new(
                (site % WIDTH) as f32 * 0.003,
                (site / WIDTH) as f32 * 0.003,
                if feature { 0.025 } else { 0.018 },
            );
            net.add_neuron(Neuron::new(
                NeuronId(id as u64),
                position,
                if feature {
                    Polarity::Inhibitory
                } else {
                    Polarity::Excitatory
                },
                None,
                NeuronConfig {
                    threshold: 1.,
                    resting_potential: 0.,
                    reset_potential: 0.,
                    membrane_tau_us: if latch {
                        8_000.
                    } else if release && id >= path.ramp() {
                        5_000.
                    } else {
                        500.
                    },
                    refractory_period_us: if id == base { 4_000 } else { 1_000 },
                    ..Default::default()
                },
                SimTime::ZERO,
            )?)?;
        }
        Ok(path)
    }

    fn latch(&self) -> usize {
        self.base + 1
    }
    fn feature(&self) -> usize {
        self.latch() + ADDRESSES
    }
    fn ramp(&self) -> usize {
        self.feature() + FEATURES
    }

    pub fn is_feature(&self, cell: usize) -> bool {
        (self.feature()..self.ramp()).contains(&cell)
    }

    pub fn contact_port(&self, id: SynapseId, layout: Layout) -> Option<usize> {
        let start = self.contacts.first()?.0;
        let size = (layout.ports * FEATURES) as u64;
        (start..start + size)
            .contains(&id.0)
            .then(|| (id.0 - start) as usize / FEATURES)
    }

    pub fn output_edges(&self) -> &[SynapseId] {
        &self.contacts
    }

    fn target(&self, layout: Layout, port: usize) -> usize {
        if self.release {
            self.ramp() + 2 * port
        } else {
            layout.vote + port
        }
    }

    pub fn site_port(&self, layout: Layout, cell: usize) -> Option<usize> {
        (0..layout.ports).find(|&port| self.target(layout, port) == cell)
    }

    pub fn connect(
        &mut self,
        layout: Layout,
        mode: Mode,
        add: &mut impl FnMut(usize, usize, f32, u64, bool) -> Result<SynapseId>,
    ) -> Result<Vec<SynapseId>> {
        let mut muted = Vec::new();
        for address in 0..ADDRESSES {
            add(layout.effect + address, self.base, 1.2, 100, false)?;
            add(
                layout.tonic + address,
                self.latch() + address,
                0.72,
                100,
                false,
            )?;
            add(0, self.latch() + address, 0.74, 3_499, false)?;
        }
        let mut seed = 0x5207b765ab991999;
        for site in 0..WIDTH * WIDTH {
            let y = (site / WIDTH).min(WIDTH - 2);
            let x = (site % WIDTH).min(WIDTH - 2);
            let pool: Vec<_> = (y..y + 2)
                .flat_map(|row| {
                    (x..x + 2).flat_map(move |col| {
                        (0..CHANNELS).map(move |channel| (row * WIDTH + col) * CHANNELS + channel)
                    })
                })
                .collect();
            for index in 0..PER_TILE {
                let i = site * PER_TILE + index;
                let mut selected = Vec::with_capacity(3);
                while selected.len() < 3 {
                    let address = pool[(draw(&mut seed) % pool.len() as u64) as usize];
                    if !selected.iter().any(|a| a / 2 == address / 2) {
                        selected.push(address);
                    }
                }
                for address in selected {
                    let edge = add(self.latch() + address, self.feature() + i, 0.36, 100, false)?;
                    if matches!(mode, Mode::MotorOnly) {
                        muted.push(edge);
                    }
                }
                let alternate = add(0, self.feature() + i, 1.25, 3_599, false)?;
                if !matches!(mode, Mode::MotorOnly) || i >= CONTROL_FEATURES {
                    muted.push(alternate);
                }
            }
        }
        for port in 0..layout.ports {
            for feature in 0..FEATURES {
                let edge = add(
                    self.feature() + feature,
                    self.target(layout, port),
                    0.,
                    self.arrival() - 3_600,
                    true,
                )?;
                self.contacts.push(edge);
                if matches!(mode, Mode::Cut) {
                    muted.push(edge);
                }
            }
        }
        for port in 0..layout.ports {
            let vote = layout.vote + port;
            let target = self.target(layout, port);
            self.clock.push(add(0, target, 1.25, CLOSE - 1, false)?);
            self.copy
                .push(add(layout.copy + port, target, 0.001, COPY_DELAY, false)?);
            self.seen.push(add(self.base, target, 0.001, 200, false)?);
            if self.release {
                let filter = target + 1;
                add(layout.early + port, target, 1.12, 100, false)?;
                add(layout.early + port, filter, 0.70, 150, false)?;
                add(target, filter, 0.70, 50, false)?;
                add(filter, vote, 1.15, 2_850, false)?;
            } else {
                for j in 0..RAMP {
                    let relay = self.ramp() + port * RAMP + j;
                    add(
                        layout.early + port,
                        relay,
                        1.25,
                        3_000 + j as u64 * 90,
                        false,
                    )?;
                    add(relay, vote, 0.055, 100, false)?;
                }
            }
        }
        Ok(muted)
    }

    fn arrival(&self) -> u64 {
        if self.release { 15_900 } else { ARRIVAL }
    }
}

#[derive(Default, Clone)]
struct Local {
    opened: Option<SimTime>,
    closed: Option<SimTime>,
    observed: bool,
}

#[derive(Clone)]
pub struct Rule {
    pub path: Pathway,
    local: Vec<Local>,
    credit: Credit,
    frequency: Vec<f32>,
}

impl Rule {
    pub fn new(path: Pathway, ports: usize, credit: Credit) -> Self {
        let frequency = if matches!(credit, Credit::Habituating) {
            vec![0.; path.contacts.len()]
        } else {
            Vec::new()
        };
        Self {
            path,
            local: vec![Local::default(); ports],
            credit,
            frequency,
        }
    }

    pub fn accepts(&self, edge: &Synapse, layout: Layout, polarity: Polarity) -> bool {
        match polarity {
            Polarity::Inhibitory => self.path.contact_port(edge.id(), layout).is_some(),
            Polarity::Excitatory => self
                .path
                .site_port(layout, edge.post().0 as usize)
                .is_some_and(|p| {
                    edge.id() == self.path.clock[p]
                        || edge.id() == self.path.copy[p]
                        || edge.id() == self.path.seen[p]
                }),
        }
    }

    pub fn arrive(&mut self, port: usize, edge: &mut Synapse, time: SimTime) {
        let local = &mut self.local[port];
        if self.path.clock[port] == edge.id() {
            local.closed = Some(time);
        } else if self.path.copy[port] == edge.id() {
            local.opened = Some(time);
            local.observed = false;
        } else if self.path.seen[port] == edge.id() {
            local.observed |= local
                .opened
                .and_then(|t| time.duration_since(t))
                .is_some_and(|age| (3_000..=6_500).contains(&age));
        } else if edge.is_plastic() {
            edge.record_pre_arrival(time, 64_000.)
                .expect("monotone native arrival");
        }
    }

    pub fn spike(&mut self, port: usize, incoming: &mut [Synapse], time: SimTime) {
        let local = &mut self.local[port];
        if local.closed != Some(time) {
            return;
        }
        let current_copy = local.opened.and_then(|at| time.duration_since(at))
            == Some(CLOSE - COPY_US - COPY_DELAY);
        let first = self.path.contacts[port * FEATURES].0;
        for edge in incoming
            .iter_mut()
            .filter(|edge| edge.is_plastic() && edge.is_enabled())
        {
            let present = edge
                .pre_trace_updated_at()
                .and_then(|at| time.duration_since(at))
                == Some(CLOSE - self.path.arrival());
            let factor = match self.credit {
                Credit::Standard => 1.,
                Credit::Attenuated => UNIFORM_CREDIT,
                Credit::Habituating => {
                    // This contact samples only its own arrivals, including when
                    // the attached motor population did not issue an action.
                    let index = port * FEATURES + (edge.id().0 - first) as usize;
                    let frequency = &mut self.frequency[index];
                    let factor = 1. - *frequency;
                    let sample = if present { 1. } else { 0. };
                    *frequency += FREQUENCY_RATE * (sample - *frequency);
                    factor
                }
            };
            let increment = if present && current_copy && local.observed {
                STEP * factor
            } else {
                0.
            };
            let next = (edge.weight().get() * 0.92 + increment).min(MAX_WEIGHT);
            edge.set_weight(Weight::new(next).expect("bounded weight"))
                .expect("bounded recent use");
        }
        *local = Local::default();
    }

    pub fn clear(&mut self) {
        self.local.fill(Local::default());
    }
}
