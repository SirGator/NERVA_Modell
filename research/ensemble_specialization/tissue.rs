use nerva::{config::LearningConfig, learning::PairStdp};

const LEARNERS: usize = 24;
const CLUSTERS: usize = 4;
const INWARD: usize = BANK * LEARNERS;
const TOTAL_CELLS: usize = CELLS + LEARNERS + CLUSTERS;
const TOTAL_CONTACTS: usize = CONTACTS + INWARD + (1 + CLUSTERS) * LEARNERS;
const RECEIVER_BASE: f32 = 0.73;
const TRAIN_SLOT: u64 = 20_000;
const REST: u64 = 150_000;
const TEST_WINDOW: u64 = 12_000;

type Runtime = Simulation<PairStdp>;
type Weights = Vec<f32>;

fn afferent(target: usize, from: usize) -> SynapseId {
    SynapseId((CONTACTS + target * BANK + from) as u64)
}

fn graph(seed: u64, dose: u16, weights: Option<&[f32]>) -> Result<Network> {
    let (mut net, _, _, _) = Circuit::activity_probe(seed, 0, Policy::Fast)?
        .sim
        .into_parts();
    for i in 2 * BANK..3 * BANK {
        net.neuron_mut(nid(i))
            .ok_or("missing receiver")?
            .set_threshold(RECEIVER_BASE)?;
    }
    let mut draw = Draw(seed ^ 0x900c42);
    for c in 0..CLUSTERS {
        let x = 0.28 + 0.43 * (c % 2) as f32;
        let y = 0.28 + 0.43 * (c / 2) as f32;
        net.add_neuron(Neuron::new(
            nid(CELLS + LEARNERS + c),
            Position3D::new(x, y, 0.96),
            Polarity::Inhibitory,
            None,
            config(1., 1900., 650, false),
            SimTime::ZERO,
        )?)?;
        for j in 0..LEARNERS / CLUSTERS {
            let target = c * (LEARNERS / CLUSTERS) + j;
            net.add_neuron(Neuron::new(
                nid(CELLS + target),
                Position3D::new(x + (j as f32 - 2.5) * 0.035, y, 0.9),
                Polarity::Excitatory,
                None,
                config(draw.around(1., 0.09), draw.around(2850., 200.), 850, true),
                SimTime::ZERO,
            )?)?;
        }
    }
    for target in 0..LEARNERS {
        let group = target / (LEARNERS / CLUSTERS);
        let mut initial = (0..BANK).map(|_| draw.around(1., 0.4)).collect::<Vec<_>>();
        let total: f32 = initial.iter().sum();
        for (from, weight) in initial.iter_mut().enumerate() {
            *weight *= (f32::from(dose) * 0.001 * BANK as f32) / total;
            let value = weights.map_or(*weight, |w| w[target * BANK + from]);
            let delay = 95 + (250. * draw.unit()) as u64;
            net.add_synapse(Synapse::new(
                afferent(target, from),
                nid(2 * BANK + from),
                nid(CELLS + target),
                Weight::new(value)?,
                delay,
                true,
            )?)?;
        }
        let first = CONTACTS + INWARD + (1 + CLUSTERS) * target;
        net.add_synapse(Synapse::new(
            SynapseId(first as u64),
            nid(CELLS + target),
            nid(CELLS + LEARNERS + group),
            Weight::new(1.13)?,
            85,
            false,
        )?)?;
        for c in 0..CLUSTERS {
            net.add_synapse(Synapse::new(
                SynapseId((first + c + 1) as u64),
                nid(CELLS + LEARNERS + c),
                nid(CELLS + target),
                Weight::new(if c == group { 0.20 } else { 0.43 })?,
                100,
                false,
            )?)?;
        }
    }
    if net.neuron_count() != TOTAL_CELLS || net.synapse_count() != TOTAL_CONTACTS {
        return Err("unexpected graph budget".into());
    }
    Ok(net)
}

fn native(net: Network, plastic: bool, competition: bool) -> Result<Runtime> {
    let rule = PairStdp::try_from_config(&LearningConfig {
        a_plus: 0.0014,
        a_minus: 0.0007,
        tau_plus_us: 1700.,
        tau_minus_us: 1700.,
        stdp_window_us: 2800,
        min_weight: 0.001,
        max_weight: 0.16,
        ..Default::default()
    })?;
    let mut sim = GraphBuilder::new(net, rule, RuntimeConfig::default(), DECAY_LENGTH).build()?;
    if competition {
        let ids = (2 * BANK..3 * BANK)
            .chain(CELLS..CELLS + LEARNERS)
            .map(nid)
            .collect::<Vec<_>>();
        sim = sim.with_incoming_competition(&ids)?;
    }
    sim.set_learning_enabled(plastic);
    Ok(sim)
}

fn weights(net: &Network) -> Weights {
    (0..LEARNERS)
        .flat_map(|target| {
            (0..BANK).map(move |from| {
                net.synapse(afferent(target, from))
                    .expect("validated graph")
                    .weight()
                    .get()
            })
        })
        .collect()
}

fn shuffle(a: &[f32], seed: u64) -> Weights {
    let mut shuffled = a.to_vec();
    let mut draw = Draw(seed);
    for row in shuffled.chunks_exact_mut(BANK) {
        for lane in 0..PLANES {
            for idx in (1..BANK / PLANES).rev() {
                let other = ((idx + 1) as f32 * draw.unit()) as usize;
                row.swap(lane + idx * PLANES, lane + other * PLANES);
            }
        }
    }
    shuffled
}

fn deliver(sim: &mut Runtime, base: u64, pulses: &[Pulse]) -> Result<()> {
    for &(dt, source) in pulses {
        if dt >= TEST_WINDOW || source >= BANK {
            return Err("invalid sensory pulse".into());
        }
        sim.schedule_external_input(SimTime(base + dt), nid(source), 1.125)?;
    }
    Ok(())
}

fn background(sim: &mut Runtime, base: u64, sources: &[usize]) -> Result<()> {
    for dt in (0..TEST_WINDOW).step_by(CONTRAST_INTERVAL as usize) {
        for &source in sources {
            sim.schedule_external_input(SimTime(base + dt), nid(source), 1.125)?;
        }
    }
    Ok(())
}

fn learn(net: Network, exposure: &[Vec<Pulse>], competitive: bool) -> Result<Weights> {
    let mut sim = native(net, true, competitive)?;
    for (i, pulse) in exposure.iter().enumerate() {
        let origin = 1 + (i as u64) * TRAIN_SLOT;
        deliver(&mut sim, origin, pulse)?;
        sim.run_until(SimTime(origin + TRAIN_SLOT - 1))?;
        sim.drain_event_log();
    }
    sim.freeze_learning();
    sim.run_until(SimTime(exposure.len() as u64 * TRAIN_SLOT + REST))?;
    Ok(weights(sim.network()))
}

#[derive(Serialize)]
pub struct Observation {
    ensemble: Vec<(u16, u16)>,
    sensor_hash: u64,
    receiver_hash: u64,
    receiver_count: usize,
}

fn probe(sim: &Runtime, pulses: &[Pulse], interfering: &[usize]) -> Result<Observation> {
    let mut s = sim.diagnostic_fork()?;
    let origin = TEST_WINDOW + 1;
    background(&mut s, origin, interfering)?;
    deliver(&mut s, origin, pulses)?;
    s.run_until(SimTime(origin + TEST_WINDOW - 1))?;
    let mut o = Observation {
        ensemble: Vec::new(),
        sensor_hash: 0xcbf29ce484222325,
        receiver_hash: 0xcbf29ce484222325,
        receiver_count: 0,
    };
    for event in s.drain_event_log().into_events() {
        if let ObservationEvent::SpikeEmitted(spike) = event {
            let i = spike.neuron_id.0 as usize;
            if i < BANK {
                hash(&mut o.sensor_hash, spike.time.0);
                hash(&mut o.sensor_hash, i as u64);
            } else if (2 * BANK..3 * BANK).contains(&i) {
                o.receiver_count += 1;
                hash(&mut o.receiver_hash, spike.time.0);
                hash(&mut o.receiver_hash, i as u64);
            } else if (CELLS..CELLS + LEARNERS).contains(&i) {
                o.ensemble
                    .push(((spike.time.0 - origin) as u16, (i - CELLS) as u16));
            }
        }
    }
    Ok(o)
}

#[derive(Serialize)]
struct Condition {
    crowded: bool,
    blank: Observation,
    references: Vec<Observation>,
    probes: Vec<Observation>,
}

#[derive(Serialize)]
struct Arm {
    name: &'static str,
    active_contacts: usize,
    afferent_hash: u64,
    changed_weights: usize,
    maximum_mass_change: f64,
    conditions: Vec<Condition>,
}

#[derive(Serialize)]
pub struct Study {
    cells: usize,
    learners: usize,
    contacts: usize,
    wiring: u64,
    frames: usize,
    arms: Vec<Arm>,
}

pub fn study(
    seed: u64,
    family: u64,
    dose: u16,
    training: &[Vec<Pulse>],
    references: &[Vec<Pulse>],
    probes: &[Vec<Pulse>],
    confirm: bool,
) -> Result<Study> {
    let base = graph(seed, dose, None)?;
    let mut wiring = 0xcbf29ce484222325;
    for e in base.synapses() {
        for v in [e.id().0, e.pre().0, e.post().0, e.delay_us()] {
            hash(&mut wiring, v);
        }
    }
    let initial = weights(&base);
    let mut policies = vec![("frozen", initial.clone())];
    if confirm {
        let competed = learn(base.clone(), training, true)?;
        policies.push(("stdp", learn(base, training, false)?));
        policies.push(("shuffled", shuffle(&competed, family ^ seed ^ 0xcafe9)));
        policies.push(("competition", competed));
    }
    let mut draw = Draw(family ^ 0x54f117);
    let crowd = (0..BANK).filter(|_| draw.unit() < 0.16).collect::<Vec<_>>();
    let mut arms = Vec::new();
    for (name, snapshot) in policies {
        let graph = graph(seed, dose, Some(&snapshot))?;
        let active_contacts = graph
            .synapses()
            .filter(|s| s.is_enabled() && s.weight().get() > 0.)
            .count();
        if active_contacts != TOTAL_CONTACTS {
            return Err("lost active synapses".into());
        }
        let sim = native(graph, false, false)?;
        let mut conditions = Vec::new();
        for (crowded, common) in [(false, &[][..]), (true, crowd.as_slice())] {
            conditions.push(Condition {
                crowded,
                blank: probe(&sim, &[], common)?,
                references: references
                    .iter()
                    .map(|p| probe(&sim, p, common))
                    .collect::<Result<_>>()?,
                probes: probes
                    .iter()
                    .map(|p| probe(&sim, p, common))
                    .collect::<Result<_>>()?,
            });
        }
        let max_delta = initial
            .chunks_exact(BANK)
            .zip(snapshot.chunks_exact(BANK))
            .map(|(a, b)| {
                let delta = a
                    .iter()
                    .zip(b)
                    .map(|(u, v)| f64::from(*u) - f64::from(*v))
                    .sum::<f64>();
                delta.abs()
            })
            .fold(0., f64::max);
        let mut afferent_hash = 0xcbf29ce484222325;
        for w in &snapshot {
            hash(&mut afferent_hash, u64::from(w.to_bits()));
        }
        arms.push(Arm {
            name,
            active_contacts,
            afferent_hash,
            changed_weights: initial
                .iter()
                .zip(snapshot)
                .filter(|(a, b)| **a != *b)
                .count(),
            maximum_mass_change: max_delta,
            conditions,
        });
    }
    Ok(Study {
        cells: TOTAL_CELLS,
        learners: LEARNERS,
        contacts: TOTAL_CONTACTS,
        wiring,
        frames: training.len(),
        arms,
    })
}
