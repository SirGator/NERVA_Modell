//! Compare candidate fields, then inhibit the selected address with a decaying cell.
//! An utterance of k fields has a fixed budget of k emissions. Only the explicit
//! Mask control can inspect the selected set during generation.
use super::continuation::{Changes, Stats};
use super::{
    Neuron, NeuronConfig, Polarity, Position3D, Readout, Result, SimTime, Snapshot, id, validate,
};
use serde::Deserialize;
use serde_json::{Value, json};

const SIZE: usize = 9;
const INTERVAL: u64 = 1000;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Field {
    // All dynamic indices follow the static and predecessor ranges.
    fixed: Vec<usize>,
    previous: Vec<Vec<usize>>,
    positions: Vec<Vec<usize>>,
}
type Frame = Vec<Field>;

#[derive(Deserialize)]
#[serde(tag = "phase", rename_all = "snake_case", deny_unknown_fields)]
pub(super) enum Request {
    Learn {
        inputs: usize,
        frames: Vec<Frame>,
        lessons: Vec<(usize, Vec<usize>)>,
        rounds: Vec<Vec<usize>>,
    },
    Say {
        state: Snapshot,
        frames: Vec<Frame>,
    },
}

fn check_frames(frames: &[Frame], inputs: usize) -> Result<()> {
    if frames.is_empty() || frames.len() > 50_000 {
        return Err("invalid inventory".into());
    }
    for frame in frames {
        let n = frame.len();
        if n > SIZE {
            return Err("too many fields".into());
        }
        for f in frame {
            validate(&f.fixed, inputs)?;
            if f.previous.len() != n + 1 || f.positions.len() != n {
                return Err("wrong local context".into());
            }
            let mut last = *f.fixed.last().unwrap();
            for block in [&f.previous, &f.positions] {
                let mut end = last;
                for u in block.iter().filter(|x| !x.is_empty()) {
                    validate(u, inputs)?;
                    if u[0] <= last {
                        return Err("context collision".into());
                    }
                    end = end.max(*u.last().unwrap());
                }
                last = end;
            }
        }
    }
    Ok(())
}

fn perm(order: &[usize], n: usize) -> bool {
    let mut seen = vec![false; n];
    order.len() == n
        && order
            .iter()
            .all(|&x| x < n && !std::mem::replace(&mut seen[x], true))
}

fn active(f: &Field, last: usize, pos: usize) -> Vec<usize> {
    let mut cue = f.fixed.clone();
    cue.extend(&f.previous[last]);
    cue.extend(&f.positions[pos]);
    cue
}

fn learn(
    inputs: usize,
    frames: Vec<Frame>,
    lessons: Vec<(usize, Vec<usize>)>,
    rounds: Vec<Vec<usize>>,
) -> Result<Value> {
    check_frames(&frames, inputs)?;
    if !(1..=120000).contains(&lessons.len())
        || !(1..=16).contains(&rounds.len())
        || lessons
            .iter()
            .any(|(i, y)| *i >= frames.len() || !perm(y, frames[*i].len()))
        || rounds.iter().any(|r| !perm(r, lessons.len()))
    {
        return Err("invalid phrase course".into());
    }
    let mut net = Readout::new(inputs, 2)?;
    let mut reports = Vec::new();
    for round in rounds {
        let mut stats = Stats::default();
        for j in round {
            let (index, targets) = &lessons[j];
            let frame = &frames[*index];
            let mut prev = frame.len();
            // The teacher compares orders of the values that remain available.
            for (position, &y) in targets
                .iter()
                .enumerate()
                .take(targets.len().saturating_sub(1))
            {
                let mut rival = None;
                let mut truth = None;
                for (i, f) in frame.iter().enumerate() {
                    if targets[..position].contains(&i) {
                        continue;
                    }
                    let cue = active(f, prev, position);
                    let value = net.present(&cue)?[0];
                    if i == y {
                        truth = Some((value, cue));
                    } else if rival.as_ref().is_none_or(|(v, _)| value > *v) {
                        rival = Some((value, cue));
                    }
                }
                let (yes, a) = truth.ok_or("missing teacher")?;
                let (no, b) = rival.ok_or("missing competitor")?;
                let gap = 1. + f64::from(no) - f64::from(yes);
                if gap > 0. {
                    let mut d = Changes::new();
                    for i in a {
                        *d.entry((i, 0)).or_default() += 1;
                    }
                    for i in b {
                        *d.entry((i, 0)).or_default() -= 1;
                    }
                    d.retain(|_, v| *v != 0);
                    stats.update(&mut net, None, d, gap)?;
                }
                net.learned += 1;
                prev = y;
            }
        }
        reports.push(stats.report());
    }
    Ok(json!({"state":net.snapshot(true),"stats":reports}))
}

#[derive(Clone, Copy, PartialEq)]
enum Memory {
    Off,
    Short,
    Medium,
    Long,
    Swapped,
    Mask,
}

fn cells(n: usize, mode: Memory) -> Result<Vec<Neuron>> {
    let tau = match mode {
        Memory::Short => 2000.,
        Memory::Medium => 4000.,
        _ => 16000.,
    };
    let cfg = NeuronConfig {
        resting_potential: 0.,
        reset_potential: 0.,
        threshold: 100.,
        membrane_tau_us: tau,
        refractory_period_us: 50,
        ..Default::default()
    };
    (0..n)
        .map(|i| {
            Ok(Neuron::new(
                id(i),
                Position3D::ORIGIN,
                Polarity::Inhibitory,
                None,
                cfg,
                SimTime::ZERO,
            )?)
        })
        .collect()
}

fn step(net: &mut Readout, frame: &Frame, mode: Memory) -> Result<Value> {
    let n = frame.len();
    let mut marks = cells(n, mode)?;
    let mut order = Vec::new();
    let mut history = Vec::new();
    let mut last = n;
    for pos in 0..n {
        let time = SimTime((pos as u64 + 1) * INTERVAL);
        let raw = frame
            .iter()
            .map(|f| Ok(net.present(&active(f, last, pos))?[0]))
            .collect::<Result<Vec<f32>>>()?;
        let low = raw.iter().copied().fold(f32::INFINITY, f32::min);
        let high = raw.iter().copied().fold(f32::NEG_INFINITY, f32::max);
        let mut best = f32::NEG_INFINITY;
        let mut next = 0;
        let mut record = Vec::new();
        for (i, mark) in marks.iter_mut().enumerate() {
            mark.advance_to(time)?;
            let strength = mark.membrane_potential();
            let drive = (raw[i] - low) / (high - low).max(1e-6);
            let value = drive - 2. * strength;
            if mode == Memory::Long {
                record.push([raw[i], drive, strength, value]);
            }
            if mode == Memory::Mask && order.contains(&i) {
                continue;
            }
            if value > best {
                best = value;
                next = i;
            }
        }
        if !best.is_finite() {
            return Err("invalid response current".into());
        }
        if mode == Memory::Long {
            history.push(record);
        }
        if !matches!(mode, Memory::Off | Memory::Mask) {
            let address = if mode == Memory::Swapped {
                n - 1 - next
            } else {
                next
            };
            if marks[address].integrate_input(time, 1.)?.is_some() {
                return Err("unexpected memory spike".into());
            }
        }
        last = next;
        order.push(next);
    }
    Ok(json!({"order":order,"history":history}))
}

pub(super) fn run(req: Request) -> Result<Value> {
    match req {
        Request::Learn {
            inputs,
            frames,
            lessons,
            rounds,
        } => learn(inputs, frames, lessons, rounds),
        Request::Say { state, frames } => {
            if state.outputs != 2 || state.rows.iter().flatten().any(|v| v.0 != 0) {
                return Err("expected scalar reader".into());
            }
            check_frames(&frames, state.rows.len())?;
            let mut net = Readout::restore(&state)?;
            let mut answers = Vec::new();
            for frame in &frames {
                answers.push(json!({
                  "off":step(&mut net,frame,Memory::Off)?,
                  "short":step(&mut net,frame,Memory::Short)?,
                  "medium":step(&mut net,frame,Memory::Medium)?,
                  "long":step(&mut net,frame,Memory::Long)?,
                  "swapped":step(&mut net,frame,Memory::Swapped)?,
                  "mask":step(&mut net,frame,Memory::Mask)?
                }));
            }
            Ok(json!(answers))
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    fn trial(n: usize) -> Frame {
        (0..n)
            .map(|i| Field {
                fixed: vec![i],
                previous: vec![vec![]; n + 1],
                positions: vec![vec![]; n],
            })
            .collect()
    }
    #[test]
    fn memory_retains_each_address_even_with_one_preferred_field() -> Result<()> {
        for n in 2..=SIZE {
            let frame = trial(n);
            let mut snapshot = Readout::new(n, 2)?.snapshot(false);
            snapshot.rows[0] = vec![(0, 100.)];
            let mut net = Readout::restore(&snapshot)?;
            let expected: Vec<usize> = (0..n).collect();
            for m in [Memory::Long, Memory::Mask] {
                assert_eq!(step(&mut net, &frame, m)?["order"], json!(expected));
            }
            for m in [Memory::Off, Memory::Swapped] {
                assert_eq!(step(&mut net, &frame, m)?["order"], json!(vec![0; n]));
            }
            if n > 2 {
                assert_ne!(
                    step(&mut net, &frame, Memory::Short)?["order"],
                    json!(expected)
                );
            }
        }
        Ok(())
    }
    #[test]
    fn teaching_compares_two_fields_after_shared_cues_cancel() -> Result<()> {
        let mut fields = trial(2);
        for f in &mut fields {
            f.fixed.push(2);
        }
        let r = learn(3, vec![fields], vec![(0, vec![1, 0])], vec![vec![0]])?;
        assert_eq!(r["state"]["rows"], json!([[[0, -0.5]], [[0, 0.5]], []]));
        Ok(())
    }
    #[test]
    fn reject_invalid_addresses_and_orders() {
        assert!(!perm(&[0, 0], 2));
        assert!(learn(2, vec![trial(2)], vec![(0, vec![0, 2])], vec![vec![0]]).is_err());
        assert!(check_frames(&[trial(10)], 10).is_err());
        let mut frame = trial(1);
        frame[0].positions[0].push(0);
        assert!(check_frames(&[frame], 2).is_err());
        assert!(check_frames(&[trial(1)], 1).is_ok());
    }
}
