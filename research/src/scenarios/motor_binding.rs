//! Shared two-port association from observed motion to the port that produced it.
use crate::{Result, error};
use nerva::{
    config::{LearningConfig, NeuronConfig, RuntimeConfig},
    core::{Network, Neuron, NeuronId, NeuronRole, Polarity, SimTime, Synapse, SynapseId},
    development::{ConfirmedGrowthConfig, ConfirmedGrowthDomain},
    learning::PairStdp,
    math::Position3D,
    primitives::Weight,
    runtime::Simulation,
};

pub(super) const MOTOR_DELAY: u64 = 10;

fn fail(e: impl std::fmt::Display) -> crate::ExperimentError {
    error(e.to_string())
}

pub(super) fn cell(
    network: &mut Network,
    id: u64,
    role: NeuronRole,
    threshold: f32,
    refractory: u64,
) -> Result<()> {
    cell_with_polarity(
        network,
        id,
        role,
        threshold,
        refractory,
        Polarity::Excitatory,
    )
}

pub(super) fn cell_with_polarity(
    network: &mut Network,
    id: u64,
    role: NeuronRole,
    threshold: f32,
    refractory: u64,
    polarity: Polarity,
) -> Result<()> {
    network
        .add_neuron(
            Neuron::new(
                NeuronId(id),
                Position3D::ORIGIN,
                polarity,
                Some(role),
                NeuronConfig {
                    resting_potential: 0.0,
                    reset_potential: 0.0,
                    threshold,
                    membrane_tau_us: 300.0,
                    refractory_period_us: refractory,
                    ..Default::default()
                },
                SimTime::ZERO,
            )
            .map_err(fail)?,
        )
        .map_err(fail)
}

pub(super) fn link(
    network: &mut Network,
    source: u64,
    target: u64,
    weight: f32,
    delay: u64,
) -> Result<SynapseId> {
    let edge = SynapseId(network.synapse_count() as u64);
    network
        .add_synapse(
            Synapse::new(
                edge,
                NeuronId(source),
                NeuronId(target),
                Weight::new(weight).map_err(fail)?,
                delay,
                false,
            )
            .map_err(fail)?,
        )
        .map_err(fail)?;
    Ok(edge)
}

/// Each pair starts at the given base ID. A copy afferent per port
/// confirms recent coincident motion without prescribing which side.
pub(super) fn bind_motor(
    network: Network,
    flow: u64,
    copy: u64,
    anchors: Vec<SynapseId>,
    window: u64,
    frozen: bool,
) -> Result<Simulation<PairStdp>> {
    let rule = PairStdp::new(&LearningConfig {
        max_weight: 2.0,
        a_plus: 0.0,
        a_minus: 0.0,
        ..Default::default()
    });
    let mut sim = Simulation::new(network, rule, RuntimeConfig::default(), 1_024.0)
        .map_err(fail)?
        .with_confirmed_growth(ConfirmedGrowthConfig {
            delays_us: vec![MOTOR_DELAY],
            window_us: window,
            candidates_per_delay: 2,
            potentiation: 0.78,
            depression: 0.18,
            domains: vec![ConfirmedGrowthDomain {
                sources: vec![
                    NeuronId(flow),
                    NeuronId(flow + 1),
                    NeuronId(copy),
                    NeuronId(copy + 1),
                ],
                observations: anchors,
            }],
        })
        .map_err(fail)?;
    if frozen {
        sim.freeze_learning();
    }
    Ok(sim)
}
