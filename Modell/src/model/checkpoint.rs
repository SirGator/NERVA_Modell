//! Versioned CPU model state for local storage. No input replay, QMP handles,
//! VM data or observational logs. Raw Serde data is an implementation detail.

use super::{
    DesktopButtonRegulation, DesktopDirectionRegulation, KeyboardLayout, Model, ModelKind, Result,
    VisualExposure, hemispheres::Hemispheres,
};
use std::fs::{self, File, OpenOptions};
use std::io::{BufReader, BufWriter, Read, Seek, SeekFrom, Write};
use std::path::Path;
use std::sync::atomic::{AtomicU64, Ordering};

const MAGIC: &[u8; 8] = b"NERVA-VM";
// Bump on incompatible state, enum order, channel mapping or dynamics changes
// in any of nerva, nerva-qemu and nerva-vm. All header numbers are LE.
const VERSION: u32 = 1;
const REGULATED_VERSION: u32 = 2;
const EXPOSURE_VERSION: u32 = 3;
const BUTTON_REGULATION_VERSION: u32 = 4;
const HEMISPHERE_VERSION: u32 = 5;
type PartitionedModel = (
    Model,
    Hemispheres,
    Option<DesktopDirectionRegulation>,
    Option<DesktopButtonRegulation>,
    Option<VisualExposure>,
);
const HEADER: u64 = 8 + 4 + 8 + 4;

fn checksum(file: &mut File) -> Result<u32> {
    file.seek(SeekFrom::Start(HEADER))?;
    let mut crc = crc32fast::Hasher::new();
    let mut buffer = [0; 65536];
    loop {
        let n = file.read(&mut buffer)?;
        if n == 0 {
            return Ok(crc.finalize());
        }
        crc.update(&buffer[..n]);
    }
}

/// Atomically store a serializable research circuit in a new local file.
/// Allocate a distinct eight-byte magic for each circuit and bump its version
/// when state layout or semantics change. The visual model reserves NERVA-VM.
pub fn save<T: serde::Serialize + ?Sized>(
    path: impl AsRef<Path>,
    magic: [u8; 8],
    version: u32,
    state: &T,
) -> Result<()> {
    static ID: AtomicU64 = AtomicU64::new(0);
    let path = path.as_ref();
    let temp = path.with_file_name(format!(
        ".nerva-{}-{}.tmp",
        std::process::id(),
        ID.fetch_add(1, Ordering::Relaxed)
    ));
    let mut options = OpenOptions::new();
    #[cfg(unix)]
    {
        use std::os::unix::fs::OpenOptionsExt;
        options.mode(0o600);
    }
    let mut file = options
        .read(true)
        .write(true)
        .create_new(true)
        .open(&temp)?;
    let result = (|| -> Result<()> {
        file.seek(SeekFrom::Start(HEADER))?;
        postcard::to_io(state, BufWriter::new(&mut file))?.flush()?;
        let size = file.stream_position()? - HEADER;
        let crc = checksum(&mut file)?;
        file.rewind()?;
        file.write_all(&magic)?;
        file.write_all(&version.to_le_bytes())?;
        file.write_all(&size.to_le_bytes())?;
        file.write_all(&crc.to_le_bytes())?;
        file.sync_all()?;
        fs::hard_link(&temp, path)?;
        Ok(())
    })();
    let cleaned = fs::remove_file(temp);
    result?;
    cleaned?;
    #[cfg(unix)]
    File::open(
        path.parent()
            .filter(|p| !p.as_os_str().is_empty())
            .unwrap_or(Path::new(".")),
    )?
    .sync_all()?;
    Ok(())
}

/// Decode a trusted local circuit after checking its header, CRC and extent.
/// Validate the restored runtime and circuit before use. The stream decoder
/// supports owned state with individual strings up to 64 KiB.
pub fn load<T: serde::de::DeserializeOwned>(
    path: impl AsRef<Path>,
    expected_magic: [u8; 8],
    expected_version: u32,
) -> Result<T> {
    let mut file = File::open(path)?;
    let mut magic = [0; 8];
    let mut version = [0; 4];
    let mut length = [0; 8];
    let mut crc = [0; 4];
    file.read_exact(&mut magic)?;
    file.read_exact(&mut version)?;
    file.read_exact(&mut length)?;
    file.read_exact(&mut crc)?;
    if magic != expected_magic || u32::from_le_bytes(version) != expected_version {
        return Err("unsupported NERVA checkpoint format or version".into());
    }
    if file.metadata()?.len().checked_sub(HEADER) != Some(u64::from_le_bytes(length))
        || checksum(&mut file)? != u32::from_le_bytes(crc)
    {
        return Err("NERVA checkpoint length or checksum mismatch".into());
    }
    file.seek(SeekFrom::Start(HEADER))?;
    let mut reader = BufReader::new(file);
    let (state, _) = postcard::from_io::<T, _>((&mut reader, &mut [0; 65536]))?;
    if reader.read(&mut [0])? != 0 {
        return Err("unexpected bytes after NERVA model".into());
    }
    Ok(state)
}

impl Model {
    /// Save a new checkpoint after a successful observation or at startup.
    /// The target appears atomically and an existing file is never replaced.
    /// Use a directory on a local filesystem supporting hard links.
    pub fn save_checkpoint(&self, path: impl AsRef<Path>) -> Result<()> {
        if let Some(layout) = self.initial_hemispheres() {
            return save(
                path,
                *MAGIC,
                HEMISPHERE_VERSION,
                &(
                    self,
                    layout,
                    self.desktop_direction_regulation,
                    self.desktop_button_regulation,
                    self.visual_exposure,
                ),
            );
        }
        if let Some(buttons) = self.desktop_button_regulation {
            let direction = self
                .desktop_direction_regulation
                .ok_or("desktop button regulation requires separate direction regulation")?;
            return save(
                path,
                *MAGIC,
                BUTTON_REGULATION_VERSION,
                &(self, direction, self.visual_exposure, buttons),
            );
        }
        if let Some(exposure) = self.visual_exposure {
            return save(
                path,
                *MAGIC,
                EXPOSURE_VERSION,
                &(self, self.desktop_direction_regulation, exposure),
            );
        }
        match self.desktop_direction_regulation {
            Some(regulation) => save(path, *MAGIC, REGULATED_VERSION, &(self, regulation)),
            None => save(path, *MAGIC, VERSION, self),
        }
    }

    /// Restore a trusted local checkpoint from the same model version.
    /// CRC detects accidental corruption and provides no authentication.
    /// Reattach read-only observers and the corresponding VM separately.
    pub fn load_checkpoint(path: impl AsRef<Path>) -> Result<Self> {
        let path = path.as_ref();
        let mut file = File::open(path)?;
        file.seek(SeekFrom::Start(MAGIC.len() as u64))?;
        let mut version = [0; 4];
        file.read_exact(&mut version)?;
        let model: Self = match u32::from_le_bytes(version) {
            VERSION => load(path, *MAGIC, VERSION)?,
            REGULATED_VERSION => {
                let (mut model, regulation): (Self, DesktopDirectionRegulation) =
                    load(path, *MAGIC, REGULATED_VERSION)?;
                model.desktop_direction_regulation = Some(regulation);
                model
            }
            EXPOSURE_VERSION => {
                let (mut model, regulation, exposure): (
                    Self,
                    Option<DesktopDirectionRegulation>,
                    VisualExposure,
                ) = load(path, *MAGIC, EXPOSURE_VERSION)?;
                model.desktop_direction_regulation = regulation;
                model.visual_exposure = Some(exposure);
                model
            }
            BUTTON_REGULATION_VERSION => {
                let (mut model, direction, exposure, buttons): (
                    Self,
                    DesktopDirectionRegulation,
                    Option<VisualExposure>,
                    DesktopButtonRegulation,
                ) = load(path, *MAGIC, BUTTON_REGULATION_VERSION)?;
                model.desktop_direction_regulation = Some(direction);
                model.visual_exposure = exposure;
                model.desktop_button_regulation = Some(buttons);
                model
            }
            HEMISPHERE_VERSION => {
                let (mut model, layout, direction, buttons, exposure): PartitionedModel =
                    load(path, *MAGIC, HEMISPHERE_VERSION)?;
                // Never wire the starting layout over a developed graph.
                model.initial_hemispheres = Some(layout);
                model.desktop_direction_regulation = direction;
                model.desktop_button_regulation = buttons;
                model.visual_exposure = exposure;
                model
            }
            _ => return Err("unsupported NERVA checkpoint format or version".into()),
        };
        model.validate_checkpoint()?;
        Ok(model)
    }

    fn validate_checkpoint(&self) -> Result<()> {
        self.simulation.validate_checkpoint()?;
        let learning = self.simulation.plasticity_rule();
        if learning.metaplasticity_config().is_some() && learning.three_factor_config().is_some() {
            return Err("checkpoint combines metaplasticity and delayed learning".into());
        }
        let sensor = self.sensor_config();
        sensor.validate()?;
        if let Some(exposure) = self.visual_exposure {
            exposure.validate(sensor)?;
        }
        let cfg = &self.config;
        // Competition may be installed on a frozen graph and then combined
        // with resumed cellular maintenance. This is a valid runtime state.
        let mut construction = cfg.clone();
        if construction.synaptic_competition {
            construction.homeostasis = false;
        }
        construction.validate()?;
        let keys = cfg.keyboard.keys();
        let recurrent = cfg.kind == ModelKind::Recurrent;
        if let Some(layout) = self.initial_hemispheres() {
            if !recurrent || layout.bridges > cfg.core_fanout {
                return Err("incompatible initial hemisphere layout".into());
            }
            layout.validate_shape(cfg.processing_neurons)?;
        }
        if let Some(regulation) = self.desktop_direction_regulation {
            if cfg.keyboard != KeyboardLayout::Full {
                return Err("invalid desktop keyboard in checkpoint".into());
            }
            regulation.validate(&self.executed_keys)?;
        }
        if let Some(regulation) = self.desktop_button_regulation {
            if self.desktop_direction_regulation.is_none() {
                return Err("invalid desktop button regulation in checkpoint".into());
            }
            regulation.validate(&self.executed_keys)?;
        }
        if self.simulation.current_time().0 >= self.next_start
            || self.simulation.learning_enabled() != cfg.learning
            || self.simulation.homeostasis_enabled() != cfg.homeostasis
            || self.simulation.chemical_field().is_some() != cfg.neuromodulation
            || !self.sensory_gain.is_finite()
            || self.sensory_gain <= 0.0
            || self.sensory_root.root().channels.len() != sensor.channels()
            || self.motor_root.root().channels.len() != keys.len()
            || self.motor_neurons.len() != keys.len()
            || self.processing.len() != if recurrent { cfg.processing_neurons } else { 0 }
            || self.action_copies.len() != if recurrent { keys.len() } else { 0 }
            || self.executed_keys.iter().any(|key| !keys.contains(key))
        {
            return Err("inconsistent model clocks, configuration or channels".into());
        }
        let cells = self
            .processing
            .iter()
            .chain(&self.motor_neurons)
            .chain(&self.action_copies);
        if self.network().neuron_count() != sensor.channels() + cells.clone().count()
            || cells.enumerate().any(|(i, id)| {
                id.0 != (sensor.channels() + i) as u64 || self.network().neuron(*id).is_none()
            })
        {
            return Err("inconsistent population layout".into());
        }
        Ok(())
    }
}
