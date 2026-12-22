//! Receptor layer used by the LR-0088 research host.
//!
//! The spatial rule reads only immediate neighbours of the same colour.
//! Each temporal trace reads only the history of its own receptor.

const CHANNELS: usize = 3;
const ALPHA: f32 = 1. / 16.;
const MAX_PIXELS: usize = 4096 * 2160;
const MAX_RECEPTORS: usize = 65_536;

#[derive(Clone, Copy)]
pub struct Grid {
    width: usize,
    height: usize,
}

impl Grid {
    pub fn new(width: usize, height: usize) -> Result<Self, &'static str> {
        if width == 0 || height == 0 || width.checked_mul(height).is_none_or(|n| n > MAX_RECEPTORS)
        {
            return Err("invalid receptor dimensions");
        }
        Ok(Self { width, height })
    }

    pub fn rgb_bytes(width: usize, height: usize) -> Result<usize, &'static str> {
        match width.checked_mul(height) {
            Some(pixels) if (1..=MAX_PIXELS).contains(&pixels) => Ok(CHANNELS * pixels),
            _ => Err("invalid frame dimensions"),
        }
    }

    pub fn pool(self, rgb: &[u8], width: usize, height: usize) -> Result<Vec<f32>, &'static str> {
        if rgb.len() != Self::rgb_bytes(width, height)?
            || self.width > width
            || self.height > height
        {
            return Err("frame size or empty receptor field");
        }

        let x_bin: Vec<_> = (0..width).map(|x| x * self.width / width).collect();
        let mut sums = vec![[0u32; CHANNELS]; self.width * self.height];
        let mut counts = vec![0u32; sums.len()];
        for (y, row) in rgb.chunks_exact(CHANNELS * width).enumerate() {
            let start = y * self.height / height * self.width;
            for (rgb, &x) in row.as_chunks::<CHANNELS>().0.iter().zip(&x_bin) {
                let field = start + x;
                counts[field] += 1;
                for (sum, &sample) in sums[field].iter_mut().zip(rgb) {
                    *sum += u32::from(sample);
                }
            }
        }
        Ok(sums
            .into_iter()
            .zip(counts)
            .flat_map(|(rgb, n)| rgb.map(|sum| sum as f32 / (255. * n as f32)))
            .collect())
    }

    fn contrast(self, values: &[f32]) -> Vec<f32> {
        let mut result = vec![0.; values.len()];
        for y in 0..self.height {
            for x in 0..self.width {
                let index = y * self.width + x;
                let neighbours = [
                    x.checked_sub(1).map(|x| y * self.width + x),
                    (x + 1 < self.width).then_some(index + 1),
                    y.checked_sub(1).map(|y| y * self.width + x),
                    (y + 1 < self.height).then_some(index + self.width),
                ];
                let count = neighbours.iter().flatten().count();
                if count == 0 {
                    continue;
                }
                for channel in 0..CHANNELS {
                    let i = CHANNELS * index + channel;
                    result[i] = neighbours
                        .iter()
                        .flatten()
                        .map(|&j| values[i] - values[CHANNELS * j + channel])
                        .sum::<f32>()
                        / count as f32;
                }
            }
        }
        result
    }
}

#[derive(serde::Serialize)]
pub struct Signals {
    pub absolute: Vec<f32>,
    pub difference: Vec<f32>,
    pub residual: Vec<f32>,
    pub contrast: Vec<f32>,
    pub centred_residual: Vec<f32>,
}

#[derive(Default, serde::Deserialize, serde::Serialize)]
pub struct ReceptorHistory {
    trace: Vec<f32>,
    previous: Vec<f32>,
}

pub struct Receptors {
    grid: Grid,
    history: ReceptorHistory,
}

impl Receptors {
    pub fn new(grid: Grid) -> Self {
        Self {
            grid,
            history: ReceptorHistory::default(),
        }
    }

    pub fn history(&self) -> &ReceptorHistory {
        &self.history
    }

    pub fn restore(
        grid: Grid,
        history: ReceptorHistory,
        observed: bool,
    ) -> Result<Self, &'static str> {
        let expected = if observed {
            grid.width * grid.height * CHANNELS
        } else {
            0
        };
        if history.trace.len() != expected
            || history.previous.len() != expected
            || history
                .trace
                .iter()
                .chain(&history.previous)
                .any(|x| !(0.0..=1.0).contains(x))
        {
            return Err("invalid receptor history");
        }
        Ok(Self { grid, history })
    }

    pub fn pool(&self, rgb: &[u8], width: usize, height: usize) -> Result<Vec<f32>, &'static str> {
        self.grid.pool(rgb, width, height)
    }

    // One digital receptor sample per invocation. Discarding an emission does
    // not skip the local time step. Callers must supply the validated pool.
    pub fn tick(&mut self, input: &[f32], emit: bool) -> Option<Signals> {
        let ReceptorHistory { trace, previous } = &mut self.history;
        if trace.is_empty() {
            trace.extend_from_slice(input);
            previous.extend_from_slice(input);
        }
        let output = emit.then(|| {
            let residual = input
                .iter()
                .zip(trace.iter())
                .map(|(&x, &b)| x - b)
                .collect::<Vec<_>>();
            Signals {
                absolute: input.to_vec(),
                difference: input
                    .iter()
                    .zip(previous.iter())
                    .map(|(&x, &last)| x - last)
                    .collect(),
                contrast: self.grid.contrast(input),
                centred_residual: self.grid.contrast(&residual),
                residual,
            }
        });
        for (b, &x) in trace.iter_mut().zip(input) {
            *b += ALPHA * (x - *b);
        }
        previous.copy_from_slice(input);
        output
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn close(a: &[f32], b: &[f32]) {
        assert_eq!(a.len(), b.len());
        assert!(a.iter().zip(b).all(|(&x, &y)| (x - y).abs() <= 2e-6));
    }

    #[test]
    fn seeded_trace_reads_before_learning_and_recovers_signed_changes() {
        let mut r = Receptors::new(Grid::new(1, 1).unwrap());
        let black = [0., 0., 0.];
        let red = [0.8, 0., 0.];
        close(&r.tick(&black, true).unwrap().residual, &black);
        let rise = r.tick(&red, true).unwrap();
        close(&rise.residual, &red);
        close(&rise.difference, &red);
        let stay = r.tick(&red, true).unwrap();
        close(&stay.residual, &[0.75, 0., 0.]);
        close(&stay.difference, &black);
        let fall = r.tick(&black, true).unwrap();
        close(&fall.residual, &[-0.096875, 0., 0.]);
        close(&fall.difference, &[-0.8, 0., 0.]);
    }

    #[test]
    fn static_contrast_persists_and_boundaries_do_not_wrap() {
        let grid = Grid::new(2, 2).unwrap();
        let x = [0.8, 0., 0., 0., 0., 0., 0., 0., 0., 0., 0., 0.];
        let y = x.map(|p| p + 0.1);
        let expected = [0.8, 0., 0., -0.4, 0., 0., -0.4, 0., 0., 0., 0., 0.];
        close(&grid.contrast(&x), &expected);
        close(&grid.contrast(&y), &expected);
        let mut r = Receptors::new(grid);
        r.tick(&[0.; 12], false);
        for _ in 0..256 {
            r.tick(&y, false);
        }
        let settled = r.tick(&y, true).unwrap();
        close(&settled.contrast, &expected);
        close(&settled.residual, &[0.; 12]);
        close(&settled.absolute, &y);
    }

    #[test]
    fn equal_pooled_fields_hide_subfield_permutations() {
        let grid = Grid::new(1, 1).unwrap();
        let red_blue = [255, 0, 0, 0, 0, 255];
        let blue_red = [0, 0, 255, 255, 0, 0];
        let a = grid.pool(&red_blue, 2, 1).unwrap();
        let b = grid.pool(&blue_red, 2, 1).unwrap();
        assert_ne!(red_blue, blue_red);
        close(&a, &b);
        close(&a, &[0.5, 0., 0.5]);
        assert!(Grid::new(2, 2).unwrap().pool(&red_blue, 2, 1).is_err());
    }
}
