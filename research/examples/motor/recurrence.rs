//! Each fired prediction travels back to a state cell after one clock period.
//! Read a single motor spike and its chain of incoming state activations.
use super::*;
use nerva::runtime::ObservationEvent;

const GATE: usize = VALUES;
const BIN: usize = GATE + VALUES * OPS;
const MOTOR: usize = BIN + VALUES * BINS;
const END: usize = MOTOR + VALUES * ACTIONS;

pub(super) fn build(weights: &[Vec<f32>], connected: bool) -> Result<Sim> {
    let mut net = Network::new();
    if weights.len() != VALUES || weights.iter().any(|w| w.len() != LINKS) {
        return Err("invalid forecast bank".into());
    }
    for i in 0..END {
        let threshold = match i {
            0..GATE => 0.05,
            GATE..BIN => 0.15,
            BIN..MOTOR => 0.1,
            _ => 0.85,
        };
        cell(&mut net, i, threshold)?;
    }
    for (state, bank) in weights.iter().enumerate() {
        for op in 0..OPS {
            let gate = GATE + state * OPS + op;
            connect(&mut net, state, gate, 0.1, 1, false)?;
            for bin in 0..BINS {
                connect(
                    &mut net,
                    gate,
                    BIN + state * BINS + bin,
                    bank[op * BINS + bin],
                    1,
                    false,
                )?;
            }
        }
        for bin in 0..BINS {
            let unit = BIN + state * BINS + bin;
            connect(
                &mut net,
                unit,
                MOTOR + state * ACTIONS + bin / VALUES,
                0.1,
                1,
                false,
            )?;
            if connected {
                connect(&mut net, unit, bin % VALUES, 0.1, GAP - 2, false)?;
            }
        }
    }
    simulate(net, false)
}

#[derive(Serialize, Debug)]
pub(super) struct Probe {
    inputs: Vec<usize>,
    prior: Option<usize>,
    states: Vec<u16>,
    spikes: usize,
    latency: Option<u64>,
}

pub(super) fn probe(
    sim: &mut Sim,
    start: usize,
    rows: &[Vec<usize>],
    capacity: usize,
    offsets: [u8; ACTIONS],
) -> Result<Probe> {
    let mut sorted = offsets;
    sorted.sort();
    if start >= VALUES
        || rows.len() != ROWS
        || !(2..=8).contains(&capacity)
        || sorted != [0, 1, 2, 3, 4, 5]
    {
        return Err("invalid planning cues".into());
    }
    let mut report = Probe {
        inputs: vec![],
        prior: None,
        states: vec![],
        spikes: 0,
        latency: None,
    };
    let mut origins = Vec::new();
    let first = sim.current_time().as_micros() + GAP;
    sim.schedule_external_input(SimTime(first), id(start), 0.1)?;
    for (time, ops) in rows.iter().enumerate() {
        let now = first + time as u64 * GAP;
        for s in 0..VALUES {
            for (i, &op) in ops.iter().enumerate() {
                if op >= OPS || ops[..i].contains(&op) {
                    return Err("bad gate input".into());
                }
                sim.schedule_external_input(SimTime(now + 1), id(GATE + s * OPS + op), 0.1)?;
            }
            for (x, offset) in offsets.iter().enumerate() {
                // Withhold the final two pulses. Zero or one prediction
                // leaves this motor below threshold even after the ramp.
                for t in 0..=(capacity - 2) {
                    let when = now + 10 + u64::from(*offset) + 6 * t as u64;
                    let drive = if t == 0 {
                        0.9 - 0.1 * capacity as f32
                    } else {
                        0.1
                    };
                    sim.schedule_external_input(SimTime(when), id(MOTOR + s * ACTIONS + x), drive)?;
                }
            }
        }
        report.spikes += sim.run_until(SimTime(now + 70))?.spikes_emitted;
        let mut incoming = [None; VALUES];
        let log = sim.drain_event_log();
        for event in log.events() {
            if let ObservationEvent::SynapticArrival { target, source, .. } = event {
                let v = target.0 as usize;
                if v < VALUES {
                    let bin = source.0 as usize - BIN;
                    incoming[v].get_or_insert((bin / BINS, (bin % BINS) / VALUES));
                }
            }
        }
        if time > 0 {
            origins.push(incoming);
        }
        let mask = (0..VALUES)
            .filter(|&s| fired(sim, s, now).is_some())
            .fold(0u16, |m, s| m | (1 << s));
        report.states.push(mask);
        let winner = (MOTOR..END)
            .filter_map(|cell| fired(sim, cell, now).map(|delay| (delay, cell - MOTOR)))
            .min();
        if let Some((delay, winner)) = winner {
            let mut s = winner / ACTIONS;
            report.prior = Some(s);
            report.latency = Some(delay);
            report.inputs.push(winner % ACTIONS);
            for layer in origins.iter().rev() {
                let (parent, action) = layer[s].ok_or("state missing its synaptic origin")?;
                report.inputs.push(action);
                s = parent;
            }
            if s != start {
                return Err("broken state trace".into());
            }
            report.inputs.reverse();
            break;
        }
        if mask == 0 {
            break;
        }
    }
    // Drain recurrent arrivals without further phase input. State cells
    // alone cannot open a gate for another transition.
    report.spikes += sim
        .run_until(SimTime(sim.current_time().as_micros() + GAP + 3))?
        .spikes_emitted;
    sim.drain_event_log();
    Ok(report)
}

#[test]
fn recover_a_probe_three_transitions_beyond_the_start() -> Result<()> {
    // All operations load the input except op 1, which can disagree
    // with op 0 at state 3, input 4. No program is presented to the net.
    let mut weights = vec![];
    for s in 0..VALUES {
        let mut table = std::array::from_fn(|x| [x; OPS]);
        if s == 3 {
            table[4][1] = 9;
        }
        weights.push(rehearse(table, false)?);
    }
    let mut rows = vec![vec![0]; ROWS];
    rows[3].push(1);
    let mut sim = build(&weights, true)?;
    for cap in [8, 2, 3, 4, 5, 6, 7, 8] {
        let read = probe(&mut sim, 2, &rows, cap, [0, 1, 2, 3, 4, 5])?;
        assert_eq!(read.states, [4, 63, 63, 63]);
        assert_eq!(read.inputs.len(), 4);
        assert_eq!(&read.inputs[2..], [3, 4]);
        assert_eq!(read.prior, Some(3));
        assert_eq!(read.latency, Some((14 + 6 * (cap - 2)) as u64));
    }
    let disconnected = probe(
        &mut build(&weights, false)?,
        2,
        &rows,
        8,
        [0, 1, 2, 3, 4, 5],
    )?;
    assert_eq!(disconnected.states, [4, 0]);
    assert!(disconnected.inputs.is_empty());
    let silent = probe(&mut sim, 2, &vec![vec![0]; ROWS], 8, [0, 1, 2, 3, 4, 5])?;
    assert!(silent.inputs.is_empty());
    assert_eq!(silent.states.len(), ROWS);
    Ok(())
}
