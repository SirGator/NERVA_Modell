//! Learn an internal forecast projection by rehearsal. During exploration,
//! drive the next input by the first motor spike. No task IDs or programs.
use nerva::{
    config::{LearningConfig, NeuronConfig, RuntimeConfig},
    core::{Network, Neuron, NeuronId, Polarity, SimTime, Synapse, SynapseId},
    learning::PairStdp,
    math::Position3D,
    primitives::Weight,
    runtime::Simulation,
};
use serde::{Deserialize, Serialize};
use std::io::{self, BufRead, Write};

#[path = "motor/recurrence.rs"]
mod recurrence;

type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;
type Sim = Simulation<PairStdp>;
const OPS: usize = 8;
const ACTIONS: usize = 6;
const VALUES: usize = 16;
const BINS: usize = ACTIONS * VALUES;
const LINKS: usize = OPS * BINS;
const MOTORS: usize = OPS + BINS;
const GAP: u64 = 1_000_000;
const ROWS: usize = 12;
const PERIODS: usize = 6;
const PHASES: usize = PERIODS * (PERIODS + 1) / 2;

fn id(i: usize) -> NeuronId {
    NeuronId(i as u64)
}

fn cell(net: &mut Network, index: usize, threshold: f32) -> Result<()> {
    net.add_neuron(Neuron::new(
        id(index),
        Position3D::ORIGIN,
        Polarity::Excitatory,
        None,
        NeuronConfig {
            resting_potential: 0.0,
            reset_potential: 0.0,
            threshold,
            membrane_tau_us: 10_000.0,
            refractory_period_us: 500,
            ..Default::default()
        },
        SimTime::ZERO,
    )?)?;
    Ok(())
}

fn connect(
    net: &mut Network,
    from: usize,
    to: usize,
    w: f32,
    delay: u64,
    plastic: bool,
) -> Result<()> {
    net.add_synapse(Synapse::new(
        SynapseId(net.synapse_count() as u64),
        id(from),
        id(to),
        Weight::new(w)?,
        delay,
        plastic,
    )?)?;
    Ok(())
}

fn simulate(net: Network, plastic: bool) -> Result<Sim> {
    let stdp = PairStdp::new(&LearningConfig {
        enabled: plastic,
        a_plus: 0.2,
        a_minus: 0.0,
        stdp_window_us: 30,
        ..Default::default()
    });
    Ok(Simulation::new(
        net,
        stdp,
        RuntimeConfig::default(),
        1024.0,
    )?)
}

fn fired(sim: &Sim, index: usize, start: u64) -> Option<u64> {
    sim.network()
        .neuron(id(index))?
        .last_spike()?
        .as_micros()
        .checked_sub(start)
}

// Each operation neuron projects to all six sets of outcome neurons.
// Motor cells get one fixed afferent per outcome neuron, unless cut.
fn projection(weights: &[f32], plastic: bool, cut: bool) -> Result<Sim> {
    if weights.len() != LINKS || !weights.iter().all(|w| (0.0..=0.25).contains(w)) {
        return Err("invalid forecast projection".into());
    }
    let mut net = Network::new();
    for i in 0..MOTORS + ACTIONS {
        cell(
            &mut net,
            i,
            if i < OPS {
                1.0
            } else if i < MOTORS {
                0.1
            } else {
                0.85
            },
        )?;
    }
    for (i, &weight) in weights.iter().enumerate() {
        connect(&mut net, i / BINS, OPS + i % BINS, weight, 1, true)?;
    }
    if !cut {
        for bin in 0..BINS {
            connect(&mut net, OPS + bin, MOTORS + bin / VALUES, 0.1, 1, false)?;
        }
    }
    simulate(net, plastic)
}

type Table = [[usize; OPS]; ACTIONS];

fn rehearse(values: Table, frozen: bool) -> Result<Vec<f32>> {
    let mut sim = projection(&[0.001; LINKS], !frozen, true)?;
    for op in 0..OPS {
        let start = (op as u64 + 1) * GAP;
        sim.schedule_external_input(SimTime(start), id(op), 1.2)?;
        for (x, row) in values.iter().enumerate() {
            if row[op] >= VALUES {
                return Err("forecast exceeds sensor range".into());
            }
            sim.schedule_external_input(SimTime(start + 10), id(OPS + x * VALUES + row[op]), 1.2)?;
        }
    }
    sim.run_until(SimTime((OPS as u64 + 1) * GAP))?;
    Ok((0..LINKS)
        .map(|i| {
            sim.network()
                .synapse(SynapseId(i as u64))
                .expect("fixed projection")
                .weight()
                .get()
        })
        .collect())
}

#[derive(Serialize, Debug)]
struct Choice {
    action: usize,
    times: [u64; ACTIONS],
    bins: Vec<Vec<usize>>,
}

fn choose(sim: &mut Sim, active: &[usize], cap: usize, offsets: [u8; ACTIONS]) -> Result<Choice> {
    let mut sorted = offsets;
    sorted.sort();
    if active.is_empty()
        || active.iter().any(|&i| i >= OPS)
        || !matches!(cap, 0 | 2 | 8)
        || sorted != [0, 1, 2, 3, 4, 5]
    {
        return Err("invalid motor cues".into());
    }
    let start = sim.current_time().as_micros() + GAP;
    for &op in active {
        sim.schedule_external_input(SimTime(start), id(op), 1.2)?;
    }
    // Even eight distinct arrivals cannot fire a motor cell on their own.
    // The identical staircase of pulses has one sub-slot per motor.
    for (x, offset) in offsets.iter().enumerate() {
        for t in 0..=cap {
            let when = start + 10 + u64::from(*offset) + 6 * t as u64;
            let drive = if t == 0 { 0.9 - 0.1 * cap as f32 } else { 0.1 };
            sim.schedule_external_input(SimTime(when), id(MOTORS + x), drive)?;
        }
    }
    sim.run_until(SimTime(start + 70))?;
    sim.drain_event_log();
    let mut times = [0; ACTIONS];
    for (x, time) in times.iter_mut().enumerate() {
        *time = fired(sim, MOTORS + x, start).ok_or("missing motor spike")?;
    }
    let action = (0..ACTIONS).min_by_key(|&x| times[x]).unwrap();
    let bins = (0..ACTIONS)
        .map(|x| {
            (0..VALUES)
                .filter(|v| fired(sim, OPS + x * VALUES + v, start).is_some())
                .collect()
        })
        .collect();
    Ok(Choice {
        action,
        times,
        bins,
    })
}

// Inputs are spike identities returned by cycle_memory for each phase.
// Each OR cell contributes once to a period cell. A period cell must
// receive every phase before its operation gates can pass any spikes.
#[derive(Serialize, Debug)]
struct Support {
    periods: Vec<usize>,
    rows: Vec<Vec<usize>>,
}

fn support(spikes: &[Vec<usize>]) -> Result<Support> {
    if spikes.len() != PHASES {
        return Err("expected all phase readouts".into());
    }
    const OR: usize = PHASES * OPS;
    const AND: usize = OR + PHASES;
    const GATE: usize = AND + PERIODS;
    const OUT: usize = GATE + PHASES * OPS;
    let mut net = Network::new();
    for i in 0..OUT + ROWS * OPS {
        let threshold = match i {
            0..OR => 1.0,
            OR..AND => 0.05,
            AND..GATE => 0.1 * (i - AND) as f32 + 0.05,
            GATE..OUT => 0.15,
            _ => 0.05,
        };
        cell(&mut net, i, threshold)?;
    }
    let mut phase = 0;
    for p in 1..=PERIODS {
        let period = AND + p - 1;
        for residue in 0..p {
            connect(&mut net, OR + phase, period, 0.1, 1, false)?;
            for op in 0..OPS {
                let input = phase * OPS + op;
                connect(&mut net, input, OR + phase, 0.1, 1, false)?;
                connect(&mut net, input, GATE + input, 0.1, 3, false)?;
                connect(&mut net, period, GATE + input, 0.1, 1, false)?;
                for row in (residue..ROWS).step_by(p) {
                    connect(&mut net, GATE + input, OUT + row * OPS + op, 0.1, 1, false)?;
                }
            }
            phase += 1;
        }
    }
    let mut sim = simulate(net, false)?;
    for (phase, ops) in spikes.iter().enumerate() {
        for &op in ops {
            if op >= OPS {
                return Err("invalid operation index".into());
            }
            sim.schedule_external_input(SimTime(1), id(phase * OPS + op), 1.2)?;
        }
    }
    sim.run_until(SimTime(6))?;
    let periods = (1..=PERIODS)
        .filter(|p| fired(&sim, AND + p - 1, 1).is_some())
        .collect();
    let rows = (0..ROWS)
        .map(|row| {
            (0..OPS)
                .filter(|op| fired(&sim, OUT + row * OPS + op, 1).is_some())
                .collect()
        })
        .collect();
    Ok(Support { periods, rows })
}

#[derive(Deserialize)]
#[serde(tag = "request", rename_all = "snake_case", deny_unknown_fields)]
enum Request {
    Panel {
        values: Table,
        offsets: [u8; ACTIONS],
    },
    Rehearse {
        values: Table,
        frozen: bool,
    },
    Load {
        weights: Vec<Vec<f32>>,
    },
    Probe {
        start: usize,
        rows: Vec<Vec<usize>>,
        capacity: usize,
        offsets: [u8; ACTIONS],
        connected: bool,
    },
    Support {
        spikes: Vec<Vec<usize>>,
    },
    Choose {
        state: usize,
        active: Vec<usize>,
        capacity: usize,
        offsets: [u8; ACTIONS],
    },
}

fn main() -> Result<()> {
    let mut output = io::stdout().lock();
    let mut banks: Vec<[Sim; 2]> = Vec::new();
    let mut feedback = None;
    for line in io::stdin().lock().lines() {
        let answer = match serde_json::from_str::<Request>(&line?)? {
            Request::Panel { values, offsets } => {
                let w = rehearse(values, false)?;
                let mut sim = projection(&w, false, false)?;
                let candidates = (0..OPS).collect::<Vec<_>>();
                serde_json::to_value(choose(&mut sim, &candidates, OPS, offsets)?)?
            }
            Request::Rehearse { values, frozen } => {
                serde_json::to_value(rehearse(values, frozen)?)?
            }
            Request::Load { weights } => {
                if weights.len() != VALUES {
                    return Err("expected all contexts".into());
                }
                feedback = Some([
                    recurrence::build(&weights, false)?,
                    recurrence::build(&weights, true)?,
                ]);
                banks.clear();
                let mut tables = Vec::new();
                for bank in weights {
                    let mut sim = projection(&bank, false, false)?;
                    let mut table = [[0; OPS]; ACTIONS];
                    for op in 0..OPS {
                        let read = choose(&mut sim, &[op], 8, [0, 1, 2, 3, 4, 5])?;
                        for (x, bins) in read.bins.iter().enumerate() {
                            if bins.len() != 1 {
                                return Err("ambiguous individual forecast".into());
                            }
                            table[x][op] = bins[0];
                        }
                    }
                    tables.push(table);
                    banks.push([sim, projection(&bank, false, true)?]);
                }
                serde_json::to_value(tables)?
            }
            Request::Probe {
                start,
                rows,
                capacity,
                offsets,
                connected,
            } => {
                let sims = feedback.as_mut().ok_or("projection not loaded")?;
                serde_json::to_value(recurrence::probe(
                    &mut sims[usize::from(connected)],
                    start,
                    &rows,
                    capacity,
                    offsets,
                )?)?
            }
            Request::Support { spikes } => serde_json::to_value(support(&spikes)?)?,
            Request::Choose {
                state,
                active,
                capacity,
                offsets,
            } => {
                let bank = banks.get_mut(state).ok_or("missing forecast context")?;
                let sim = &mut bank[usize::from(capacity == 0)];
                serde_json::to_value(choose(sim, &active, capacity, offsets)?)?
            }
        };
        serde_json::to_writer(&mut output, &answer)?;
        writeln!(output)?;
        output.flush()?;
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::collections::BTreeSet;

    fn data() -> Table {
        std::array::from_fn(|x| std::array::from_fn(|op| (op % (x + 1) + x) % VALUES))
    }

    #[test]
    fn reloading_and_ablation() -> Result<()> {
        for frozen in [true, false] {
            let bank = rehearse(data(), frozen)?;
            let mut sim = projection(&bank, false, false)?;
            for op in 0..OPS {
                let read = choose(&mut sim, &[op], 8, [0, 1, 2, 3, 4, 5])?;
                for (x, hits) in read.bins.iter().enumerate() {
                    let expected = if frozen { vec![] } else { vec![data()[x][op]] };
                    assert_eq!(*hits, expected);
                }
            }
        }
        Ok(())
    }

    #[test]
    fn local_maximum_for_every_nonempty_input_mask() -> Result<()> {
        let bank = rehearse(data(), false)?;
        for cap in [8, 2, 0] {
            let mut sim = projection(&bank, false, cap == 0)?;
            for mask in 1..1 << OPS {
                let ops = (0..OPS)
                    .filter(|i| mask & (1 << i) != 0)
                    .collect::<Vec<_>>();
                let offsets = std::array::from_fn(|i| ((i + mask) % ACTIONS) as u8);
                let read = choose(&mut sim, &ops, cap, offsets)?;
                for (x, delay) in offsets.iter().enumerate() {
                    let expected = ops.iter().map(|&op| data()[x][op]).collect::<BTreeSet<_>>();
                    assert_eq!(read.bins[x], expected.iter().copied().collect::<Vec<_>>());
                    // Compare to CheckMotor.latency only after the spikes have fired.
                    assert_eq!(
                        read.times[x],
                        10 + u64::from(*delay) + 6 * cap.saturating_sub(expected.len()) as u64
                    );
                }
                assert_eq!(
                    read.action,
                    (0..ACTIONS)
                        .min_by_key(|&x| (cap.saturating_sub(read.bins[x].len()), offsets[x]))
                        .unwrap()
                );
            }
        }
        Ok(())
    }

    #[test]
    fn one_missing_phase_blocks_a_period_and_all_its_operations() -> Result<()> {
        let mut spikes = vec![vec![]; PHASES];
        spikes[1] = vec![1, 2];
        spikes[2] = vec![3];
        spikes[3] = vec![4];
        spikes[5] = vec![5];
        let first = support(&spikes)?;
        assert_eq!(first.periods, vec![2]);
        for (r, active) in first.rows.iter().enumerate() {
            assert_eq!(*active, if r % 2 == 0 { vec![1, 2] } else { vec![3] });
        }
        spikes[4] = vec![7];
        let second = support(&spikes)?;
        assert_eq!(second.periods, vec![2, 3]);
        assert_eq!(second.rows[0], vec![1, 2, 4]);
        assert_eq!(second.rows[1], vec![3, 7]);
        Ok(())
    }
}
