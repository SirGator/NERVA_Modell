//! Use the same local mean correction as in continuous direct token graphs.
use super::*;
use nerva::development::LocalResponse;

const TARGETS: [&str; 5] = ["half", "paired", "high", "low-set", "high-set"];
const RATES: [u32; 2] = [3, 15];

#[derive(Clone, Copy)]
pub(super) struct Regulation {
    target: &'static str,
    rate: u32,
}

impl Regulation {
    fn name(self) -> String {
        format!("{}-{}", self.target, self.rate)
    }

    pub(super) fn apply(
        self,
        s: &mut Series,
        ports: &TokenPorts,
        samples: &[(Vec<f32>, Vec<f32>)],
    ) -> Result<()> {
        let mut next = vec![];
        for &id in ports.outputs() {
            let cell = s.graph.network().neuron(id).unwrap();
            let tau = cell.params().membrane_tau_us / 1_000_000.;
            let current = cell.intrinsic_current();
            let row = s.field.ids.iter().position(|&i| i == id).unwrap();
            let mut observed = LocalResponse::<0>::default();
            for (image, later) in samples {
                let target = match self.target {
                    "half" => 0.5 * later[row],
                    "paired" => later[row],
                    "high" => 1.5 * later[row],
                    "low-set" => 0.2,
                    "high-set" => 0.35,
                    _ => unreachable!(),
                };
                observed.observe(&[], target - image[row])?;
            }
            assert_eq!(observed.samples(), 16);
            let bias = observed.adjusted_baseline(
                (current * tau).clamp(-0.5, 0.5),
                self.rate as f32 / 100.,
                0.5,
            )?;
            next.push(bias / tau);
        }
        s.graph.diagnostic_output_currents(ports, &next)
    }
}

pub(super) fn intervene(model: &mut Model, ports: &TokenPorts, arm: &str) -> Result<String> {
    let mut currents: Vec<_> = ports
        .outputs()
        .iter()
        .map(|&id| model.network().neuron(id).unwrap().intrinsic_current())
        .collect();
    if matches!(arm, "mean" | "off") {
        let b = if arm == "mean" {
            currents.iter().sum::<f32>() / currents.len() as f32
        } else {
            0.
        };
        currents.fill(b);
        model.diagnostic_output_currents(ports, &currents)?;
    }
    Ok(format!(
        "\t{}",
        currents
            .iter()
            .map(f32::to_string)
            .collect::<Vec<_>>()
            .join(",")
    ))
}

fn grid() -> impl Iterator<Item = Regulation> {
    RATES
        .into_iter()
        .flat_map(|rate| TARGETS.map(move |target| Regulation { target, rate }))
}

fn train(
    t: Trial,
    origin: &Model,
    ports: &TokenPorts,
    edges: &[Contact],
    regulation: Option<Regulation>,
    name: &str,
) -> Result<()> {
    let mut s = Series::new(origin, edges, ports)?;
    s.regulation = regulation;
    for k in 0..16 {
        s.cycle(
            t,
            ports,
            if name == "independent" { k % 4 } else { 0 },
            "centered",
            10,
        )?;
    }
    s.measure(t, ports, name, 16, true)?;
    if name == "local" {
        for arm in ["mean", "off", "block-e", "block-i"] {
            s.measure(t, ports, arm, 16, true)?;
        }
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
                    .ok_or("unknown current rule")?,
            ),
        ),
        _ => return Err("expected current development SEED or confirmation SEED SETTING".into()),
    };
    let allowed = if choice.is_some() {
        15321..=15340
    } else {
        15311..=15320
    };
    if !allowed.contains(&seed) {
        return Err("invalid current seed".into());
    }
    print_header(false);
    eprintln!("seed\tswap\tarm\tports\tweight\tcontacts\tcycles\tcancelled\tweights\tcurrents");
    let mut cycle = CYCLE;
    cycle.reverse();
    for swap in 0..4 {
        let t = trial(cycle, swap, seed);
        let (origin, ports, field, edges) = acquire(t, Exposure::Paired)?;
        train(t, &origin, &ports, &edges, None, "fixed")?;
        if choice.is_some() {
            train(t, &origin, &ports, &edges, choice, "local")?;
            train(t, &origin, &ports, &[], choice, "base")?;
            let shuffled = field.randomized(&origin, &edges, seed ^ ((swap as u64) << 32));
            train(t, &origin, &ports, &shuffled, choice, "random")?;
            let (other, ids, _, independent) = acquire(t, Exposure::Independent)?;
            train(t, &other, &ids, &independent, choice, "independent")?;
        } else {
            for regulation in grid() {
                train(
                    t,
                    &origin,
                    &ports,
                    &edges,
                    Some(regulation),
                    &regulation.name(),
                )?;
            }
        }
    }
    Ok(())
}

#[test]
fn live_current_and_weight_batches_respect_the_observation_boundary() -> Result<()> {
    let (origin, ports, _, edges) = acquire(trial(CYCLE, 1, 15311), Exposure::Paired)?;
    let mut trained = Series::new(&origin, &edges, &ports)?;
    let start = trained.graph.next_observation_us();
    let before = trained.graph.diagnostic_fork()?;
    let graph = &mut trained.graph;
    assert!(graph.same_replay_state(&before));
    assert!(graph.diagnostic_output_currents(&ports, &[0.; 3]).is_err());
    assert!(
        graph
            .diagnostic_output_currents(&ports, &[1., 2., f32::NAN, 4.])
            .is_err()
    );
    let first = trained.paths[0].edge;
    assert!(
        graph
            .diagnostic_contact_weights(&[
                (first, Weight::new(0.1)?),
                (SynapseId(u64::MAX), Weight::new(0.2)?),
            ])
            .is_err()
    );
    assert!(graph.same_replay_state(&before));
    graph.diagnostic_contact_weights(&[(first, Weight::new(0.1)?)])?;
    assert_eq!(graph.network().synapse(first).unwrap().weight().get(), 0.1);
    let currents = [1., -0.5, 0., 2.];
    graph.diagnostic_output_currents(&ports, &currents)?;
    assert_eq!(graph.next_observation_us(), start);
    assert_eq!(
        graph.token_activities(&ports)?,
        before.token_activities(&ports)?
    );
    for cell in graph.network().neurons() {
        let old = before
            .network()
            .neuron(cell.id())
            .unwrap()
            .intrinsic_current();
        let wanted = ports
            .outputs()
            .iter()
            .position(|&id| id == cell.id())
            .map_or(old, |i| currents[i]);
        assert_eq!(cell.intrinsic_current(), wanted);
    }
    Ok(())
}

#[test]
fn homeostasis_keeps_zero_error_and_clamps_the_cell_baseline() -> Result<()> {
    let (origin, ports, _, edges) = acquire(trial(CYCLE, 2, 15311), Exposure::Paired)?;
    let mut series = Series::new(&origin, &edges, &ports)?;
    let n = series.field.ids.len();
    let rule = Regulation {
        target: "paired",
        rate: 15,
    };
    let episode = vec![(vec![0.5; n], vec![0.5; n]); 16];
    rule.apply(&mut series, &ports, &episode)?;
    for &id in ports.outputs() {
        assert_eq!(
            series
                .graph
                .network()
                .neuron(id)
                .unwrap()
                .intrinsic_current(),
            0.
        );
    }
    for (f, z, want) in [(0., 10., 0.5), (10., 0., -0.5)] {
        rule.apply(&mut series, &ports, &vec![(vec![f; n], vec![z; n]); 16])?;
        for &id in ports.outputs() {
            let neuron = series.graph.network().neuron(id).unwrap();
            let tau = neuron.params().membrane_tau_us / 1_000_000.;
            assert!((neuron.intrinsic_current() * tau - want).abs() < 1e-6);
        }
    }
    Ok(())
}
