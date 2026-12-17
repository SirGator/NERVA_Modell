use crate::{
    GROUP, GroupMap, Result,
    learning::{EffectProtection, LocalFeedback, Scope},
};
use nerva::{
    config::{NeuronConfig, RuntimeConfig},
    core::{Neuron, NeuronId, Polarity, SimTime, Synapse, SynapseId},
    framework::GraphBuilder,
    math::Position3D,
    primitives::Weight,
    runtime::Simulation,
};
use serde::{Deserialize, Serialize};

pub(crate) type Tissue = Simulation<LocalFeedback>;
const SIDE: usize = 8;
const TILES: usize = SIDE * SIDE;
const CHANNELS: usize = 6;
const PAIRS: [(usize, usize); 6] = [(0, 2), (0, 4), (2, 4), (1, 3), (1, 5), (3, 5)];
const LAGS: [i64; 21] = [
    -160, -144, -128, -112, -96, -80, -64, -48, -32, -16, 0, 16, 32, 48, 64, 80, 96, 112, 128, 144,
    160,
];
const PER_TILE: usize = PAIRS.len() * LAGS.len();
pub(crate) const ADDRESSES: usize = TILES * CHANNELS;
pub(crate) const EFFECT_CELL: usize = 3 * ADDRESSES + ADDRESSES / 4;
pub(crate) const MOTOR: usize = EFFECT_CELL + ADDRESSES;
pub(crate) const EFFECT: usize = 0;

#[derive(Clone, Copy, Debug, PartialEq, Serialize, Deserialize)]
pub(crate) struct Layout {
    pub(crate) cohorts: usize,
    pub(crate) tonic: usize,
    combination: usize,
    pub(crate) copy: usize,
    pub(crate) observe: usize,
    pub(crate) brake: usize,
    pub(crate) motor_brake: usize,
    pub(crate) observe_tile: usize,
}

impl Layout {
    pub(crate) fn new(cohorts: usize) -> Self {
        let tonic = MOTOR + cohorts * GROUP;
        let combination = tonic + ADDRESSES;
        let copy = combination + TILES * PER_TILE;
        let observe = copy + cohorts;
        let brake = observe + 1;
        let motor_brake = brake + cohorts * (copy - tonic);
        Self {
            cohorts,
            tonic,
            combination,
            copy,
            observe,
            brake,
            motor_brake,
            observe_tile: motor_brake + cohorts,
        }
    }

    pub(crate) fn feature_tile(self, cell: usize) -> usize {
        if cell < self.combination {
            (cell - self.tonic) / CHANNELS
        } else {
            (cell - self.combination) / PER_TILE
        }
    }

    pub(crate) fn tile_end(self) -> usize {
        self.observe_tile + TILES
    }
}

#[allow(dead_code)]
mod feedback_front {
    include!("../../../../relay_transfer/circuit.rs");
    include!("../../../../activity_regulation/circuit.rs");

    pub fn graph(seed: u64) -> Result<Network> {
        let mut front = Circuit::activity_probe(seed, 0, Policy::Fast)?;
        for i in 2 * BANK..3 * BANK {
            front
                .sim
                .update_neuron(nid(i), |cell| cell.set_threshold(0.73))?;
        }
        Ok(front.sim.into_parts().0)
    }
}

fn sample(seed: &mut u64) -> f32 {
    *seed = seed.wrapping_add(0x9e3779b97f4a7c15);
    let z = (*seed ^ (*seed >> 30)).wrapping_mul(0xbf58476d1ce4e5b9);
    let z = (z ^ (z >> 27)).wrapping_mul(0x94d049bb133111eb);
    ((z ^ (z >> 31)) >> 40) as f32 / 16_777_216.
}

fn at_tile(tile: usize, depth: f32) -> Position3D {
    Position3D::new(
        (tile % SIDE) as f32 * 0.03,
        (tile / SIDE) as f32 * 0.03,
        depth,
    )
}

fn position(id: usize, layout: Layout) -> Position3D {
    match id {
        id if (MOTOR..layout.tonic).contains(&id) => {
            Position3D::new((id - MOTOR) as f32 * 0.012, 0.10, 0.11)
        }
        EFFECT_CELL..MOTOR => {
            let address = id - EFFECT_CELL;
            let (x, y) = (address / CHANNELS % SIDE, address / (CHANNELS * SIDE));
            Position3D::new(
                (x as f32 + 0.5) / SIDE as f32,
                (y as f32 + 0.5) / SIDE as f32,
                0.9,
            )
        }
        id if (layout.tonic..layout.combination).contains(&id) => {
            at_tile(layout.feature_tile(id), 0.)
        }
        id if (layout.combination..layout.copy).contains(&id) => {
            at_tile(layout.feature_tile(id), 0.025)
        }
        id if (layout.brake..layout.motor_brake).contains(&id) => {
            let candidate = layout.tonic + (id - layout.brake) / layout.cohorts;
            let tile = layout.feature_tile(candidate);
            at_tile(tile, 0.060 + (id % 2) as f32 * 0.001)
        }
        id if (layout.observe_tile..layout.tile_end()).contains(&id) => {
            at_tile(id - layout.observe_tile, 0.080)
        }
        _ => Position3D::new(0.10, 0.10, 0.09 + (id % 2) as f32 * 0.002),
    }
}

fn parameters(id: usize, layout: Layout, seed: &mut u64) -> NeuronConfig {
    let mut cfg = NeuronConfig {
        resting_potential: 0.,
        reset_potential: 0.,
        threshold: 1.,
        membrane_tau_us: 500.,
        refractory_period_us: 200,
        ..Default::default()
    };
    match id {
        id if (MOTOR..layout.tonic).contains(&id) => {
            cfg.threshold = 0.82 + 0.12 * sample(seed);
            cfg.membrane_tau_us = 18_000.;
            cfg.refractory_period_us = 4_000;
            cfg.intrinsic.threshold_adaptation_gain = 0.26;
            cfg.intrinsic.threshold_adaptation_tau_us = 22_000.;
            cfg.intrinsic.intrinsic_drive = 58. + 9. * sample(seed);
        }
        id if (layout.combination..layout.copy).contains(&id) => {
            cfg.membrane_tau_us = 12.;
            cfg.refractory_period_us = 4_000;
        }
        EFFECT_CELL..MOTOR => {
            cfg.membrane_tau_us = 3_000.;
            cfg.refractory_period_us = 3_000;
        }
        id if id == layout.observe => cfg.refractory_period_us = 14_000,
        id if (layout.brake..layout.motor_brake).contains(&id) => {
            cfg.threshold = 0.72;
            cfg.refractory_period_us = 4_000;
        }
        id if (layout.motor_brake..layout.observe_tile).contains(&id) => {
            cfg.refractory_period_us = 6_000;
        }
        id if (layout.observe_tile..layout.tile_end()).contains(&id) => {
            cfg.refractory_period_us = 14_000;
        }
        _ => {}
    }
    cfg
}

pub(crate) fn build(
    mut seed: u64,
    groups: &GroupMap,
    learning: bool,
    scope: Scope,
    protection: EffectProtection,
    layout: Layout,
) -> Result<Tissue> {
    let mut net = feedback_front::graph(seed)?;
    let tally = if scope.adds_observers() {
        layout.tile_end()
    } else {
        layout.observe_tile
    };
    for cell in EFFECT_CELL..tally {
        let polarity = if (layout.motor_brake..layout.observe_tile).contains(&cell) {
            Polarity::Inhibitory
        } else {
            Polarity::Excitatory
        };
        net.add_neuron(Neuron::new(
            NeuronId(cell as u64),
            position(cell, layout),
            polarity,
            None,
            parameters(cell, layout, &mut seed),
            SimTime::ZERO,
        )?)?;
    }

    let mut next = net.synapse_count() as u64;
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
    for tile in 0..TILES {
        let receptor = layout.tonic + tile * CHANNELS;
        for (pair, (a, b)) in PAIRS.into_iter().enumerate() {
            for (slot, lag) in LAGS.into_iter().enumerate() {
                let feature = layout.combination + tile * PER_TILE + pair * LAGS.len() + slot;
                add(receptor + a, feature, 0.65, 320 + lag.max(0) as u64, false)?;
                add(
                    receptor + b,
                    feature,
                    0.65,
                    320 + (-lag).max(0) as u64,
                    false,
                )?;
            }
        }
    }
    for address in 0..ADDRESSES {
        add(
            2 * ADDRESSES + address,
            EFFECT_CELL + address,
            1.25,
            550,
            false,
        )?;
        add(EFFECT_CELL + address, layout.observe, 1.5, 180, false)?;
        if scope.adds_observers() {
            add(
                EFFECT_CELL + address,
                layout.observe_tile + address / CHANNELS,
                1.7,
                180,
                false,
            )?;
        }
    }
    for source in layout.tonic..layout.copy {
        for action in 0..layout.cohorts {
            let target = layout.brake + layout.cohorts * (source - layout.tonic) + action;
            add(source, target, 0.04, 110, true)?;
            add(layout.copy + action, target, 0.0008, 280, false)?;
            add(
                scope.observation_source(source, layout),
                target,
                0.0008,
                290,
                false,
            )?;
            add(target, layout.motor_brake + action, 1.2, 170, false)?;
        }
    }
    for action in 0..layout.cohorts {
        for &port in groups.cohort(action) {
            add(layout.motor_brake + action, MOTOR + port, 1.1, 130, false)?;
        }
    }
    let mut tissue = GraphBuilder::new(
        net,
        LocalFeedback::new(scope, layout, protection),
        RuntimeConfig::default(),
        4.,
    )
    .build()?;
    tissue.set_learning_enabled(learning);
    Ok(tissue)
}

pub(crate) fn cut_motor_brakes(tissue: &mut Tissue, layout: Layout) -> Result<()> {
    let network = tissue.network();
    let mut cut = Vec::new();
    for cell in layout.motor_brake..layout.observe_tile {
        cut.extend(
            network
                .outgoing_synapses(NeuronId(cell as u64))?
                .filter(|edge| (MOTOR..layout.tonic).contains(&(edge.post().0 as usize)))
                .map(Synapse::id),
        );
    }
    tissue.disable_synapses_and_cancel_arrivals(&cut)?;
    Ok(())
}

#[derive(Clone, Copy, Deserialize)]
#[serde(rename_all = "snake_case")]
pub(crate) enum FeaturePath {
    Direct,
    Coincidence,
}

pub(crate) fn cut_feature_path(
    tissue: &mut Tissue,
    layout: Layout,
    path: FeaturePath,
) -> Result<()> {
    let sources = match path {
        FeaturePath::Direct => layout.tonic..layout.combination,
        FeaturePath::Coincidence => layout.combination..layout.copy,
    };
    let network = tissue.network();
    let mut cut = Vec::new();
    for cell in sources {
        cut.extend(
            network
                .outgoing_synapses(NeuronId(cell as u64))?
                .filter(|edge| {
                    (layout.brake..layout.motor_brake).contains(&(edge.post().0 as usize))
                })
                .map(Synapse::id),
        );
    }
    tissue.disable_synapses_and_cancel_arrivals(&cut)?;
    Ok(())
}
