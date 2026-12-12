// H117. Read-only, single-tick forks. Never pass a counterfactual cell on.
// PROBES contains the original copy targets followed by three H116 groups.
fn forks(cells: &[Cell], b: &Batch) -> (Vec<[u32; 5]>, Vec<(usize, Cell)>) {
    let mut records = Vec::new();
    let mut check = Vec::new();
    let Some(key) = b.copy.iter().position(|&x| x) else {
        return (records, check);
    };
    assert_eq!(b.copy.iter().filter(|&&x| x).count(), 1);
    for (j, &i) in PROBES[key].iter().enumerate() {
        let id = code(i, b.seed);
        let [light, on, off]: [u8; 3] = std::array::from_fn(|p| b.vision[anchor(id, p)]);
        let gain = 0.65 + ((id >> 8) & 65535) as f32 * (0.7 / 65536.);
        let original = j < COPY;
        let local = i % (N / AREAS);
        assert_eq!(
            original,
            local < COPY * P / AREAS && copy_port(local) == key
        );
        let mut mask = 0;
        let mut weights = [[0f32; 4]; 4];
        for (case, result) in weights.iter_mut().enumerate() {
            let mut cell = cells[i];
            let mut visual = u16::from(light);
            if case & 2 != 0 {
                visual += u16::from(on) + u16::from(off);
            }
            let mut pos = f64::from(visual) * f64::from(gain);
            if case & 1 != 0 {
                pos += f64::from(0.9f32);
            }
            let mut neg = 0.;
            let mut pre = [false; 4];
            for (k, src) in sources(i, N).into_iter().enumerate() {
                if b.previous[src] != 0 {
                    let w = f64::from(cell.plastic.weights[k]);
                    if src % 5 == 0 {
                        neg += w;
                    } else {
                        pos += w;
                        pre[k] = true;
                    }
                }
            }
            let spike = cell.integrate(b.model, b.tick, pos, neg);
            mask |= u32::from(spike) << case;
            cell.plastic.step(pre, spike);
            if FIXED {
                cell.plastic.weights = cells[i].plastic.weights;
            }
            *result = cell.plastic.weights;
            if case == 2 + usize::from(original) {
                check.push((i, cell));
            }
        }
        let dependent = weights[3] != weights[2] && weights[3] != weights[1];
        assert!(!dependent || mask == 8);
        records.push([i as u32, on.into(), off.into(), mask, dependent.into()]);
    }
    (records, check)
}
