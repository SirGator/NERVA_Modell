//! Offline local files only. Keep the existing line format for all experiments.
//! The NERVA VM checkpoint envelope adds version, extent, CRC and no-clobber publication.
use crate::Result;
use nerva_vm::model::checkpoint;
use serde::{Serialize, de::DeserializeOwned};
use std::{ffi::OsString, path::PathBuf};

#[derive(Default)]
pub(super) struct Files {
    pub(super) load: Option<PathBuf>,
    pub(super) save: Option<PathBuf>,
}

impl Files {
    pub(super) fn parse(mut args: impl Iterator<Item = OsString>) -> Result<Self> {
        let mut files = Self::default();
        while let Some(flag) = args.next() {
            let slot = match flag.to_str() {
                Some("--load") => &mut files.load,
                Some("--save") => &mut files.save,
                _ => return Err("expected --load or --save with a local path".into()),
            };
            let path = args.next().ok_or("missing checkpoint path")?;
            if path.is_empty()
                || path == "--save"
                || path == "--load"
                || slot.replace(PathBuf::from(path)).is_some()
            {
                return Err("invalid or duplicate checkpoint option".into());
            }
        }
        Ok(files)
    }

    pub(super) fn read<T: DeserializeOwned>(&self, tag: [u8; 8]) -> Result<Option<T>> {
        let Some(path) = &self.load else {
            return Ok(None);
        };
        if !path.is_file() || path.metadata()?.len() > 64 * 1024 * 1024 {
            return Err("expected a local sensory checkpoint of at most 64 MiB".into());
        }
        Ok(Some(
            checkpoint::load(path, tag, 1).map_err(|e| e.to_string())?,
        ))
    }

    pub(super) fn write<T: Serialize + ?Sized>(&self, tag: [u8; 8], state: &T) -> Result<()> {
        if let Some(path) = &self.save {
            checkpoint::save(path, tag, 1, state).map_err(|e| e.to_string())?;
        }
        Ok(())
    }
}

#[cfg(test)]
pub(super) fn scratch(label: &str) -> PathBuf {
    std::env::temp_dir().join(format!(
        "nerva-organization-{}-{label}-{}.bin",
        std::process::id(),
        std::time::SystemTime::now()
            .duration_since(std::time::UNIX_EPOCH)
            .unwrap()
            .as_nanos()
    ))
}

#[cfg(test)]
#[test]
fn files_require_unambiguous_arguments_and_distinct_tags() -> Result<()> {
    for bad in [
        vec!["--save"],
        vec!["--load", ""],
        vec!["--load", "--save", "a"],
        vec!["--load", "a", "--load", "b"],
        vec!["--store", "bad"],
    ] {
        assert!(Files::parse(bad.into_iter().map(OsString::from)).is_err());
    }
    let path = scratch("state");
    let f = Files {
        load: Some(path.clone()),
        save: Some(path.clone()),
    };
    f.write(*b"NERVA-FG", &77u64)?;
    assert!(f.write(*b"NERVA-FG", &3u64).is_err());
    assert_eq!(f.read::<u64>(*b"NERVA-FG")?, Some(77));
    assert!(f.read::<u64>(*b"NERVA-TQ").is_err());
    let mut bytes = std::fs::read(&path)?;
    *bytes.last_mut().unwrap() ^= 1;
    std::fs::write(&path, bytes)?;
    assert!(f.read::<u64>(*b"NERVA-FG").is_err());
    std::fs::remove_file(path)?;
    Ok(())
}
