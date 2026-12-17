//! Degree-preserving local replacement between cortical ports and relay cells.

use nerva::{
    config::{LearningConfig, NeuronConfig, RuntimeConfig},
    core::{Network, Neuron, NeuronId, Polarity, SimTime, Synapse, SynapseId},
    framework::GraphBuilder,
    learning::PairStdp,
    math::Position3D,
    primitives::Weight,
    runtime::{ObservationEvent, Simulation},
};
use serde::Deserialize;
use serde_json::{Value, json};

type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;
type Tissue = Simulation<PairStdp>;
type Trace = Vec<(u64, usize)>;
const PORTS: usize = 96;
const RELAYS: usize = 120;
const CELLS: usize = PORTS + RELAYS;
const DEGREE: usize = 16;
const DELAY_US: u64 = 900;
const FRAME_US: u64 = 16_000;
const BLOCK: usize = 16;
const RADIUS: f32 = 0.60;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Job {
    seed: u64,
    exposure: Vec<Trace>,
    probes: Vec<Trace>,
}

struct Draw(u64);

impl Draw {
    fn next(&mut self) -> u64 {
        self.0 = self.0.wrapping_add(0x9e3779b97f4a7c15);
        let x = (self.0 ^ (self.0 >> 30)).wrapping_mul(0xbf58476d1ce4e5b9);
        let y = (x ^ (x >> 27)).wrapping_mul(0x94d049bb133111eb);
        y ^ (y >> 31)
    }

    fn bounded(&mut self, width: usize) -> usize {
        let w = width as u64;
        let ceiling = u64::MAX - u64::MAX % w;
        loop {
            let r = self.next();
            if r < ceiling {
                return (r % w) as usize;
            }
        }
    }

    fn coord(&mut self) -> f32 {
        (self.next() >> 40) as f32 * (0.50 / 16_777_216.)
    }

    fn point(&mut self) -> Position3D {
        Position3D::new(self.coord(), self.coord(), self.coord())
    }
}

fn edge(target: usize, slot: usize, source: usize) -> Result<Synapse> {
    Ok(Synapse::new(
        SynapseId((target * DEGREE + slot) as u64),
        NeuronId(source as u64),
        NeuronId((PORTS + target) as u64),
        Weight::new(0.60)?,
        DELAY_US,
        false,
    )?)
}

type Rows = Vec<Vec<usize>>;
type Eligibility = Vec<Vec<bool>>;

fn build(seed: u64) -> Result<(Tissue, Rows, Eligibility)> {
    let mut draw = Draw(seed);
    let mut points = (0..PORTS).map(|_| draw.point()).collect::<Vec<_>>();
    for _ in 0..RELAYS / 2 {
        let x = draw.coord();
        let y = draw.coord();
        let z = draw.coord();
        points.push(Position3D::new(x, y, z));
        points.push(Position3D::new(x + 0.01, y, z));
    }
    let mut network = Network::new();
    for (i, p) in points.iter().copied().enumerate() {
        let source = i < PORTS;
        network.add_neuron(Neuron::new(
            NeuronId(i as u64),
            p,
            Polarity::Excitatory,
            None,
            NeuronConfig {
                threshold: 1.,
                reset_potential: 0.,
                resting_potential: 0.,
                membrane_tau_us: if source { 1000. } else { 120. },
                refractory_period_us: if source { 30 } else { 6000 },
                ..Default::default()
            },
            SimTime::ZERO,
        )?)?;
    }
    let mut rows = Vec::new();
    let mut eligible = Vec::new();
    for target in 0..RELAYS {
        let allowed = points[..PORTS]
            .iter()
            .map(|&p| p.distance_to(points[PORTS + target]) <= RADIUS)
            .collect::<Vec<_>>();
        let mut sources = (0..PORTS).filter(|&i| allowed[i]).collect::<Vec<_>>();
        if sources.len() < DEGREE + 1 {
            return Err("insufficient nearby cortex ports".into());
        }
        for slot in 0..DEGREE {
            let choose = slot + draw.bounded(sources.len() - slot);
            sources.swap(slot, choose);
            network.add_synapse(edge(target, slot, sources[slot])?)?;
        }
        sources.truncate(DEGREE);
        rows.push(sources);
        eligible.push(allowed);
    }
    let config = LearningConfig {
        enabled: false,
        ..Default::default()
    };
    let mut sim = GraphBuilder::new(
        network,
        PairStdp::try_from_config(&config)?,
        RuntimeConfig::default(),
        5.,
    )
    .build()?;
    sim.freeze_learning();
    Ok((sim, rows, eligible))
}

fn advance(sim: &mut Tissue, pulse: &Trace) -> Result<(Trace, Trace)> {
    let origin = sim.current_time().0;
    for &(time, source) in pulse {
        if time >= 4000 || source >= PORTS {
            return Err("invalid visual pulse".into());
        }
        sim.schedule_external_input(SimTime(origin + time + 1), NeuronId(source as u64), 1.6)?;
    }
    sim.run_until(SimTime(origin + FRAME_US))?;
    let mut from = Vec::new();
    let mut to = Vec::new();
    for event in sim.drain_event_log().into_events() {
        if let ObservationEvent::SpikeEmitted(spike) = event {
            let t = spike.time.0 - origin;
            let i = spike.neuron_id.0 as usize;
            if i < PORTS {
                from.push((t, i));
            } else {
                to.push((t, i - PORTS));
            }
        }
    }
    Ok((from, to))
}

fn accumulate(evidence: &mut [Vec<u16>], local: &Eligibility, from: &Trace, to: &Trace) {
    let mut hits = vec![vec![false; PORTS]; RELAYS];
    for &(post, target) in to {
        for &(pre, source) in from {
            if local[target][source]
                && post
                    .checked_sub(pre + DELAY_US)
                    .is_some_and(|age| age <= 300)
            {
                hits[target][source] = true;
            }
        }
    }
    for (row, matches) in evidence.iter_mut().zip(hits) {
        for (total, hit) in row.iter_mut().zip(matches) {
            *total += u16::from(hit);
        }
    }
}

fn options(rows: &Rows, eligible: &Eligibility, left: usize) -> Vec<(usize, usize)> {
    let right = left + 1;
    let mut out = Vec::new();
    for (a, &x) in rows[left].iter().enumerate() {
        for (b, &y) in rows[right].iter().enumerate() {
            if x != y
                && eligible[left][y]
                && eligible[right][x]
                && !rows[left].contains(&y)
                && !rows[right].contains(&x)
            {
                out.push((a, b));
            }
        }
    }
    out
}

fn switch(sim: &mut Tissue, rows: &mut Rows, left: usize, a: usize, b: usize) -> Result<()> {
    let right = left + 1;
    let (x, y) = (rows[left][a], rows[right][b]);
    let first = SynapseId((left * DEGREE + a) as u64);
    let second = SynapseId((right * DEGREE + b) as u64);
    if sim.has_pending_arrival(first) || sim.has_pending_arrival(second) {
        return Err("development boundary has pending arrivals".into());
    }
    let mut copy = sim.diagnostic_fork()?;
    copy.remove_synapse(first)?;
    copy.remove_synapse(second)?;
    copy.add_synapse(edge(left, a, y)?)?;
    copy.add_synapse(edge(right, b, x)?)?;
    *sim = copy;
    rows[left][a] = y;
    rows[right][b] = x;
    Ok(())
}

#[derive(Clone, Copy)]
enum Arm {
    Adaptive,
    Fixed,
    Random,
}

type Swaps = Vec<(usize, usize)>;

fn history(job: &Job, arm: Arm, matched: &[(usize, usize)]) -> Result<(Value, Swaps)> {
    let (mut sim, mut rows, eligible) = build(job.seed)?;
    let initial = rows.clone();
    let mut random = Draw(job.seed ^ 0x9e573f);
    let mut evidence = vec![vec![0; PORTS]; RELAYS];
    let mut changes = Vec::new();
    let mut schedule = Vec::new();
    for (index, wave) in job.exposure.iter().enumerate() {
        let (source, target) = advance(&mut sim, wave)?;
        accumulate(&mut evidence, &eligible, &source, &target);
        if (index + 1) % BLOCK != 0 {
            continue;
        }
        let block = (index + 1) / BLOCK;
        for left in (0..RELAYS).step_by(2) {
            let right = left + 1;
            let action = match arm {
                Arm::Fixed => None,
                Arm::Random => {
                    if matched.contains(&(block, left)) {
                        let pool = options(&rows, &eligible, left);
                        if pool.is_empty() {
                            return Err("no budget-matched random swap".into());
                        }
                        Some(pool[random.bounded(pool.len())])
                    } else {
                        None
                    }
                }
                Arm::Adaptive => options(&rows, &eligible, left)
                    .into_iter()
                    .filter_map(|(a, b)| {
                        let (x, y) = (rows[left][a], rows[right][b]);
                        let (old_l, new_l) = (evidence[left][x], evidence[left][y]);
                        let (old_r, new_r) = (evidence[right][y], evidence[right][x]);
                        if new_l >= 3 && new_r >= 3 && new_l > old_l && new_r > old_r {
                            Some((new_l + new_r - old_l - old_r, (a, b)))
                        } else {
                            None
                        }
                    })
                    .max_by_key(|(score, _)| *score)
                    .map(|(_, slots)| slots),
            };
            if let Some((a, b)) = action {
                let (x, y) = (rows[left][a], rows[right][b]);
                changes.push(json!([
                    block,
                    left,
                    a,
                    b,
                    x,
                    y,
                    evidence[left][x],
                    evidence[left][y],
                    evidence[right][y],
                    evidence[right][x]
                ]));
                switch(&mut sim, &mut rows, left, a, b)?;
                schedule.push((block, left));
            }
        }
        evidence.iter_mut().for_each(|row| row.fill(0));
    }
    let measured = endpoints(&sim)?;
    if measured != rows || degrees(&rows) != degrees(&initial) {
        return Err("individual degrees changed".into());
    }
    let mut probes = Vec::new();
    for wave in &job.probes {
        let mut probe = sim.diagnostic_fork()?;
        let (_, reply) = advance(&mut probe, wave)?;
        if endpoints(&probe)? != rows {
            return Err("probe rewired".into());
        }
        probes.push(reply);
    }
    Ok((
        json!({"initial":initial,"final":rows,"probes":probes,"swaps":changes}),
        schedule,
    ))
}

fn endpoints(sim: &Tissue) -> Result<Rows> {
    let mut rows = vec![vec![0; DEGREE]; RELAYS];
    if sim.network().neurons().count() != CELLS
        || sim.network().synapses().count() != RELAYS * DEGREE
    {
        return Err("development size changed".into());
    }
    for edge in sim.network().synapses() {
        let k = edge.id().0 as usize;
        let (target, slot) = (k / DEGREE, k % DEGREE);
        if edge.post().0 as usize != PORTS + target
            || edge.pre().0 >= PORTS as u64
            || !edge.is_enabled()
            || edge.delay_us() != DELAY_US
            || edge.weight().get() != 0.60
        {
            return Err("slot parameters changed".into());
        }
        rows[target][slot] = edge.pre().0 as usize;
    }
    Ok(rows)
}

fn degrees(rows: &Rows) -> [usize; PORTS] {
    let mut degree = [0; PORTS];
    for &source in rows.iter().flatten() {
        degree[source] += 1;
    }
    degree
}

fn run(job: Job) -> Result<Value> {
    let (adapted, schedule) = history(&job, Arm::Adaptive, &[])?;
    let (fixed, _) = history(&job, Arm::Fixed, &[])?;
    let (random, matched) = history(&job, Arm::Random, &schedule)?;
    if schedule != matched {
        return Err("random arm replacement count changed".into());
    }
    Ok(
        json!({"cells": CELLS, "contacts": RELAYS * DEGREE,"adaptive":adapted,"fixed":fixed,"random":random}),
    )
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
    fn native_pair_swap_keeps_every_degree_and_slot() -> Result<()> {
        let (mut sim, mut rows, eligible) = build(100)?;
        let before = degrees(&rows);
        let slots = options(&rows, &eligible, 0);
        let (a, b) = slots[0];
        let (first, second) = (rows[0][a], rows[1][b]);
        switch(&mut sim, &mut rows, 0, a, b)?;
        assert_eq!((rows[0][a], rows[1][b]), (second, first));
        assert_eq!(degrees(&rows), before);
        assert_eq!(endpoints(&sim)?, rows);
        Ok(())
    }
}
