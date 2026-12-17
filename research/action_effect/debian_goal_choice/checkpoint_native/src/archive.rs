use std::fs::{File, OpenOptions, hard_link, remove_file};
use std::io::{ErrorKind, Read};
use std::os::unix::fs::OpenOptionsExt;
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicU64, Ordering};

const MAGIC: &[u8] = b"NERVATGOAL\0\x01";
const MAX_STATE: u64 = 64 * 1024 * 1024;
static NEXT_TEMP: AtomicU64 = AtomicU64::new(0);

#[derive(Clone, Debug, Deserialize, PartialEq, Eq, Serialize)]
#[serde(deny_unknown_fields)]
struct Binding {
    a: Vec<usize>,
    b: Vec<usize>,
}

impl Binding {
    fn groups(&self) -> MotorGroups {
        MotorGroups {
            a: self.a.clone(),
            b: self.b.clone(),
        }
    }

    fn matches(&self, groups: &MotorGroups) -> bool {
        self.a == groups.a && self.b == groups.b
    }
}

#[derive(Clone, Deserialize, Serialize)]
struct Identity {
    seed: u64,
    learning: bool,
    trace_enabled: bool,
    collapsed_delays: bool,
    binding: Binding,
    completed: u64,
    graph: u64,
    wiring: u64,
}

impl Identity {
    fn next_sequence(&self) -> Result<u64> {
        self.completed
            .checked_add(1)
            .ok_or("experience sequence exhausted".into())
    }

    fn validate_boundary(&self, sim: &Tissue) -> Result<()> {
        self.binding.groups().validate()?;
        sim.validate_checkpoint()?;
        if self.completed.checked_mul(FRAME) != Some(sim.current_time().0)
            || sim.pending_event_count() != 0
            || sim.learning_enabled() != self.learning
            || sim.homeostasis_enabled()
            || sim.network().neuron_count() != CELLS
            || sim.network().synapse_count() != 274_192
        {
            return Err("checkpoint does not match the timing host boundary".into());
        }
        Ok(())
    }

    fn validate_graph(&self, resume: &Tissue) -> Result<()> {
        self.validate_boundary(resume)?;
        let template = build(self.seed, self.collapsed_delays)?;
        let (_, _, graph, wiring) = inventory(&template);
        if (self.graph, self.wiring) != (graph, wiring) {
            return Err("checkpoint identity differs from the native template".into());
        }
        for (loaded, source) in resume.network().neurons().zip(template.network().neurons()) {
            if (
                loaded.id(),
                loaded.position(),
                loaded.polarity(),
                loaded.params(),
            ) != (
                source.id(),
                source.position(),
                source.polarity(),
                source.params(),
            ) {
                return Err("checkpoint cell differs from the native template".into());
            }
        }
        for (loaded, source) in resume
            .network()
            .synapses()
            .zip(template.network().synapses())
        {
            if (
                loaded.id(),
                loaded.pre(),
                loaded.post(),
                loaded.delay_us(),
                loaded.is_enabled(),
                loaded.is_plastic(),
                loaded.short_term_config(),
            ) != (
                source.id(),
                source.pre(),
                source.post(),
                source.delay_us(),
                source.is_enabled(),
                source.is_plastic(),
                source.short_term_config(),
            ) {
                return Err("checkpoint contact differs from the native template".into());
            }
            if source.is_plastic() && self.learning {
                if !(0. ..=0.75).contains(&loaded.weight().get()) {
                    return Err("checkpoint plastic weight outside its native bounds".into());
                }
            } else {
                let expected = if source.id().0 < MOTORS as u64 && !self.trace_enabled {
                    Weight::ZERO
                } else {
                    source.weight()
                };
                if loaded.weight() != expected {
                    return Err("checkpoint modified a fixed native connection".into());
                }
            }
        }
        Ok(())
    }
}

struct ReadCheckpoint {
    identity: Identity,
    sim: Tissue,
    bytes: u64,
    checkpoint_hash: String,
}

fn checksum(payload: &[u8]) -> u64 {
    payload.iter().fold(0xcbf29ce484222325, |h, &value| {
        (h ^ u64::from(value)).wrapping_mul(0x100000001b3)
    })
}

fn pack(identity: &Identity, sim: &Tissue) -> Result<(Vec<u8>, String)> {
    identity.validate_boundary(sim)?;
    let payload = postcard::to_stdvec(&(identity, sim))?;
    let len = payload.len() as u64;
    let sum = checksum(&payload);
    let mut bytes = Vec::with_capacity(MAGIC.len() + 16 + payload.len());
    bytes.extend_from_slice(MAGIC);
    bytes.extend_from_slice(&len.to_le_bytes());
    bytes.extend_from_slice(&sum.to_le_bytes());
    bytes.extend_from_slice(&payload);
    if bytes.len() as u64 > MAX_STATE {
        return Err("checkpoint exceeds the file size limit".into());
    }
    Ok((bytes, format!("{sum:016x}")))
}

fn load_checkpoint(path: &Path, expected_hash: Option<&str>) -> Result<ReadCheckpoint> {
    let file = OpenOptions::new()
        .read(true)
        .custom_flags(libc::O_NONBLOCK | libc::O_NOFOLLOW)
        .open(path)?;
    let metadata = file.metadata()?;
    if !metadata.is_file() || metadata.len() > MAX_STATE {
        return Err("expected a regular checkpoint file of at most 64 MiB".into());
    }
    let mut bytes = Vec::with_capacity(metadata.len() as usize);
    file.take(MAX_STATE + 1).read_to_end(&mut bytes)?;
    if bytes.len() as u64 > MAX_STATE {
        return Err("checkpoint exceeds the file size limit".into());
    }
    let checkpoint = bytes
        .strip_prefix(MAGIC)
        .ok_or("unsupported checkpoint version")?;
    let (header, payload) = checkpoint
        .split_at_checked(16)
        .ok_or("truncated checkpoint header")?;
    let declared_size = u64::from_le_bytes(header[..8].try_into()?);
    let declared_sum = u64::from_le_bytes(header[8..].try_into()?);
    let checkpoint_hash = format!("{declared_sum:016x}");
    if declared_size != payload.len() as u64 || declared_sum != checksum(payload) {
        return Err("checkpoint length or checksum mismatch".into());
    }
    if expected_hash.is_some_and(|want| want != checkpoint_hash) {
        return Err("checkpoint does not match the caller's expected hash".into());
    }
    let ((identity, sim), remainder) = postcard::take_from_bytes::<(Identity, Tissue)>(payload)?;
    if !remainder.is_empty() {
        return Err("checkpoint contains trailing data".into());
    }
    identity.validate_graph(&sim)?;
    Ok(ReadCheckpoint {
        identity,
        sim,
        bytes: bytes.len() as u64,
        checkpoint_hash,
    })
}

struct TemporaryLink(PathBuf);

impl Drop for TemporaryLink {
    fn drop(&mut self) {
        let _ = remove_file(&self.0);
    }
}

fn save_new(path: &Path, data: &[u8]) -> Result<()> {
    path.file_name()
        .ok_or("checkpoint destination needs a filename")?;
    let parent = path
        .parent()
        .filter(|p| !p.as_os_str().is_empty())
        .unwrap_or(Path::new("."));
    let dir = File::open(parent)?;
    if !dir.metadata()?.is_dir() {
        return Err("checkpoint parent is not a directory".into());
    }
    let (temp, mut file) = loop {
        let id = NEXT_TEMP.fetch_add(1, Ordering::Relaxed);
        let staged = parent.join(format!(
            ".nerva-checkpoint-{}-{id}.part",
            std::process::id()
        ));
        match OpenOptions::new()
            .create_new(true)
            .write(true)
            .mode(0o600)
            .open(&staged)
        {
            Ok(file) => break (TemporaryLink(staged), file),
            Err(error) if error.kind() == ErrorKind::AlreadyExists => continue,
            Err(error) => return Err(error.into()),
        }
    };
    file.write_all(data)?;
    file.sync_all()?;
    // Link a fully written file, atomically refusing any existing destination.
    hard_link(&temp.0, path)?;
    drop(temp);
    dir.sync_all()?;
    Ok(())
}
