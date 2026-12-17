use crate::{Result, feature_graph};
use feature_graph::{CHANNELS, Feature, HEIGHT, Native, WIDTH};
use nerva::{
    config::{NeuronConfig, RuntimeConfig},
    core::{Neuron, NeuronId, Polarity, SimTime, Synapse, SynapseId},
    framework::GraphBuilder,
    learning::NoPlasticity,
    math::Position3D,
    primitives::Weight,
};
use serde::{Deserialize, Serialize};

#[derive(Clone, Copy, Deserialize, Serialize)]
#[serde(rename_all = "snake_case")]
pub enum Mode {
    Intact,
    CutToPools,
    CutFast,
    CutSlow,
    CutAfter,
}

#[derive(Clone, Copy, Default, Deserialize, Serialize)]
#[serde(rename_all = "snake_case")]
pub enum Relay {
    #[default]
    Legacy,
    Simultaneous,
    Serial,
}

impl Relay {
    pub fn is_legacy(&self) -> bool {
        matches!(self, Self::Legacy)
    }

    fn arrival(self, feature: Feature, midpoint: i32, x: usize, y: usize) -> u64 {
        let phase = if matches!(self, Self::Serial) {
            // Each offset class has only one midpoint parity for a given direction.
            let column = ((midpoint - 2 * x as i32 + 4) / 2) as usize;
            let row = feature.y + 2 - y;
            (row * 5 + column) * CHANNELS + feature.channel
        } else {
            0
        };
        600 + 40 * phase as u64
    }
}

pub const DIRECTIONS: usize = 2;

pub struct Regional {
    pub motion: Native,
    pub original_end: usize,
    pub centres: Vec<(usize, usize)>,
    pub fast: usize,
    pub slow: usize,
    pub fast_flag: usize,
    pub slow_flag: usize,
    pub mixed: usize,
}

fn centres() -> Vec<(usize, usize)> {
    (2..HEIGHT)
        .step_by(4)
        .flat_map(|y| (2..WIDTH).step_by(4).map(move |x| (x, y)))
        .collect()
}

fn site(x: usize, y: usize, z: f32) -> Position3D {
    Position3D::new(0.01 * x as f32, 0.01 * y as f32, z)
}

impl Regional {
    pub fn build(mode: Mode, relay: Relay) -> Result<Self> {
        let front = if matches!(mode, Mode::CutAfter) {
            feature_graph::Mode::CutAfter
        } else {
            feature_graph::Mode::Intact
        };
        let Native {
            features,
            veto,
            evidence,
            tissue,
        } = Native::build(front)?;
        let mut network = tissue.into_parts().0;
        let original_end = evidence + features.len();
        let centres = centres();
        let fast = original_end + features.len();
        let slow = fast + DIRECTIONS * centres.len();
        let fast_flag = slow + DIRECTIONS * centres.len();
        let slow_flag = fast_flag + DIRECTIONS;
        let mixed = slow_flag + DIRECTIONS;

        let mut mirrors = Vec::with_capacity(features.len());
        for index in 0..features.len() {
            mirrors.push(
                network
                    .neuron(NeuronId((evidence + index) as u64))
                    .ok_or("missing native motion cell")?
                    .position(),
            );
        }
        let mut add_cell =
            |id, position, polarity, membrane_tau_us, refractory_period_us| -> Result<()> {
                network.add_neuron(Neuron::new(
                    NeuronId(id as u64),
                    position,
                    polarity,
                    None,
                    NeuronConfig {
                        threshold: 1.,
                        resting_potential: 0.,
                        reset_potential: 0.,
                        membrane_tau_us,
                        refractory_period_us,
                        ..Default::default()
                    },
                    SimTime::ZERO,
                )?)?;
                Ok(())
            };
        for (index, position) in mirrors.into_iter().enumerate() {
            add_cell(
                original_end + index,
                position,
                Polarity::Inhibitory,
                800.,
                1_000,
            )?;
        }
        let (tau, refractory) = if relay.is_legacy() {
            (800., 1_000)
        } else {
            (40., 30)
        };
        for (tile, &(x, y)) in centres.iter().enumerate() {
            for sign in 0..DIRECTIONS {
                let index = tile * DIRECTIONS + sign;
                for layer in [fast, slow] {
                    add_cell(
                        layer + index,
                        site(x, y, 0.16),
                        Polarity::Excitatory,
                        tau,
                        refractory,
                    )?;
                }
            }
        }
        for sign in 0..DIRECTIONS {
            for layer in [fast_flag, slow_flag, mixed] {
                add_cell(
                    layer + sign,
                    site(WIDTH / 2, HEIGHT / 2, 0.20),
                    Polarity::Excitatory,
                    800.,
                    1_000,
                )?;
            }
        }

        let mut next = network.synapse_count() as u64;
        let mut wire = |from: usize, to: usize, weight, delay, enabled| -> Result<()> {
            let mut synapse = Synapse::new(
                SynapseId(next),
                NeuronId(from as u64),
                NeuronId(to as u64),
                Weight::new(weight)?,
                delay,
                false,
            )?;
            synapse.set_enabled(enabled);
            network.add_synapse(synapse)?;
            next += 1;
            Ok(())
        };
        let (excitation, inhibition) = if relay.is_legacy() {
            (0.22, 0.24)
        } else {
            (1.25, 0.10)
        };
        for (index, &feature) in features.iter().enumerate() {
            let source = evidence + index;
            let negative = original_end + index;
            wire(source, negative, 1.15, 100, true)?;
            let sign = usize::from(feature.dx > 0);
            let midpoint = 2 * feature.x as i32 + feature.dx;
            let (excites, inhibits) = if feature.dx.unsigned_abs() == 2 {
                (fast, slow)
            } else {
                (slow, fast)
            };
            for (tile, &(x, y)) in centres.iter().enumerate() {
                if (2 * x as i32 - midpoint).abs() <= 4 && y.abs_diff(feature.y) <= 2 {
                    let slot = tile * DIRECTIONS + sign;
                    let connected = !matches!(mode, Mode::CutToPools);
                    let arrival = relay.arrival(feature, midpoint, x, y);
                    wire(source, excites + slot, excitation, arrival, connected)?;
                    wire(
                        negative,
                        inhibits + slot,
                        inhibition,
                        arrival - 100,
                        connected,
                    )?;
                }
            }
        }
        for sign in 0..DIRECTIONS {
            for tile in 0..centres.len() {
                let slot = tile * DIRECTIONS + sign;
                wire(
                    fast + slot,
                    fast_flag + sign,
                    1.15,
                    200,
                    !matches!(mode, Mode::CutFast),
                )?;
                wire(
                    slow + slot,
                    slow_flag + sign,
                    1.15,
                    200,
                    !matches!(mode, Mode::CutSlow),
                )?;
            }
            wire(fast_flag + sign, mixed + sign, 0.65, 200, true)?;
            wire(slow_flag + sign, mixed + sign, 0.65, 200, true)?;
        }
        let mut tissue =
            GraphBuilder::new(network, NoPlasticity, RuntimeConfig::default(), 5.).build()?;
        tissue.set_learning_enabled(false);
        Ok(Self {
            motion: Native {
                features,
                veto,
                evidence,
                tissue,
            },
            original_end,
            centres,
            fast,
            slow,
            fast_flag,
            slow_flag,
            mixed,
        })
    }
}
