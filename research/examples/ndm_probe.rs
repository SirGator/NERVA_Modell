//! Read-only assay for the simulation prefix of a trusted NDM0 v1 checkpoint.
//! The live process is never contacted. No response identity is needed here.
use nerva::{
    core::{NeuronId, SimTime},
    learning::PairStdp,
    runtime::{GeometryUpdate, ObservationEvent, Simulation},
};
use serde_json::json;
use std::{collections::BTreeSet, io::Read};

type Tissue = Simulation<PairStdp>;
type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;
const COPY: u64 = 249;
const OUTPUTS: u64 = 7;
const BODY: u64 = COPY - OUTPUTS;

fn read(data: &[u8]) -> Result<Tissue> {
    let bytes = data
        .strip_prefix(b"NDM0\x01")
        .ok_or("unsupported checkpoint")?;
    let (sum, payload) = bytes.split_at_checked(8).ok_or("truncated checkpoint")?;
    let digest = payload.iter().fold(0xcbf29ce484222325u64, |h, &v| {
        (h ^ u64::from(v)).wrapping_mul(0x100000001b3)
    });
    if sum != digest.to_le_bytes() {
        return Err("invalid checksum".into());
    }
    let (s, tail) = postcard::take_from_bytes::<Tissue>(payload)?;
    if tail.is_empty()
        || s.network().neuron_count() != 256
        || !s.current_time().0.is_multiple_of(100000)
    {
        return Err("unexpected model".into());
    }
    s.validate_checkpoint()?;
    Ok(s)
}

fn answer(s: &Tissue, root: Option<u64>, cut: Option<u64>) -> Result<BTreeSet<u64>> {
    let mut copy = s.diagnostic_fork()?;
    copy.set_learning_enabled(false);
    let at = s.current_time().0 + 1;
    if let Some(i) = cut {
        let mut g = GeometryUpdate::default();
        for &id in s.network().outgoing_synapse_ids(NeuronId(COPY + i)) {
            g.enabled.push((id, false));
        }
        if g.enabled.len() != 16 {
            return Err("wrong copy fan out".into());
        }
        copy.apply_geometry(s.current_time(), g)?;
    }
    if let Some(i) = root {
        copy.schedule_external_input(SimTime(at), NeuronId(COPY + i), 1.6)?;
    }
    copy.run_until(SimTime(at + 1500))?;
    let mut after = BTreeSet::new();
    for ev in copy.drain_event_log().into_events() {
        match ev {
            ObservationEvent::SpikeEmitted(e) if e.neuron_id.0 < BODY && e.time.0 == at + 1500 => {
                after.insert(e.neuron_id.0);
            }
            ObservationEvent::WeightChanged { .. } => return Err("diagnostic plasticity".into()),
            _ => {}
        }
    }
    Ok(after)
}

fn main() -> Result<()> {
    let mut bytes = vec![];
    std::io::stdin()
        .lock()
        .take(64 * 1024 * 1024 + 1)
        .read_to_end(&mut bytes)?;
    if bytes.len() > 64 * 1024 * 1024 {
        return Err("checkpoint too large".into());
    }
    let s = read(&bytes)?;
    let background = answer(&s, None, None)?;
    let mut motor = vec![];
    let mut cut = vec![];
    let mut sham = vec![];
    for i in 0..OUTPUTS {
        motor.push(&answer(&s, Some(i), None)? - &background);
        cut.push(&answer(&s, Some(i), Some(i))? - &background);
        sham.push(&answer(&s, Some(i), Some((i + 1) % OUTPUTS))? - &background);
    }
    serde_json::to_writer(
        std::io::stdout().lock(),
        &json!({"at":s.current_time().0,
        "motor":motor,"cut":cut,"sham":sham,"background":background,
        "edges":s.network().synapse_count(),"plastic":s.learning_enabled()}),
    )?;
    Ok(())
}
