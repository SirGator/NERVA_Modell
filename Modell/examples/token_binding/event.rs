//! Existing paired input/output neurons supply the two local observations.
//! Only the independent diagnostic below knows the training assignments.
use super::*;
#[path = "voltage.rs"]
pub(super) mod voltage;

const SOURCES: [&str; 3] = ["own", "paired", "burst"];
#[derive(Clone, Copy)]
struct Setting {
    source: &'static str,
    statistic: &'static str,
    rate: u32,
}
impl Setting {
    fn name(self) -> String {
        format!("{}-{}-{}", self.source, self.statistic, self.rate)
    }
}
fn grid() -> impl Iterator<Item = Setting> {
    [3, 10, 30].into_iter().flat_map(|rate| {
        SOURCES.into_iter().flat_map(move |source| {
            ["raw", "centered"].map(move |statistic| Setting {
                source,
                statistic,
                rate,
            })
        })
    })
}

pub(super) struct Cue {
    output: usize,
    input: usize,
    source: &'static str,
    pub(super) statistic: &'static str,
    pub(super) rule: PairingRule,
    adjusted: Vec<(f32, f32)>,
}
impl Cue {
    fn responses(&self, later: &[f32]) -> [bool; 3] {
        [
            later[self.output] > 0.25,
            later[self.input] > 0.25,
            later[self.input] > 2.,
        ]
    }
    pub(super) fn response(&self, k: usize, image: &[f32], later: &[f32]) -> (f32, f32) {
        if self.adjusted.is_empty() {
            self.events(image, later)
        } else {
            self.adjusted[k]
        }
    }

    fn events(&self, image: &[f32], later: &[f32]) -> (f32, f32) {
        let response = self.responses(later);
        let selected = match self.source {
            "own" => response[0],
            "paired" => response[1],
            "burst" => response[2],
            _ => unreachable!(),
        };
        (f32::from(image[self.output] > 0.25), f32::from(selected))
    }
}
pub(super) struct Feedback(Vec<Cue>);
impl Feedback {
    fn new(s: &Series, ports: &TokenPorts, setting: Setting) -> Result<Self> {
        let rule = PairingRule::new(
            16,
            0.01,
            1e-6,
            setting.rate as f32 / 1000.,
            Weight::new(0.25)?,
        )?;
        let pos = |id| s.field.ids.iter().position(|&i| i == id).unwrap();
        let mut map = vec![];
        let graph = s.graph.network();
        for (&i, &j) in ports.inputs().iter().zip(ports.outputs()) {
            let neighbor = graph.incoming_synapse_ids(j).iter().any(|&link| {
                let contact = graph.synapse(link).unwrap();
                contact.pre() == i && contact.is_enabled()
            });
            assert!(neighbor && graph.neuron(i).unwrap().polarity() == Polarity::Excitatory);
            for id in [i, j] {
                assert_eq!(
                    graph.neuron(id).unwrap().params().activity_trace_tau_us,
                    50000.
                );
            }
            map.push(Cue {
                input: pos(i),
                output: pos(j),
                source: setting.source,
                statistic: setting.statistic,
                rule,
                adjusted: vec![],
            });
        }
        Ok(Self(map))
    }
    pub(super) fn receiver(&self, row: usize) -> Option<&Cue> {
        self.0.iter().find(|c| c.output == row)
    }
}

/// Counts for the report. Excluded from the local update, including selection.
#[derive(Default)]
struct Counts([[usize; 2]; 3]);
impl Counts {
    fn observe(&mut self, coupling: &Feedback, samples: &[Sample], t: Trial, shift: usize) {
        for (c, (_, late)) in t.cycle.into_iter().zip(samples) {
            let hit = (c + t.swap + shift) % 4;
            for (j, pair) in coupling.0.iter().enumerate() {
                for (i, present) in pair.responses(late).into_iter().enumerate() {
                    self.0[i][usize::from(j != hit)] += usize::from(present);
                }
            }
        }
    }
    fn text(&self) -> String {
        self.0
            .iter()
            .flatten()
            .map(usize::to_string)
            .collect::<Vec<_>>()
            .join(",")
    }
}

fn train(
    t: Trial,
    graph: &Model,
    ports: &TokenPorts,
    edges: &[Contact],
    setting: Option<Setting>,
    name: &str,
) -> Result<()> {
    let mut s = Series::new(graph, edges, ports)?;
    let mapping = Feedback::new(&s, ports, setting.unwrap_or_else(|| grid().next().unwrap()))?;
    let mut counts = Counts::default();
    for k in 0..16 {
        let shift = if name == "independent" { k % 4 } else { 0 };
        let samples = s.present(t, ports, shift)?;
        counts.observe(&mapping, &samples, t, shift);
        if !s.paths.is_empty() {
            s.update(&samples, "centered", 10, setting.map(|_| &mapping))?;
        }
    }
    let evaluate =
        |arm: &str| s.measure_with(t, ports, arm, 16, |_| Ok(format!("\t{}", counts.text())));
    evaluate(name)?;
    if name == "local" {
        evaluate("block-e")?;
        evaluate("block-i")?;
    }
    Ok(())
}

pub(super) fn run(args: &[String]) -> Result<()> {
    let (seed, choice) = match args {
        [cmd, seed] if cmd == "development" => (seed.parse::<u64>()?, None),
        [cmd, seed, arm] if cmd == "confirmation" => (
            seed.parse()?,
            Some(
                grid()
                    .find(|r| r.name() == *arm)
                    .ok_or("unknown event setting")?,
            ),
        ),
        _ => return Err("expected event development SEED or confirmation SEED SETTING".into()),
    };
    let allowed = if choice.is_some() {
        15381..=15400
    } else {
        15371..=15380
    };
    if !allowed.contains(&seed) {
        return Err("invalid event seed".into());
    }
    print_header(false);
    eprintln!("seed\tswap\tarm\tports\tweight\tcontacts\tcycles\tcancelled\tweights\tevents");
    let mut cycle = CYCLE;
    cycle.reverse();
    for swap in 0..4 {
        let t = trial(cycle, swap, seed);
        let (origin, ports, field, edges) = acquire(t, Exposure::Paired)?;
        train(t, &origin, &ports, &edges, None, "fixed")?;
        if let Some(selected) = choice {
            for source in SOURCES {
                let name = if source == selected.source {
                    "local"
                } else {
                    source
                };
                train(
                    t,
                    &origin,
                    &ports,
                    &edges,
                    Some(Setting { source, ..selected }),
                    name,
                )?;
            }
            let shuffled = field.randomized(&origin, &edges, seed ^ ((swap as u64) << 32));
            let (other, ids, _, independent) = acquire(t, Exposure::Independent)?;
            train(t, &origin, &ports, &[], choice, "base")?;
            train(t, &origin, &ports, &shuffled, choice, "random")?;
            train(t, &other, &ids, &independent, choice, "independent")?;
        } else {
            for setting in grid() {
                train(t, &origin, &ports, &edges, Some(setting), &setting.name())?;
            }
        }
    }
    Ok(())
}

#[test]
fn agreement_gives_zero_update_at_an_output_even_with_active_sources() -> Result<()> {
    let (graph, ports, _, edges) = acquire(trial(CYCLE, 0, 15371), Exposure::Paired)?;
    let mut s = Series::new(&graph, &edges, &ports)?;
    let before = s.graph.diagnostic_fork()?;
    let n = s.field.ids.len();
    let mut samples = vec![];
    for k in 0..16 {
        let v = if k % 2 == 0 { 3. } else { 0. };
        samples.push((vec![v; n], vec![v; n]));
    }
    for choice in grid() {
        let feedback = Feedback::new(&s, &ports, choice)?;
        s.update(&samples, "centered", 10, Some(&feedback))?;
    }
    for path in &s.paths {
        let weight = |g: &Model| g.network().synapse(path.edge).unwrap().weight();
        assert_eq!(weight(&s.graph), weight(&before));
    }
    Ok(())
}

#[test]
fn later_events_have_distinct_local_sources_and_strict_thresholds() -> Result<()> {
    let rule = PairingRule::new(1, 0.01, 1e-6, 0.01, Weight::new(0.25)?)?;
    let mut c = Cue {
        output: 0,
        input: 1,
        source: "own",
        statistic: "raw",
        rule,
        adjusted: vec![],
    };
    let now = [0.3, 1., 8.];
    let later = [0.25, 2., 9.];
    assert_eq!(c.events(&now, &later), (1., 0.));
    c.source = "paired";
    assert_eq!(c.events(&now, &later), (1., 1.));
    c.source = "burst";
    assert_eq!(c.events(&now, &later), (1., 0.));
    assert_eq!(c.events(&now, &[0., 2.01, 0.]), (1., 1.));
    Ok(())
}
