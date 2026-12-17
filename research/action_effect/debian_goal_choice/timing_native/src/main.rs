use nerva::{
    config::{LearningConfig, NeuronConfig, RuntimeConfig},
    core::{Network, Neuron, NeuronId, Polarity, SimTime, Synapse, SynapseId},
    framework::GraphBuilder,
    learning::PairStdp,
    math::Position3D,
    primitives::Weight,
    runtime::{ObservationEvent, Simulation},
};
use serde::{Deserialize, Serialize};

type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;
type Tissue = Simulation<PairStdp>;
type Pulse = (u64, usize);

const MOTORS: usize = 16;
const GROUP_SIZE: usize = 8;
const QUORUM: usize = 6;
const TILES: usize = 64;
const CHANNELS: usize = 6;
const PAIRS: [(usize, usize); 6] = [(0, 2), (0, 4), (2, 4), (1, 3), (1, 5), (3, 5)];
const LAGS: [i64; 21] = [
    -160, -144, -128, -112, -96, -80, -64, -48, -32, -16, 0, 16, 32, 48, 64, 80, 96, 112, 128, 144,
    160,
];
const ADDRESSES: usize = TILES * CHANNELS;
const PER_TILE: usize = PAIRS.len() * LAGS.len();
const FEATURES: usize = TILES * PER_TILE;
const PLAN: usize = MOTORS;
const SENSOR: usize = PLAN + MOTORS;
const FEATURE: usize = SENSOR + ADDRESSES;
const CELLS: usize = FEATURE + FEATURES;
const FRAME: u64 = 64_000;
const MOTOR_AT: u64 = 22_000;
const TRACE_DELAY: u64 = 9_500;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Episode {
    motor_ports: Vec<usize>,
    pulses: Vec<Pulse>,
    feedback_us: u64,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Goal {
    pulses: Vec<Pulse>,
    feedback_us: u64,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct MotorGroups {
    a: Vec<usize>,
    b: Vec<usize>,
}

impl MotorGroups {
    fn validate(&self) -> Result<()> {
        validate_ports(&self.a)?;
        validate_ports(&self.b)?;
        if self.a.len() != GROUP_SIZE
            || self.b.len() != GROUP_SIZE
            || self.a.iter().any(|port| self.b.contains(port))
        {
            return Err("motor_groups must partition the 16 ports into two groups of eight".into());
        }
        Ok(())
    }
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Job {
    seed: u64,
    learning: bool,
    #[serde(default = "enabled")]
    trace_enabled: bool,
    #[serde(default)]
    collapsed_delays: bool,
    motor_groups: MotorGroups,
    episodes: Vec<Episode>,
    probes: Vec<Goal>,
}

fn enabled() -> bool {
    true
}

#[derive(Debug, Default, Serialize)]
struct Trace {
    motors: Vec<Pulse>,
    receptors: Vec<Pulse>,
    features: Vec<Pulse>,
    plan: Vec<Pulse>,
    changes: usize,
}

#[derive(Serialize)]
#[serde(rename_all = "lowercase")]
enum Choice {
    A,
    B,
    Abstain,
}

#[derive(Serialize)]
struct Votes {
    a: usize,
    b: usize,
}

#[derive(Serialize)]
struct Decision {
    choice: Choice,
    votes: Votes,
    #[serde(flatten)]
    trace: Trace,
}

#[derive(Serialize)]
struct Record {
    cells: usize,
    contacts: usize,
    graph: u64,
    wiring: u64,
    quorum: usize,
    before: Vec<Decision>,
    acquisition: Vec<Trace>,
    after: Vec<Decision>,
}

fn draw(seed: &mut u64) -> f32 {
    *seed = seed.wrapping_add(0x9e3779b97f4a7c15);
    let z = (*seed ^ (*seed >> 30)).wrapping_mul(0xbf58476d1ce4e5b9);
    let z = (z ^ (z >> 27)).wrapping_mul(0x94d049bb133111eb);
    ((z ^ (z >> 31)) >> 40) as f32 / 16_777_216.
}

fn position(id: usize, seed: &mut u64) -> Position3D {
    let tile = match id {
        SENSOR..FEATURE => (id - SENSOR) / CHANNELS,
        FEATURE..CELLS => (id - FEATURE) / PER_TILE,
        _ => return Position3D::new(0.25 * draw(seed), 0.25 * draw(seed), 0.25 * draw(seed)),
    };
    Position3D::new(
        (tile % 8) as f32 * 0.03 + 0.004 * draw(seed),
        (tile / 8) as f32 * 0.03 + 0.004 * draw(seed),
        0.004 * draw(seed),
    )
}

fn build(mut seed: u64, collapsed_delays: bool) -> Result<Tissue> {
    let mut net = Network::new();
    for cell in 0..CELLS {
        let (tau, refractory) = match cell {
            PLAN..SENSOR => (4_000., 200),
            FEATURE..CELLS => (12., 500),
            _ => (500., 200),
        };
        net.add_neuron(Neuron::new(
            NeuronId(cell as u64),
            position(cell, &mut seed),
            Polarity::Excitatory,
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
    }
    let mut next = 0;
    let mut add = |pre: usize, post: usize, weight, delay, plastic| -> Result<()> {
        net.add_synapse(Synapse::new(
            SynapseId(next),
            NeuronId(pre as u64),
            NeuronId(post as u64),
            Weight::new(weight)?,
            delay,
            plastic,
        )?)?;
        next += 1;
        Ok(())
    };
    for port in 0..MOTORS {
        add(port, PLAN + port, 1.15, TRACE_DELAY, false)?;
    }
    for tile in 0..TILES {
        let receptor = SENSOR + tile * CHANNELS;
        for (pair, (a, b)) in PAIRS.into_iter().enumerate() {
            for (slot, lag) in LAGS.into_iter().enumerate() {
                let lag = if collapsed_delays { 0 } else { lag };
                let feature = FEATURE + tile * PER_TILE + pair * LAGS.len() + slot;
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
    for feature in FEATURE..CELLS {
        for port in 0..MOTORS {
            for delay in [200, 400] {
                add(
                    feature,
                    PLAN + port,
                    0.045 + 0.01 * draw(&mut seed),
                    delay,
                    true,
                )?;
            }
        }
    }
    let config = LearningConfig {
        enabled: true,
        a_plus: 0.055,
        a_minus: 0.022,
        tau_plus_us: 5_000.,
        tau_minus_us: 5_000.,
        stdp_window_us: 8_000,
        max_weight: 0.75,
        ..Default::default()
    };
    Ok(GraphBuilder::new(
        net,
        PairStdp::try_from_config(&config)?,
        RuntimeConfig::default(),
        5.,
    )
    .build()?)
}

fn inventory(sim: &Tissue) -> (usize, usize, u64, u64) {
    let mut hash = 0xcbf29ce484222325_u64;
    let mut wiring = hash;
    let mut count = 0;
    for s in sim.network().synapses() {
        for value in [
            s.pre().0,
            s.post().0,
            u64::from(s.weight().get().to_bits()),
            u64::from(s.is_plastic()),
        ] {
            hash = (hash ^ value).wrapping_mul(0x100000001b3);
            wiring = (wiring ^ value).wrapping_mul(0x100000001b3);
        }
        hash = (hash ^ s.delay_us()).wrapping_mul(0x100000001b3);
        count += 1;
    }
    (sim.network().neurons().count(), count, hash, wiring)
}

fn validate_ports(motor_ports: &[usize]) -> Result<()> {
    if motor_ports.windows(2).any(|p| p[0] >= p[1])
        || motor_ports.iter().any(|&port| port >= MOTORS)
    {
        return Err("motor ports must be unique, sorted and in 0..16".into());
    }
    Ok(())
}

fn frame(
    sim: &mut Tissue,
    motor_ports: &[usize],
    pulses: &[Pulse],
    feedback: u64,
) -> Result<Trace> {
    validate_ports(motor_ports)?;
    if feedback > FRAME - 10_000
        || pulses.windows(2).any(|p| p[0] >= p[1])
        || pulses
            .iter()
            .any(|&(offset, address)| offset > 3_000 || address >= ADDRESSES)
    {
        return Err(
            "invalid feedback timing or unsorted, repeated, or invalid sensor pulse".into(),
        );
    }
    let start = sim.current_time().0;
    for &port in motor_ports {
        sim.schedule_external_input(SimTime(start + MOTOR_AT), NeuronId(port as u64), 1.15)?;
    }
    for &(offset, address) in pulses {
        sim.schedule_external_input(
            SimTime(start + feedback + offset),
            NeuronId((SENSOR + address) as u64),
            1.125,
        )?;
    }
    sim.run_until(SimTime(start + FRAME))?;
    sim.apply_geometry(SimTime(start + FRAME), Default::default())?;
    let mut trace = Trace::default();
    for event in sim.drain_event_log().into_events() {
        match event {
            ObservationEvent::SpikeEmitted(spike) => {
                let t = spike.time.0 - start;
                let id = spike.neuron_id.0 as usize;
                match id {
                    0..PLAN => trace.motors.push((t, id)),
                    PLAN..SENSOR => trace.plan.push((t, id - PLAN)),
                    SENSOR..FEATURE => trace.receptors.push((t, id - SENSOR)),
                    FEATURE..CELLS => trace.features.push((t, id - FEATURE)),
                    _ => return Err("unexpected spike source".into()),
                }
            }
            ObservationEvent::WeightChanged { .. } => trace.changes += 1,
            _ => {}
        }
    }
    Ok(trace)
}

fn decide(trace: Trace, groups: &MotorGroups) -> Decision {
    let mut active = [false; MOTORS];
    for &(_, port) in &trace.plan {
        active[port] = true;
    }
    let count = |ports: &[usize]| ports.iter().filter(|&&port| active[port]).count();
    let votes = Votes {
        a: count(&groups.a),
        b: count(&groups.b),
    };
    let choice = match (votes.a >= QUORUM, votes.b >= QUORUM) {
        (true, false) => Choice::A,
        (false, true) => Choice::B,
        _ => Choice::Abstain,
    };
    Decision {
        choice,
        votes,
        trace,
    }
}

fn probes(base: &Tissue, goals: &[Goal], groups: &MotorGroups) -> Result<Vec<Decision>> {
    goals
        .iter()
        .map(|goal| {
            let mut probe = base.diagnostic_fork()?;
            probe.freeze_learning();
            Ok(decide(
                frame(&mut probe, &[], &goal.pulses, goal.feedback_us)?,
                groups,
            ))
        })
        .collect()
}

fn run(job: Job) -> Result<Record> {
    job.motor_groups.validate()?;
    let mut sim = build(job.seed, job.collapsed_delays)?;
    let (cells, contacts, graph, wiring) = inventory(&sim);
    if !job.trace_enabled {
        for port in 0..MOTORS {
            sim.update_synapse(SynapseId(port as u64), |s| s.set_weight(Weight::ZERO))?;
        }
    }
    let before = probes(&sim, &job.probes, &job.motor_groups)?;
    sim.set_learning_enabled(job.learning);
    let acquisition = job
        .episodes
        .iter()
        .map(|episode| {
            frame(
                &mut sim,
                &episode.motor_ports,
                &episode.pulses,
                episode.feedback_us,
            )
        })
        .collect::<Result<_>>()?;
    let after = probes(&sim, &job.probes, &job.motor_groups)?;
    Ok(Record {
        cells,
        contacts,
        graph,
        wiring,
        quorum: QUORUM,
        before,
        acquisition,
        after,
    })
}

fn main() -> Result<()> {
    let job = serde_json::from_reader(std::io::stdin().lock())?;
    serde_json::to_writer(std::io::stdout().lock(), &run(job)?)?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn temporal_feature_and_delayed_motor_trace_have_separate_sources() -> Result<()> {
        let mut sim = build(123, false)?;
        let (cells, contacts, _, wiring) = inventory(&sim);
        assert_eq!((cells, contacts), (8_480, 274_192));
        let tile = 19;
        let pulses = [(1_000, tile * CHANNELS + 1), (1_061, tile * CHANNELS + 3)];
        let trace = frame(&mut sim, &[5], &pulses, 25_000)?;
        assert_eq!(trace.motors, [(22_000, 5)]);
        assert_eq!(
            trace.features,
            [(26_384, tile * PER_TILE + 3 * LAGS.len() + 14)]
        );
        assert_eq!(trace.plan, [(31_500, 5)]);
        let mut collapsed = build(123, true)?;
        assert_eq!(inventory(&collapsed).3, wiring);
        let trace = frame(&mut collapsed, &[5], &pulses, 25_000)?;
        assert!(trace.features.is_empty());
        assert_eq!(trace.plan, [(31_500, 5)]);
        Ok(())
    }

    #[test]
    fn same_port_spikes_cannot_count_as_several_votes() {
        let groups = MotorGroups {
            a: (0..8).collect(),
            b: (8..16).collect(),
        };
        let trace = Trace {
            plan: (0..16).map(|t| (t, 3)).collect(),
            ..Trace::default()
        };
        let decision = decide(trace, &groups);
        assert!(matches!(decision.choice, Choice::Abstain));
        assert_eq!(decision.votes.a, 1);
    }
}
