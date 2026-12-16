use nerva::{
    config::{NeuronConfig, RuntimeConfig},
    core::{Network, Neuron, NeuronId, Polarity, SimTime, Synapse, SynapseId},
    framework::GraphBuilder,
    learning::NoPlasticity,
    math::Position3D,
    primitives::Weight,
    runtime::{ObservationEvent, Simulation},
};
use serde::Serialize;

pub type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;
const SIDE: usize = 8;
const PLANES: usize = 6;
pub const BANK: usize = SIDE * SIDE * PLANES;
const INHIBITION: usize = BANK / 4;
const CELLS: usize = 3 * BANK + INHIBITION;
const CONTACTS: usize = 9 * BANK;
const ORIGIN: u64 = 16_000;
pub const WINDOW: u64 = 10_000;
const DECAY_LENGTH: f32 = 4.;
const CONTRAST_INTERVAL: u64 = 900;

#[derive(Clone, Copy, PartialEq, Eq, Serialize)]
#[serde(rename_all = "lowercase")]
pub enum Layout {
    Direct,
    Relay,
}

#[derive(Clone, Copy, PartialEq, Eq)]
pub enum Cut {
    None,
    Return,
    Parallel,
}

pub struct Draw(pub u64);
impl Draw {
    pub fn unit(&mut self) -> f32 {
        self.0 = self.0.wrapping_add(0x9e3779b97f4a7c15);
        let x = (self.0 ^ (self.0 >> 30)).wrapping_mul(0xbf58476d1ce4e5b9);
        let y = (x ^ (x >> 27)).wrapping_mul(0x94d049bb133111eb);
        (((y ^ (y >> 31)) >> 40) as f32) / 16777216.
    }

    fn around(&mut self, mid: f32, radius: f32) -> f32 {
        mid + radius * (2. * self.unit() - 1.)
    }
}

fn nid(i: usize) -> NeuronId {
    NeuronId(i as u64)
}

fn cell_coords(i: usize) -> (usize, usize, usize) {
    (i / PLANES % SIDE, i / (PLANES * SIDE), i % PLANES)
}

fn adjacent(i: usize) -> usize {
    let (x, y, plane) = cell_coords(i);
    ((SIDE * y) + (x ^ 1)) * PLANES + plane
}

fn pool_cell(i: usize) -> usize {
    let (x, y, plane) = cell_coords(i);
    3 * BANK + (y / 2 * SIDE / 2 + x / 2) * PLANES + plane
}

fn config(threshold: f32, tau: f32, refractory: u64, adapt: bool) -> NeuronConfig {
    let mut cfg = NeuronConfig {
        resting_potential: 0.,
        reset_potential: 0.,
        threshold,
        membrane_tau_us: tau,
        refractory_period_us: refractory,
        ..Default::default()
    };
    if adapt {
        cfg.intrinsic.threshold_adaptation_gain = 0.34;
        cfg.intrinsic.threshold_adaptation_tau_us = 8000.;
    }
    cfg
}

fn nameplate(net: &mut Network, seed: u64, adaptive: bool) -> Result<()> {
    let mut draw = Draw(seed ^ 0x321db);
    for i in 0..BANK {
        let (x, y, _) = cell_coords(i);
        let thresholds = config(
            draw.around(1., 0.055),
            draw.around(3600., 280.),
            850,
            adaptive,
        );
        for (bank, z) in [(0, 0.5), (1, 0.25), (2, 0.75)] {
            let cfg = if bank == 0 {
                config(1., 1050., 160, false)
            } else {
                thresholds.clone()
            };
            net.add_neuron(Neuron::new(
                nid(bank * BANK + i),
                Position3D::new(x as f32 / SIDE as f32, y as f32 / SIDE as f32, z),
                Polarity::Excitatory,
                None,
                cfg,
                SimTime::ZERO,
            )?)?;
        }
    }
    for i in 0..INHIBITION {
        let x = (i / PLANES % (SIDE / 2)) * 2;
        let y = i / (PLANES * (SIDE / 2)) * 2;
        net.add_neuron(Neuron::new(
            nid(3 * BANK + i),
            Position3D::new(
                (x as f32 + 0.5) / SIDE as f32,
                (y as f32 + 0.5) / SIDE as f32,
                0.5,
            ),
            Polarity::Inhibitory,
            None,
            config(1., 2250., 620, false),
            SimTime::ZERO,
        )?)?;
    }
    Ok(())
}

pub struct Circuit {
    sim: Simulation<NoPlasticity>,
    background: Vec<usize>,
}

#[derive(Clone, PartialEq, Debug, Serialize)]
pub struct Budget {
    cells: usize,
    inhibitory_cells: usize,
    contacts: usize,
    active_contacts: usize,
    afferent_contacts: usize,
    positive_weight: f64,
    inhibitory_magnitude: f64,
    afferent_amplitude: f64,
    budget_hash: u64,
    wiring_hash: u64,
}

fn hash(h: &mut u64, v: u64) {
    for b in v.to_le_bytes() {
        *h = (*h ^ u64::from(b)).wrapping_mul(0x100000001b3);
    }
}

#[derive(Serialize)]
pub struct Trial {
    pub spikes: [Vec<(u16, u16)>; 4],
    pub arrivals: [usize; 9],
    pub magnitude: [f64; 9],
    pub active_contacts: usize,
    pub canceled: usize,
}

impl Circuit {
    pub fn new(seed: u64, layout: Layout, adaptive: bool) -> Result<Self> {
        let mut net = Network::new();
        nameplate(&mut net, seed, adaptive)?;
        let mut draw = Draw(seed ^ 0x620d1);
        for i in 0..BANK {
            let r = BANK + i;
            let o = 2 * BANK + i;
            let gate = pool_cell(i);
            let dest = match layout {
                Layout::Direct => 2 * BANK,
                Layout::Relay => BANK,
            };
            let own = draw.around(1.09, 0.035);
            let side = draw.around(0.30, 0.018);
            let afferent_gate = draw.around(0.43, 0.025);
            let recurrence = draw.around(0.63, 0.025);
            let inhibition = draw.around(0.24, 0.016);
            let edges = [
                (i, dest + i, own, 630),
                (i, dest + adjacent(i), side, 660),
                (i, gate, afferent_gate, 210),
                (r, o, recurrence, 790),
                (o, r, recurrence, 790),
                (r, gate, recurrence, 790),
                (o, gate, recurrence, 790),
                (gate, r, inhibition, 180),
                (gate, o, inhibition, 180),
            ];
            for (j, (pre, post, magnitude, delay)) in edges.into_iter().enumerate() {
                net.add_synapse(Synapse::new(
                    SynapseId((9 * i + j) as u64),
                    nid(pre),
                    nid(post),
                    Weight::new(magnitude)?,
                    delay,
                    false,
                )?)?;
            }
        }
        let mut sim =
            GraphBuilder::new(net, NoPlasticity, RuntimeConfig::default(), DECAY_LENGTH).build()?;
        sim.freeze_learning();
        Ok(Self {
            sim,
            background: Vec::new(),
        })
    }

    pub fn budget(&self) -> Result<Budget> {
        let net = self.sim.network();
        let mut b = Budget {
            cells: net.neuron_count(),
            inhibitory_cells: INHIBITION,
            contacts: net.synapse_count(),
            active_contacts: 0,
            afferent_contacts: 0,
            positive_weight: 0.,
            inhibitory_magnitude: 0.,
            afferent_amplitude: 0.,
            budget_hash: 0xcbf29ce484222325,
            wiring_hash: 0xcbf29ce484222325,
        };
        if b.contacts != CONTACTS || b.cells != CELLS {
            return Err("unexpected anatomical budget".into());
        }
        for id in 0..CONTACTS {
            let edge = net
                .synapse(SynapseId(id as u64))
                .ok_or("missing budget item")?;
            b.active_contacts += usize::from(edge.is_enabled());
            let magnitude = f64::from(edge.weight().get());
            if edge.pre().0 >= (3 * BANK) as u64 {
                b.inhibitory_magnitude += magnitude;
            } else {
                b.positive_weight += magnitude;
            }
            if id % 9 < 2 {
                b.afferent_contacts += 1;
                b.afferent_amplitude += f64::from(
                    net.synaptic_attenuation(edge.id(), DECAY_LENGTH)? * edge.weight().get(),
                );
            }
            for item in [
                id as u64,
                edge.pre().0,
                u64::from(edge.weight().get().to_bits()),
                edge.delay_us(),
            ] {
                hash(&mut b.budget_hash, item);
                hash(&mut b.wiring_hash, item);
            }
            hash(&mut b.wiring_hash, edge.post().0);
        }
        Ok(b)
    }

    pub fn prepare(&self, background: &[usize]) -> Result<Self> {
        let mut sim = self.sim.diagnostic_fork()?;
        for t in (ORIGIN - 15 * CONTRAST_INTERVAL..ORIGIN).step_by(CONTRAST_INTERVAL as usize) {
            Self::pulse(&mut sim, t, background)?;
        }
        sim.run_until(SimTime(ORIGIN - 1))?;
        sim.drain_event_log();
        Ok(Self {
            sim,
            background: background.to_vec(),
        })
    }

    fn pulse(sim: &mut Simulation<NoPlasticity>, t: u64, sources: &[usize]) -> Result<()> {
        for &source in sources {
            sim.schedule_external_input(SimTime(t), nid(source), 1.125)?;
        }
        Ok(())
    }

    pub fn observe(&self, features: &[(u64, usize)], cut: Cut) -> Result<Trial> {
        let mut sim = self.sim.diagnostic_fork()?;
        let mut canceled = 0;
        if cut != Cut::None {
            let slot = if cut == Cut::Return { 4 } else { 6 };
            let ids = (0..BANK)
                .map(|i| SynapseId((9 * i + slot) as u64))
                .collect::<Vec<_>>();
            canceled = sim.disable_synapses_and_cancel_arrivals(&ids)?;
        }
        for t in (ORIGIN..ORIGIN + WINDOW).step_by(CONTRAST_INTERVAL as usize) {
            Self::pulse(&mut sim, t, &self.background)?;
        }
        for &(t, source) in features {
            Self::pulse(&mut sim, ORIGIN + t, &[source])?;
        }
        sim.run_until(SimTime(ORIGIN + WINDOW - 1))?;
        let mut trial = Trial {
            spikes: std::array::from_fn(|_| Vec::new()),
            arrivals: [0; 9],
            magnitude: [0.; 9],
            active_contacts: CONTACTS - if cut == Cut::None { 0 } else { BANK },
            canceled,
        };
        for event in sim.drain_event_log().into_events() {
            match event {
                ObservationEvent::SpikeEmitted(spike) if spike.time.0 >= ORIGIN => {
                    let i = spike.neuron_id.0 as usize;
                    trial.spikes[i / BANK]
                        .push(((spike.time.0 - ORIGIN) as u16, (i % BANK) as u16));
                }
                ObservationEvent::SynapticArrival {
                    time,
                    synapse_id,
                    amplitude,
                    ..
                } if time.0 >= ORIGIN => {
                    let i = synapse_id.0 as usize % 9;
                    trial.arrivals[i] += 1;
                    trial.magnitude[i] += f64::from(amplitude.abs());
                }
                _ => {}
            }
        }
        Ok(trial)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn exact_equal_inventory_and_only_afferent_endpoints_differ() -> Result<()> {
        let d = Circuit::new(89001, Layout::Direct, true)?;
        let r = Circuit::new(89001, Layout::Relay, true)?;
        let mut direct = d.budget()?;
        let relay = r.budget()?;
        assert_ne!(direct.wiring_hash, relay.wiring_hash);
        direct.wiring_hash = relay.wiring_hash;
        assert_eq!(direct, relay);
        for id in 0..CONTACTS {
            let sid = SynapseId(id as u64);
            let a = d.sim.network().synapse(sid).unwrap();
            let b = r.sim.network().synapse(sid).unwrap();
            if id % 9 < 2 {
                assert_eq!(a.post().0, b.post().0 + BANK as u64);
            } else {
                assert_eq!(a, b);
            }
        }
        Ok(())
    }

    #[test]
    fn equal_cut_budgets_and_shared_fork_input() -> Result<()> {
        let prepared = Circuit::new(89001, Layout::Relay, true)?.prepare(&[0, 6, 12, 18])?;
        let p = [(250, 0), (3850, 0)];
        let intact = prepared.observe(&p, Cut::None)?;
        let removed = prepared.observe(&p, Cut::Return)?;
        let comparison = prepared.observe(&p, Cut::Parallel)?;
        assert_eq!(intact.active_contacts, CONTACTS);
        assert_eq!(removed.active_contacts, CONTACTS - BANK);
        assert_eq!(removed.active_contacts, comparison.active_contacts);
        assert_eq!(removed.arrivals[4], 0);
        assert_eq!(comparison.arrivals[6], 0);
        assert_eq!(intact.spikes[0], removed.spikes[0]);
        assert_eq!(intact.spikes[0], comparison.spikes[0]);
        Ok(())
    }
}
