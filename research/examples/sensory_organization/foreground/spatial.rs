//! Fixed spatial electrode measurements of the residual receptor spikes.
//! No teaching signal, image identity, expected size or future frame enters here.
//! Preserve the 128 available electrodes and at most 24 impulses per image.

use serde::{Deserialize, Serialize};

#[derive(Clone, Copy, Debug, Deserialize, Serialize)]
#[serde(rename_all = "snake_case")]
pub(super) enum Layout {
    /// One isotropic measurement centered on the spatial extent.
    Single,
    /// Two maps with different centers and receptive field widths.
    Paired,
    /// Controls that duplicate the same field on each half.
    Broad,
    Focal,
}

#[derive(Clone, Copy)]
enum Field {
    Single,
    Broad,
    Focal,
}

const WIDTH: usize = 8;
const PRECISION: f64 = 1_000_000_000.0;

#[derive(Clone, Copy)]
struct Point {
    x: f64,
    y: f64,
    off: bool,
}

struct Bounds {
    midpoint: [f64; 2],
    centroid: [f64; 2],
    scale: [f64; 2],
    span: f64,
}

impl Bounds {
    fn new(points: &mut [Point]) -> Self {
        let n = points.len() as f64;
        let mut min = [f64::INFINITY; 2];
        let mut max = [0.0_f64; 2];
        let mut centroid = [0.0; 2];
        for p in points.iter() {
            for (j, x) in [p.x, p.y].into_iter().enumerate() {
                min[j] = min[j].min(x);
                max[j] = max[j].max(x);
                centroid[j] += x;
            }
        }
        let midpoint = std::array::from_fn(|j| (max[j] - min[j]) * 0.5);
        let span = (max[0] - min[0]).max(max[1] - min[1]) + 1.0;
        // Center before computing moments. The same integer translation
        // then leaves the intermediate floating point work unchanged.
        for p in points.iter_mut() {
            p.x -= min[0];
            p.y -= min[1];
        }
        let mut scale = [0.0; 2];
        for j in 0..2 {
            centroid[j] = (centroid[j] - n * min[j]) / n;
            let dev: f64 = points
                .iter()
                .map(|p| {
                    let d = [p.x, p.y][j] - centroid[j];
                    d * d
                })
                .sum();
            scale[j] = if dev > 0.0 {
                2.0 / (dev / n).sqrt()
            } else {
                1.0
            };
        }
        Self {
            midpoint,
            centroid,
            scale,
            span,
        }
    }
}

impl Field {
    fn project(self, points: &[Point], bounds: &Bounds, start: usize, out: &mut Vec<usize>) {
        let (height, quota, center, scale) = match self {
            Self::Single => (16, 24, bounds.midpoint, [9.6 / bounds.span; 2]),
            Self::Broad => (8, 12, bounds.midpoint, bounds.scale),
            Self::Focal => (8, 12, bounds.centroid, bounds.scale),
        };
        let size = WIDTH * height;
        let mut drive = [0_u64; 128];
        for p in points {
            let x = (p.x - center[0]) * scale[0] + 3.5;
            let y = (p.y - center[1]) * scale[1] + (height - 1) as f64 * 0.5;
            for i in 0..size {
                let dx = x - (i % WIDTH) as f64;
                let dy = y - (i / WIDTH) as f64;
                let vote = match self {
                    Self::Focal => (1.0 - dx.abs()).max(0.0) * (1.0 - dy.abs()).max(0.0),
                    _ => (-(dx * dx + dy * dy) / 0.72).exp(),
                };
                // Reverse the wiring within this map for negative contrasts.
                let address = if p.off { size - i - 1 } else { i };
                drive[address] += (vote * PRECISION).round() as u64;
            }
        }
        let mut order: Vec<_> = (0..size).filter(|&i| drive[i] > 0).collect();
        order.sort_by_key(|&i| std::cmp::Reverse(drive[i]));
        out.extend(
            order
                .into_iter()
                .take(quota.min(points.len()))
                .map(|i| start + i),
        );
    }
}

impl Layout {
    pub(super) fn measure(self, signal: &[i32], width: usize) -> Vec<usize> {
        if signal.is_empty() {
            return Vec::new();
        }
        let mut points: Vec<_> = signal
            .iter()
            .map(|&s| {
                let p = s.unsigned_abs() as usize - 1;
                Point {
                    x: (p % width) as f64,
                    y: (p / width) as f64,
                    off: s < 0,
                }
            })
            .collect();
        points.sort_unstable_by_key(|p| (p.y as usize, p.x as usize));
        let bounds = Bounds::new(&mut points);
        let mut out = Vec::with_capacity(24);
        match self {
            Self::Single => Field::Single.project(&points, &bounds, 0, &mut out),
            Self::Paired | Self::Broad | Self::Focal => {
                let a = if matches!(self, Self::Focal) {
                    Field::Focal
                } else {
                    Field::Broad
                };
                let b = if matches!(self, Self::Broad) {
                    Field::Broad
                } else {
                    Field::Focal
                };
                a.project(&points, &bounds, 0, &mut out);
                b.project(&points, &bounds, 64, &mut out);
            }
        }
        out.sort_unstable();
        out
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn reordering_translation_and_scale_controls() {
        let mut signal: Vec<i32> = (0..11)
            .flat_map(|x| [1 + x, 1 + 200 * x, 1 + x + 200 * x])
            .collect();
        signal.sort_unstable();
        signal.dedup();
        let shifted: Vec<_> = signal.iter().rev().map(|v| v + 200 * 31 + 52).collect();
        for kind in [Layout::Single, Layout::Paired, Layout::Broad, Layout::Focal] {
            let a = kind.measure(&signal, 200);
            assert_eq!(a, kind.measure(&shifted, 200));
            assert_eq!(a.len(), 24);
            assert!(a.windows(2).all(|p| p[0] < p[1]) && a[23] < 128);
            assert!(kind.measure(&[], 200).is_empty());
            assert!(kind.measure(&[1], 200).len() <= 2);
            if matches!(kind, Layout::Broad | Layout::Focal) {
                assert!(a[..12].iter().zip(&a[12..]).all(|(x, y)| *x + 64 == *y));
            }
        }
    }

    #[test]
    fn opposite_signs_and_flat_strokes_are_supported() {
        let line: Vec<i32> = (1..=16).collect();
        for kind in [Layout::Single, Layout::Paired, Layout::Broad, Layout::Focal] {
            let out = kind.measure(&line, 20);
            assert!(!out.is_empty() && out.len() <= 24);
            let mut bend = line.clone();
            bend.extend([21, 41, 61, 81]);
            let reversed: Vec<_> = bend.iter().map(|v| -v).collect();
            assert_ne!(kind.measure(&bend, 20), kind.measure(&reversed, 20));
        }
    }
}
