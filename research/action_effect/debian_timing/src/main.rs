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
const MOTORS: usize = 16;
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
const COPY: usize = MOTORS;
const SENSOR: usize = 2 * MOTORS;
const FEATURE: usize = SENSOR + ADDRESSES;
const PREDICTOR: usize = FEATURE + FEATURES;
const OUTPUT: usize = PREDICTOR + FEATURES;
const CELLS: usize = OUTPUT + FEATURES;
const FRAME: u64 = 64_000;
const MOTOR_AT: u64 = 22_000;

#[derive(Clone, Deserialize)]
#[serde(deny_unknown_fields)]
struct Episode {
    motor_ports: Vec<usize>,
    pulses: Vec<(u64, usize)>,
    feedback_us: u64,
    #[serde(default)]
    interrupt_copy: bool,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Job {
    seed: u64,
    learning: bool,
    collapsed_delays: bool,
    episodes: Vec<Episode>,
    probes: Vec<Episode>,
}

#[derive(Debug, Default, Serialize)]
struct Trace {
    motors: Vec<(u64, usize)>,
    copy: Vec<(u64, usize)>,
    receptors: Vec<(u64, usize)>,
    features: Vec<(u64, usize)>,
    predictor: Vec<(u64, usize)>,
    output: Vec<(u64, usize)>,
    changes: usize,
}

#[derive(Serialize)]
struct Record {
    cells: usize,
    contacts: usize,
    graph: u64,
    wiring: u64,
    before: Vec<Trace>,
    acquisition: Vec<Trace>,
    after: Vec<Trace>,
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
        FEATURE..PREDICTOR => (id - FEATURE) / PER_TILE,
        PREDICTOR..OUTPUT => (id - PREDICTOR) / PER_TILE,
        OUTPUT..CELLS => (id - OUTPUT) / PER_TILE,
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
    for i in 0..CELLS {
        let (tau, refractory) = match i {
            FEATURE..PREDICTOR => (12., 500),
            PREDICTOR..OUTPUT => (4_000., 4_000),
            _ => (500., 200),
        };
        net.add_neuron(Neuron::new(
            NeuronId(i as u64),
            position(i, &mut seed),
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
    for motor in 0..MOTORS {
        add(motor, COPY + motor, 1.15, 400, false)?;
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
    for i in 0..FEATURES {
        add(FEATURE + i, PREDICTOR + i, 1.15, 200, false)?;
        add(PREDICTOR + i, OUTPUT + i, 1.15, 250, false)?;
        for motor in 0..MOTORS {
            add(
                COPY + motor,
                PREDICTOR + i,
                0.045 + 0.01 * draw(&mut seed),
                450,
                true,
            )?;
        }
    }
    let config = LearningConfig {
        enabled: true,
        a_plus: 0.026,
        a_minus: 0.022,
        tau_plus_us: 5_000.,
        tau_minus_us: 5_000.,
        stdp_window_us: 8_000,
        max_weight: 0.20,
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
        for v in [
            s.pre().0,
            s.post().0,
            u64::from(s.weight().get().to_bits()),
            u64::from(s.is_plastic()),
        ] {
            hash = (hash ^ v).wrapping_mul(0x100000001b3);
            wiring = (wiring ^ v).wrapping_mul(0x100000001b3);
        }
        hash = (hash ^ s.delay_us()).wrapping_mul(0x100000001b3);
        count += 1;
    }
    (sim.network().neurons().count(), count, hash, wiring)
}

fn frame(sim: &mut Tissue, episode: &Episode) -> Result<Trace> {
    if episode.motor_ports.len() > MOTORS
        || episode.motor_ports.windows(2).any(|p| p[0] >= p[1])
        || episode.motor_ports.iter().any(|&port| port >= MOTORS)
        || episode.feedback_us > FRAME - 10_000
        || episode.pulses.windows(2).any(|p| p[0] >= p[1])
        || episode
            .pulses
            .iter()
            .any(|&(offset, address)| offset > 3_000 || address >= ADDRESSES)
    {
        return Err("invalid replay episode".into());
    }
    let start = sim.current_time().0;
    if episode.interrupt_copy {
        for id in 0..MOTORS {
            sim.update_synapse(SynapseId(id as u64), |s| s.set_delay_us(20_400))?;
        }
    }
    for &port in &episode.motor_ports {
        sim.schedule_external_input(SimTime(start + MOTOR_AT), NeuronId(port as u64), 1.15)?;
    }
    for &(offset, address) in &episode.pulses {
        sim.schedule_external_input(
            SimTime(start + episode.feedback_us + offset),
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
                    0..COPY => trace.motors.push((t, id)),
                    COPY..SENSOR => trace.copy.push((t, id - COPY)),
                    SENSOR..FEATURE => trace.receptors.push((t, id - SENSOR)),
                    FEATURE..PREDICTOR => trace.features.push((t, id - FEATURE)),
                    PREDICTOR..OUTPUT => trace.predictor.push((t, id - PREDICTOR)),
                    OUTPUT..CELLS => trace.output.push((t, id - OUTPUT)),
                    _ => return Err("unexpected spike source".into()),
                }
            }
            ObservationEvent::WeightChanged { .. } => trace.changes += 1,
            _ => {}
        }
    }
    Ok(trace)
}

fn probes(base: &Tissue, episodes: &[Episode]) -> Result<Vec<Trace>> {
    episodes
        .iter()
        .map(|episode| {
            let mut probe = base.diagnostic_fork()?;
            probe.freeze_learning();
            frame(&mut probe, episode)
        })
        .collect()
}

fn run(job: Job) -> Result<Record> {
    let mut sim = build(job.seed, job.collapsed_delays)?;
    let (cells, contacts, graph, wiring) = inventory(&sim);
    let before = probes(&sim, &job.probes)?;
    sim.set_learning_enabled(job.learning);
    let acquisition = job
        .episodes
        .iter()
        .map(|episode| {
            if episode.interrupt_copy {
                return Err("copy interruption belongs in isolated diagnostic forks".into());
            }
            frame(&mut sim, episode)
        })
        .collect::<Result<_>>()?;
    let after = probes(&sim, &job.probes)?;
    Ok(Record {
        cells,
        contacts,
        graph,
        wiring,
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
    fn adjacent_lags_select_different_cells_on_an_arbitrary_tile() -> Result<()> {
        let mut sim = build(123, false)?;
        let (cells, contacts, _, wiring) = inventory(&sim);
        assert_eq!((cells, contacts), (24_608, 161_296));
        let mut collapsed = build(123, true)?;
        assert_eq!(inventory(&collapsed).3, wiring);
        let tile = 19;
        let mut stimulus = Episode {
            motor_ports: vec![],
            pulses: vec![(1_000, tile * CHANNELS + 1), (1_061, tile * CHANNELS + 3)],
            feedback_us: 25_000,
            interrupt_copy: false,
        };
        let first = frame(&mut sim, &stimulus)?;
        let id = tile * PER_TILE + 3 * LAGS.len() + 14;
        assert_eq!(first.features, [(26_384, id)]);
        assert_eq!(first.output, [(26_834, id)]);
        stimulus.pulses[1].0 = 1_077;
        let second = frame(&mut sim, &stimulus)?;
        assert_eq!(second.features, [(26_400, id + 1)]);
        assert_eq!(second.output, [(26_850, id + 1)]);
        assert!(frame(&mut collapsed, &stimulus)?.output.is_empty());
        Ok(())
    }
}
