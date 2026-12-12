//! E8 and E9b. Only full images cross the input boundary. The circuit selects its
//! action before the host can supply a picture of that action's effect.
use super::*;
use std::ffi::OsString;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct View {
    before: PathBuf,
    after: PathBuf,
    cue: PathBuf,
    example: PathBuf,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Effect {
    answer: PathBuf,
}

// A distinct header protects even the zero-width control from being
// interpreted under the E8 clock. The serialized Circuit layout is unchanged.
pub(super) const FIELD_MAGIC: [u8; 8] = *b"NERVA-F9";

#[derive(Clone, Copy, PartialEq, Eq)]
enum Clock {
    Original,
    Field,
    // E9d. The whole lesson uses the same interval, including unmarked trials.
    Delayed(u64),
}

impl Clock {
    fn magic(self) -> [u8; 8] {
        match self {
            Self::Original => *b"NERVA-E2",
            Self::Field | Self::Delayed(_) => FIELD_MAGIC,
        }
    }

    fn readout(self) -> u64 {
        match self {
            Self::Original => 610,
            Self::Field | Self::Delayed(_) => 620,
        }
    }
}

fn settings(seed: u64) -> Settings {
    Settings {
        ports: 2,
        arm: Arm::Plastic,
        depression: 0.0004,
        noise_seed: Some(seed),
        noise_steps: 32,
    }
}

fn fresh(seed: u64) -> Result<Circuit> {
    Circuit::new(settings(seed))
}

fn field(seed: u64, count: usize, wiring: u64) -> Result<Circuit> {
    Circuit::with_projection(
        settings(seed),
        count,
        wiring,
        300.,
        width::Projection::Sensory,
    )
}

// Even an impulse right at the start of exploration contributes
// exp(-10000/300) > 3e-15 at readout. Test a much smaller floor to
// distinguish these events from charge left over from older windows.
const FLOOR: f32 = 1e-18;

const LEADS: [u64; 6] = [300, 700, 999, 1000, 1200, 3000];

struct Decision {
    drive: Vec<f32>,
    choice: Option<usize>,
    shift: u64,
    prior_edges: usize,
    noise: Option<Value>,
}

fn choose(
    net: &mut Circuit,
    views: &[Vec<usize>; 3],
    free: bool,
    floor: f32,
    spacing: Option<u64>,
    clock: Clock,
) -> Result<Decision> {
    // The clock is fixed for the process. A spaced presentation is always
    // a pair of distinguishable visual changes without a preceding hint.
    if let Some(gap) = spacing
        && (free
            || net.testing
            || !matches!(gap, 50 | 150 | 300 | 450 | 600)
            || !views[0].is_empty()
            || views[1].is_empty()
            || views[2].is_empty())
    {
        return Err("invalid demonstration or display interval".into());
    }
    let shift = match clock {
        Clock::Delayed(lead) => {
            if free || net.testing || spacing.is_some() || !LEADS.contains(&lead) {
                return Err("invalid timing for a delayed lesson".into());
            }
            lead - 300
        }
        _ => 0,
    };
    let prior_edges = net.sim.network().synapse_count();
    if free {
        if net.testing || views.iter().any(|v| !v.is_empty()) {
            return Err("unexpected stimulus during free exploration".into());
        }
        let noise = net.explore_above(floor)?;
        return Ok(Decision {
            drive: serde_json::from_value(noise["drive"].clone())?,
            choice: serde_json::from_value(noise["choice"].clone())?,
            shift,
            prior_edges,
            noise: Some(noise),
        });
    }
    if net.testing && (!views[0].is_empty() || !views[2].is_empty()) {
        return Err("additional display during blind test".into());
    }
    for (lag, active) in [0, shift + 600 - spacing.unwrap_or(300), shift + 600]
        .into_iter()
        .zip(views)
    {
        for &i in active {
            net.sim
                .schedule_external_input(SimTime(net.start + lag), id(i), 1.2)?;
        }
    }
    // Both the direct and the two-hop sensory routes arrive by +620.
    // E9b uses that time for its matched zero-width control as well.
    let at = SimTime(net.start + shift + clock.readout());
    net.sim.run_until(at)?;
    let (drive, peak) = net.readout(at)?;
    let choice = peak.filter(|&p| drive[p] > 0.25);
    Ok(Decision {
        drive,
        choice,
        shift,
        prior_edges,
        noise: None,
    })
}

fn observe(
    net: &mut Circuit,
    decision: Decision,
    views: &[Vec<usize>; 3],
    answer: &[usize],
) -> Result<Value> {
    let start = net.start;
    let (effect, copy) = if decision.noise.is_some() {
        (42_000, 42_440)
    } else {
        (8_000 + decision.shift, 720 + decision.shift)
    };
    if let Some(port) = decision.choice {
        net.sim
            .schedule_external_input(SimTime(start + copy), id(COPY + port), 1.2)?;
    }
    for &i in answer {
        net.sim
            .schedule_external_input(SimTime(start + effect), id(i), 1.2)?;
    }
    net.start += WINDOW;
    let mut row = net.finish(
        start,
        &views[1],
        decision.prior_edges,
        decision.drive,
        decision.choice,
    )?;
    row["views"] = json!(views);
    row["consequence"] = json!(answer);
    Ok(row)
}

fn send(out: &mut impl Write, value: &Value) -> Result<()> {
    serde_json::to_writer(&mut *out, value)?;
    writeln!(out)?;
    out.flush()?;
    Ok(())
}

pub(super) fn run(
    mut args: impl Iterator<Item = OsString>,
    mut lines: impl Iterator<Item = io::Result<String>>,
) -> Result<()> {
    let source = args.next().ok_or("missing source")?;
    let identifier = args.next().ok_or("missing seed or checkpoint")?;
    let clock = match source.to_str() {
        Some("field" | "field-resume") => Clock::Field,
        Some("new" | "resume") => Clock::Original,
        _ => return Err("unknown source".into()),
    };
    let resume = source == "resume" || source == "field-resume";
    let mut net = match source.to_str() {
        Some("new") => fresh(identifier.to_str().ok_or("invalid seed")?.parse()?)?,
        Some("field") => {
            let seed = identifier.to_str().ok_or("invalid seed")?.parse()?;
            let count = args
                .next()
                .ok_or("missing field size")?
                .to_str()
                .ok_or("invalid field size")?
                .parse()?;
            let wiring = args
                .next()
                .ok_or("missing field wiring")?
                .to_str()
                .ok_or("invalid field wiring")?
                .parse()?;
            field(seed, count, wiring)?
        }
        _ => Circuit::load_format(identifier.into(), clock.magic())?,
    };
    let hidden = net.sim.network().neuron_count() - COPY - 2 * net.cfg.ports;
    if net.cfg.ports != 2
        || (clock == Clock::Original && hidden != 0)
        || (clock == Clock::Field && !width::field_size(hidden))
        || net.noise.is_none()
        || !matches!(net.cfg.arm, Arm::Plastic)
        || net.testing
        || !net.sim.learning_enabled()
    {
        return Err("incompatible starting state".into());
    }
    let mode = args.next().ok_or("missing mode")?;
    if source == "field" && mode != "free" {
        return Err("start a sensory field with free exploration".into());
    }
    let free = mode == "free" || mode == "floor";
    let floor = if mode == "floor" { FLOOR } else { 0. };
    let spacing = if mode == "spaced" && resume {
        let n = args.next().ok_or("missing display interval")?;
        let gap = n.to_str().ok_or("invalid interval")?.parse::<u64>()?;
        if !matches!(gap, 50 | 150 | 300 | 450 | 600) {
            return Err("unregistered display interval".into());
        }
        Some(gap)
    } else {
        None
    };
    let clock = if mode == "delay" && source == "field-resume" {
        let n = args.next().ok_or("missing feedback interval")?;
        let lead = n.to_str().ok_or("invalid interval")?.parse::<u64>()?;
        if !LEADS.contains(&lead) {
            return Err("unregistered feedback interval".into());
        }
        Clock::Delayed(lead)
    } else {
        clock
    };
    let save = match mode.to_str() {
        Some("delay") if matches!(clock, Clock::Delayed(_)) => Some(PathBuf::from(
            args.next().ok_or("missing checkpoint destination")?,
        )),
        Some("spaced") if spacing.is_some() => Some(PathBuf::from(
            args.next().ok_or("missing checkpoint destination")?,
        )),
        Some("free" | "floor" | "learn") => Some(PathBuf::from(
            args.next().ok_or("missing checkpoint destination")?,
        )),
        Some("blind") if resume => {
            net.freeze_pulses(None)?;
            None
        }
        _ => return Err("invalid learning or blind mode".into()),
    };
    if args.next().is_some() || save.as_ref().is_some_and(|p| p.exists()) {
        return Err("extra option or existing checkpoint".into());
    }
    let mut out = io::stdout().lock();
    while let Some(line) = lines.next() {
        let v: View = serde_json::from_str(&line?)?;
        let before = Frame::read_ppm(&v.before)?;
        let after = Frame::read_ppm(&v.after)?;
        let cue = Frame::read_ppm(&v.cue)?;
        let example = Frame::read_ppm(&v.example)?;
        // Compare raw pixels too. In particular a difference outside the
        // strongest receptor responses cannot hide an extra blind input.
        if spacing.is_some() && before.rgb() != after.rgb() {
            return Err("unexpected hint".into());
        }
        if (net.testing || free)
            && (before.rgb() != after.rgb()
                || cue.rgb() != example.rgb()
                || free && before.rgb() != cue.rgb())
        {
            return Err("unexpected additional images".into());
        }
        let views = [
            retina::encode(&before, &after, true)?,
            retina::encode(&before, &cue, true)?,
            retina::encode(&cue, &example, true)?,
        ];
        let decision = choose(&mut net, &views, free, floor, spacing, clock)?;
        send(
            &mut out,
            &json!({"choice":decision.choice,"noise":decision.noise}),
        )?;
        let line = lines.next().ok_or("missing visual consequence")??;
        let result: Effect = serde_json::from_str(&line)?;
        let effect = retina::encode(&before, &Frame::read_ppm(&result.answer)?, true)?;
        send(&mut out, &observe(&mut net, decision, &views, &effect)?)?;
    }
    if let Some(path) = save {
        checkpoint::save(path, clock.magic(), 1, &net)?;
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn sensory_field_is_nested_and_has_no_fixed_motor_path() -> Result<()> {
        let mut smaller = Vec::new();
        for n in [0, 256, 1024, 4096, 16384, 32768, 65536, 131072] {
            let net = field(7811, n, 91)?;
            let graph = net.sim.network();
            assert_eq!(graph.neuron_count(), COPY + 4 + n);
            assert_eq!(graph.synapse_count(), 2 + 3 * n);
            for i in COPY + 2..COPY + 4 {
                assert_eq!(graph.neuron(id(i)).unwrap().threshold(), 65536.);
            }
            let mut wiring = 91;
            let mut edges = Vec::new();
            for i in 0..n {
                let post = id(COPY + 4 + i);
                let cell = graph.neuron(post).unwrap();
                assert_eq!(cell.role(), Some(NeuronRole::Processing));
                assert_eq!(cell.threshold(), 1.);
                assert_eq!(cell.params().membrane_tau_us, 300.);
                assert_eq!(cell.params().refractory_period_us, 1000);
                let inputs = width::triple(&mut wiring, COPY);
                for (j, pre) in inputs.into_iter().enumerate() {
                    let edge = graph.synapse(SynapseId((2 + 3 * i + j) as u64)).unwrap();
                    assert!(!inputs[..j].contains(&pre));
                    assert_eq!((edge.pre(), edge.post()), (id(pre), post));
                    assert_eq!((edge.delay_us(), edge.weight().get()), (10, 0.55));
                    assert!(!edge.is_plastic() && edge.is_enabled());
                    edges.push(edge.pre());
                }
            }
            assert!(edges.starts_with(&smaller));
            smaller = edges;
        }
        assert!(field(7811, 257, 91).is_err());
        assert!(field(7811, 32769, 101).is_err());
        assert!(field(7811, 131073, 101).is_err());
        Ok(())
    }

    #[test]
    fn coincidence_needs_two_inputs_of_the_same_volley() -> Result<()> {
        let [a, b, c] = width::triple(&mut 91, COPY);
        for gap in [300, 450] {
            for joined in [false, true] {
                let mut net = field(7811, 256, 91)?;
                // A shared sensor is refractory. Use the other two sources
                // together in the late volley for the positive case.
                let views = [
                    vec![],
                    vec![a],
                    if joined { vec![a, b, c] } else { vec![a, b] },
                ];
                let d = choose(&mut net, &views, false, 0., Some(gap), Clock::Field)?;
                assert_eq!(d.choice, None);
                let start = net.start;
                let row = observe(&mut net, d, &views, &[])?;
                let spikes = row["spikes"].as_array().unwrap();
                assert_eq!(spikes.contains(&json!([start + 610, COPY + 4])), joined);
            }
        }
        Ok(())
    }

    #[test]
    fn learned_motor_readout_includes_the_second_hop_at_the_deadline() -> Result<()> {
        let [a, b, c] = width::triple(&mut 91, COPY);
        let empty = [vec![], vec![], vec![]];
        for count in [0, 256] {
            let mut net = field(7811, count, 91)?;
            for _ in 0..32 {
                let d = choose(&mut net, &empty, true, 0., None, Clock::Field)?;
                let feedback = if d.choice == Some(0) {
                    vec![a, b]
                } else {
                    vec![]
                };
                observe(&mut net, d, &empty, &feedback)?;
            }
            for blind in [false, true] {
                if blind {
                    net.freeze_pulses(None)?;
                }
                let mut direct = 0.;
                let mut extra = 0.;
                for edge in net
                    .sim
                    .network()
                    .synapses()
                    .filter(|s| s.is_plastic() && s.post() == id(COPY + 2))
                {
                    if edge.pre().0 >= (COPY + 4) as u64 {
                        extra += edge.weight().get();
                    } else if [id(a), id(b)].contains(&edge.pre()) {
                        direct += edge.weight().get();
                    }
                }
                assert!(direct > 0.);
                assert_eq!(extra > 0., count > 0);
                let views = if blind {
                    [vec![], vec![a, b], vec![]]
                } else {
                    [vec![], vec![c], vec![a, b]]
                };
                let d = choose(
                    &mut net,
                    &views,
                    false,
                    0.,
                    (!blind).then_some(450),
                    Clock::Field,
                )?;
                let lag: f32 = if blind { 300. } else { 0. };
                let expected = direct * (-(lag + 10.) / 300.).exp() + extra * (-lag / 300.).exp();
                assert!(
                    (d.drive[0] - expected).abs() < 1e-5,
                    "{:?} vs {expected}",
                    d.drive
                );
                assert_eq!(d.choice, Some(0));
                observe(&mut net, d, &views, &[])?;
            }
        }
        Ok(())
    }

    #[test]
    fn even_an_empty_field_cannot_resume_on_the_old_clock() -> Result<()> {
        let path = std::env::temp_dir().join(format!("nerva-field-{}.nvm", std::process::id()));
        for count in [0, 256] {
            let state = field(7811, count, 91)?;
            checkpoint::save(&path, FIELD_MAGIC, 1, &state)?;
            let load = |source: &str| {
                run(
                    [
                        OsString::from(source),
                        path.clone().into_os_string(),
                        OsString::from("blind"),
                    ]
                    .into_iter(),
                    std::iter::empty(),
                )
            };
            assert!(load("resume").is_err());
            load("field-resume")?;
            std::fs::remove_file(&path)?;
        }
        Ok(())
    }

    #[test]
    fn only_the_chosen_port_is_copied_after_the_decision() -> Result<()> {
        let empty = [vec![], vec![], vec![]];
        let mut net = fresh(7811)?;
        for _ in 0..32 {
            let d = choose(&mut net, &empty, true, 0., None, Clock::Original)?;
            let channels: Vec<_> = d.choice.into_iter().map(|p| p + 20).collect();
            observe(&mut net, d, &empty, &channels)?;
        }
        for p in [0, 1, 0, 1, 0, 1, 0, 1] {
            let cue = [vec![], vec![100 + p, 110 + p, 120 + p], vec![20 + p]];
            let d = choose(&mut net, &cue, false, 0., None, Clock::Original)?;
            assert_eq!(d.choice, Some(p));
            let start = net.start;
            let row = observe(&mut net, d, &cue, &[20 + p])?;
            assert!(
                row["spikes"]
                    .as_array()
                    .unwrap()
                    .contains(&json!([start + 720, COPY + p]))
            );
            assert!(row["increase"].as_u64().unwrap() > 0 || row["formed"].as_u64().unwrap() > 0);
        }
        net.freeze_pulses(None)?;
        for p in 0..2 {
            let cue = [vec![], vec![100 + p, 110 + p, 120 + p], vec![]];
            for _ in 0..2 {
                let d = choose(&mut net, &cue, false, 0., None, Clock::Original)?;
                assert_eq!(d.choice, Some(p));
                let row = observe(&mut net, d, &cue, &[])?;
                assert_eq!(row["movement"], 0.);
            }
        }
        assert!(
            choose(
                &mut net,
                &[vec![1], vec![2], vec![]],
                false,
                0.,
                None,
                Clock::Original
            )
            .is_err()
        );
        assert!(
            choose(
                &mut net,
                &[vec![], vec![1], vec![2]],
                false,
                0.,
                None,
                Clock::Original
            )
            .is_err()
        );
        Ok(())
    }

    #[test]
    fn delayed_feedback_respects_refractory_boundary_and_mode() -> Result<()> {
        // Channel 1 belongs to every image, 2 to the marker and example.
        let views = [vec![1, 2], vec![1, 3], vec![1, 2, 4]];
        let mut net = field(7811, 0, 91)?;
        for lead in LEADS {
            let start = net.start;
            let d = choose(&mut net, &views, false, 0., None, Clock::Delayed(lead))?;
            assert_eq!(d.shift, lead - 300);
            let row = observe(&mut net, d, &views, &[6])?;
            let spikes = row["spikes"].as_array().unwrap();
            let at = |t: u64, cell: usize| spikes.contains(&json!([start + t, cell]));
            assert!(at(0, 1) && at(0, 2) && at(lead, 3) && at(lead + 300, 4));
            assert_eq!(at(lead, 1), lead >= 1000);
            assert_eq!(at(lead + 300, 2), lead >= 700);
            assert_eq!(at(lead + 300, 1), (700..1000).contains(&lead));
            assert!(at(lead + 7700, 6));
            assert_eq!(net.start, start + WINDOW);
        }
        let delay = Clock::Delayed(1200);
        assert!(choose(&mut net, &views, false, 0., None, Clock::Delayed(301)).is_err());
        assert!(choose(&mut net, &views, true, 0., None, delay).is_err());
        assert!(choose(&mut net, &views, false, 0., Some(300), delay).is_err());
        net.freeze_pulses(None)?;
        assert!(choose(&mut net, &[vec![], vec![3], vec![]], false, 0., None, delay).is_err());
        Ok(())
    }

    #[test]
    fn spacing_shifts_only_the_first_visible_volley() -> Result<()> {
        let views = [vec![], vec![40, 41], vec![41, 42]];
        for lag in [50, 150, 300, 450, 600] {
            let mut net = fresh(7811)?;
            let t = net.start;
            let decision = choose(&mut net, &views, false, 0., Some(lag), Clock::Original)?;
            assert_eq!(decision.choice, None);
            let row = observe(&mut net, decision, &views, &[])?;
            let spikes = row["spikes"].as_array().unwrap();
            assert_eq!(spikes.len(), 3);
            for (dt, c) in [(600 - lag, 40), (600 - lag, 41), (600, 42)] {
                assert!(spikes.contains(&json!([t + dt, c])));
            }
        }
        let mut net = fresh(7811)?;
        for gap in [0, 200, 601] {
            assert!(choose(&mut net, &views, false, 0., Some(gap), Clock::Original).is_err());
        }
        let hinted = [vec![2], vec![1], vec![3]];
        assert!(choose(&mut net, &hinted, false, 0., Some(50), Clock::Original).is_err());
        assert!(choose(&mut net, &views, true, 0., Some(50), Clock::Original).is_err());
        net.freeze_pulses(None)?;
        assert!(choose(&mut net, &views, false, 0., Some(50), Clock::Original).is_err());
        Ok(())
    }

    #[test]
    fn floor_preserves_current_impulses_and_excludes_residue() -> Result<()> {
        let empty = [vec![], vec![], vec![]];
        let mut net = fresh(7811)?;
        let mut rejected = 0;
        for _ in 0..128 {
            let d = choose(&mut net, &empty, true, FLOOR, None, Clock::Original)?;
            let peak = d.drive.iter().copied().fold(0., f32::max);
            if d.noise.as_ref().unwrap()["arrivals"]
                .as_array()
                .unwrap()
                .is_empty()
            {
                assert!(peak <= FLOOR && d.choice.is_none());
                rejected += usize::from(peak > 0.);
            } else {
                assert!(peak > FLOOR);
            }
            let channels: Vec<_> = d.choice.into_iter().map(|p| p + 20).collect();
            observe(&mut net, d, &empty, &channels)?;
        }
        assert!(rejected > 0);
        Ok(())
    }

    #[test]
    fn reject_external_action_and_teaching_fields() {
        for key in [
            "copy", "action", "port", "correct", "expected", "reward", "label", "answer", "lag",
            "spacing",
        ] {
            let raw = format!(r#"{{"before":"b","after":"a","cue":"c","example":"e","{key}":1}}"#);
            assert!(serde_json::from_str::<View>(&raw).is_err());
            let raw = format!(r#"{{"answer":"a","{key}":1}}"#);
            assert!(serde_json::from_str::<Effect>(&raw).is_err());
        }
    }
}
