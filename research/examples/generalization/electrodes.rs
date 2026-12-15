use nerva::development::Burst;

const PLANE: usize = 64;

// Fixed compressive electrodes for the existing visual transducer. Capping
// per-channel counts limits the leverage of long, uniform cursor edges.
pub(super) fn receptors(input: &Burst) -> Vec<usize> {
    let mut drive = [0u64; 2 * PLANE];
    for (&address, &count) in input {
        let i = (address.wrapping_mul(0x9e3779b9) >> 25) as usize;
        drive[i] += u64::from(count.min(4));
    }
    let mut order: Vec<_> = (0..drive.len()).filter(|&i| drive[i] > 0).collect();
    order.sort_by_key(|&i| std::cmp::Reverse(drive[i]));
    order.into_iter().take(24).map(|i| i + PLANE).collect()
}
