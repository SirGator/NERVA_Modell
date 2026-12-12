// H107. Read only the original core's spikes. No connection to its next state.
const GROUPS: usize = 4;
const DATA: &[u8; GROUPS * P * OUT * 4] = include_bytes!("contacts.bin");
struct Panels {
    motors: Vec<Neuron>,
    sources: Vec<usize>,
}

impl Panels {
    fn new(h: &Head) -> Result<Self> {
        let sources: Vec<_> = DATA
            .chunks_exact(4)
            .map(|w| u32::from_le_bytes(w.try_into().unwrap()) as usize)
            .collect();
        for (group, cells) in sources.chunks_exact(P * OUT).enumerate() {
            let mut ids = std::collections::BTreeSet::new();
            for (k, motor) in cells.chunks_exact(OUT).enumerate() {
                let mut counts = [0; AREAS];
                for (j, &i) in motor.iter().enumerate() {
                    if i >= N || i % 5 == 0 || i % (N / AREAS) < P * COPY / AREAS || !ids.insert(i)
                    {
                        return Err("invalid or shared contact".into());
                    }
                    if group >= 2
                        && (code(i, h.seed) as u8 as usize != j || i / (N / AREAS) != j / 32)
                    {
                        return Err("unbalanced channel".into());
                    }
                    counts[i / (N / AREAS)] += 1;
                }
                if counts != [32; AREAS]
                    || (group == 0 && !motor_sources(N, k).eq(motor.iter().copied()))
                {
                    return Err("regional contacts or control".into());
                }
            }
        }
        let motors = (0..GROUPS).flat_map(|_| h.motor.iter().cloned()).collect();
        Ok(Self { motors, sources })
    }

    fn observe(&mut self, previous: &[u8], at: SimTime) -> Result<Vec<(u32, u32)>> {
        let mut results = Vec::with_capacity(GROUPS * P);
        for (motor, ids) in self.motors.iter_mut().zip(self.sources.chunks_exact(OUT)) {
            let count = ids.iter().map(|&i| u32::from(previous[i])).sum::<u32>();
            let fired = count > 0 && motor.integrate_input(at, count as f32 * 0.01875)?.is_some();
            results.push((count, u32::from(fired)));
        }
        Ok(results)
    }
}
