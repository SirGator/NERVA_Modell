// H114. Full-screen brightness and its positive and negative changes.
// The only frame history is the last unscaled gray raster, saved in Head.
const SIDE: usize = 64;
const GRID: usize = SIDE * SIDE;
const V: usize = 3 * GRID;
const OFFSET: usize = N + 256 + 2 * P;

fn retune(h: &mut Head) -> Result<()> {
    if h.tick != 48 || h.motor.len() != P || h.copies.len() != P || h.sensory.len() != 256 {
        return Err("wrong parent".into());
    }
    h.poisson = PoissonSensoryTransducer::new(h.seed);
    // Motor and copy IDs in H108 start after core + 256. Leave them intact.
    h.sensory = (0..V)
        .map(|i| neuron(if i < 256 { i } else { OFFSET + i - 256 }))
        .collect::<Result<_>>()?;
    h.prev_gray.clear();
    Ok(())
}

fn contrast(now: f32, prev: f32) -> [f32; 3] {
    let d = now - prev;
    let scale = |r: f32, gain: f64| ((f64::from(r * 120.) * gain) as f32).min(120.);
    [
        scale(now, LUMA),
        scale(d.max(0.), TRANSIENT),
        scale((-d).max(0.), TRANSIENT),
    ]
}

fn project(h: &mut Head, frame: &Frame, start: u64) -> Result<()> {
    let gray = nerva_qemu::vision_encoder::grayscale(frame, SIDE, SIDE)?;
    for (i, &v) in gray.iter().enumerate() {
        let before = h.prev_gray.get(i).copied().unwrap_or(v);
        for (p, value) in contrast(v, before).into_iter().enumerate() {
            h.poisson.push(ReceptorSignal {
                channel: ChannelId((p * GRID + i) as u64),
                at: SimTime(start),
                value,
            })?;
        }
    }
    h.prev_gray = gray;
    Ok(())
}

// The low eight hash bits keep H108's coarse spatial assignment. Separate
// higher bits shift the three fields within the corresponding coarse tile.
#[inline]
fn anchor(id: u64, p: usize) -> usize {
    let phase = (id >> (24 + 4 * p)) as usize;
    let x = 4 * (id as usize & 15) + (phase & 3);
    let y = 4 * ((id as usize >> 4) & 15) + ((phase >> 2) & 3);
    p * GRID + y * SIDE + x
}

fn pools(vision: &[u8; V]) -> [u8; V] {
    let mut horizontal = [0u8; V];
    let mut total = [0u8; V];
    for i in 0..V {
        let row = i / SIDE * SIDE;
        horizontal[i] = (0..4).map(|d| vision[row + (i + d) % SIDE]).sum();
    }
    for i in 0..V {
        let base = i / GRID * GRID;
        total[i] = (0..4)
            .map(|d| horizontal[base + (i + d * SIDE) % GRID])
            .sum();
    }
    total
}

#[cfg(test)]
mod pooling_tests {
    use super::*;

    #[test]
    fn exact_against_individual_contacts_including_wrap() {
        for uniform in [false, true] {
            let input = std::array::from_fn(|i| {
                if uniform {
                    10
                } else {
                    (mix(i as u64) % 11) as u8
                }
            });
            let pooled = pools(&input);
            for (i, &value) in pooled.iter().enumerate() {
                let x = i % SIDE;
                let y = (i / SIDE) % SIDE;
                let base = i / GRID * GRID;
                let mut raw = 0u32;
                for u in 0..4 {
                    for v in 0..4 {
                        raw += input[base + (y + v) % SIDE * SIDE + (x + u) % SIDE] as u32;
                    }
                }
                assert_eq!(u32::from(value), raw);
                assert!(raw <= 160);
            }
            assert_eq!(
                16 * input.iter().map(|&z| z as u32).sum::<u32>(),
                pooled.iter().map(|&z| z as u32).sum::<u32>()
            );
        }
    }

    #[test]
    fn previous_raster_and_polarities() {
        assert_eq!(contrast(0.1, 0.1)[1..], [0., 0.]);
        assert_eq!(contrast(0.0, 0.1)[1], 0.);
        assert_eq!(contrast(0.1, 0.0)[2], 0.);
        assert_eq!(contrast(0.1, 0.0)[1] > 0., TRANSIENT > 0.);
        assert_eq!(contrast(0.0, 0.1)[2], contrast(0.1, 0.0)[1]);
        assert!(contrast(1., 0.)[1] <= 120.);
    }
}
