//! Read-only extraction of effect spike identities from acknowledged Baby-1 checkpoints.

use nerva::{core::NeuronId, learning::PairStdp, runtime::Simulation};
use serde::Deserialize;
use serde_json::json;
use std::io::Read;

type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;
const MAGIC: &[u8] = b"BABY1COPY\x01";
const MAX_FILE: u64 = 64 * 1024 * 1024;
const BANK: u64 = 384;
const FRONT: u64 = 1248;
const COPY: u64 = 1539;
const EFFECT: u64 = 1567;
const END: u64 = 1951;
const FRAME_US: u64 = 24_000;

#[allow(dead_code)]
#[derive(Deserialize)]
enum Controller {
    Joint,
    Frozen,
    Random,
}

#[allow(dead_code)]
#[derive(Deserialize)]
enum Policy {
    Off,
    Immediate,
    Delayed,
}

#[allow(dead_code)]
#[derive(Deserialize)]
struct Ticket {
    step: u64,
    action: usize,
    acknowledged: bool,
}

#[derive(Deserialize)]
struct Agent {
    mode: Controller,
    clock: u64,
    _random: u64,
    brain: Simulation<PairStdp>,
}

#[derive(Deserialize)]
struct State {
    engine: Agent,
    _policy: Policy,
    ticket: Option<Ticket>,
    first_copy_edge: usize,
}

fn read(path: &std::path::Path) -> Result<State> {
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
        .strip_prefix(MAGIC)
        .and_then(|b| b.split_at_checked(8))
        .ok_or("incompatible checkpoint")?;
    let actual = payload.iter().fold(0xcbf29ce484222325_u64, |h, &b| {
        (h ^ u64::from(b)).wrapping_mul(0x100000001b3)
    });
    if hash != actual.to_le_bytes() {
        return Err("checkpoint checksum".into());
    }
    let (state, rest) = postcard::take_from_bytes::<State>(payload)?;
    if !rest.is_empty()
        || state.engine.clock.checked_mul(FRAME_US) != Some(state.engine.brain.current_time().0)
        || state.engine.brain.network().neuron_count() != END as usize
        || state.engine.brain.network().synapse_count()
            != state.first_copy_edge + ((EFFECT - COPY) * BANK) as usize
        || state.engine.brain.learning_enabled() != matches!(state.engine.mode, Controller::Joint)
        || state
            .ticket
            .as_ref()
            .is_some_and(|t| t.action >= 7 || t.step != state.engine.clock)
    {
        return Err("invalid acknowledged checkpoint shape".into());
    }
    state.engine.brain.validate_checkpoint()?;
    Ok(state)
}

fn minimum_visual(brain: &Simulation<PairStdp>) -> Result<u64> {
    let (mut into_relay, mut into_receiver, mut into_effect) = (u64::MAX, u64::MAX, u64::MAX);
    for edge in brain.network().synapses() {
        let source = edge.pre().0;
        let target = edge.post().0;
        if (EFFECT..END).contains(&target) {
            if (2 * BANK..3 * BANK).contains(&source) {
                into_effect = into_effect.min(edge.delay_us());
            } else if !(COPY..EFFECT).contains(&source) {
                return Err("unexpected effect input".into());
            }
        }
        if source < BANK {
            if (BANK..2 * BANK).contains(&target) {
                into_relay = into_relay.min(edge.delay_us());
            } else if target < 3 * BANK || target >= FRONT {
                return Err("unexpected receptor path".into());
            }
        }
        if (BANK..2 * BANK).contains(&source) && (2 * BANK..3 * BANK).contains(&target) {
            into_receiver = into_receiver.min(edge.delay_us());
        }
        if source >= FRONT && target < FRONT {
            return Err("unexpected descending path to front tissue".into());
        }
    }
    if (into_relay, into_receiver, into_effect) != (630, 790, 550) {
        return Err("unexpected sensory delay profile".into());
    }
    Ok(250 + into_relay + into_receiver + into_effect)
}

fn main() -> Result<()> {
    let path = std::env::args_os().nth(1).ok_or("checkpoint required")?;
    let state = read(std::path::Path::new(&path))?;
    let brain = &state.engine.brain;
    let pending = (0..FRONT)
        .chain(COPY..END)
        .filter(|&id| brain.has_pending_neuron_event(NeuronId(id)))
        .count();
    let effects = (EFFECT..END)
        .map(|id| {
            let cell = brain
                .network()
                .neuron(NeuronId(id))
                .ok_or("missing effect neuron")?;
            Ok((cell.spike_count(), cell.last_spike().map(|t| t.0)))
        })
        .collect::<Result<Vec<_>>>()?;
    let ticket = state
        .ticket
        .as_ref()
        .map(|t| (t.step, t.action, t.acknowledged));
    serde_json::to_writer(
        std::io::stdout().lock(),
        &json!({
            "clock":state.engine.clock, "time_us": brain.current_time().0,
            "pending_relevant":pending, "minimum_fresh_rgb_us":minimum_visual(brain)?,
            "effect_first_id":EFFECT, "effects":effects, "ticket":ticket,
        }),
    )?;
    Ok(())
}
