// H121. Two read-only branches over one recorded window. A map stores
// exceptions to the true state, never substitutes them into the true run.
use std::collections::{BTreeMap, BTreeSet};

type Changes = BTreeMap<usize, Cell>;

fn route_step(
    i: usize,
    mut cell: Cell,
    b: &Batch,
    alternate: &Changes,
    copy: bool,
    contrast: bool,
) -> Cell {
    let id = code(i, b.seed);
    let planes = if contrast { 3 } else { 1 };
    let visual: u16 = (0..planes)
        .map(|p| u16::from(b.vision[anchor(id, p)]))
        .sum();
    let gain = 0.65 + ((id >> 8) & 65535) as f32 * (0.7 / 65536.);
    let mut pos = f64::from(visual) * f64::from(gain);
    if copy {
        pos += f64::from(COPY_GAIN);
    }
    let mut neg = 0.;
    let mut pre = [false; 4];
    for (j, src) in sources(i, b.previous.len()).into_iter().enumerate() {
        let fired = alternate
            .get(&src)
            .map_or(b.previous[src] != 0, |c| c.last == b.tick - 1);
        if fired {
            let w = f64::from(cell.plastic.weights[j]);
            if src % 5 == 0 {
                neg += w;
            } else {
                pos += w;
                pre[j] = true;
            }
        }
    }
    let fired = cell.integrate(b.model, b.tick, pos, neg);
    let weights = cell.plastic.weights;
    cell.plastic.step(pre, fired);
    if ROUTE_FIXED {
        cell.plastic.weights = weights;
    }
    cell
}

fn follow(changes: &Changes, cells: &[Cell], b: &Batch, checks: &mut Changes) -> Changes {
    assert!(!b.copy.contains(&true));
    let mut visit = BTreeSet::new();
    for (&i, c) in changes {
        visit.insert(i);
        if (c.last == b.tick - 1) != (b.previous[i] != 0) {
            // Both the ring and affine pairs are reciprocal. Only a
            // differing spike carries a difference to a new target.
            for other in sources(i, cells.len()) {
                assert!(sources(other, cells.len()).contains(&i));
                visit.insert(other);
            }
        }
    }
    let mut next = Changes::new();
    for i in visit {
        let actual = checks
            .entry(i)
            .or_insert_with(|| route_step(i, cells[i], b, &Changes::new(), false, true));
        let cell = route_step(
            i,
            *changes.get(&i).unwrap_or(&cells[i]),
            b,
            changes,
            false,
            true,
        );
        if cell != *actual {
            next.insert(i, cell);
        }
    }
    next
}

#[derive(Default, Serialize)]
struct Delta {
    lost: u32,
    gained: u32,
    outside: u32,
    weight_count: u32,
    weight_outside: u32,
    weight_l1: f64,
    initial_still_different: u32,
    motor_arrivals: u32,
    motor_spikes: u32,
}

struct Branch {
    changes: Changes,
    weights: BTreeSet<(usize, usize)>,
    motors: Vec<Neuron>,
    spikes: [u32; P],
    first: [u32; P],
    totals: [u32; P],
    steps: Vec<Delta>,
}

impl Branch {
    fn new(motors: &[Neuron]) -> Self {
        Self {
            changes: Changes::new(),
            weights: BTreeSet::new(),
            motors: motors.to_vec(),
            spikes: [0; P],
            first: [STEPS; P],
            totals: [0; P],
            steps: vec![],
        }
    }

    fn observe(
        &mut self,
        tick: u32,
        cells: &[Cell],
        joint: &BTreeSet<usize>,
        arrivals: &[u32; P],
        hits: &[u32; P],
    ) -> Result<()> {
        static PORT: std::sync::LazyLock<BTreeMap<usize, usize>> = std::sync::LazyLock::new(|| {
            let map: BTreeMap<_, _> = (0..P)
                .flat_map(|k| motor_sources(N, k).map(move |i| (i, k)))
                .collect();
            assert_eq!(map.len(), P * OUT);
            map
        });
        let mut d = Delta::default();
        let sub = self.steps.len() as u32;
        let mut input = *arrivals;
        for (&i, alt) in &self.changes {
            let real = cells[i];
            let outside = !joint.contains(&i);
            if (real.last == tick) != (alt.last == tick) {
                d.lost += u32::from(real.last == tick);
                d.gained += u32::from(alt.last == tick);
                d.outside += u32::from(outside);
                if let Some(&k) = PORT.get(&i) {
                    input[k] =
                        input[k] + u32::from(alt.last == tick) - u32::from(real.last == tick);
                }
            }
            for j in 0..4 {
                let a = real.plastic.weights[j];
                let b = alt.plastic.weights[j];
                if a != b {
                    if sub == 0 {
                        self.weights.insert((i, j));
                    }
                    d.weight_count += 1;
                    d.weight_outside += u32::from(outside);
                    d.weight_l1 += (f64::from(a) - f64::from(b)).abs();
                    d.initial_still_different += u32::from(self.weights.contains(&(i, j)));
                }
            }
        }
        let at = SimTime(u64::from(tick) * DT);
        for k in 0..P {
            self.totals[k] += input[k];
            d.motor_arrivals += input[k].abs_diff(arrivals[k]);
            let fired = input[k] > 0
                && self.motors[k]
                    .integrate_input(at, input[k] as f32 * 0.01875)?
                    .is_some();
            d.motor_spikes += u32::from(fired).abs_diff(hits[k]);
            if fired {
                self.spikes[k] += 1;
                self.first[k] = self.first[k].min(sub);
            }
        }
        self.steps.push(d);
        Ok(())
    }

    fn report(&self) -> Value {
        let key = decode(&self.spikes, &self.first, &self.totals).map(|k| PORTS[k]);
        json!({"steps":self.steps, "keys":key.into_iter().collect::<Vec<_>>(), "motor":self.spikes})
    }
}

struct RouteProbe {
    cells: Vec<[u32; 6]>,
    joint: BTreeSet<usize>,
    branches: [Branch; 2],
}

impl RouteProbe {
    fn new(motors: &[Neuron]) -> Self {
        Self {
            cells: vec![],
            joint: BTreeSet::new(),
            branches: std::array::from_fn(|_| Branch::new(motors)),
        }
    }

    fn prepare(&mut self, cells: &[Cell], b: &Batch) -> Changes {
        let mut checks = Changes::new();
        if self.branches[0].steps.is_empty() {
            let key = b.copy.iter().position(|v| *v).expect("missing copy");
            assert_eq!(b.copy.iter().filter(|v| **v).count(), 1);
            for &i in &RECEIVERS[key] {
                let id = code(i, b.seed);
                let [on, off] = [1, 2].map(|p| u32::from(b.vision[anchor(id, p)]));
                let cases: [Cell; 4] = std::array::from_fn(|j| {
                    route_step(i, cells[i], b, &Changes::new(), j & 1 != 0, j & 2 != 0)
                });
                let mut mask = 0;
                for (j, c) in cases.iter().enumerate() {
                    mask |= u32::from(c.last == b.tick) << j;
                }
                let both = cases[3];
                let weights = cases[2].plastic.weights;
                let different = cases[1].plastic.weights != both.plastic.weights
                    && weights != both.plastic.weights;
                assert!(!different || mask == 8);
                if mask == 8 {
                    assert!(on + off > 0 && cases[1].plastic.weights == weights);
                    self.joint.insert(i);
                    // Remove the copy only at jointly necessary cells.
                    self.branches[0].changes.insert(i, cases[2]);
                    // Replace only the four magnitudes. Keep the actual spike,
                    // membrane, traces and timing of the plasticity rule.
                    if different {
                        let mut alt = both;
                        alt.plastic.weights = weights;
                        self.branches[1].changes.insert(i, alt);
                    }
                }
                checks.insert(i, both);
                self.cells.push([
                    i as u32,
                    on,
                    off,
                    mask,
                    u32::from(different),
                    b.vision[anchor(id, 0)].into(),
                ]);
            }
        } else {
            for v in &mut self.branches {
                v.changes = follow(&v.changes, cells, b, &mut checks);
            }
        }
        checks
    }

    fn report(self) -> Value {
        json!({"cells":self.cells, "omit":self.branches[0].report(), "weights":self.branches[1].report()})
    }
}

#[cfg(test)]
#[test]
fn sparse_follow_matches_every_dense_cell() -> Result<()> {
    // Same topology on a test ring. Feedback has already happened.
    let n = 4096;
    let kernel = Kernel::new()?;
    let mut cells: Vec<_> = (0..n).map(|i| Cell::new(i, 71)).collect();
    let mut alt = cells.clone();
    for (i, c) in alt.iter_mut().enumerate().step_by(113) {
        assert!(c.integrate(&kernel, 1, 1.05, 0.));
        c.plastic.step([true; 4], true);
        c.plastic.weights[i % 4] *= 0.5;
    }
    let none = Changes::new();
    let diff = |a: &[Cell], b: &[Cell]| -> Changes {
        (0..n)
            .filter(|&i| a[i] != b[i])
            .map(|i| (i, b[i]))
            .collect()
    };
    let mut partial = diff(&cells, &alt);
    for tick in 2..=32 {
        let flags =
            |a: &[Cell]| -> Vec<_> { a.iter().map(|x| u8::from(x.last == tick - 1)).collect() };
        let previous = flags(&cells);
        let changed = flags(&alt);
        let vision = std::array::from_fn(|i| u8::from((i + tick as usize) % 7 == 0));
        let batch = Batch {
            model: &kernel,
            tick,
            seed: 71,
            previous: &previous,
            vision: &vision,
            copy: [false; P],
        };
        let other = Batch {
            previous: &changed,
            ..batch
        };
        partial = follow(&partial, &cells, &batch, &mut Changes::new());
        for i in 0..n {
            cells[i] = route_step(i, cells[i], &batch, &none, false, true);
            alt[i] = route_step(i, alt[i], &other, &none, false, true);
        }
        assert_eq!(partial, diff(&cells, &alt));
    }
    Ok(())
}
