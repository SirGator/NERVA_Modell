use crate::Result;
use nerva::{
    config::{NeuronConfig, RuntimeConfig},
    core::{Network, Neuron, NeuronId, Polarity, SimTime, Synapse, SynapseId},
    framework::GraphBuilder,
    learning::NoPlasticity,
    math::Position3D,
    primitives::Weight,
    runtime::Simulation,
};
use serde::{Deserialize, Serialize};

pub const WIDTH: usize = 32;
pub const HEIGHT: usize = 20;
pub const CHANNELS: usize = 6;
pub const OFFSETS: [usize; 2] = [1, 2];
pub const ADDRESSES: usize = WIDTH * HEIGHT * CHANNELS;
pub const BEFORE: usize = 1;
pub const AFTER: usize = BEFORE + ADDRESSES;
pub const BEFORE_LATCH: usize = AFTER + ADDRESSES;
pub const AFTER_LATCH: usize = BEFORE_LATCH + ADDRESSES;
pub const PAIRED: usize = AFTER_LATCH + ADDRESSES;
const CUTOFF_US: u64 = 20_000;

#[derive(Clone, Copy, Deserialize, Serialize)]
#[serde(rename_all = "snake_case")]
pub enum Mode {
    Intact,
    CutBefore,
    CutAfter,
    DelayedAfter,
    PermutedAfter,
}

pub type Tissue = Simulation<NoPlasticity>;
pub type Pulse = (u64, usize);

#[derive(Clone, Copy)]
pub struct Feature {
    pub x: usize,
    pub y: usize,
    pub channel: usize,
    pub dx: i32,
}

impl Feature {
    fn before(self) -> usize {
        address(self.x, self.y, self.channel)
    }

    fn after(self, mode: Mode) -> usize {
        let x = (self.x as i32 + self.dx) as usize;
        let x = match mode {
            Mode::PermutedAfter => (13 * x + 11) % WIDTH,
            _ => x,
        };
        address(x, self.y, self.channel)
    }
}

fn address(x: usize, y: usize, channel: usize) -> usize {
    CHANNELS * (WIDTH * y + x) + channel
}

pub struct Native {
    pub features: Vec<Feature>,
    pub veto: usize,
    pub evidence: usize,
    pub tissue: Tissue,
}

fn place(x: f32, y: f32, depth: f32) -> Position3D {
    Position3D::new(0.01 * x, 0.01 * y, depth)
}

fn features() -> Vec<Feature> {
    let mut features = Vec::new();
    for offset in OFFSETS {
        for y in 0..HEIGHT {
            for x in 0..WIDTH - offset {
                for channel in 0..CHANNELS {
                    features.push(Feature {
                        x,
                        y,
                        channel,
                        dx: offset as i32,
                    });
                    features.push(Feature {
                        x: x + offset,
                        y,
                        channel,
                        dx: -(offset as i32),
                    });
                }
            }
        }
    }
    features
}

impl Native {
    pub fn build(mode: Mode) -> Result<Self> {
        let features = features();
        let veto = PAIRED + features.len();
        let evidence = veto + features.len();
        let mut network = Network::new();
        let mut neuron = |id, position, polarity, tau, refractory| -> Result<()> {
            network.add_neuron(Neuron::new(
                NeuronId(id as u64),
                position,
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
            Ok(())
        };
        neuron(0, place(16., 10., 0.), Polarity::Excitatory, 500., 200)?;
        for address in 0..ADDRESSES {
            let site = address / CHANNELS;
            let (x, y) = ((site % WIDTH) as f32, (site / WIDTH) as f32);
            for (base, depth, tau, refractory) in [
                (BEFORE, 0.02, 500., 3_300),
                (AFTER, 0.04, 500., 3_300),
                (BEFORE_LATCH, 0.06, 8_000., 4_000),
                (AFTER_LATCH, 0.08, 8_000., 4_000),
            ] {
                neuron(
                    base + address,
                    place(x, y, depth),
                    Polarity::Excitatory,
                    tau,
                    refractory,
                )?;
            }
        }
        for (index, feature) in features.iter().enumerate() {
            let y = feature.y as f32;
            let mid = feature.x as f32 + feature.dx as f32 / 2.;
            neuron(
                PAIRED + index,
                place(mid, y, 0.1),
                Polarity::Excitatory,
                600.,
                3_000,
            )?;
            neuron(
                veto + index,
                place(mid, y, 0.12),
                Polarity::Inhibitory,
                500.,
                1_000,
            )?;
            neuron(
                evidence + index,
                place(mid, y, 0.14),
                Polarity::Excitatory,
                600.,
                1_000,
            )?;
        }

        let mut next = 0;
        let mut connect = |before, after, magnitude, delay, enabled| -> Result<()> {
            let mut synapse = Synapse::new(
                SynapseId(next),
                NeuronId(before as u64),
                NeuronId(after as u64),
                Weight::new(magnitude)?,
                delay,
                false,
            )?;
            synapse.set_enabled(enabled);
            network.add_synapse(synapse)?;
            next += 1;
            Ok(())
        };
        for address in 0..ADDRESSES {
            connect(BEFORE + address, BEFORE_LATCH + address, 0.72, 100, true)?;
            connect(AFTER + address, AFTER_LATCH + address, 0.72, 100, true)?;
            connect(0, BEFORE_LATCH + address, 0.74, 3_499, true)?;
            connect(0, AFTER_LATCH + address, 0.74, 11_499, true)?;
        }
        let after_delay = if matches!(mode, Mode::DelayedAfter) {
            5_100
        } else {
            600
        };
        for (index, feature) in features.iter().enumerate() {
            let paired = PAIRED + index;
            connect(
                BEFORE_LATCH + feature.before(),
                paired,
                0.65,
                8_600,
                !matches!(mode, Mode::CutBefore),
            )?;
            connect(
                AFTER_LATCH + feature.after(mode),
                paired,
                0.65,
                after_delay,
                !matches!(mode, Mode::CutAfter),
            )?;
            connect(paired, evidence + index, 1.25, 400, true)?;
            connect(paired, veto + index, 1.15, 200, true)?;
            connect(veto + index, evidence + (index ^ 1), 0.80, 200, true)?;
        }
        let mut tissue =
            GraphBuilder::new(network, NoPlasticity, RuntimeConfig::default(), 5.).build()?;
        tissue.set_learning_enabled(false);
        Ok(Self {
            features,
            veto,
            evidence,
            tissue,
        })
    }

    pub fn trial(&self, before: &[Pulse], after: &[Pulse]) -> Result<Tissue> {
        let mut branch = self.tissue.diagnostic_fork()?;
        branch.schedule_external_input(SimTime(1), NeuronId(0), 1.2)?;
        for (origin, start, pulses) in [(BEFORE, 0, before), (AFTER, 8_000, after)] {
            for &(relative, address) in pulses {
                branch.schedule_external_input(
                    SimTime(start + relative),
                    NeuronId((origin + address) as u64),
                    1.125,
                )?;
            }
        }
        branch.run_until(SimTime(CUTOFF_US))?;
        Ok(branch)
    }
}
