use std::ffi::OsString;
use std::fs::{File, OpenOptions, hard_link, remove_file};
use std::io::{ErrorKind, Read, Write};
use std::os::unix::fs::OpenOptionsExt;
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicU64, Ordering};

use nerva::{learning::PlasticityRule, runtime::Simulation};
use serde::{Deserialize, Serialize, de::DeserializeOwned};

use crate::{
    Architecture, Control, Result,
    cohort::MagnitudeRelay,
    evidence::{self, Policy},
    graph::{Tissue, WINDOW_US},
};

const PAIR_MAGIC: &[u8] = b"NERVAFORECAST\0\x01";
const EVIDENCE_MAGIC: &[u8] = b"NERVAFORECAST\0\x02";
const MAX_BYTES: u64 = 128 * 1024 * 1024;
static NEXT_TEMP: AtomicU64 = AtomicU64::new(0);
type EvidenceTissue = Simulation<evidence::Rule>;

#[derive(Clone, Copy, Deserialize, Eq, PartialEq, Serialize)]
pub(crate) struct EvidenceMode {
    pub policy: Policy,
    pub relay: Option<MagnitudeRelay>,
}

#[derive(Default)]
pub(crate) struct Options {
    output: Option<PathBuf>,
    resume: Option<PathBuf>,
    expect_completed: Option<u64>,
    expect_hash: Option<String>,
}

impl Options {
    pub(crate) fn parse(args: impl IntoIterator<Item = OsString>) -> Result<Self> {
        let mut args = args.into_iter();
        let mut output = Self::default();
        while let Some(flag) = args.next() {
            let value = args.next().ok_or("checkpoint option requires a value")?;
            match flag.to_str() {
                Some("--checkpoint-out") if output.output.is_none() => {
                    output.output = Some(value.into())
                }
                Some("--resume") if output.resume.is_none() => output.resume = Some(value.into()),
                Some("--expect-completed") if output.expect_completed.is_none() => {
                    output.expect_completed =
                        Some(value.to_str().ok_or("invalid completed count")?.parse()?);
                }
                Some("--expect-hash") if output.expect_hash.is_none() => {
                    let hash = value.into_string().map_err(|_| "invalid checkpoint hash")?;
                    if hash.len() != 16 || !hash.bytes().all(|b| b.is_ascii_hexdigit()) {
                        return Err("checkpoint hash must have 16 hexadecimal digits".into());
                    }
                    output.expect_hash = Some(hash.to_ascii_lowercase());
                }
                _ => return Err("unsupported or repeated checkpoint option".into()),
            }
        }
        if output.resume.is_some() != output.expect_completed.is_some()
            || (output.expect_hash.is_some() && output.resume.is_none())
        {
            return Err(
                "resume requires --expect-completed; --expect-hash applies only to resume".into(),
            );
        }
        Ok(output)
    }

    pub(crate) fn writes_checkpoint(&self) -> bool {
        self.output.is_some()
    }

    pub(crate) fn start(
        &self,
        architecture: Architecture,
        control: Control,
        template: Tissue,
    ) -> Result<(u64, Tissue)> {
        let Some(path) = self.resume.as_ref() else {
            return Ok((0, template));
        };
        let (identity, tissue): (Identity, Tissue) =
            load(path, PAIR_MAGIC, self.expect_hash.as_deref())?;
        identity.validate_request(architecture, control, self.expect_completed)?;
        identity.validate_boundary(&tissue)?;
        validate_template(&tissue, &template, control)?;
        Ok((identity.completed, tissue))
    }

    pub(crate) fn start_evidence(
        &self,
        architecture: Architecture,
        control: Control,
        mode: EvidenceMode,
        template: EvidenceTissue,
    ) -> Result<(u64, EvidenceTissue)> {
        let Some(path) = self.resume.as_ref() else {
            return Ok((0, template));
        };
        let ((identity, saved_mode), tissue): ((Identity, EvidenceMode), EvidenceTissue) =
            load(path, EVIDENCE_MAGIC, self.expect_hash.as_deref())?;
        identity.validate_request(architecture, control, self.expect_completed)?;
        if saved_mode != mode {
            return Err("checkpoint evidence policy or magnitude relay mismatch".into());
        }
        identity.validate_evidence_boundary(&tissue)?;
        validate_graph(&tissue, &template, control)?;
        tissue
            .plasticity_rule()
            .validate_template(template.plasticity_rule())?;
        Ok((identity.completed, tissue))
    }

    pub(crate) fn snapshot(
        &self,
        architecture: Architecture,
        control: Control,
        completed: u64,
        tissue: &Tissue,
    ) -> Result<Option<Snapshot>> {
        self.output
            .as_ref()
            .map(|path| {
                let identity = Identity {
                    architecture,
                    control,
                    completed,
                    last_batch_us: tissue.current_time().0,
                };
                identity.validate_boundary(tissue)?;
                Snapshot::new(path.clone(), PAIR_MAGIC, identity, &(identity, tissue))
            })
            .transpose()
    }

    pub(crate) fn snapshot_evidence(
        &self,
        architecture: Architecture,
        control: Control,
        mode: EvidenceMode,
        completed: u64,
        tissue: &EvidenceTissue,
    ) -> Result<Option<Snapshot>> {
        self.output
            .as_ref()
            .map(|path| {
                let identity = Identity {
                    architecture,
                    control,
                    completed,
                    last_batch_us: tissue.current_time().0,
                };
                identity.validate_evidence_boundary(tissue)?;
                Snapshot::new(
                    path.clone(),
                    EVIDENCE_MAGIC,
                    identity,
                    &((identity, mode), tissue),
                )
            })
            .transpose()
    }
}

#[derive(Clone, Copy, Deserialize, Serialize)]
struct Identity {
    architecture: Architecture,
    control: Control,
    completed: u64,
    last_batch_us: u64,
}

impl Identity {
    fn validate_request(
        self,
        architecture: Architecture,
        control: Control,
        completed: Option<u64>,
    ) -> Result<()> {
        if self.architecture != architecture
            || self.control != control
            || Some(self.completed) != completed
        {
            return Err("checkpoint architecture, control or completed sequence mismatch".into());
        }
        Ok(())
    }

    fn validate_boundary(self, tissue: &Simulation<impl PlasticityRule>) -> Result<()> {
        tissue.validate_checkpoint()?;
        let end = self
            .completed
            .checked_mul(WINDOW_US)
            .ok_or("checkpoint time overflow")?;
        let latest = tissue.current_time().0;
        // Even a blank third image has the ordinary second-pair latch clock.
        let correct_window = if end == 0 {
            latest == 0
        } else {
            (end - WINDOW_US + 35_500..=end).contains(&latest)
        };
        if !correct_window
            || latest != self.last_batch_us
            || tissue.pending_event_count() != 0
            || !tissue.event_log().is_empty()
            || tissue.homeostasis_enabled()
            || tissue.learning_enabled() != self.control.learns()
        {
            return Err("checkpoint must have a completed empty episode boundary".into());
        }
        Ok(())
    }

    fn validate_evidence_boundary(self, tissue: &EvidenceTissue) -> Result<()> {
        self.validate_boundary(tissue)?;
        tissue.plasticity_rule().validate_state(
            self.completed,
            tissue.current_time(),
            tissue.learning_enabled(),
        )
    }
}

fn validate_template(saved: &Tissue, template: &Tissue, control: Control) -> Result<()> {
    validate_graph(saved, template, control)?;
    let mut rule = saved.plasticity_rule().clone();
    rule.clear_rule_state();
    if &rule != template.plasticity_rule() {
        return Err("checkpoint learning rule differs from the native configuration".into());
    }
    Ok(())
}

fn validate_graph<R: PlasticityRule>(
    saved: &Simulation<R>,
    template: &Simulation<R>,
    control: Control,
) -> Result<()> {
    let restored = saved.network();
    let expected = template.network();
    if restored.neuron_count() != expected.neuron_count()
        || restored.synapse_count() != expected.synapse_count()
    {
        return Err("checkpoint graph inventory differs from the native template".into());
    }
    for (a, b) in restored.neurons().zip(expected.neurons()) {
        if (a.id(), a.position(), a.polarity(), a.params())
            != (b.id(), b.position(), b.polarity(), b.params())
        {
            return Err("checkpoint neuron differs from the native template".into());
        }
    }
    for (a, b) in restored.synapses().zip(expected.synapses()) {
        if (
            a.id(),
            a.pre(),
            a.post(),
            a.delay_us(),
            a.is_enabled(),
            a.is_plastic(),
            a.short_term_config(),
        ) != (
            b.id(),
            b.pre(),
            b.post(),
            b.delay_us(),
            b.is_enabled(),
            b.is_plastic(),
            b.short_term_config(),
        ) {
            return Err("checkpoint contact differs from the native template".into());
        }
        if b.is_plastic() && control.learns() {
            if !(0. ..=1.).contains(&a.weight().get()) {
                return Err("checkpoint plastic weight outside its native bounds".into());
            }
        } else if a.weight() != b.weight() {
            return Err("checkpoint modified a fixed native connection".into());
        }
    }
    Ok(())
}

fn checksum(payload: &[u8]) -> u64 {
    payload.iter().fold(0xcbf29ce484222325, |h, &value| {
        (h ^ u64::from(value)).wrapping_mul(0x100000001b3)
    })
}

fn load<T: DeserializeOwned>(path: &Path, magic: &[u8], expect_hash: Option<&str>) -> Result<T> {
    let file = OpenOptions::new()
        .read(true)
        .custom_flags(libc::O_NONBLOCK | libc::O_NOFOLLOW)
        .open(path)?;
    let metadata = file.metadata()?;
    if !metadata.is_file() || metadata.len() > MAX_BYTES {
        return Err("expected a regular checkpoint file of at most 128 MiB".into());
    }
    let mut bytes = Vec::with_capacity(metadata.len() as usize);
    file.take(MAX_BYTES + 1).read_to_end(&mut bytes)?;
    if bytes.len() as u64 > MAX_BYTES {
        return Err("checkpoint exceeds 128 MiB".into());
    }
    let checkpoint = bytes
        .strip_prefix(magic)
        .ok_or("unsupported checkpoint version")?;
    let (header, payload) = checkpoint
        .split_at_checked(16)
        .ok_or("truncated checkpoint header")?;
    let len = u64::from_le_bytes(header[..8].try_into()?);
    let sum = u64::from_le_bytes(header[8..].try_into()?);
    if len != payload.len() as u64 || sum != checksum(payload) {
        return Err("checkpoint length or checksum mismatch".into());
    }
    if expect_hash.is_some_and(|want| want != format!("{sum:016x}")) {
        return Err("checkpoint does not match expected hash".into());
    }
    let (state, rest) = postcard::take_from_bytes(payload)?;
    if !rest.is_empty() {
        return Err("checkpoint contains trailing data".into());
    }
    Ok(state)
}

pub(crate) struct Snapshot {
    path: PathBuf,
    magic: &'static [u8],
    payload: Vec<u8>,
    identity: Identity,
    total: usize,
}

#[derive(Serialize)]
pub(crate) struct Receipt {
    completed: u64,
    last_batch_us: u64,
    bytes: usize,
    hash: String,
}

struct Temporary(PathBuf);

impl Drop for Temporary {
    fn drop(&mut self) {
        let _ = remove_file(&self.0);
    }
}

impl Snapshot {
    fn new(
        path: PathBuf,
        magic: &'static [u8],
        identity: Identity,
        state: &impl Serialize,
    ) -> Result<Self> {
        let payload = postcard::to_stdvec(state)?;
        let total = magic.len() + 16 + payload.len();
        if total as u64 > MAX_BYTES {
            return Err("checkpoint exceeds 128 MiB".into());
        }
        Ok(Self {
            path,
            magic,
            payload,
            identity,
            total,
        })
    }

    pub(crate) fn publish(self) -> Result<Receipt> {
        self.path
            .file_name()
            .ok_or("checkpoint destination must name a file")?;
        let parent = self
            .path
            .parent()
            .filter(|p| !p.as_os_str().is_empty())
            .unwrap_or(Path::new("."));
        let dir = File::open(parent)?;
        if !dir.metadata()?.is_dir() {
            return Err("checkpoint parent must be an existing directory".into());
        }
        let (temp, mut file) = loop {
            let id = NEXT_TEMP.fetch_add(1, Ordering::Relaxed);
            let staged = parent.join(format!(".nerva-forecast-{}-{id}.part", std::process::id()));
            match OpenOptions::new()
                .create_new(true)
                .write(true)
                .mode(0o600)
                .open(&staged)
            {
                Ok(file) => break (Temporary(staged), file),
                Err(error) if error.kind() == ErrorKind::AlreadyExists => continue,
                Err(error) => return Err(error.into()),
            }
        };
        let sum = checksum(&self.payload);
        file.write_all(self.magic)?;
        file.write_all(&(self.payload.len() as u64).to_le_bytes())?;
        file.write_all(&sum.to_le_bytes())?;
        file.write_all(&self.payload)?;
        file.sync_all()?;
        hard_link(&temp.0, &self.path)?;
        drop(temp);
        dir.sync_all()?;
        Ok(Receipt {
            completed: self.identity.completed,
            last_batch_us: self.identity.last_batch_us,
            bytes: self.total,
            hash: format!("{sum:016x}"),
        })
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use nerva::{config::RuntimeConfig, core::SynapseId, framework::GraphBuilder};

    #[test]
    fn rejects_fixed_contact_and_native_rule_modifications() -> Result<()> {
        let (_, template) = crate::graph::Graph::build()?;
        let mut rewired = template.diagnostic_fork()?;
        rewired.update_synapse(SynapseId(0), |edge| edge.set_delay_us(edge.delay_us() + 1))?;
        let wrong_contact = validate_template(&rewired, &template, Control::Intact).unwrap_err();
        assert!(
            wrong_contact
                .to_string()
                .contains("checkpoint contact differs")
        );
        drop(rewired);

        let rule = template
            .plasticity_rule()
            .clone()
            .with_learning_signal_gain(1.25)?;
        let modified = GraphBuilder::new(
            template.network().clone(),
            rule,
            RuntimeConfig::default(),
            5.,
        )
        .build()?;
        let wrong_rule = validate_template(&modified, &template, Control::Intact).unwrap_err();
        assert!(
            wrong_rule
                .to_string()
                .contains("checkpoint learning rule differs")
        );
        Ok(())
    }
}
