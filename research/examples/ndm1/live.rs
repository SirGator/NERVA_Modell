//! NDM1 v1 wraps a validated NDM0 v1 checkpoint plus the private motor traces.
use super::*;
use serde_json::json;
use std::io::{BufRead, Write};
use stream::{MAX_STATE, Request, digest, regular};

#[derive(Deserialize)]
#[serde(untagged, deny_unknown_fields)]
enum Command {
    Control { detach: bool },
    Data(Request),
}

const MAGIC: &[u8] = b"NDM1\x01";

pub(super) fn encode(agent: &Agent) -> Result<Vec<u8>> {
    let mut buffer = MAGIC.to_vec();
    let data = postcard::to_stdvec(&(stream::encode(&agent.tissue)?, &agent.state))?;
    buffer.extend(digest(&data).to_le_bytes());
    buffer.extend(data);
    Ok(buffer)
}

pub(super) fn decode(bytes: &[u8]) -> Result<Agent> {
    let (sum, data) = bytes
        .strip_prefix(MAGIC)
        .and_then(|b| b.split_at_checked(8))
        .ok_or("invalid NDM1 checkpoint")?;
    if sum != digest(data).to_le_bytes() {
        return Err("NDM1 checksum".into());
    }
    let ((prefix, state), tail) = postcard::take_from_bytes::<(Vec<u8>, Peripheral)>(data)?;
    let tissue = stream::decode(&prefix)?;
    let frozen = matches!(state.mode, Mode::Frozen | Mode::Random);
    if !tail.is_empty()
        || tissue.arm != if frozen { Arm::Frozen } else { Arm::Joint }
        || state.poles.iter().any(|b| {
            b.q.len() != BODY
                || !(0. ..=4.).contains(&b.fatigue)
                || !(0. ..=1.).contains(&b.residual_trace)
                || state.mode != Mode::Joint && b.residual_trace != 0.
                || b.q.iter().any(|x| {
                    !(0. ..=1.).contains(x)
                        || !matches!(state.mode, Mode::Joint | Mode::Short) && *x != 0.
                })
        })
    {
        return Err("invalid NDM1 local state".into());
    }
    Ok(Agent { tissue, state })
}

pub(super) fn run(args: &[String]) -> Result<()> {
    let mut a = match args {
        [cmd, file] if cmd == "--resume" => decode(&regular(file.into(), MAX_STATE)?)?,
        [cmd, seed, family, rest @ ..] if cmd == "--stream" && rest.len() <= 1 => {
            let mode = rest
                .first()
                .map_or(Ok(Mode::Joint), |s| serde_json::from_value(json!(s)))?;
            Agent::new(seed.parse()?, family.parse()?, mode)?
        }
        _ => return Err("use --stream SEED FAMILY [MODE] or --resume FILE".into()),
    };
    let mut out = std::io::stdout().lock();
    for line in std::io::stdin().lock().lines() {
        let reply = match serde_json::from_str::<Command>(&line?)? {
            Command::Control { detach: true } => {
                a.tissue.pending = None;
                json!({"detached":true})
            }
            Command::Control { detach: false } => return Err("invalid control".into()),
            Command::Data(Request::Save { save }) => {
                let bytes = encode(&a)?;
                let mut file = std::fs::OpenOptions::new()
                    .create_new(true)
                    .write(true)
                    .open(save)?;
                file.write_all(&bytes)?;
                file.sync_all()?;
                json!({"saved":true})
            }
            Command::Data(Request::Image {
                width,
                height,
                path,
            }) => {
                let rgb = regular(path, Frame::bytes(width, height)? as u64)?;
                let (t, r) = a.observe(Frame { width, height, rgb })?;
                json!({"step":a.tissue.step,"mode":a.state.mode,"response":r,
                    "spikes":t.spikes.len(),"changes":t.changes,"hash":digest(&postcard::to_stdvec(&t.spikes)?),
                    "active":t.active,"edges":a.tissue.sim.network().synapse_count(),"growth":t.report.growth,
                    "stable":t.report.stable,"limited":t.report.limited,"pixels":t.pixels,
                    "action":t.action.map_or("wait",|x|LABELS[x])})
            }
        };
        writeln!(out, "{reply}")?;
        out.flush()?;
    }
    Ok(())
}
