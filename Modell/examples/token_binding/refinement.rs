//! Paired learning after formation. Test trajectories only run on forks.
use super::*;
#[path = "current.rs"]
mod current;
#[path = "event.rs"]
mod event;
#[path = "maturation.rs"]
mod maturation;
#[path = "residual.rs"]
mod residual;
#[path = "scale.rs"]
mod scale;
#[path = "variety.rs"]
mod variety;
use crate::SynapseId;

const RATES: [u32; 3] = [2, 10, 40];
const CHECKS: [usize; 3] = [1, 4, 16];
const RULES: [&str; 3] = ["raw", "centered", "matched"];

struct Path {
    edge: SynapseId,
    x: usize,
    y: usize,
    sign: Polarity,
}

struct Series {
    graph: Model,
    field: Field,
    edges: Vec<Contact>,
    paths: Vec<Path>,
    regulation: Option<current::Regulation>,
}

impl Series {
    fn new(model: &Model, edges: &[Contact], ports: &TokenPorts) -> Result<Self> {
        let mut graph = model.diagnostic_fork()?;
        let ids = graph.diagnostic_insert_formed_synapses_within(edges, RADIUS)?;
        let field = Field::new(&graph, ports)?;
        let pos = |id| field.ids.iter().position(|&i| i == id).unwrap();
        let paths = edges
            .iter()
            .zip(ids)
            .map(|(&(i, j, _), edge)| Path {
                edge,
                x: pos(i),
                y: pos(j),
                sign: graph.network().neuron(i).unwrap().polarity(),
            })
            .collect();
        Ok(Self {
            graph,
            field,
            edges: edges.to_vec(),
            paths,
            regulation: None,
        })
    }

    fn present(&mut self, trial: Trial, ports: &TokenPorts, shift: usize) -> Result<Vec<Sample>> {
        self.present_with(trial, ports, shift, |class, visit| {
            trial.appearance.frame(class, visit)
        })
    }
    fn present_with(
        &mut self,
        trial: Trial,
        ports: &TokenPorts,
        shift: usize,
        render: impl Fn(usize, usize) -> Result<Frame>,
    ) -> Result<Vec<Sample>> {
        self.present_observed(trial, ports, shift, render, |_, _| Ok(()))
    }

    fn present_observed(
        &mut self,
        trial: Trial,
        ports: &TokenPorts,
        shift: usize,
        render: impl Fn(usize, usize) -> Result<Frame>,
        mut observe: impl FnMut(&Model, SimTime) -> Result<()>,
    ) -> Result<Vec<Sample>> {
        let blank = image(0, 0, 0)?;
        let mut visits = [0; 4];
        let show = Presentation {
            picture_us: 48_000,
            pulses: 9,
            rounds: ROUNDS,
        };
        let mut samples = Vec::with_capacity(16);
        for class in trial.cycle {
            let frame = render(class, visits[class])?;
            visits[class] += 1;
            let early = self.graph.step_for(&frame, show.picture_us)?;
            let x = self
                .field
                .increment(&self.graph, SimTime(early.end_us), 48_000)?;
            observe(&self.graph, SimTime(early.end_us))?;
            let label = (class + trial.swap + shift) % 4;
            let late = present_symbol(&mut self.graph, &blank, ports, Some(label), show)?;
            let z = self.field.increment(&self.graph, late, 50_000)?;
            samples.push((x, z));
        }
        assert_eq!(visits, [4; 4]);
        Ok(samples)
    }

    fn cycle(
        &mut self,
        trial: Trial,
        ports: &TokenPorts,
        shift: usize,
        variant: &str,
        rate: u32,
    ) -> Result<()> {
        let samples = self.present(trial, ports, shift)?;
        if let Some(adapt) = self.regulation {
            adapt.apply(self, ports, &samples)?;
        }
        if rate == 0 || self.paths.is_empty() {
            return Ok(());
        }
        self.update(&samples, variant, rate, None)
    }

    fn update(
        &mut self,
        samples: &[Sample],
        variant: &str,
        rate: u32,
        feedback: Option<&event::Feedback>,
    ) -> Result<()> {
        self.update_by(samples, variant, rate, feedback, |_| 0.)
    }

    fn update_by(
        &mut self,
        samples: &[Sample],
        variant: &str,
        rate: u32,
        feedback: Option<&event::Feedback>,
        level: impl Fn(&Path) -> f32,
    ) -> Result<()> {
        let n = samples.len();
        if n != 16 && !(matches!(n, 32 | 64) && variant == "centered" && feedback.is_none()) {
            return Err("unsupported observation count for refinement".into());
        }
        let default = PairingRule::new(n, 0.01, 1e-6, rate as f32 / 1000., Weight::new(0.25)?)?;
        let mut proposed = Vec::new();
        let mut sums = vec![0f64; self.field.ids.len()];
        for p in &self.paths {
            let cue = feedback.and_then(|c| c.receiver(p.y));
            let (variant, rule) = cue.map_or((variant, default), |c| (c.statistic, c.rule));
            let factor = if variant == "matched" {
                let (vf, vz) = samples.iter().fold((0.16, 0.16), |(f, z), (a, b)| {
                    (f + f64::from(a[p.y]).powi(2), z + f64::from(b[p.y]).powi(2))
                });
                (vf / vz).sqrt() as f32
            } else {
                1.
            };
            let mut raw = PairingEvidence::default();
            let mut centered = CenteredPairing::default();
            for (k, (image, later)) in samples.iter().enumerate() {
                let x = image[p.x];
                let (f, z) = if let Some(c) = cue {
                    c.response(k, image, later)
                } else {
                    (image[p.y], factor * later[p.y])
                };
                if variant == "raw" {
                    raw.observe(x, f, z)?;
                } else {
                    centered.observe(x, f, z)?;
                }
            }
            let w = self.graph.network().synapse(p.edge).unwrap().weight();
            let window = if variant == "raw" {
                raw
            } else {
                centered.evidence_with_level(level(p))?
            };
            assert_eq!(window.samples(), n);
            let new = rule.updated(p.sign, window, w).get();
            proposed.push(new);
            sums[p.y] += f64::from(new);
        }
        let mut batch = Vec::new();
        for (p, w) in self.paths.iter().zip(proposed) {
            let next = (f64::from(w) * 1.5 / sums[p.y].max(1.5)) as f32;
            if next != self.graph.network().synapse(p.edge).unwrap().weight().get() {
                batch.push((p.edge, Weight::new(next)?));
            }
        }
        self.graph.diagnostic_contact_weights(&batch)
    }

    fn evaluate(&self, t: Trial, ports: &TokenPorts, arm: &str, cycles: usize) -> Result<()> {
        self.measure(t, ports, arm, cycles, false)
    }

    fn measure(
        &self,
        t: Trial,
        ports: &TokenPorts,
        arm: &str,
        cycles: usize,
        observe: bool,
    ) -> Result<()> {
        self.measure_with(t, ports, arm, cycles, |fork| {
            if observe {
                current::intervene(fork, ports, arm)
            } else {
                Ok(String::new())
            }
        })
    }

    fn measure_with(
        &self,
        t: Trial,
        ports: &TokenPorts,
        arm: &str,
        cycles: usize,
        prepare: impl FnOnce(&mut Model) -> Result<String>,
    ) -> Result<()> {
        let mut fork = self.graph.diagnostic_fork()?;
        let extra = prepare(&mut fork)?;
        assert_eq!(
            fork.next_observation_us(),
            1 + (64 + cycles as u64 * 16) * 98_000
        );
        if arm == "uniform" {
            for target in &self.field.sites {
                for sign in [Polarity::Excitatory, Polarity::Inhibitory] {
                    let group: Vec<_> = self
                        .paths
                        .iter()
                        .filter(|p| p.y == target.row && p.sign == sign)
                        .collect();
                    if !group.is_empty() {
                        let mean = group
                            .iter()
                            .map(|p| {
                                f64::from(fork.network().synapse(p.edge).unwrap().weight().get())
                            })
                            .sum::<f64>()
                            / group.len() as f64;
                        for p in group {
                            fork.diagnostic_synapse_weight(p.edge, mean as f32)?;
                        }
                    }
                }
            }
        }
        let block = match arm {
            "block-e" => Some(Polarity::Excitatory),
            "block-i" => Some(Polarity::Inhibitory),
            _ => None,
        };
        let mut cancelled = 0;
        if let Some(sign) = block {
            let group: Vec<_> = self
                .paths
                .iter()
                .filter(|p| p.sign == sign)
                .map(|p| p.edge)
                .collect();
            if !group.is_empty() {
                cancelled = fork.diagnostic_block_synapses(&group)?;
            }
        }
        assert_eq!(
            fork.token_activities(ports)?,
            self.graph.token_activities(ports)?
        );
        let weights = self
            .paths
            .iter()
            .map(|p| {
                fork.network()
                    .synapse(p.edge)
                    .unwrap()
                    .weight()
                    .get()
                    .to_string()
            })
            .collect::<Vec<_>>()
            .join(",");
        describe(
            &fork,
            ports,
            t,
            arm,
            &self.edges,
            &format!("\t{cycles}\t{cancelled}\t{weights}{extra}"),
        );
        t.evaluate(&mut fork, ports, arm, None)
    }
}

fn acquire(t: Trial, exposure: Exposure) -> Result<(Model, TokenPorts, Field, Vec<Contact>)> {
    acquire_observed(t, exposure, false)
}

fn acquire_observed(
    t: Trial,
    exposure: Exposure,
    record: bool,
) -> Result<(Model, TokenPorts, Field, Vec<Contact>)> {
    acquire_with(t, exposure, record, |class, visit, _| {
        t.appearance.frame(class, visit)
    })
}

fn acquire_with(
    t: Trial,
    exposure: Exposure,
    record: bool,
    render: impl Fn(usize, usize, usize) -> Result<Frame>,
) -> Result<(Model, TokenPorts, Field, Vec<Contact>)> {
    let (model, ports) = with_visual_parameters(t.seed, true, true, 4, t.visual)?;
    acquire_from(t, model, ports, exposure, record, render)
}

fn acquire_from(
    t: Trial,
    mut model: Model,
    ports: TokenPorts,
    exposure: Exposure,
    record: bool,
    render: impl Fn(usize, usize, usize) -> Result<Frame>,
) -> Result<(Model, TokenPorts, Field, Vec<Contact>)> {
    let mut field = Field::new(&model, &ports)?;
    field.record = record.then(|| Vec::with_capacity(64));
    t.acquire_rendered(&mut model, &ports, exposure, Some(&mut field), render)?;
    let edges = field.choose("centered")?;
    retention::modify(
        &mut model,
        &ports,
        &field,
        retention::Mode::parse("all-half")?,
    )?;
    Ok((model, ports, field, edges))
}

fn execute(t: Trial, selected: Option<(&str, u32, usize)>) -> Result<()> {
    let (origin, ports, field, edges) = acquire(t, Exposure::Paired)?;
    if let Some((rule, rate, count)) = selected {
        let random = field.randomized(&origin, &edges, t.seed ^ ((t.swap as u64) << 32));
        let (ind, other, _, shuffled) = acquire(t, Exposure::Independent)?;
        for (arm, graph, ids, links) in [
            ("local", &origin, &ports, edges.as_slice()),
            ("fixed", &origin, &ports, &edges),
            ("random", &origin, &ports, &random),
            ("base", &origin, &ports, &[]),
            ("independent", &ind, &other, &shuffled),
        ] {
            let mut s = Series::new(graph, links, ids)?;
            for k in 0..count {
                let shift = if arm == "independent" { k % 4 } else { 0 };
                s.cycle(t, ids, shift, rule, if arm == "fixed" { 0 } else { rate })?;
            }
            s.evaluate(t, ids, arm, count)?;
            if arm == "local" {
                for control in ["block-e", "block-i", "uniform"] {
                    s.evaluate(t, ids, control, count)?;
                }
            }
        }
    } else {
        for (name, rate) in std::iter::once(("fixed", 0)).chain(
            RULES
                .into_iter()
                .flat_map(|name| RATES.map(|rate| (name, rate))),
        ) {
            let mut s = Series::new(&origin, &edges, &ports)?;
            for k in 1..=16 {
                s.cycle(t, &ports, 0, name, rate)?;
                if CHECKS.contains(&k) {
                    s.evaluate(t, &ports, &format!("{name}-{rate}-{k}"), k)?;
                }
            }
        }
    }
    Ok(())
}

fn order(seed: u64) -> Result<()> {
    if !(15281..=15310).contains(&seed) {
        return Err("unknown refinement graph".into());
    }
    print_header(false);
    eprintln!("seed\tswap\tarm\tports\tweight\tcontacts\tcycles\tcancelled\tweights");
    let mut reversed = CYCLE;
    reversed.reverse();
    let orders = [CYCLE, reversed];
    for swap in 0..4 {
        for (i, first) in orders.into_iter().enumerate() {
            let (origin, ports, _, edges) = acquire(trial(first, swap, seed), Exposure::Paired)?;
            for (j, middle) in orders.into_iter().enumerate() {
                let mut s = Series::new(&origin, &edges, &ports)?;
                for _ in 0..16 {
                    s.cycle(trial(middle, swap, seed), &ports, 0, "centered", 10)?;
                }
                for (k, last) in orders.into_iter().enumerate() {
                    s.evaluate(trial(last, swap, seed), &ports, &format!("{i}{j}{k}"), 16)?;
                }
            }
        }
    }
    Ok(())
}

pub(super) fn run(args: &[String]) -> Result<()> {
    if let [cmd, tail @ ..] = args
        && cmd == "residual"
    {
        return residual::run(tail);
    }
    if let [cmd, tail @ ..] = args
        && cmd == "voltage"
    {
        return event::voltage::run(tail);
    }
    if let [cmd, tail @ ..] = args
        && cmd == "sources"
    {
        return variety::sources::run(tail);
    }
    if let [cmd, tail @ ..] = args
        && cmd == "variety"
    {
        return variety::run(tail);
    }
    if let [cmd, tail @ ..] = args
        && cmd == "consolidation"
    {
        return maturation::consolidate(tail);
    }
    if let [cmd, tail @ ..] = args
        && cmd == "maturation"
    {
        return maturation::run(tail);
    }
    if let [cmd, tail @ ..] = args
        && cmd == "event"
    {
        return event::run(tail);
    }
    if let [cmd, tail @ ..] = args
        && cmd == "scale"
    {
        return scale::run(tail);
    }
    if let [cmd, tail @ ..] = args
        && cmd == "current"
    {
        return current::run(tail);
    }
    if let [cmd, seed] = args
        && cmd == "order"
    {
        return order(seed.parse()?);
    }
    let (seed, choice) = match args {
        [series, seed] if series == "development" => (seed.parse::<u64>()?, None),
        [series, seed, choice] if series == "confirmation" => {
            let parts: Vec<_> = choice.split('-').collect();
            let [rule, rate, cycles] = parts[..] else {
                return Err("invalid learning variant".into());
            };
            let rate = rate.parse::<u32>()?;
            let cycles = cycles.parse::<usize>()?;
            if !RULES.contains(&rule) || !RATES.contains(&rate) || !CHECKS.contains(&cycles) {
                return Err("invalid learning setting".into());
            }
            (seed.parse()?, Some((rule, rate, cycles)))
        }
        _ => {
            return Err("expected refinement development SEED or confirmation SEED VARIANT".into());
        }
    };
    let mut cycle = CYCLE;
    if choice.is_some() {
        if !(15291..=15310).contains(&seed) {
            return Err("invalid confirmation".into());
        }
        cycle.reverse();
    } else if !(15281..=15290).contains(&seed) {
        return Err("invalid development".into());
    }
    print_header(false);
    eprintln!("seed\tswap\tarm\tports\tweight\tcontacts\tcycles\tcancelled\tweights");
    for shift in 0..4 {
        execute(trial(cycle, shift, seed), choice)?;
    }
    Ok(())
}

#[test]
fn feedback_changes_only_new_magnitudes_at_a_live_boundary() -> Result<()> {
    let t = trial(CYCLE, 0, 15281);
    let (model, ports, _, edges) = acquire(t, Exposure::Paired)?;
    let mut trained = Series::new(&model, &edges, &ports)?;
    let mut control = Series::new(&model, &edges, &ports)?;
    trained.cycle(t, &ports, 0, "centered", 10)?;
    control.cycle(t, &ports, 0, "fixed", 0)?;
    assert_eq!(trained.graph.next_observation_us(), 1 + 80 * 98_000);
    assert_eq!(
        trained.graph.token_activities(&ports)?,
        control.graph.token_activities(&ports)?
    );
    let frozen = control.graph.network();
    let changed = trained.graph.network();
    assert_eq!(frozen.synapse_count(), changed.synapse_count());
    let mut count = 0;
    for s in changed.synapses() {
        let old = frozen.synapse(s.id()).unwrap();
        assert_eq!((s.pre(), s.post()), (old.pre(), old.post()));
        if s.weight() != old.weight() {
            assert!(trained.paths.iter().any(|p| p.edge == s.id()));
            count += 1;
        }
    }
    assert!(count > 0);
    Ok(())
}
