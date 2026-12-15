//! A line advances at most one frame. Saving and pausing do not advance time.
//! Local process boundary only. The caller owns the isolated guest.
use super::*;
use serde_json::json;
use std::fs::{File, OpenOptions};
use std::io::{BufRead, Read, Write};
use std::path::PathBuf;

const MAGIC: &[u8] = b"NDM0\x01";
pub(super) const MAX_STATE: u64 = 64 * 1024 * 1024;

#[derive(Deserialize)]
#[serde(untagged, deny_unknown_fields)]
pub(super) enum Request {
    Image {
        width: usize,
        height: usize,
        path: PathBuf,
    },
    Save {
        save: PathBuf,
    },
}

pub(super) fn regular(path: PathBuf, limit: u64) -> Result<Vec<u8>> {
    if !path.is_file() {
        return Err("regular input file required".into());
    }
    let mut buf = vec![];
    File::open(path)?.take(limit + 1).read_to_end(&mut buf)?;
    if buf.len() as u64 > limit {
        return Err("oversized input".into());
    }
    Ok(buf)
}

pub(super) fn digest(bytes: &[u8]) -> u64 {
    bytes.iter().fold(0xcbf29ce484222325, |h, &v| {
        (h ^ u64::from(v)).wrapping_mul(0x100000001b3)
    })
}

pub(super) fn encode(m: &Model) -> Result<Vec<u8>> {
    m.sim.validate_checkpoint()?;
    m.retina.validate()?;
    m.development.validate(&m.sim)?;
    let mut bytes = MAGIC.to_vec();
    let data = postcard::to_stdvec(m)?;
    bytes.extend(digest(&data).to_le_bytes());
    bytes.extend(data);
    Ok(bytes)
}

pub(super) fn decode(bytes: &[u8]) -> Result<Model> {
    let b = bytes
        .strip_prefix(MAGIC)
        .ok_or("wrong checkpoint version")?;
    let (sum, data) = b.split_at_checked(8).ok_or("incomplete checkpoint")?;
    if sum != digest(data).to_le_bytes() {
        return Err("checkpoint checksum".into());
    }
    let (m, tail) = postcard::take_from_bytes::<Model>(data)?;
    if !tail.is_empty()
        || m.step.checked_mul(STEP) != Some(m.sim.current_time().0)
        || m.pending.is_some_and(|p| p >= OUTPUTS)
        || m.sim.network().neuron_count() != N
        || m.sim.learning_enabled() != (m.arm != Arm::Frozen)
        || m.retina.previous.is_some() != (m.step > 0)
    {
        return Err("inconsistent organism clock or state".into());
    }
    m.sim.validate_checkpoint()?;
    m.retina.validate()?;
    m.development.validate(&m.sim)?;
    Ok(m)
}

pub(super) fn run(args: &[String]) -> Result<()> {
    let mut model = match args {
        [cmd, file] if cmd == "--resume" => decode(&regular(file.into(), MAX_STATE)?)?,
        [cmd, seed, family, rest @ ..] if cmd == "--stream" && rest.len() <= 1 => {
            let arm = match rest.first().map(String::as_str) {
                None | Some("joint") => Arm::Joint,
                Some("frozen") => Arm::Frozen,
                _ => return Err("unexpected live mode".into()),
            };
            Model::new(seed.parse()?, family.parse()?, arm)?
        }
        _ => return Err("use --stream SEED FAMILY [joint|frozen] or --resume FILE".into()),
    };
    let mut stdout = std::io::stdout().lock();
    for line in std::io::stdin().lock().lines() {
        let result = match serde_json::from_str::<Request>(&line?)? {
            Request::Save { save } => {
                let bytes = encode(&model)?;
                let mut file = OpenOptions::new().create_new(true).write(true).open(save)?;
                file.write_all(&bytes)?;
                file.sync_all()?;
                json!({"saved":true})
            }
            Request::Image {
                width,
                height,
                path,
            } => {
                let rgb = regular(path, Frame::bytes(width, height)? as u64)?;
                let tick = model.observe(Frame { width, height, rgb })?;
                json!({"step":model.step,"spikes":tick.spikes.len(),"changes":tick.changes,
                    "hash":digest(&postcard::to_stdvec(&tick.spikes)?),"active":tick.active,
                    "edges":model.sim.network().synapse_count(),"growth":tick.report.growth,
                    "stable":tick.report.stable,"limited":tick.report.limited,"pixels":tick.pixels,
                    "action":tick.action.map_or("wait",|x|LABELS[x])})
            }
        };
        writeln!(stdout, "{result}")?;
        stdout.flush()?;
    }
    Ok(())
}
