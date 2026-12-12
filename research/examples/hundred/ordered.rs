//! H156. Directional counts over the same attenuated pixels used by reentry.
//! The fixed transducer has no knowledge of the desktop or lesson schedule.
use super::{GRID, Result};

const DISTANCES: [usize; 8] = [4, 8, 16, 24, 32, 48, 64, 96];

fn fields(gray: &[u8], width: usize) -> Vec<u8> {
    let mut codes = vec![0; gray.len()];
    for (i, &v) in gray.iter().enumerate() {
        if v <= 71 {
            codes[i] |= 1;
            let left = !i.is_multiple_of(width);
            if left {
                codes[i - 1] |= 2;
            }
            if i >= width {
                codes[i - width] |= 4;
                if left {
                    codes[i - width - 1] |= 8;
                }
            }
        }
    }
    codes
}

fn add(plane: &mut [u32], a: &[u8], b: &[u8]) {
    for (&x, &y) in a.iter().zip(b) {
        plane[usize::from((x << 4) | y)] += 1;
    }
}

fn counts(gray: &[u8], width: usize) -> Vec<u32> {
    let codes = fields(gray, width);
    let mut hist = vec![0; GRID];
    let (right, below) = hist.split_at_mut(GRID / 2);
    for (i, &d) in DISTANCES.iter().enumerate() {
        let start = i * 256;
        if d < width {
            let plane = &mut right[start..start + 256];
            for row in codes.chunks_exact(width) {
                add(plane, row, &row[d..]);
            }
        }
        let step = d * width;
        if step < codes.len() {
            add(&mut below[start..start + 256], &codes, &codes[step..]);
        }
    }
    hist
}

fn encode(n: u32) -> f32 {
    (16 * n).isqrt().min(255) as f32 / 255.
}

pub fn sample(gray: &[u8]) -> Result<Vec<f32>> {
    if gray.len() != 1280 * 800 || gray.iter().any(|&v| v > 153) {
        return Err("invalid visual field".into());
    }
    Ok(counts(gray, 1280).into_iter().map(encode).collect())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn exact_conversion_into_existing_contacts() {
        for n in 0..=1280 * 800 {
            assert_eq!((encode(n) * 255.) as u32, (16 * n).isqrt().min(255));
        }
    }

    #[test]
    fn bit_order_padding_and_edges() {
        assert_eq!(fields(&[72, 71, 0, 153], 2), [6, 1, 1, 0]);
        assert_eq!(fields(&[0, 0, 0, 0], 2), [15, 5, 3, 1]);
        let x = counts(&[72; 12 * 8], 12);
        assert_eq!(x[0], 64);
        assert_eq!(x[256], 32);
        assert_eq!(x[2048], 48);
        assert_eq!(x.iter().sum::<u32>(), 144);
        assert!(sample(&[]).is_err());
    }

    #[test]
    fn near_and_distant_swaps() {
        // CheckOrderedFields.lean, with marked pixels on different rows.
        for m in [5, 98] {
            let w = 3 * m + 1;
            let mut a = vec![153; 2 * w];
            let mut b = a.clone();
            a[m] = 0;
            a[w + 2 * m] = 0;
            b[2 * m] = 0;
            b[w + m] = 0;
            let (x, y) = (counts(&a, w), counts(&b, w));
            if m == 5 {
                assert_eq!((x[24], y[24]), (1, 0));
                assert_eq!((x[66], y[66]), (0, 1));
            } else {
                assert_eq!(x, y);
            }
        }
    }
}
