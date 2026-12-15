//! LR-0077. Native experiment boundary. Neurons see physical inputs only.
//! All decisions, eligibility criteria and scoring remain in the offline analysis.
#[path = "aesm/graph.rs"]
mod graph;

use nerva::{
    config::{LearningConfig, RuntimeConfig},
    core::{Network, NeuronId, SimTime},
    development::retina::{AfferentLayout, Change, RetinalProjection},
    framework::{
        GraphBuilder,
        aesm::{Aesm, AesmConfig, Budget, Conduction, Growth, Protection, Reservoir, Wiring},
    },
    learning::PairStdp,
    runtime::ObservationEvent,
};
use serde::Deserialize;
use serde_json::{Value, json};
use std::io;

type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;
const FRAME: u64 = 32_000;

#[derive(Clone, Copy, Deserialize)]
#[serde(deny_unknown_fields)]
struct Settings {
    n: usize,
    seed: u64,
    mixed: bool,
    refill: Option<u64>,
    delay: bool,
    wiring: bool,
    stdp: bool,
    lock: Option<bool>,
    growth: bool,
    mobile: bool,
    center: Option<f32>,
}
#[derive(Clone, Copy, Deserialize)]
#[serde(deny_unknown_fields)]
struct Exposure {
    probe: bool,
    first: Option<usize>,
    second: Option<usize>,
    gap: u64,
    omit: bool,
    drive: bool,
}
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Session {
    cfg: Settings,
    ports: Vec<u64>,
    images: Vec<Vec<Change>>,
    frames: Vec<Exposure>,
    #[serde(default)]
    restore_weights: bool,
}

fn initialize(cfg: Settings, restore: Option<&Network>) -> Result<Aesm> {
    if cfg.mobile {
        return Err("retired motion experiment: use stationary/archive.sh for LR-0077".into());
    }
    let rule = LearningConfig {
        enabled: true,
        a_plus: 0.005,
        a_minus: 0.0056,
        tau_plus_us: 2000.,
        tau_minus_us: 2000.,
        stdp_window_us: 3500,
        max_weight: 1.,
        ..Default::default()
    };
    rule.validate()?;
    let system = AesmConfig {
        budget: cfg.refill.map(|refill| Budget {
            capacity: 64,
            initial: 64,
            refill,
        }),
        conduction: cfg.delay.then_some(Conduction {
            min_us: 1000,
            max_us: 3500,
            step_us: 100,
            window_us: 3500,
            confirmations: 2,
        }),
        wiring: cfg.wiring.then_some(Wiring {
            radius: 0.9,
            max_in: 10,
            confirmations: 2,
            window_us: 3500,
            delay_us: 1500,
            weight: 0.4,
            prune_after: 12,
        }),
        weight_plasticity: cfg.stdp,
        growth: cfg.growth.then(Growth::default),
        reservoirs: cfg
            .center
            .into_iter()
            .map(|x| Reservoir {
                center: nerva::math::Position3D::new(x, 1., 1.),
                radius: 1.2,
                budget: Budget {
                    capacity: 256,
                    initial: 0,
                    refill: 128,
                },
                transfer: 8,
            })
            .collect(),
        protection: cfg.lock.map(|lock| Protection {
            window_us: 3500,
            confirmations: 2,
            hold_windows: 16,
            lock,
        }),
        ..Default::default()
    };
    let mut net = graph::build(cfg.n, cfg.seed, cfg.mixed)?;
    if let Some(live) = restore {
        if cfg.growth || cfg.delay || cfg.wiring || net.synapse_count() != live.synapse_count() {
            return Err("isolated weight transfer requires an unchanged graph".into());
        }
        for edge in net.synapses_mut() {
            let other = live.synapse(edge.id()).ok_or("missing transfer contact")?;
            if other.pre() != edge.pre()
                || other.post() != edge.post()
                || other.delay_us() != edge.delay_us()
            {
                return Err("transfer endpoint changed".into());
            }
            let w = other.weight();
            edge.set_weight_clamped(w, w, w)?;
        }
    }
    Ok(
        GraphBuilder::new(net, PairStdp::new(&rule), RuntimeConfig::default(), 5.)
            .build_aesm(system)?,
    )
}

fn currents(session: &Session) -> Result<Vec<Vec<f32>>> {
    let n = session.cfg.n;
    if session.ports.len() != n / 4
        || session.ports.iter().any(|&i| i as usize >= n)
        || session
            .ports
            .iter()
            .collect::<std::collections::BTreeSet<_>>()
            .len()
            != n / 4
    {
        return Err("invalid stimulus geometry".into());
    }
    if session.images.is_empty() {
        let mut data = vec![vec![0.; n]; 2];
        for (k, &j) in session.ports.iter().enumerate() {
            data[k / (n / 8)][j as usize] = 1.6;
        }
        return Ok(data);
    }
    if n != 256 || session.images.len() != 4 {
        return Err("unexpected replay".into());
    }
    // Projection and dose are held at the LR-0074 Debian calibration.
    // No calls to finish, hence no retinal learning.
    let mut eye = RetinalProjection::with_layout(
        1280,
        800,
        session.ports.iter().copied().map(NeuronId).collect(),
        session.cfg.seed + 710_000,
        AfferentLayout::RepeatedBranches,
    )?;
    let mut rows = vec![];
    for (i, image) in session.images.iter().enumerate() {
        let mut row = vec![0f64; n];
        for (id, v) in eye.project(image, SimTime(i as u64 + 1))? {
            row[id.0 as usize] += f64::from(v);
        }
        rows.push(
            row.into_iter()
                .map(|a| (a * 0.3305686925982451) as f32)
                .collect(),
        );
    }
    Ok(rows)
}

fn run_frame(
    sys: &mut Aesm,
    at: u64,
    session: &Session,
    row: &[Vec<f32>],
    frame: Exposure,
) -> Result<Value> {
    if frame.probe && frame.drive {
        return Err("training pulse in probe".into());
    }
    for (index, t) in [(frame.first, 1000), (frame.second, 1000 + frame.gap)] {
        if let Some(i) = index {
            let values = row.get(i).ok_or("invalid physical input")?;
            for (k, &j) in session.ports.iter().enumerate() {
                let v = values[j as usize];
                if v > 0. && !(frame.omit && k % 4 == 0) {
                    sys.schedule_external_input(SimTime(at + t), NeuronId(j), v)?;
                }
            }
        }
    }
    if frame.drive {
        for j in 0..session.cfg.n {
            sys.schedule_external_input(SimTime(at + 4200), NeuronId(j as u64), 0.2)?;
        }
    }
    // Classify arrivals from positions at the start of the window, before
    // the development step can move or retire a cell.
    let sites = sys
        .network()
        .neurons()
        .map(|n| (n.id(), n.position()))
        .collect::<std::collections::BTreeMap<_, _>>();
    let report = sys.run_window(SimTime(at + FRAME), !frame.probe)?;
    let mut spikes = vec![];
    let mut far_arrivals = 0;
    for event in report.events {
        match event {
            ObservationEvent::SpikeEmitted(s) => spikes.push((s.time.0 - at, s.neuron_id.0)),
            ObservationEvent::SynapticArrival { source, target, .. }
                if sites[&source].distance_to(sites[&target]) >= graph::FAR =>
            {
                far_arrivals += 1
            }
            _ => (),
        }
    }
    Ok(json!({"at":at,"spikes":spikes,"far_arrivals":far_arrivals,"stats":report.stats}))
}

fn run(session: Session) -> Result<Value> {
    let mut state = initialize(session.cfg, None)?;
    let rows = currents(&session)?;
    let initial = graph::snapshot(state.network());
    let mut at = 0;
    let mut outputs = vec![];
    for &frame in &session.frames {
        let result = if frame.probe {
            let mut probe = if session.restore_weights {
                initialize(session.cfg, Some(state.network()))?
            } else {
                state.fork()?
            };
            run_frame(&mut probe, at, &session, &rows, frame)?
        } else {
            let result = run_frame(&mut state, at, &session, &rows, frame)?;
            at += FRAME;
            result
        };
        outputs.push(result);
    }
    Ok(
        json!({"initial":initial,"end":graph::snapshot(state.network()),"currents":rows,"sim_us":at,"events":outputs}),
    )
}

fn main() -> Result<()> {
    let session = serde_json::from_reader(io::stdin().lock())?;
    serde_json::to_writer(io::stdout().lock(), &run(session)?)?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    fn fixed(restore_weights: bool) -> Session {
        let train = Exposure {
            probe: false,
            first: Some(0),
            second: Some(1),
            gap: 2000,
            drive: true,
            omit: false,
        };
        let probe = Exposure {
            probe: true,
            drive: false,
            ..train
        };
        Session {
            cfg: Settings {
                n: 128,
                seed: 1601,
                mixed: false,
                refill: Some(29),
                delay: false,
                wiring: false,
                stdp: true,
                lock: None,
                mobile: false,
                growth: false,
                center: None,
            },
            ports: (0..32).collect(),
            images: vec![],
            frames: vec![train, probe, train],
            restore_weights,
        }
    }
    #[test]
    fn archived_motion_is_rejected() {
        let mut job = fixed(false);
        job.cfg.mobile = true;
        assert!(run(job).is_err());
    }
    #[test]
    fn both_probe_paths_preserve_training() -> Result<()> {
        let live = run(fixed(false))?;
        let cold = run(fixed(true))?;
        let mut no_probe = fixed(false);
        no_probe.frames.remove(1);
        let short = run(no_probe)?;
        assert_eq!(live["end"], cold["end"]);
        assert_eq!(cold["end"], short["end"]);
        assert_eq!(live["events"][2], short["events"][1]);
        assert_eq!(live["events"][2], cold["events"][2]);
        assert_eq!(live["events"][1]["stats"]["weight_changes"], 0);
        Ok(())
    }
    #[test]
    fn removal_targets_every_fourth_receptor() -> Result<()> {
        let mut session = fixed(false);
        session.frames = vec![Exposure {
            omit: true,
            ..session.frames[1]
        }];
        let out = run(session)?;
        let driven = out["events"][0]["spikes"]
            .as_array()
            .unwrap()
            .iter()
            .filter(|s| s[0] == 1000)
            .map(|s| s[1].as_u64().unwrap())
            .collect::<Vec<_>>();
        assert_eq!(driven, (0..16).filter(|i| i % 4 != 0).collect::<Vec<_>>());
        Ok(())
    }
}
