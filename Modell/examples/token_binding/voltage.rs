//! Does information between spikes help the existing paired update?
use super::*;

#[derive(Clone, Copy)]
struct Window {
    gain: u32,
    low: u32,
    high: u32,
    stat: &'static str,
    rate: u32,
}

impl Window {
    fn name(self) -> String {
        format!(
            "{}-{}-{}-{}-{}",
            self.gain, self.low, self.high, self.stat, self.rate
        )
    }
    fn setting(self) -> Setting {
        Setting {
            source: "burst",
            statistic: self.stat,
            rate: self.rate,
        }
    }
    fn adjust(self, spike: f32, event: f32, v: f32) -> (f32, f32) {
        let k = self.gain as f32 / 100.;
        let f = spike + k * v;
        let z = if event == 1. {
            f.max(1. + k * self.high as f32 / 100.)
        } else {
            f.min(k * self.low as f32 / 100.)
        };
        (f, z)
    }
}

fn settings() -> Vec<Window> {
    let mut list = Vec::new();
    for gain in [0, 25, 100] {
        for (low, high) in [(25, 25), (50, 50), (75, 25)] {
            if gain == 0 && low != 25 {
                continue;
            }
            for stat in ["raw", "centered"] {
                for rate in [10, 30] {
                    list.push(Window {
                        gain,
                        low,
                        high,
                        stat,
                        rate,
                    });
                }
            }
        }
    }
    list
}

fn read(model: &Model, now: SimTime, ports: &TokenPorts) -> Result<[f32; 4]> {
    let mut values = [0.; 4];
    for (out, &id) in values.iter_mut().zip(ports.outputs()) {
        // The last update may precede the end of the image. Never advance
        // the live cell here or treat an old potential as a fresh response.
        let mut cell = model.network().neuron(id).unwrap().clone();
        cell.advance_to(now)?;
        let rest = cell.params().resting_potential;
        let width = cell.threshold() - rest;
        if width <= 0. || !width.is_finite() {
            return Err("invalid voltage range".into());
        }
        *out = ((cell.membrane_potential() - rest) / width).clamp(0., 1.);
    }
    Ok(values)
}

fn practice(
    t: Trial,
    graph: &Model,
    ports: &TokenPorts,
    edges: &[Contact],
    setting: Option<Window>,
    arm: &str,
) -> Result<()> {
    let mut s = Series::new(graph, edges, ports)?;
    let mut link = Feedback::new(
        &s,
        ports,
        setting.unwrap_or_else(|| settings()[0]).setting(),
    )?;
    let mut measurements = vec![];
    for k in 0..16 {
        let shift = if arm == "independent" { k % 4 } else { 0 };
        let mut v = vec![];
        let samples = s.present_observed(
            t,
            ports,
            shift,
            |class, visit| t.appearance.frame(class, visit),
            |m, now| {
                v.push(read(m, now, ports)?);
                Ok(())
            },
        )?;
        for (j, cue) in link.0.iter_mut().enumerate() {
            let mut adjusted = vec![];
            let avg = v.iter().map(|x| x[j]).sum::<f32>() / 16.;
            for (i, (x, z)) in samples.iter().enumerate() {
                let (spike, event) = cue.events(x, z);
                measurements.push(format!("{}:{}:{}", spike, event, v[i][j]));
                if let Some(window) = setting {
                    let potential = match arm {
                        "average" => avg,
                        "shifted" => v[(i + 15) % 16][j],
                        _ => v[i][j],
                    };
                    adjusted.push(window.adjust(spike, event, potential));
                }
            }
            cue.adjusted = adjusted;
        }
        if !s.paths.is_empty() {
            s.update(&samples, "centered", 10, setting.map(|_| &link))?;
        }
    }
    let trace = measurements.join(",");
    let show = |name| s.measure_with(t, ports, name, 16, |_| Ok(format!("\t{trace}")));
    show(arm)?;
    if arm == "local" {
        show("block-e")?;
        show("block-i")?;
    }
    Ok(())
}

pub(in super::super) fn run(args: &[String]) -> Result<()> {
    let (seed, choice) = match args {
        [cmd, seed] if cmd == "development" => (seed.parse::<u64>()?, None),
        [cmd, seed, name] if cmd == "confirmation" => (
            seed.parse()?,
            Some(
                settings()
                    .into_iter()
                    .find(|w| w.gain > 0 && w.name() == *name)
                    .ok_or("invalid voltage setting")?,
            ),
        ),
        _ => return Err("expected voltage development SEED or confirmation SEED SETTING".into()),
    };
    let allowed = if choice.is_some() {
        15491..=15510
    } else {
        15481..=15490
    };
    if !allowed.contains(&seed) {
        return Err("invalid voltage seed".into());
    }
    print_header(false);
    eprintln!("seed\tswap\tarm\tports\tweight\tcontacts\tcycles\tcancelled\tweights\tvoltage");
    let mut cycle = CYCLE;
    if choice.is_some() {
        cycle.reverse();
    }
    for swap in 0..4 {
        let t = trial(cycle, swap, seed);
        let (g, p, f, edges) = acquire(t, Exposure::Paired)?;
        practice(t, &g, &p, &edges, None, "fixed")?;
        if let Some(w) = choice {
            for name in ["local", "average", "shifted"] {
                practice(t, &g, &p, &edges, choice, name)?;
            }
            practice(t, &g, &p, &edges, Some(Window { gain: 0, ..w }), "zero")?;
            let shuffled = f.randomized(&g, &edges, seed ^ ((swap as u64) << 32));
            let (other, ids, _, independent) = acquire(t, Exposure::Independent)?;
            practice(t, &g, &p, &[], choice, "base")?;
            practice(t, &g, &p, &shuffled, choice, "random")?;
            practice(t, &other, &ids, &independent, choice, "independent")?;
        } else {
            for w in settings() {
                practice(t, &g, &p, &edges, Some(w), &w.name())?;
            }
        }
    }
    Ok(())
}

#[test]
fn zero_gain_is_the_original_event_rule() {
    for w in settings().into_iter().filter(|w| w.gain == 0) {
        for y in [0., 1.] {
            for b in [0., 1.] {
                for v in [0., 0.4, 1.] {
                    assert_eq!(w.adjust(y, b, v), (y, b));
                }
            }
        }
    }
}
