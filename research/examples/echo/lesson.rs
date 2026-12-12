//! E8. Only full images cross the input boundary. The circuit selects its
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

fn fresh(seed: u64) -> Result<Circuit> {
    Circuit::new(Settings {
        ports: 2,
        arm: Arm::Plastic,
        depression: 0.0004,
        noise_seed: Some(seed),
        noise_steps: 32,
    })
}

// Even an impulse right at the start of exploration contributes
// exp(-10000/300) > 3e-15 at readout. Test a much smaller floor to
// distinguish these events from charge left over from older windows.
const FLOOR: f32 = 1e-18;

struct Decision {
    drive: Vec<f32>,
    choice: Option<usize>,
    prior_edges: usize,
    noise: Option<Value>,
}

fn choose(
    net: &mut Circuit,
    views: &[Vec<usize>; 3],
    free: bool,
    floor: f32,
    spacing: Option<u64>,
) -> Result<Decision> {
    // The clock is fixed for the process. A spaced presentation is always
    // a pair of distinguishable visual changes without a preceding hint.
    if let Some(gap) = spacing {
        if free
            || net.testing
            || !matches!(gap, 50 | 150 | 300 | 450 | 600)
            || !views[0].is_empty()
            || views[1].is_empty()
            || views[2].is_empty()
        {
            return Err("invalid demonstration or display interval".into());
        }
    }
    let prior_edges = net.sim.network().synapse_count();
    if free {
        if net.testing || views.iter().any(|v| !v.is_empty()) {
            return Err("unexpected stimulus during free exploration".into());
        }
        let noise = net.explore_above(floor)?;
        return Ok(Decision {
            drive: serde_json::from_value(noise["drive"].clone())?,
            choice: serde_json::from_value(noise["choice"].clone())?,
            prior_edges,
            noise: Some(noise),
        });
    }
    if net.testing && (!views[0].is_empty() || !views[2].is_empty()) {
        return Err("additional display during blind test".into());
    }
    for (lag, active) in [0, 600 - spacing.unwrap_or(300), 600]
        .into_iter()
        .zip(views)
    {
        for &i in active {
            net.sim
                .schedule_external_input(SimTime(net.start + lag), id(i), 1.2)?;
        }
    }
    let at = SimTime(net.start + 610);
    net.sim.run_until(at)?;
    let (drive, peak) = net.readout(at)?;
    let choice = peak.filter(|&p| drive[p] > 0.25);
    Ok(Decision {
        drive,
        choice,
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
        (8_000, 720)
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
    let mut net = match source.to_str() {
        Some("new") => fresh(identifier.to_str().ok_or("invalid seed")?.parse()?)?,
        Some("resume") => Circuit::load(identifier.into())?,
        _ => return Err("unknown source".into()),
    };
    if net.cfg.ports != 2
        || net.noise.is_none()
        || !matches!(net.cfg.arm, Arm::Plastic)
        || net.testing
        || !net.sim.learning_enabled()
    {
        return Err("incompatible starting state".into());
    }
    let mode = args.next().ok_or("missing mode")?;
    let free = mode == "free" || mode == "floor";
    let floor = if mode == "floor" { FLOOR } else { 0. };
    let spacing = if mode == "spaced" && source == "resume" {
        let n = args.next().ok_or("missing display interval")?;
        let gap = n.to_str().ok_or("invalid interval")?.parse::<u64>()?;
        if !matches!(gap, 50 | 150 | 300 | 450 | 600) {
            return Err("unregistered display interval".into());
        }
        Some(gap)
    } else {
        None
    };
    let save = match mode.to_str() {
        Some("spaced") if spacing.is_some() => Some(PathBuf::from(
            args.next().ok_or("missing checkpoint destination")?,
        )),
        Some("free" | "floor" | "learn") => Some(PathBuf::from(
            args.next().ok_or("missing checkpoint destination")?,
        )),
        Some("blind") if source == "resume" => {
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
        let decision = choose(&mut net, &views, free, floor, spacing)?;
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
        checkpoint::save(path, *b"NERVA-E2", 1, &net)?;
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn only_the_chosen_port_is_copied_after_the_decision() -> Result<()> {
        let empty = [vec![], vec![], vec![]];
        let mut net = fresh(7811)?;
        for _ in 0..32 {
            let d = choose(&mut net, &empty, true, 0., None)?;
            let channels: Vec<_> = d.choice.into_iter().map(|p| p + 20).collect();
            observe(&mut net, d, &empty, &channels)?;
        }
        for p in [0, 1, 0, 1, 0, 1, 0, 1] {
            let cue = [vec![], vec![100 + p, 110 + p, 120 + p], vec![20 + p]];
            let d = choose(&mut net, &cue, false, 0., None)?;
            assert_eq!(d.choice, Some(p));
            let start = net.start;
            let row = observe(&mut net, d, &cue, &[20 + p])?;
            assert!(row["spikes"]
                .as_array()
                .unwrap()
                .contains(&json!([start + 720, COPY + p])));
            assert!(row["increase"].as_u64().unwrap() > 0 || row["formed"].as_u64().unwrap() > 0);
        }
        net.freeze_pulses(None)?;
        for p in 0..2 {
            let cue = [vec![], vec![100 + p, 110 + p, 120 + p], vec![]];
            for _ in 0..2 {
                let d = choose(&mut net, &cue, false, 0., None)?;
                assert_eq!(d.choice, Some(p));
                let row = observe(&mut net, d, &cue, &[])?;
                assert_eq!(row["movement"], 0.);
            }
        }
        assert!(choose(&mut net, &[vec![1], vec![2], vec![]], false, 0., None).is_err());
        assert!(choose(&mut net, &[vec![], vec![1], vec![2]], false, 0., None).is_err());
        Ok(())
    }

    #[test]
    fn spacing_shifts_only_the_first_visible_volley() -> Result<()> {
        let views = [vec![], vec![40, 41], vec![41, 42]];
        for lag in [50, 150, 300, 450, 600] {
            let mut net = fresh(7811)?;
            let t = net.start;
            let decision = choose(&mut net, &views, false, 0., Some(lag))?;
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
            assert!(choose(&mut net, &views, false, 0., Some(gap)).is_err());
        }
        let hinted = [vec![2], vec![1], vec![3]];
        assert!(choose(&mut net, &hinted, false, 0., Some(50)).is_err());
        assert!(choose(&mut net, &views, true, 0., Some(50)).is_err());
        net.freeze_pulses(None)?;
        assert!(choose(&mut net, &views, false, 0., Some(50)).is_err());
        Ok(())
    }

    #[test]
    fn floor_preserves_current_impulses_and_excludes_residue() -> Result<()> {
        let empty = [vec![], vec![], vec![]];
        let mut net = fresh(7811)?;
        let mut rejected = 0;
        for _ in 0..128 {
            let d = choose(&mut net, &empty, true, FLOOR, None)?;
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
