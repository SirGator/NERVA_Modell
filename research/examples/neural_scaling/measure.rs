//! Only observation and interventions use regional coordinates as categories.
use super::*;
use std::cmp::Reverse;
use std::collections::BinaryHeap;

// Linear partition with knots at -0.8, -0.4, 0, 0.4 and 0.8.
fn weights(z: f32) -> [(usize, f64); 2] {
    let coordinate = (f64::from(z) * 2.5 + 2.).clamp(0., 4.);
    let i = (coordinate.floor() as usize).min(3);
    let r = coordinate - i as f64;
    [(i, 1. - r), (i + 1, r)]
}

fn fingerprint(bytes: &[u8]) -> String {
    format!(
        "{:016x}",
        bytes
            .iter()
            .fold(0xcbf29ce484222325u64, |h, &v| (h ^ u64::from(v))
                .wrapping_mul(0x100000001b3))
    )
}

impl Engine {
    // Include pending runtime events, afferents, traces, RNG and resource
    // counters. This fingerprint is a replay diagnostic, not authentication.
    pub(super) fn audit(&self) -> Result<Value> {
        let net = self.sim.network();
        let mut signs = [0usize; 2];
        for v in net.neurons() {
            signs[usize::from(v.polarity() == Polarity::Inhibitory)] += 1;
        }
        let mut delay = std::collections::BTreeMap::<u64, usize>::new();
        let mut weight = [0usize; 11];
        for s in net.synapses().filter(|s| s.is_enabled()) {
            *delay.entry(s.delay_us()).or_default() += 1;
            weight[(s.weight().get() * 10.) as usize] += 1;
        }
        Ok(
            json!({"at_us":self.at,"state":fingerprint(&self.save()?),"signs":signs,
            "delay_us":delay,"weight_deciles":weight}),
        )
    }

    pub(super) fn inspect(&self) -> Value {
        let n = self.sim.network();
        let size = n.neuron_count();
        let mut mass = [0.; 5];
        let mut trace = [0.; 5];
        let mut negative = [0.; 5];
        let mut flow = [[0.; 5]; 5];
        let mut inhibitory = [[0.; 5]; 5];
        let mut delays = [[0.; 5]; 5];
        let mut strength = [[0.; 5]; 5];
        let mut degree = vec![0usize; size];
        let mut outward = vec![0usize; size];
        let mut cells = Vec::new();
        let mut near = 0;
        let mut lengths = 0.;
        let mut paths = vec![Vec::new(); size];
        let mut lag = vec![u64::MAX; size];
        let mut heap = BinaryHeap::new();
        for v in n.neurons() {
            let z = v.position().z / self.cfg.span;
            let sign = v.polarity() == Polarity::Inhibitory;
            let w = weights(z);
            for (k, a) in w {
                mass[k] += a;
                trace[k] += a * f64::from(v.activity_trace_at(SimTime(self.at)));
                if sign {
                    negative[k] += a
                }
            }
            cells.push((w, sign, v.position()));
        }
        let mut active = 0;
        for e in n.synapses().filter(|e| e.is_enabled()) {
            let (i, j) = (e.pre().0 as usize, e.post().0 as usize);
            let (a, inh, p) = cells[i];
            let (b, _, q) = cells[j];
            let distance = ((p.x - q.x).powi(2) + (p.y - q.y).powi(2) + (p.z - q.z).powi(2)).sqrt();
            near += usize::from(distance < 0.7 * self.cfg.span);
            lengths += f64::from(distance);
            paths[i].push((j, e.delay_us()));
            active += 1;
            degree[j] += 1;
            outward[i] += 1;
            for (r, x) in a {
                for (s, y) in b {
                    flow[r][s] += x * y;
                    delays[r][s] += x * y * e.delay_us() as f64;
                    strength[r][s] += x * y * f64::from(e.weight().get());
                    if inh {
                        inhibitory[r][s] += x * y
                    }
                }
            }
        }
        for id in self.cfg.targets() {
            lag[id.0 as usize] = 0;
            heap.push(Reverse((0u64, id.0 as usize)));
        }
        while let Some(Reverse((t, i))) = heap.pop() {
            if lag[i] < t {
                continue;
            }
            for &(j, d) in &paths[i] {
                if t + d < lag[j] {
                    lag[j] = t + d;
                    heap.push(Reverse((t + d, j)));
                }
            }
        }
        let out = &lag[self.cfg.n / 2..self.cfg.n];
        let first = out.iter().copied().filter(|x| *x != u64::MAX).min();
        let bound = |v: &Vec<usize>| [*v.iter().min().unwrap(), *v.iter().max().unwrap()];
        let depth = cells
            .iter()
            .map(|(_, _, p)| p.z / self.cfg.span)
            .collect::<Vec<_>>();
        let mut gap = 0f64;
        for (_, f, s) in self.eye.learned() {
            gap += f64::from((f - s).abs())
        }
        json!({"n":size,"s":n.synapse_count(),"enabled":active,"degree":bound(&degree),
            "out_degree":bound(&outward),"short":near,"sum_length":lengths,"depth":depth,
            "mass":mass,"negative_mass":negative,"flow":flow,"delay_mass":delays,"strength":strength,
            "inhibitory_mass":inhibitory,"trace":trace,"reachable":out.iter().filter(|x|**x!=u64::MAX).count(),
            "first_path_us":first,"graph":fingerprint(&postcard::to_stdvec(n).expect("serializable network")),
            "eye":fingerprint(&postcard::to_stdvec(&self.eye).expect("serializable eye")),
            "learned":self.eye.learned().count(),"gap":gap,"born":self.born})
    }

    pub(super) fn interrupt(&mut self, down: bool) -> Result<Value> {
        let net = self.sim.network();
        let mut used = BTreeSet::new();
        let mut removed = Vec::new();
        let mut weight = 0f64;
        let mut spikes = 0u64;
        let mut delay = 0u64;
        let mut inhib = 0;
        for e in net.synapses().filter(|e| e.is_enabled()) {
            let src = net.neuron(e.pre()).unwrap();
            if src.position().z <= 0. || net.neuron(e.post()).unwrap().position().z >= 0. {
                continue;
            }
            let Some(other) = net
                .incoming_synapses(e.post())?
                .filter(|o| {
                    let cell = net.neuron(o.pre()).unwrap();
                    o.is_enabled()
                        && cell.position().z < 0.
                        && cell.polarity() == src.polarity()
                        && !used.contains(&o.id())
                })
                .min_by_key(|o| {
                    let cell = net.neuron(o.pre()).unwrap();
                    (
                        cell.spike_count().abs_diff(src.spike_count()),
                        o.delay_us().abs_diff(e.delay_us()),
                        (o.weight().get() - e.weight().get()).abs().to_bits(),
                        o.id(),
                    )
                })
            else {
                continue;
            };
            used.insert(other.id());
            let cut = if down { e } else { other };
            removed.push(cut.id());
            weight += f64::from(cut.weight().get());
            spikes += net.neuron(cut.pre()).unwrap().spike_count();
            delay += cut.delay_us();
            inhib += usize::from(src.polarity() == Polarity::Inhibitory);
        }
        self.sim.disable_synapses_and_cancel_arrivals(&removed)?;
        Ok(
            json!({"cut":removed.len(),"weight":weight,"source_spikes":spikes,"delay_us":delay,"inhibitory":inhib}),
        )
    }

    // One developmental opportunity after block A. The local trigger is two
    // consecutive non-silent exposure windows. Each parent has one licence,
    // a shuffled order arbitrates eight available resources. Controls reuse
    // only the number of licences issued, never the classification result.
    pub(super) fn grow(&mut self, strategy: &str) -> Result<Value> {
        let c = self.cfg;
        if !self.born.is_empty()
            || c.gain
            || c.n + 8 > 8192
            || c.degree < 2
            || !c.degree.is_multiple_of(2)
            || (c.n + 8) * c.degree > 262144
        {
            return Err("unsupported developmental budget".into());
        }
        let mut order: Vec<_> = (0..c.n).collect();
        for k in (1..c.n).rev() {
            let j = self.rng.draw() as usize % (k + 1);
            order.swap(k, j);
        }
        let candidates: Vec<_> = order
            .iter()
            .copied()
            .filter(|&i| self.stress[i] >= 2)
            .collect();
        let quota = candidates.len().min(8);
        let parents = match strategy {
            "active" => candidates[..quota].to_vec(),
            "random" => order[..quota].to_vec(),
            "fixed" => (0..quota)
                .map(|k| (k * 2 + 1) * c.n / (2 * quota))
                .collect(),
            _ => return Err("unknown growth policy".into()),
        };
        let points: Vec<_> = self.sim.network().neurons().map(|n| n.position()).collect();
        for &parent in &parents {
            let index = self.sim.network().neuron_count();
            let id = NeuronId(index as u64);
            let center = points[parent];
            let mut delta = || (self.rng.unit() - 0.5) * 0.08 * c.span;
            let position =
                Position3D::new(center.x + delta(), center.y + delta(), center.z + delta());
            let sign = if self.rng.unit() < c.inhibition {
                Polarity::Inhibitory
            } else {
                Polarity::Excitatory
            };
            self.sim
                .add_neuron(c.cell(index, position, sign, self.at)?)?;
            let mut nearest: Vec<_> = (0..c.n).collect();
            nearest.sort_by_key(|&j| {
                let p = points[j];
                ((p.x - position.x).powi(2)
                    + (p.y - position.y).powi(2)
                    + (p.z - position.z).powi(2))
                .to_bits()
            });
            for &j in &nearest[..c.degree / 2] {
                let other = NeuronId(j as u64);
                for (u, v) in [(other, id), (id, other)] {
                    let sid = SynapseId(self.sim.network().synapse_count() as u64);
                    let lag = 1000 + self.rng.draw() % (c.delay + 1);
                    self.sim.add_synapse(Synapse::new(
                        sid,
                        u,
                        v,
                        Weight::new(c.weight)?,
                        lag,
                        true,
                    )?)?;
                }
            }
            self.born.push((id.0, parent as u64));
        }
        Ok(json!({"parents":parents,"candidates":candidates.len(),"time_us":self.at}))
    }
}

#[cfg(test)]
mod tests {
    #[test]
    fn mass_is_normalized_even_beyond_outer_knots() {
        for i in -100..=100 {
            let [(a, l), (b, r)] = super::weights(i as f32 / 90.);
            assert!(a < b && b < 5 && l >= 0. && r >= 0. && (l + r - 1.).abs() < 1e-14);
        }
    }
}
