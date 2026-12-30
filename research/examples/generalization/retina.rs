//! Temporal contrast followed by overlapping, translation-tied receptive fields.
//! All physical pixels participate. A long inactive horizontal interval separates
//! volleys in the sequential probe. Spatial ordering is a transduction prior.
use nerva::development::Burst;
use nerva_qemu::{Result, capture::Frame};
use std::path::PathBuf;

pub type Frames = [PathBuf; 2];

struct Event {
    x: usize,
    y: usize,
    on: bool,
}

pub struct Change {
    width: usize,
    height: usize,
    contrast: Vec<i16>,
    events: Vec<Event>,
}

impl Change {
    pub fn read(paths: &Frames) -> Result<Self> {
        Self::between(&Frame::read_ppm(&paths[0])?, &Frame::read_ppm(&paths[1])?)
    }

    fn between(before: &Frame, after: &Frame) -> Result<Self> {
        let (width, height) = (before.width(), before.height());
        if (width, height) != (after.width(), after.height()) {
            return Err("display changed dimensions".into());
        }
        let mut contrast = Vec::with_capacity(width * height);
        let (left, _) = before.rgb().as_chunks::<3>();
        let (right, _) = after.rgb().as_chunks::<3>();
        for (a, b) in left.iter().zip(right) {
            let mean = |p: &[u8]| (i16::from(p[0]) + i16::from(p[1]) + i16::from(p[2])) / 3;
            let delta = mean(b) - mean(a);
            contrast.push(delta);
        }
        Self::from_contrast(width, height, contrast)
    }

    /// Also used to project signed receptor spikes with exactly the same
    /// receptive fields and threshold as archived desktop recordings.
    pub(super) fn from_contrast(width: usize, height: usize, contrast: Vec<i16>) -> Result<Self> {
        if width == 0 || height == 0 || width.checked_mul(height) != Some(contrast.len()) {
            return Err("invalid contrast plane".into());
        }
        let mut events = Vec::new();
        for (i, &delta) in contrast.iter().enumerate() {
            if delta.unsigned_abs() > 255 {
                return Err("contrast outside one color channel".into());
            }
            if delta.unsigned_abs() >= 48 {
                events.push(Event {
                    x: i % width,
                    y: i / width,
                    on: delta > 0,
                });
            }
        }
        events.sort_unstable_by_key(|e| e.x);
        Ok(Self {
            width,
            height,
            contrast,
            events,
        })
    }

    // Center-surround coincidence at four distances. The bits indicate which
    // adjacent receptors crossed the same polarity threshold as the center.
    fn features(&self, events: &[Event], reverse: bool) -> Burst {
        let mut burst = Burst::new();
        for event in events {
            for r in 1..=4 {
                let mut address = u32::from(event.on ^ reverse) * 1024 + (r as u32 - 1) * 256;
                for (i, (dx, dy)) in [
                    (-r, -r),
                    (0, -r),
                    (r, -r),
                    (-r, 0),
                    (r, 0),
                    (-r, r),
                    (0, r),
                    (r, r),
                ]
                .into_iter()
                .enumerate()
                {
                    let x = event.x.wrapping_add_signed(dx);
                    let y = event.y.wrapping_add_signed(dy);
                    if x < self.width && y < self.height {
                        let d = self.contrast[y * self.width + x];
                        if d.abs() >= 48 && (d > 0) == event.on {
                            address += 1 << i;
                        }
                    }
                }
                let count = burst.entry(address).or_default();
                *count = count.saturating_add(1);
            }
        }
        burst
    }

    pub fn entire(&self, reverse: bool) -> Burst {
        self.features(&self.events, reverse)
    }

    pub fn volleys(&self) -> impl Iterator<Item = Burst> + '_ {
        self.events
            .chunk_by(|a, b| b.x - a.x <= 12)
            .map(|events| self.features(events, false))
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn relative_offsets_preserve_translation_and_temporal_reversal() {
        let frame = |spots: &[usize]| {
            let mut raw = vec![0; 40 * 3];
            for &x in spots {
                raw[3 * x..3 * x + 3].fill(200);
            }
            Frame::new(40, 1, raw).unwrap()
        };
        let empty = frame(&[]);
        let a = frame(&[0, 1, 21, 22]);
        let b = frame(&[4, 5, 25, 26]);
        let delta = Change::between(&empty, &a).unwrap();
        assert_eq!(delta.volleys().count(), 2);
        assert_eq!(
            delta.entire(true),
            Change::between(&b, &empty).unwrap().entire(false)
        );
        assert_eq!(Change::between(&a, &a).unwrap().volleys().count(), 0);
    }
}
