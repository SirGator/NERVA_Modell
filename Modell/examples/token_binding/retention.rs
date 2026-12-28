//! Test whether local spike statistics can identify which old afferents
//! to keep. A matched control preserves mass separately per receiver/sign.
use super::*;
use crate::SynapseId;
use nerva::development::ContactSupport;

pub(super) struct Existing {
    row: usize,
    id: SynapseId,
    support: ContactSupport,
}

impl Existing {
    pub(super) fn observe(
        &mut self,
        early: &[f32],
        late: &[f32],
        receiver: [f32; 2],
    ) -> Result<()> {
        self.support
            .observe([early[self.row], late[self.row]], receiver)?;
        Ok(())
    }
}

pub(super) fn existing(model: &Model, ids: &[NeuronId], target: NeuronId) -> Result<Vec<Existing>> {
    let net = model.network();
    let mut list = Vec::new();
    for &id in net.incoming_synapse_ids(target) {
        let source = net.synapse(id).unwrap().pre();
        let row = ids
            .iter()
            .position(|&i| i == source)
            .ok_or("port has an external afferent")?;
        list.push(Existing {
            row,
            id,
            support: Default::default(),
        });
    }
    Ok(list)
}

#[derive(Clone, Copy)]
pub(super) struct Mode {
    all: bool,
    exponent: f64,
    uniform: bool,
}
const GRID: [&str; 6] = [
    "out-half", "out-one", "out-two", "all-half", "all-one", "all-two",
];
const UNCHANGED: Mode = Mode {
    all: true,
    exponent: 0.,
    uniform: false,
};

impl Mode {
    pub(super) fn parse(name: &str) -> Result<Self> {
        let index = GRID
            .iter()
            .position(|&v| v == name)
            .ok_or("unknown retention setting")?;
        Ok(Self {
            all: index >= 3,
            exponent: [0.5, 1., 2.][index % 3],
            uniform: false,
        })
    }

    fn scale(self, r: f64) -> f64 {
        if self.exponent < 0. {
            0.
        } else if self.exponent == 0. {
            1.
        } else {
            r.powf(self.exponent)
        }
    }
}

pub(super) fn modify(
    model: &mut Model,
    ports: &TokenPorts,
    field: &Field,
    mode: Mode,
) -> Result<String> {
    use std::fmt::Write;
    let mut log = String::from("\t");
    for site in &field.sites {
        let target = field.ids[site.row];
        let active = mode.all || ports.outputs().contains(&target);
        for p in [Polarity::Excitatory, Polarity::Inhibitory] {
            let sign = if p == Polarity::Excitatory { "E" } else { "I" };
            let mut rows = Vec::new();
            let (mut initial, mut projected) = (0., 0.);
            let net = model.network();
            for c in &site.existing {
                let edge = net.synapse(c.id).unwrap();
                if net.neuron(edge.pre()).unwrap().polarity() != p {
                    continue;
                }
                assert_eq!(edge.post(), target);
                assert_eq!(c.support.samples(), 64);
                let old = f64::from(edge.weight().get());
                let r = c.support.strength(p);
                let new = if active { old * mode.scale(r) } else { old };
                initial += old;
                projected += new;
                rows.push((c.id, edge.pre(), r, old, new));
            }
            let factor = if initial > 0. {
                projected / initial
            } else {
                0.
            };
            let mut total = 0.;
            for (id, source, r, old, proposal) in rows {
                let new = if mode.uniform { old * factor } else { proposal } as f32;
                assert!((0.0..=old as f32).contains(&new));
                if old as f32 != new {
                    model.diagnostic_synapse_weight(id, new)?;
                }
                total += f64::from(new);
                if log.len() > 1 {
                    log.push(',');
                }
                write!(
                    log,
                    "{}:{}>{}:{}:{}:{}:{}",
                    id.0, source.0, target.0, sign, old, r, new
                )?;
            }
            assert!((total - projected).abs() < 1e-5);
        }
    }
    Ok(log)
}

fn execute(t: Trial, choice: Option<&str>) -> Result<()> {
    let (mut model, ports) = with_visual_parameters(t.seed, true, true, 4, t.visual)?;
    let mut field = Field::new(&model, &ports)?;
    t.acquire(&mut model, &ports, Exposure::Paired, Some(&mut field))?;
    let edges = field.choose("centered")?;
    let check = |name, mode| t.probe_with(&model, &ports, name, &edges, Some((&field, mode)));
    check("unchanged", UNCHANGED)?;
    if let Some(chosen) = choice {
        let mode = Mode::parse(chosen)?;
        check(
            "uniform",
            Mode {
                uniform: true,
                ..mode
            },
        )?;
        check(
            "zero",
            Mode {
                exponent: -1.,
                ..mode
            },
        )?;
        for name in ["local", "block-e", "block-i"] {
            check(name, mode)?;
        }
        t.probe_with(&model, &ports, "base", &[], Some((&field, mode)))?;
        let random = field.randomized(&model, &edges, t.seed ^ ((t.swap as u64) << 32));
        t.probe_with(&model, &ports, "random", &random, Some((&field, mode)))?;
        let (mut other, ids) = with_visual_parameters(t.seed, true, true, 4, t.visual)?;
        let mut observer = Field::new(&other, &ids)?;
        t.acquire(&mut other, &ids, Exposure::Independent, Some(&mut observer))?;
        t.probe_with(
            &other,
            &ids,
            "independent",
            &observer.choose("centered")?,
            Some((&observer, mode)),
        )?;
    } else {
        check(
            "zero",
            Mode {
                exponent: -1.,
                ..UNCHANGED
            },
        )?;
        for name in GRID {
            check(name, Mode::parse(name)?)?;
        }
    }
    Ok(())
}

pub(super) fn run(args: &[String]) -> Result<()> {
    let (seed, choice) = match args {
        [series, seed] if series == "development" => (seed.parse::<u64>()?, None),
        [series, seed, choice] if series == "confirmation" && GRID.contains(&choice.as_str()) => {
            (seed.parse::<u64>()?, Some(choice.as_str()))
        }
        _ => return Err("expected retention development SEED or confirmation SEED VARIANT".into()),
    };
    let mut cycle = CYCLE;
    if choice.is_some() {
        if !(15261..=15280).contains(&seed) {
            return Err("invalid retention seed".into());
        }
        cycle.reverse();
    } else if !(15071..=15080).contains(&seed) {
        return Err("invalid development seed".into());
    }
    print_header(false);
    eprintln!("seed\tswap\tarm\tports\tweight\tcontacts\tprior");
    for swap in 0..4 {
        execute(trial(cycle, swap, seed), choice)?;
    }
    Ok(())
}
