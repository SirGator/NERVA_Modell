use crate::Result;
use serde::{Serialize, de::DeserializeOwned};
use std::{
    fs::{File, OpenOptions, hard_link, remove_file},
    io::{self, ErrorKind, Read, Write},
    os::unix::fs::OpenOptionsExt,
    path::{Path, PathBuf},
    sync::atomic::{AtomicU64, Ordering},
};

const MAGIC: &[u8] = b"NERVAAMOTOR\0\x02";
const HEADER: usize = MAGIC.len() + 16;
const MAX_FILE: usize = 64 * 1024 * 1024;
static NEXT_TEMP: AtomicU64 = AtomicU64::new(0);

fn checksum(payload: &[u8]) -> u64 {
    payload.iter().fold(0xcbf29ce484222325, |state, &byte| {
        (state ^ u64::from(byte)).wrapping_mul(0x100000001b3)
    })
}

pub(super) struct Stamp {
    pub(super) bytes: usize,
    pub(super) hash: String,
}

struct Bounded(Vec<u8>);

impl Write for Bounded {
    fn write(&mut self, data: &[u8]) -> io::Result<usize> {
        if data.len() > MAX_FILE - self.0.len() {
            return Err(io::Error::other("checkpoint exceeds 64 MiB"));
        }
        self.0.extend_from_slice(data);
        Ok(data.len())
    }

    fn flush(&mut self) -> io::Result<()> {
        Ok(())
    }
}

pub(super) fn write<T: Serialize>(path: &Path, record: &T) -> Result<Stamp> {
    let Bounded(mut bytes) = postcard::to_io(record, Bounded(vec![0; HEADER]))?;
    let len = (bytes.len() - HEADER) as u64;
    let sum = checksum(&bytes[HEADER..]);
    bytes[..MAGIC.len()].copy_from_slice(MAGIC);
    bytes[MAGIC.len()..MAGIC.len() + 8].copy_from_slice(&len.to_le_bytes());
    bytes[MAGIC.len() + 8..HEADER].copy_from_slice(&sum.to_le_bytes());
    publish(path, &bytes)?;
    Ok(Stamp {
        bytes: bytes.len(),
        hash: format!("{sum:016x}"),
    })
}

pub(super) fn read<T: DeserializeOwned>(path: &Path, expected_hash: &str) -> Result<(T, Stamp)> {
    let file = OpenOptions::new()
        .read(true)
        .custom_flags(libc::O_NONBLOCK | libc::O_NOFOLLOW)
        .open(path)?;
    let metadata = file.metadata()?;
    if !metadata.is_file() || metadata.len() > MAX_FILE as u64 {
        return Err("expected a regular checkpoint file of at most 64 MiB".into());
    }
    let mut bytes = Vec::with_capacity(metadata.len() as usize);
    file.take(MAX_FILE as u64 + 1).read_to_end(&mut bytes)?;
    if bytes.len() > MAX_FILE {
        return Err("checkpoint exceeds 64 MiB".into());
    }
    let checkpoint = bytes
        .strip_prefix(MAGIC)
        .ok_or("unsupported checkpoint version")?;
    let (header, payload) = checkpoint
        .split_at_checked(16)
        .ok_or("truncated checkpoint header")?;
    let len = u64::from_le_bytes(header[..8].try_into()?);
    let sum = u64::from_le_bytes(header[8..].try_into()?);
    if len != payload.len() as u64 || sum != checksum(payload) {
        return Err("checkpoint length or checksum mismatch".into());
    }
    let hash = format!("{sum:016x}");
    if expected_hash != hash {
        return Err("checkpoint does not match the caller's expected hash".into());
    }
    let (record, rest) = postcard::take_from_bytes(payload)?;
    if !rest.is_empty() {
        return Err("checkpoint contains trailing data".into());
    }
    Ok((
        record,
        Stamp {
            bytes: bytes.len(),
            hash,
        },
    ))
}

struct Staging(PathBuf);

impl Drop for Staging {
    fn drop(&mut self) {
        let _ = remove_file(&self.0);
    }
}

fn publish(path: &Path, bytes: &[u8]) -> Result<()> {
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
    let (staging, mut file) = loop {
        let id = NEXT_TEMP.fetch_add(1, Ordering::Relaxed);
        let candidate = parent.join(format!(".nerva-motor-{}-{id}.part", std::process::id()));
        match OpenOptions::new()
            .create_new(true)
            .write(true)
            .mode(0o600)
            .open(&candidate)
        {
            Ok(file) => break (Staging(candidate), file),
            Err(error) if error.kind() == ErrorKind::AlreadyExists => continue,
            Err(error) => return Err(error.into()),
        }
    };
    file.write_all(bytes)?;
    file.sync_all()?;
    hard_link(&staging.0, path)?;
    drop(staging);
    dir.sync_all()
        .map_err(|error| format!("checkpoint published but directory sync failed: {error}"))?;
    Ok(())
}
