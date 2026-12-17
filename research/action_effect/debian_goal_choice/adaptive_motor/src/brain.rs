use crate::{
    GroupMap, Result,
    learning::{LocalFeedback, Scope},
};
use nerva::{
    config::{NeuronConfig, RuntimeConfig},
    core::{Neuron, NeuronId, Polarity, SimTime, Synapse, SynapseId},
    framework::GraphBuilder,
    math::Position3D,
    primitives::Weight,
    runtime::Simulation,
};

pub(crate) type Tissue = Simulation<LocalFeedback>;
pub(crate) const MOTORS: usize = 16;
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
pub(crate) const TONIC: usize = MOTOR + MOTORS;
const COMBINATION: usize = TONIC + ADDRESSES;
pub(crate) const COPY: usize = COMBINATION + TILES * PER_TILE;
pub(crate) const EFFECT: usize = 0;
pub(crate) const OBSERVE: usize = COPY + 2;
pub(crate) const BRAKE: usize = OBSERVE + 1;
pub(crate) const BRAKE_COUNT: usize = 2 * (COPY - TONIC);
pub(crate) const MOTOR_BRAKE: usize = BRAKE + BRAKE_COUNT;
const CELLS: usize = MOTOR_BRAKE + 2;
pub(crate) const OBSERVE_TILE: usize = CELLS;
pub(crate) const OBSERVE_TILE_END: usize = OBSERVE_TILE + TILES;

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

pub(crate) fn feature_tile(candidate: usize) -> usize {
    if candidate < COMBINATION {
        (candidate - TONIC) / CHANNELS
    } else {
        (candidate - COMBINATION) / PER_TILE
    }
}

fn position(id: usize) -> Position3D {
    match id {
        MOTOR..TONIC => Position3D::new((id - MOTOR) as f32 * 0.012, 0.10, 0.11),
        EFFECT_CELL..MOTOR => {
            let address = id - EFFECT_CELL;
            let (x, y) = (address / CHANNELS % SIDE, address / (CHANNELS * SIDE));
            Position3D::new(
                (x as f32 + 0.5) / SIDE as f32,
                (y as f32 + 0.5) / SIDE as f32,
                0.9,
            )
        }
        TONIC..COMBINATION => at_tile((id - TONIC) / CHANNELS, 0.),
        COMBINATION..COPY => at_tile((id - COMBINATION) / PER_TILE, 0.025),
        BRAKE..MOTOR_BRAKE => {
            let candidate = TONIC + (id - BRAKE) / 2;
            let tile = feature_tile(candidate);
            at_tile(tile, 0.060 + (id % 2) as f32 * 0.001)
        }
        OBSERVE_TILE..OBSERVE_TILE_END => at_tile(id - OBSERVE_TILE, 0.080),
        _ => Position3D::new(0.10, 0.10, 0.09 + (id % 2) as f32 * 0.002),
    }
}

fn parameters(id: usize, seed: &mut u64) -> NeuronConfig {
    let mut cfg = NeuronConfig {
        resting_potential: 0.,
        reset_potential: 0.,
        threshold: 1.,
        membrane_tau_us: 500.,
        refractory_period_us: 200,
        ..Default::default()
    };
    match id {
        MOTOR..TONIC => {
            cfg.threshold = 0.82 + 0.12 * sample(seed);
            cfg.membrane_tau_us = 18_000.;
            cfg.refractory_period_us = 4_000;
            cfg.intrinsic.threshold_adaptation_gain = 0.26;
            cfg.intrinsic.threshold_adaptation_tau_us = 22_000.;
            cfg.intrinsic.intrinsic_drive = 58. + 9. * sample(seed);
        }
        COMBINATION..COPY => {
            cfg.membrane_tau_us = 12.;
            cfg.refractory_period_us = 4_000;
        }
        EFFECT_CELL..MOTOR => {
            cfg.membrane_tau_us = 3_000.;
            cfg.refractory_period_us = 3_000;
        }
        OBSERVE => cfg.refractory_period_us = 14_000,
        BRAKE..MOTOR_BRAKE => {
            cfg.threshold = 0.72;
            cfg.refractory_period_us = 4_000;
        }
        MOTOR_BRAKE..CELLS => cfg.refractory_period_us = 6_000,
        OBSERVE_TILE..OBSERVE_TILE_END => cfg.refractory_period_us = 14_000,
        _ => {}
    }
    cfg
}

pub(crate) fn build(seed: u64, groups: &GroupMap, learning: bool) -> Result<Tissue> {
    build_with_scope(seed, groups, learning, Scope::Base)
}

pub(crate) fn build_with_scope(
    mut seed: u64,
    groups: &GroupMap,
    learning: bool,
    scope: Scope,
) -> Result<Tissue> {
    let mut net = feedback_front::graph(seed)?;
    let tally = if scope.adds_observers() {
        OBSERVE_TILE_END
    } else {
        CELLS
    };
    for cell in EFFECT_CELL..tally {
        let polarity = if (MOTOR_BRAKE..CELLS).contains(&cell) {
            Polarity::Inhibitory
        } else {
            Polarity::Excitatory
        };
        net.add_neuron(Neuron::new(
            NeuronId(cell as u64),
            position(cell),
            polarity,
            None,
            parameters(cell, &mut seed),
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
        let receptor = TONIC + tile * CHANNELS;
        for (pair, (a, b)) in PAIRS.into_iter().enumerate() {
            for (slot, lag) in LAGS.into_iter().enumerate() {
                let feature = COMBINATION + tile * PER_TILE + pair * LAGS.len() + slot;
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
        add(EFFECT_CELL + address, OBSERVE, 1.5, 180, false)?;
        if scope.adds_observers() {
            add(
                EFFECT_CELL + address,
                OBSERVE_TILE + address / CHANNELS,
                1.7,
                180,
                false,
            )?;
        }
    }
    for source in TONIC..COPY {
        for action in 0..2 {
            let target = BRAKE + 2 * (source - TONIC) + action;
            add(source, target, 0.04, 110, true)?;
            add(COPY + action, target, 0.0008, 280, false)?;
            add(scope.observation_source(source), target, 0.0008, 290, false)?;
            add(target, MOTOR_BRAKE + action, 1.2, 170, false)?;
        }
    }
    for (action, group) in [&groups.a, &groups.b].into_iter().enumerate() {
        for &port in group {
            add(MOTOR_BRAKE + action, MOTOR + port, 1.1, 130, false)?;
        }
    }
    let mut tissue =
        GraphBuilder::new(net, LocalFeedback::new(scope), RuntimeConfig::default(), 4.).build()?;
    tissue.set_learning_enabled(learning);
    Ok(tissue)
}
