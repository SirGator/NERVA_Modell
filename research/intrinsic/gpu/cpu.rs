//! Scalar H103 reference, linked into resident.cu. No network or guest.
include!("../../examples/hundred/affine.rs");

/// The caller supplies n weights and spikes, a distinct output region for
/// count rows, and a valid tile [start, start+count) within the network.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn cpu_tile(
    n: usize,
    start: usize,
    count: usize,
    weights: *const [f32; 4],
    previous: *const u8,
    positive: *mut f64,
    negative: *mut f64,
    masks: *mut u8,
) {
    let weights = unsafe { std::slice::from_raw_parts(weights, n) };
    let previous = unsafe { std::slice::from_raw_parts(previous, n) };
    for j in 0..count {
        let i = start + j;
        let (mut pos, mut neg) = (0., 0.);
        let mut mask = 0u8;
        // Recurrent part of hundred.rs::integrate_region, without visual
        // drive, efference copy, aggregate counters or dynamics.
        for (k, src) in sources(i, n).into_iter().enumerate() {
            if previous[src] != 0 {
                mask |= 16 << k;
                let weight = f64::from(weights[i][k]);
                if src % 5 == 0 {
                    neg += weight;
                } else {
                    pos += weight;
                    mask |= 1 << k;
                }
            }
        }
        unsafe {
            positive.add(j).write(pos);
            negative.add(j).write(neg);
            masks.add(j).write(mask);
        }
    }
}

/// Independently validate the four GPU indices even for silent inputs.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn first_wrong_index(
    n: usize,
    start: usize,
    count: usize,
    rows: *const [u32; 4],
) -> usize {
    let rows = unsafe { std::slice::from_raw_parts(rows, count) };
    rows.iter()
        .enumerate()
        .find(|(j, row)| sources(start + j, n).map(|x| x as u32) != **row)
        .map_or(n, |(j, _)| start + j)
}
