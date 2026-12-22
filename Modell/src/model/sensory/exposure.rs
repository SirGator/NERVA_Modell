//! Bounded brightness adaptation on the receptor grid, before spike generation.

use super::{ChannelRate, Result, SensorConfig, SensorEncoder, SensorMode, SpikeCoding};

const TILES: usize = 4;
const EXPOSURE_FIELDS: usize = TILES * TILES;
const DECAY_US: f32 = 60_000_000.0;
const MAX_GAIN: f32 = 2.0;
const MIN_LEVEL_FRACTION: f32 = 0.02;
const LUMINANCE: [f32; 3] = [0.2126, 0.7152, 0.0722];

#[derive(Clone, Copy, Debug, Default, PartialEq, serde::Serialize, serde::Deserialize)]
pub(in crate::model) struct VisualExposure {
    reference_hz: [f32; EXPOSURE_FIELDS],
}

impl VisualExposure {
    pub(in crate::model) fn from_encoder(encoder: &SensorEncoder) -> Result<Self> {
        let config = encoder.config();
        let mut exposure = Self::default();
        exposure.validate(config)?;
        if let Some(brightness) = encoder.last_brightness() {
            exposure.reference_hz =
                field_means(config, brightness.iter().map(|x| x * config.max_rate_hz));
        }
        Ok(exposure)
    }

    pub(in crate::model) fn validate(&self, config: SensorConfig) -> Result<()> {
        if !matches!(config.mode, SensorMode::Pixels | SensorMode::Rgb)
            || config.coding == SpikeCoding::OnOff
        {
            return Err("visual exposure requires a brightness-based pixel or RGB sensor".into());
        }
        if self
            .reference_hz
            .iter()
            .any(|value| !(0.0..=config.max_rate_hz).contains(value))
        {
            return Err("invalid visual exposure reference".into());
        }
        Ok(())
    }

    pub(in crate::model) fn apply(
        &mut self,
        rates: &mut [ChannelRate],
        config: SensorConfig,
        duration_us: u64,
    ) {
        let cap = config.max_rate_hz;
        if cap == 0.0 {
            return;
        }
        let levels = field_means(config, rates.iter().map(|rate| rate.rate_hz));
        let blend = -(-(duration_us as f32) / DECAY_US).exp_m1();
        let mut gains = [1.0; EXPOSURE_FIELDS];
        for ((reference, level), gain) in self.reference_hz.iter_mut().zip(levels).zip(&mut gains) {
            // A brighter view updates this field immediately. A dark interval
            // relaxes toward its new level in model time.
            *reference = (*reference + blend * (level - *reference)).max(level);
            *gain = (*reference / level.max(cap * MIN_LEVEL_FRACTION)).clamp(1.0, MAX_GAIN);
        }
        let n = config.resolution;
        for (index, rate) in rates.iter_mut().enumerate() {
            rate.rate_hz = (rate.rate_hz * gains[field(index % (n * n), n)]).min(cap);
        }
    }
}

fn field(index: usize, n: usize) -> usize {
    let width = n / TILES;
    (index / n / width) * TILES + (index % n / width)
}

fn field_means(config: SensorConfig, rates: impl Iterator<Item = f32>) -> [f32; EXPOSURE_FIELDS] {
    let mut means = [0.0; EXPOSURE_FIELDS];
    let n = config.resolution;
    let plane = n * n;
    let area = (plane / EXPOSURE_FIELDS) as f32;
    let rgb = config.mode == SensorMode::Rgb;
    for (index, rate) in rates.enumerate() {
        let brightness = if rgb {
            LUMINANCE[index / plane] * rate
        } else {
            rate
        };
        means[field(index % plane, n)] += brightness;
    }
    means.map(|sum| (sum / area).min(config.max_rate_hz))
}

#[cfg(test)]
mod tests {
    use super::*;
    use nerva_qemu::capture::Frame;

    #[test]
    fn darkening_one_field_leaves_other_fields_and_black_pixels_alone() -> Result<()> {
        let config = SensorConfig {
            resolution: 8,
            max_rate_hz: 100.0,
            ..SensorConfig::default()
        };
        let mut encoder = SensorEncoder::new(config)?;
        let bright = Frame::new(8, 8, [200, 200, 200].repeat(64))?;
        let before = encoder.encode(&bright)?;
        let mut exposure = VisualExposure::from_encoder(&encoder)?;
        let mut frame = bright.rgb().to_vec();
        for (index, brightness) in [(0, 100), (1, 200), (8, 0), (9, 100)] {
            frame[3 * index..3 * index + 3].fill(brightness);
        }
        let mut rates = encoder.encode(&Frame::new(8, 8, frame)?)?;
        exposure.apply(&mut rates, config, 50_000);
        assert!(rates[0].rate_hz > 78.0);
        assert_eq!(rates[1].rate_hz, 100.0);
        assert_eq!(rates[8].rate_hz, 0.0);
        assert_eq!(rates[2].rate_hz, before[2].rate_hz);
        for _ in 0..4000 {
            exposure.apply(
                &mut encoder.encode(&Frame::new(8, 8, vec![100; 192])?)?,
                config,
                50_000,
            );
        }
        assert!(exposure.reference_hz[0] < 42.0);
        Ok(())
    }

    #[test]
    fn rgb_planes_share_the_same_exposure_and_first_observation_is_neutral() -> Result<()> {
        let config = SensorConfig {
            mode: SensorMode::Rgb,
            resolution: 8,
            max_rate_hz: 100.0,
            ..SensorConfig::default()
        };
        let mut encoder = SensorEncoder::new(config)?;
        let bright = Frame::new(8, 8, [160, 80, 40].repeat(64))?;
        let mut exposure = VisualExposure::from_encoder(&encoder)?;
        let mut first = encoder.encode(&bright)?;
        let before = [first[0].rate_hz, first[64].rate_hz, first[128].rate_hz];
        exposure.apply(&mut first, config, 50_000);
        assert_eq!(
            before,
            [first[0].rate_hz, first[64].rate_hz, first[128].rate_hz]
        );

        let dark = Frame::new(8, 8, [80, 40, 20].repeat(64))?;
        let mut rates = encoder.encode(&dark)?;
        let gain_level = rates[0].rate_hz;
        exposure.apply(&mut rates, config, 50_000);
        assert!(rates[0].rate_hz > 1.99 * gain_level);
        assert_eq!(rates[0].rate_hz, 2.0 * rates[64].rate_hz);
        assert_eq!(rates[64].rate_hz, 2.0 * rates[128].rate_hz);
        Ok(())
    }
}
