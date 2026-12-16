use nerva::{config::LearningConfig, learning::PairStdp};
use serde::Deserialize;

pub type Drive = Vec<(u64, usize, f32)>;
type Trace = Vec<(u64, usize)>;
type CarrierSet = [Trace; 3];
type CapacitySim = Simulation<PairStdp>;
const PROBE_PERIOD: u64 = 6_000;
const TAIL: u64 = 6_000;
const THRESHOLD: f32 = 0.73;
const CLUSTER_SIZE: usize = 6;

#[derive(Clone, Debug, PartialEq, Eq, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct Shape {
    name: String,
    cells: usize,
    coarse_degree: usize,
    matched_degree: bool,
    local: bool,
}

fn address(lane: usize, local: usize, width: usize) -> usize {
    let (x, y, channel) = cell_coords(local);
    ((y * width) + x * (width / SIDE) + lane) * PLANES + channel
}

fn coarse(address: usize, width: usize) -> usize {
    let pixel = address / PLANES;
    let x = pixel % width / (width / SIDE);
    ((pixel / width * SIDE) + x) * PLANES + address % PLANES
}

fn front(seed: u64, width: usize, period: u64, frames: &[Drive]) -> Result<CarrierSet> {
    let mut stage: CarrierSet = Default::default();
    let lanes = width / SIDE;
    for lane in 0..lanes {
        let mut graph = Circuit::activity_probe(seed, 0, Policy::Fast)?;
        for i in 2 * BANK..3 * BANK {
            graph
                .sim
                .update_neuron(nid(i), |cell| cell.set_threshold(THRESHOLD))?;
        }
        for (frame, pulses) in frames.iter().enumerate() {
            for &(t, a, amplitude) in pulses {
                if t >= period
                    || a >= width * SIDE * PLANES
                    || !amplitude.is_finite()
                    || amplitude <= 0.
                {
                    return Err("invalid positive afferent event".into());
                }
                if (a / PLANES % width) % lanes == lane {
                    // This is the LR-0090-B suprathreshold receptor event.
                    // Relative contrast is carried by the input event's latency.
                    graph.sim.schedule_external_input(
                        SimTime(frame as u64 * period + t + 1),
                        nid(coarse(a, width)),
                        1.125,
                    )?;
                }
            }
            let end = (frame as u64 + 1) * period;
            graph.sim.run_until(SimTime(end))?;
            collect_front(&mut graph.sim, lane, width, &mut stage);
        }
        graph
            .sim
            .run_until(SimTime(frames.len() as u64 * period + TAIL))?;
        collect_front(&mut graph.sim, lane, width, &mut stage);
    }
    for spikes in &mut stage {
        spikes.sort_unstable();
    }
    Ok(stage)
}

fn collect_front(
    sim: &mut Simulation<NoPlasticity>,
    lane: usize,
    width: usize,
    stage: &mut CarrierSet,
) {
    for event in sim.drain_event_log().into_events() {
        if let ObservationEvent::SpikeEmitted(spike) = event {
            let id = spike.neuron_id.0 as usize;
            if id < 3 * BANK {
                stage[id / BANK].push((spike.time.0, address(lane, id % BANK, width)));
            }
        }
    }
}

fn receiver_position(a: usize, width: usize) -> Position3D {
    let (x, y, _) = cell_coords(coarse(a, width));
    Position3D::new(x as f32 / SIDE as f32, y as f32 / SIDE as f32, 0.75)
}

fn center(group: usize, side: usize) -> (f32, f32) {
    let scale = side as f32;
    (
        0.18 + 0.66 * ((group % side) as f32 + 0.5) / scale,
        0.18 + 0.66 * ((group / side) as f32 + 0.5) / scale,
    )
}

fn connect(
    net: &mut Network,
    pre: usize,
    post: usize,
    weight: f32,
    dt: u64,
    plastic: bool,
) -> Result<()> {
    let id = SynapseId(net.synapse_count() as u64);
    net.add_synapse(Synapse::new(
        id,
        nid(pre),
        nid(post),
        Weight::new(weight)?,
        dt,
        plastic,
    )?)?;
    Ok(())
}

fn population(seed: u64, width: usize, shape: &Shape, mass: f32) -> Result<(Network, usize)> {
    let side = match shape.cells {
        24 => 2,
        96 => 4,
        384 => 8,
        _ => return Err("unsupported population size".into()),
    };
    if shape.coarse_degree == 0 || shape.coarse_degree > BANK {
        return Err("unsupported coarse degree".into());
    }
    let inputs = width * SIDE * PLANES;
    let lanes = width / SIDE;
    let groups = side * side;
    let mut net = Network::new();
    for a in 0..inputs {
        net.add_neuron(Neuron::new(
            nid(a),
            receiver_position(a, width),
            Polarity::Excitatory,
            None,
            config(1., 1050., 160, false),
            SimTime::ZERO,
        )?)?;
    }
    for g in 0..groups {
        let (x, y) = center(g, side);
        net.add_neuron(Neuron::new(
            nid(inputs + shape.cells + g),
            Position3D::new(x, y, 0.96),
            Polarity::Inhibitory,
            None,
            config(1., 1900., 650, false),
            SimTime::ZERO,
        )?)?;
        for j in 0..CLUSTER_SIZE {
            let v = g * CLUSTER_SIZE + j;
            let mut draw = Draw(seed ^ (v as u64) ^ 0x900e11);
            net.add_neuron(Neuron::new(
                nid(inputs + v),
                Position3D::new(x + (j as f32 - 2.5) * 0.035, y, 0.90),
                Polarity::Excitatory,
                None,
                config(draw.around(1., 0.09), draw.around(2850., 200.), 850, true),
                SimTime::ZERO,
            )?)?;
        }
    }
    for v in 0..shape.cells {
        let g = v / CLUSTER_SIZE;
        let group_x = g % side;
        let group_y = g / side;
        let (x, y) = center(g, side);
        let post = inputs + v;
        let target_pos = net.neuron(nid(post)).ok_or("missing target")?.position();
        let mut draw = Draw(seed ^ 0x61ea442 ^ (v as u64));
        let mut candidates = (0..BANK)
            .map(|p| {
                let (px, py, _) = cell_coords(p);
                let dx = px as f32 / SIDE as f32 - x;
                let dy = py as f32 / SIDE as f32 - y;
                let rand = draw.unit();
                let rank = if shape.local {
                    3. * (dx * dx + dy * dy) + 0.45 * rand
                } else {
                    rand
                };
                (rank, p)
            })
            .collect::<Vec<_>>();
        candidates.sort_unstable_by(|a, b| a.0.total_cmp(&b.0).then(a.1.cmp(&b.1)));
        let parents = candidates
            .into_iter()
            .take(shape.coarse_degree)
            .map(|(_, p)| (p, draw.around(1., 0.4), 95 + (250. * draw.unit()) as u64))
            .collect::<Vec<_>>();
        let total: f32 = parents.iter().map(|(_, w, _)| w).sum();
        for (p, w, dt) in parents {
            let n = if shape.matched_degree { 1 } else { lanes };
            let first = if shape.matched_degree {
                usize::from(draw.unit() >= 0.5) % lanes
            } else {
                0
            };
            for lane in first..first + n {
                let i = address(lane, p, width);
                let attenuation = try_distance_attenuation(
                    receiver_position(i, width).distance_to(target_pos),
                    DECAY_LENGTH,
                )?;
                let per_target_mass = mass * (shape.coarse_degree.min(48) as f32 / 48.);
                let weight = per_target_mass * w / (total * attenuation * n as f32);
                connect(&mut net, i, post, weight, dt, true)?;
            }
        }
        connect(&mut net, post, inputs + shape.cells + g, 1.13, 85, false)?;
        for (dx, dy) in [(0, 0), (1, 0), (0, 1), (1, 1)] {
            let h = ((group_y + dy) % side) * side + (group_x + dx) % side;
            connect(
                &mut net,
                inputs + shape.cells + h,
                post,
                if h == g { 0.20 } else { 0.43 },
                100,
                false,
            )?;
        }
    }
    let degree = shape.coarse_degree * if shape.matched_degree { 1 } else { lanes };
    Ok((net, degree))
}

fn runtime(net: Network, plastic: bool) -> Result<CapacitySim> {
    let rule = PairStdp::try_from_config(&LearningConfig {
        a_plus: 0.002,
        a_minus: 0.001,
        tau_plus_us: 1700.,
        tau_minus_us: 1700.,
        stdp_window_us: 2800,
        min_weight: 0.001,
        max_weight: 1.95,
        ..Default::default()
    })?;
    let mut sim = GraphBuilder::new(net, rule, RuntimeConfig::default(), DECAY_LENGTH).build()?;
    sim.set_learning_enabled(plastic);
    Ok(sim)
}

fn schedule_relay(sim: &mut CapacitySim, pulses: &[(u64, usize)]) -> Result<()> {
    for &(t, i) in pulses {
        sim.schedule_external_input(SimTime(t), nid(i), 1.125)?;
    }
    Ok(())
}

fn train_cortex(net: &Network, pulses: &Trace) -> Result<(Network, usize)> {
    let mut sim = runtime(net.clone(), true)?;
    for block in pulses.chunk_by(|a, b| a.0 / 24_000 == b.0 / 24_000) {
        schedule_relay(&mut sim, block)?;
        sim.run_until(SimTime(block.last().ok_or("missing block end")?.0))?;
        sim.drain_event_log();
    }
    sim.run()?;
    let (trained, _, _, _) = sim.into_parts();
    let mut changed = 0;
    let mut replay = net.clone();
    for edge in trained.synapses().filter(|e| e.is_plastic()) {
        let target = replay
            .synapse_mut(edge.id())
            .ok_or("missing snapshot contact")?;
        changed += usize::from(target.weight() != edge.weight());
        target.set_weight(edge.weight())?;
    }
    Ok((replay, changed))
}

fn read_cortex(
    reference: &CapacitySim,
    inputs: usize,
    cells: usize,
    pulses: &Trace,
    until: u64,
) -> Result<Trace> {
    let mut sim = reference.diagnostic_fork()?;
    schedule_relay(&mut sim, pulses)?;
    sim.run_until(SimTime(until))?;
    let mut replay = Trace::new();
    let mut cortical = Trace::new();
    for event in sim.drain_event_log().into_events() {
        if let ObservationEvent::SpikeEmitted(spike) = event {
            let v = spike.neuron_id.0 as usize;
            if v < inputs {
                replay.push((spike.time.0, v));
            } else if v < inputs + cells {
                cortical.push((spike.time.0, v - inputs));
            }
        }
    }
    replay.sort_unstable();
    cortical.sort_unstable();
    if &replay != pulses {
        return Err("replay did not preserve the timed relay spikes".into());
    }
    Ok(cortical)
}

#[derive(Serialize)]
struct Population {
    cells: usize,
    contacts: usize,
    projection: usize,
    stimulated_degree: usize,
    projected_mass: (f64, f64),
    wiring: u64,
}

fn inventory(net: &Network, shape: &Shape, inputs: usize, degree: usize) -> Result<Population> {
    let mut wiring = 0xcbf29ce484222325;
    let mut count = vec![0; shape.cells];
    let mut mass = vec![0.; shape.cells];
    for edge in net.synapses() {
        if !edge.is_enabled() || edge.weight().get() <= 0. {
            return Err("inactive contact".into());
        }
        for v in [edge.id().0, edge.pre().0, edge.post().0, edge.delay_us()] {
            hash(&mut wiring, v);
        }
        if edge.is_plastic() {
            let v = edge.post().0 as usize - inputs;
            count[v] += 1;
            mass[v] +=
                f64::from(edge.weight().get() * net.synaptic_attenuation(edge.id(), DECAY_LENGTH)?);
        }
    }
    if !count.iter().all(|n| *n == degree)
        || net.neuron_count() != inputs + shape.cells + shape.cells / CLUSTER_SIZE
        || net.synapse_count() != shape.cells * (degree + 5)
    {
        return Err("inconsistent experiment inventory".into());
    }
    Ok(Population {
        cells: net.neuron_count(),
        contacts: net.synapse_count(),
        projection: shape.cells * degree,
        stimulated_degree: degree,
        projected_mass: (
            mass.iter().copied().fold(f64::INFINITY, f64::min),
            mass.iter().copied().fold(0., f64::max),
        ),
        wiring,
    })
}

#[derive(Serialize)]
struct FrontMeasures {
    references: Vec<CarrierSet>,
    probes: Vec<CarrierSet>,
    train_spikes: [usize; 3],
    input_spikes: Vec<usize>,
    input_charge: Vec<f64>,
    probe_lengths: Vec<u64>,
}

#[derive(Serialize)]
struct Arm {
    name: &'static str,
    changed_weights: usize,
    inventory: Population,
    references: Vec<Trace>,
    probes: Vec<Trace>,
}

#[derive(Serialize)]
struct Configuration {
    shape: Shape,
    arms: Vec<Arm>,
}

#[derive(Serialize)]
pub struct Study {
    width: usize,
    mass_tenths: u16,
    training_period: u64,
    input_frames: usize,
    frontend: FrontMeasures,
    configurations: Vec<Configuration>,
}

pub fn capacity(
    seed: u64,
    width: usize,
    mass_tenths: u16,
    training_period: u64,
    train: &[Drive],
    references: &[Vec<Drive>],
    probes: &[Vec<Drive>],
    shapes: &[Shape],
    learn: bool,
) -> Result<Study> {
    let inputs = width * SIDE * PLANES;
    let trained = front(seed, width, training_period, train)?;
    let reference_responses = references
        .iter()
        .map(|f| front(seed, width, PROBE_PERIOD, f))
        .collect::<Result<Vec<_>>>()?;
    let probe_responses = probes
        .iter()
        .map(|f| front(seed, width, PROBE_PERIOD, f))
        .collect::<Result<Vec<_>>>()?;
    let mut configurations = Vec::new();
    for shape in shapes {
        let (initial, degree) = population(seed, width, shape, f32::from(mass_tenths) / 10.)?;
        let learned = if learn {
            Some(train_cortex(&initial, &trained[2])?)
        } else {
            None
        };
        let mut snapshots = vec![("frozen", initial, 0)];
        if let Some((net, changed)) = learned {
            snapshots.push(("plastic", net, changed));
        }
        let mut arms = Vec::new();
        for (name, net, changed_weights) in snapshots {
            let inventory = inventory(&net, shape, inputs, degree)?;
            let sim = runtime(net, false)?;
            let read = |episodes: &[Vec<Drive>], replies: &[CarrierSet]| {
                episodes
                    .iter()
                    .zip(replies)
                    .map(|(f, o)| {
                        read_cortex(
                            &sim,
                            inputs,
                            shape.cells,
                            &o[2],
                            f.len() as u64 * PROBE_PERIOD + TAIL,
                        )
                    })
                    .collect::<Result<Vec<_>>>()
            };
            arms.push(Arm {
                name,
                changed_weights,
                inventory,
                references: read(references, &reference_responses)?,
                probes: read(probes, &probe_responses)?,
            });
        }
        configurations.push(Configuration {
            shape: shape.clone(),
            arms,
        });
    }
    let physical = references.iter().chain(probes);
    Ok(Study {
        width,
        mass_tenths,
        training_period,
        input_frames: train.len(),
        frontend: FrontMeasures {
            references: reference_responses,
            probes: probe_responses,
            train_spikes: trained.each_ref().map(Vec::len),
            input_spikes: physical
                .clone()
                .map(|p| p.iter().map(Vec::len).sum())
                .collect(),
            input_charge: physical
                .map(|p| p.iter().flatten().map(|v| f64::from(v.2)).sum())
                .collect(),
            probe_lengths: probes
                .iter()
                .map(|f| f.len() as u64 * PROBE_PERIOD + TAIL)
                .collect(),
        },
        configurations,
    })
}
