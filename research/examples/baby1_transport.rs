//! Replay only packet times, IDs and amplitudes in an existing frozen Baby-1-Copy cut.
use nerva::{
    core::{NeuronId, SimTime},
    learning::PairStdp,
    runtime::{ObservationEvent, Simulation},
};
use serde::Deserialize;
use serde_json::{Value, json};
use std::io::{BufRead, Read, Write};
use std::path::Path;

type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;
type Tissue = Simulation<PairStdp>;
type Packet = (u64, u64, f32);
const FRAME: u64 = 24000;
const SENSOR: u64 = 384;
const MAX_FILE: u64 = 64 * 1024 * 1024;

// Read-only wire mirror of the scope inspected by baby1_copy_state.rs.
#[derive(Deserialize)]
enum Mode {
    Joint,
    Frozen,
    Random,
}
#[derive(Deserialize)]
enum Policy {
    Off,
    Immediate,
    Delayed,
}
#[derive(Deserialize)]
struct Agent {
    mode: Mode,
    clock: u64,
    _random: u64,
    brain: Tissue,
}
#[derive(Deserialize)]
struct Snapshot {
    agent: Agent,
    policy: Policy,
    ticket: Option<(u64, usize, bool)>,
    first_copy_edge: usize,
}

fn read(path: &Path) -> Result<Tissue> {
    if !path.is_file() {
        return Err("regular checkpoint required".into());
    }
    let mut buffer = Vec::new();
    std::fs::File::open(path)?
        .take(MAX_FILE + 1)
        .read_to_end(&mut buffer)?;
    if buffer.len() as u64 > MAX_FILE {
        return Err("oversized checkpoint".into());
    }
    let (hash, payload) = buffer
        .strip_prefix(b"BABY1COPY\x01")
        .and_then(|b| b.split_at_checked(8))
        .ok_or("wrong checkpoint type")?;
    let actual = payload.iter().fold(0xcbf29ce484222325_u64, |h, b| {
        (h ^ u64::from(*b)).wrapping_mul(0x100000001b3)
    });
    if hash != actual.to_le_bytes() {
        return Err("checksum".into());
    }
    let (s, rest) = postcard::take_from_bytes::<Snapshot>(payload)?;
    let tissue = s.agent.brain;
    if !rest.is_empty()
        || !matches!(s.agent.mode, Mode::Frozen)
        || s.agent.clock != 1
        || !matches!(s.policy, Policy::Immediate)
        || s.ticket.is_some_and(|(t, a, ack)| t != 1 || a >= 7 || ack)
        || tissue.current_time() != SimTime(FRAME)
        || tissue.learning_enabled()
        || tissue.network().neuron_count() != 1951
        || tissue.network().synapse_count() != 38372
        || s.first_copy_edge + 28 * 384 != 38372
    {
        return Err("expected matching frozen first frame without acknowledgement".into());
    }
    tissue.validate_checkpoint()?;
    Ok(tissue)
}

fn valid(packets: &[Packet]) -> bool {
    packets.len() <= 768
        && packets
            .iter()
            .all(|&(t, i, w)| (1..=3000).contains(&t) && i < SENSOR && (w == 1.125 || w == 2.25))
}

fn probe(parent: &Tissue, packets: &[Packet]) -> Result<Value> {
    if !valid(packets) {
        return Err("wrong pulse protocol".into());
    }
    let mut tissue = parent.diagnostic_fork()?;
    tissue.set_dynamics_auditing(true);
    for &(t, cell, w) in packets {
        tissue.schedule_external_input(SimTime(FRAME + t), NeuronId(cell), w)?;
    }
    let end = SimTime(FRAME * 2);
    tissue.run_until(end)?;
    if tissue.current_time() != end {
        tissue.apply_geometry(end, Default::default())?;
    }
    let mut spikes = Vec::new();
    let mut states = Vec::new();
    for event in tissue.drain_event_log().into_events() {
        match event {
            ObservationEvent::SpikeEmitted(spike) => {
                if (1539..1567).contains(&spike.neuron_id.0) {
                    return Err("unexpected copy spike".into());
                }
                spikes.push((spike.time.0 - FRAME, spike.neuron_id.0));
            }
            ObservationEvent::NeuronIntegrated {
                target,
                time,
                potential_before,
                threshold,
                refractory_until,
                summed_input,
                spiked,
                ..
            } if [384, 768, 1567]
                .iter()
                .any(|base| [342, 344].iter().any(|address| target.0 == base + address)) =>
            {
                states.push((
                    time.0 - FRAME,
                    target.0,
                    summed_input,
                    potential_before,
                    threshold,
                    time >= refractory_until,
                    spiked,
                ));
            }
            ObservationEvent::WeightChanged { .. } => return Err("unexpected plasticity".into()),
            _ => {}
        }
    }
    Ok(json!({"spikes":spikes,"integration":states}))
}

fn main() -> Result<()> {
    let path = std::env::args_os()
        .nth(1)
        .ok_or("expected frozen checkpoint")?;
    let source = read(Path::new(&path))?;
    let mut out = std::io::stdout().lock();
    for line in std::io::stdin().lock().lines() {
        let packets: Vec<Packet> = serde_json::from_str(&line?)?;
        writeln!(out, "{}", probe(&source, &packets)?)?;
        out.flush()?;
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn rejects_internal_targets_and_extra_gain() {
        assert!(valid(&[(1175, 342, 1.125), (1248, 344, 1.125)]));
        assert!(valid(&[]));
        assert!(!valid(&[(1100, 384, 1.125)]));
        assert!(!valid(&[(1100, 342, 3.0)]));
    }
}
