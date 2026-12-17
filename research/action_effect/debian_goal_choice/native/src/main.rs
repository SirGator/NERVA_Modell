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
const ADDRESSES: usize = 384;
const FEATURES: usize = 2 * ADDRESSES;
const PLAN: usize = MOTORS;
const SENSOR: usize = PLAN + MOTORS;
const ONSET: usize = SENSOR + ADDRESSES;
const FEATURE: usize = ONSET + ADDRESSES;
const BRAKE: usize = FEATURE + FEATURES;
const CELLS: usize = BRAKE + ADDRESSES;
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
    #[serde(default = "enabled")]
    veto: bool,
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
    onsets: Vec<Pulse>,
    features: Vec<Pulse>,
    inhibition: Vec<Pulse>,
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

fn build(mut seed: u64) -> Result<Tissue> {
    let mut net = Network::new();
    for cell in 0..CELLS {
        let (tau, refractory) = match cell {
            PLAN..SENSOR => (4_000., 200),
            ONSET..FEATURE => (500., 3_300),
            FEATURE..BRAKE if cell % 2 == 1 => (100., 500),
            FEATURE..BRAKE => (1_600., 3_300),
            _ => (500., 200),
        };
        net.add_neuron(Neuron::new(
            NeuronId(cell as u64),
            Position3D::new(
                0.25 * draw(&mut seed),
                0.25 * draw(&mut seed),
                0.25 * draw(&mut seed),
            ),
            if cell >= BRAKE {
                Polarity::Inhibitory
            } else {
                Polarity::Excitatory
            },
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
    for address in 0..ADDRESSES {
        let first = FEATURE + 2 * address;
        let repeat = first + 1;
        add(BRAKE + address, first, 0.95, 100, false)?;
        add(SENSOR + address, ONSET + address, 1.15, 200, false)?;
        add(ONSET + address, first, 1.15, 2_400, false)?;
        add(SENSOR + address, repeat, 0.65, 200, false)?;
        add(SENSOR + address, repeat, 0.65, 1_400, false)?;
        add(repeat, BRAKE + address, 1.15, 100, false)?;
    }
    for feature in FEATURE..BRAKE {
        for port in 0..MOTORS {
            add(
                feature,
                PLAN + port,
                0.045 + 0.01 * draw(&mut seed),
                200,
                true,
            )?;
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

fn inventory(sim: &Tissue) -> (usize, usize, u64) {
    let mut hash = 0xcbf29ce484222325_u64;
    let mut count = 0;
    for s in sim.network().synapses() {
        for value in [
            s.pre().0,
            s.post().0,
            u64::from(s.weight().get().to_bits()),
            s.delay_us(),
            u64::from(s.is_plastic()),
        ] {
            hash = (hash ^ value).wrapping_mul(0x100000001b3);
        }
        count += 1;
    }
    (sim.network().neurons().count(), count, hash)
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
                    SENSOR..ONSET => trace.receptors.push((t, id - SENSOR)),
                    ONSET..FEATURE => trace.onsets.push((t, id - ONSET)),
                    FEATURE..BRAKE => trace.features.push((t, id - FEATURE)),
                    BRAKE..CELLS => trace.inhibition.push((t, id - BRAKE)),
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
    let mut sim = build(job.seed)?;
    let (cells, contacts, graph) = inventory(&sim);
    if !job.trace_enabled {
        for port in 0..MOTORS {
            sim.update_synapse(SynapseId(port as u64), |s| s.set_weight(Weight::ZERO))?;
        }
    }
    if !job.veto {
        for address in 0..ADDRESSES {
            sim.update_synapse(SynapseId((MOTORS + 6 * address) as u64), |s| {
                s.set_weight(Weight::ZERO)
            })?;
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
    fn local_repeat_veto_removes_only_the_corresponding_late_first_event() -> Result<()> {
        let mut sim = build(12)?;
        let (cells, contacts, _) = inventory(&sim);
        assert_eq!((cells, contacts), (1_952, 14_608));
        let single = frame(&mut sim, &[], &[(1_175, 3), (1_248, 4)], 25_000)?;
        assert_eq!(single.features, [(28_775, 6), (28_848, 8)]);
        let repeat = frame(&mut sim, &[], &[(1_175, 3), (1_248, 4), (2_375, 3)], 25_000)?;
        assert_eq!(repeat.features, [(27_575, 7), (28_848, 8)]);
        assert_eq!(repeat.inhibition, [(27_675, 3)]);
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
