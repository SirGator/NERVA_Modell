//! Unsigned motion energy sets the field of view for a pair of full frames.
//! No rectangles, glyph segmentation, target channel or calibration state.
use nerva_qemu::{Result, capture::Frame};
const N: usize = 24;
pub const CELLS: usize = 2 * N * N;

pub fn encode(a: &Frame, b: &Frame, adaptive: bool) -> Result<Vec<usize>> {
    let (w, h) = (a.width(), a.height());
    if (w, h) != (b.width(), b.height()) {
        return Err("display dimensions changed within an observation".into());
    }
    let mut changes = Vec::new();
    let (mut mass, mut xsum, mut ysum) = (0., 0., 0.);
    let (before, _) = a.rgb().as_chunks::<3>();
    let (after, _) = b.rgb().as_chunks::<3>();
    for (i, (old, new)) in before.iter().zip(after).enumerate() {
        if old == new {
            continue;
        }
        let d = |j: usize| f64::from(new[j]) - f64::from(old[j]);
        let value = 0.2126 * d(0) + 0.7152 * d(1) + 0.0722 * d(2);
        if value.abs() < 1. {
            continue;
        }
        let (x, y) = ((i % w) as f64 + 0.5, (i / w) as f64 + 0.5);
        mass += value.abs();
        xsum += x * value.abs();
        ysum += y * value.abs();
        changes.push((x, y, value));
    }
    if mass == 0. {
        return Ok(Vec::new());
    }
    let (cx, cy, scale) = if adaptive {
        let (cx, cy) = (xsum / mass, ysum / mass);
        let moment: f64 = changes
            .iter()
            .map(|(x, y, v)| ((x - cx).powi(2) + (y - cy).powi(2)) * v.abs())
            .sum();
        (cx, cy, N as f64 / (4.0 * (moment / mass).sqrt().max(1.0)))
    } else {
        (w as f64 / 2., h as f64 / 2., N as f64 / w.max(h) as f64)
    };
    // Bilinear spatial integration and centre-surround contrast.
    let mut grid = [0.; N * N];
    for (x, y, v) in changes {
        let coord = |p, c| (p - c) * scale + (N - 1) as f64 / 2.;
        let (u, r): (f64, f64) = (coord(x, cx), coord(y, cy));
        for j in [r.floor() as isize, r.floor() as isize + 1] {
            for i in [u.floor() as isize, u.floor() as isize + 1] {
                if (0..N as isize).contains(&j) && (0..N as isize).contains(&i) {
                    grid[j as usize * N + i as usize] +=
                        v * (1. - (u - i as f64).abs()) * (1. - (r - j as f64).abs());
                }
            }
        }
    }
    let mut strengths = Vec::new();
    for y in 1..N - 1 {
        for x in 1..N - 1 {
            let i = y * N + x;
            let response = grid[i] - 0.25 * (grid[i - 1] + grid[i + 1] + grid[i - N] + grid[i + N]);
            if response.abs() > 1e-6 {
                strengths.push((i + N * N * usize::from(response < 0.), response.abs()));
            }
        }
    }
    strengths.sort_by(|a, b| b.1.total_cmp(&a.1));
    let mut ids: Vec<_> = strengths.into_iter().take(80).map(|p| p.0).collect();
    ids.sort_unstable();
    Ok(ids)
}
