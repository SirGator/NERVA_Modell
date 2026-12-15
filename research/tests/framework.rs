//! Serialization lives in the host so the core keeps its dependency-free default.
use nerva::{
    RegionConfig, SystemConfig,
    config::{LearningConfig, RuntimeConfig},
    core::{NeuronId, SimTime},
    framework::{GraphBuilder, Observe, Registry, Step, TissuePlan},
    learning::{ExcitatoryCausalUtility, PairStdp, UtilityDynamicsConfig},
    math::Position3D,
    neuromodulation::ChemicalConfig,
    runtime::Simulation,
    system::{GrowthSupply, RadialGrowthConfig},
};

fn architecture() -> TissuePlan {
    let mut site = RegionConfig::new(8);
    site.geometry.columns = 4;
    site.synapses.delay_us = 100;
    site.growth.adaptation = 0.75;
    site.neurons.base.intrinsic.threshold_adaptation_gain = 0.08;
    let mut second = site;
    second.geometry.center.z = 2.;
    second.plasticity.learning_rate = 0.005;
    TissuePlan::new(SystemConfig {
        seed: 725,
        fan_in: 3,
        ..Default::default()
    })
    .with(Step::RadialGrowth(RadialGrowthConfig {
        min_distance: 0.,
        max_distance: 10.,
        replacements_per_cell: 2,
        max_active_bins: 8,
    }))
    .with(Step::TemporalLead)
    .with(Step::Supply(vec![GrowthSupply {
        center: Position3D::ORIGIN,
        radius: 5.,
        capacity: 6,
        refill_per_window: 3,
    }]))
    .with(Step::Spawn(vec![site, second]))
}

#[test]
fn json_is_an_initial_recipe_with_version_and_declared_spatial_fields() {
    let old = architecture();
    let bytes = serde_json::to_vec(&old).unwrap();
    let new: TissuePlan = serde_json::from_slice(&bytes).unwrap();
    assert_eq!(old, new);
    let registry = Registry::default();
    let mut direct = old.build(&registry).unwrap();
    let mut copy = new.build(&registry).unwrap();
    for sim in [&mut direct, &mut copy] {
        sim.schedule_external_input(SimTime(5), NeuronId(1), 35.)
            .unwrap();
        sim.advance(SimTime(65_000)).unwrap();
    }
    assert_eq!(direct.network(), copy.network());
    assert_eq!(direct.event_log(), copy.event_log());
    assert_eq!(
        direct.development_field().unwrap().supplies(),
        copy.development_field().unwrap().supplies()
    );
    let mut value = serde_json::to_value(old).unwrap();
    value["version"] = 2.into();
    assert!(
        serde_json::from_value::<TissuePlan>(value.clone())
            .unwrap()
            .build(&registry)
            .is_err()
    );
    value["system"]["fan_in_typo"] = 3.into();
    assert!(serde_json::from_value::<TissuePlan>(value).is_err());
}

#[test]
fn native_checkpoint_bytes_and_continuation_across_builder_boundary() {
    let graph = architecture()
        .build(&Registry::default())
        .unwrap()
        .network()
        .clone();
    let runtime = RuntimeConfig::default();
    let rule = || PairStdp::new(&LearningConfig::default());
    let utility = UtilityDynamicsConfig {
        eligibility_tau_us: 20_000.,
        eta: 0.1,
        utility_tau_us: 500_000.,
    };
    let mut native = Simulation::with_utility_rule(
        graph.clone(),
        rule(),
        Box::new(ExcitatoryCausalUtility),
        runtime,
        5.,
    )
    .unwrap()
    .with_utility_dynamics(utility)
    .unwrap()
    .with_neuromodulation(ChemicalConfig::default())
    .unwrap();
    let mut built = GraphBuilder::new(graph, rule(), runtime, 5.)
        .with_utility(ExcitatoryCausalUtility, utility)
        .with_chemistry(ChemicalConfig::default())
        .build()
        .unwrap();
    for simulation in [&mut native, &mut built] {
        simulation
            .schedule_external_input(SimTime(5), NeuronId(0), 35.)
            .unwrap();
        simulation
            .schedule_external_input(SimTime(405), NeuronId(1), 35.)
            .unwrap();
        assert_eq!(simulation.run_until(SimTime(50)).unwrap().spikes_emitted, 1);
    }
    let bytes = postcard::to_stdvec(&native).unwrap();
    assert_eq!(bytes, postcard::to_stdvec(&built).unwrap());
    let mut resumed: Simulation<PairStdp> = postcard::from_bytes(&bytes).unwrap();
    resumed.validate_checkpoint().unwrap();
    let expected = native.run_until(SimTime(2_000)).unwrap();
    assert!(expected.spikes_emitted > 0);
    for simulation in [&mut built, &mut resumed] {
        assert_eq!(simulation.advance(SimTime(2_000)).unwrap().report, expected);
        assert_eq!(simulation.network(), native.network());
        assert_eq!(
            postcard::to_stdvec(simulation).unwrap(),
            postcard::to_stdvec(&native).unwrap()
        );
    }
}
