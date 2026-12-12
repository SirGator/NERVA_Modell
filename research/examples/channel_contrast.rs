//! Offline paired replay. Identify input channels by their held rates and
//! compare full spike trains before, across and after selective disconnection.
#[path = "observe/protocol.rs"]
#[allow(dead_code)]
mod protocol;

use nerva::runtime::ObservationEvent;
use nerva_qemu::{Result, capture::Frame};
use nerva_vm::model::{Model, WINDOW_US, audit::AuditOptions};
use protocol::{Input, Settings, feedback};
use serde::Deserialize;
use serde_json::{Value, json};
use std::collections::BTreeSet;
use std::path::PathBuf;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Pair {
    left: PathBuf,
    right: PathBuf,
    feedback: Vec<String>,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Experiment {
    settings: Settings,
    history: Vec<Input>,
    pairs: Vec<Pair>,
    pixel: Option<[usize; 2]>,
}

struct Response {
    rates: Vec<u32>,
    roots: Vec<Vec<u64>>,
    spikes: Vec<Vec<u64>>,
    motor: Vec<usize>,
    keys: Vec<String>,
}

fn read(model: &mut Model, frame: &Frame, codes: &[String]) -> Result<Response> {
    model.record_executed_keys(&feedback(codes)?)?;
    let n = model.sensor_config().channels();
    let mut spikes =
        vec![vec![]; n + model.processing_ids().len() + model.config().keyboard.keys().len()];
    let step = model.step_observed(frame, WINDOW_US, |event| {
        if let ObservationEvent::SpikeEmitted(s) = event
            && let Some(times) = spikes.get_mut(s.neuron_id.0 as usize)
        {
            times.push(s.time.0);
        }
    })?;
    let audit = model.take_audit().ok_or("missing input audit")?;
    let mut rates = vec![0; n];
    for r in audit.input_rates {
        rates[r.channel as usize] = r.rate_hz.to_bits();
    }
    let mut roots = vec![vec![]; n];
    for s in audit.input_spikes {
        roots[s.channel.0 as usize].push(s.at.0);
    }
    let motor = model
        .config()
        .keyboard
        .keys()
        .iter()
        .map(|k| step.motor_counts[k.channel() as usize])
        .collect();
    let keys = step.keys.iter().map(|k| k.qcode().to_owned()).collect();
    Ok(Response {
        rates,
        roots,
        spikes,
        motor,
        keys,
    })
}

fn differences<T: PartialEq>(a: &[T], b: &[T]) -> Vec<usize> {
    assert_eq!(a.len(), b.len());
    (0..a.len()).filter(|&i| a[i] != b[i]).collect()
}

fn compare(a: &Response, b: &Response, core: usize, seen: &mut BTreeSet<usize>) -> Value {
    // A changed channel can retain a different residual hazard when its rate
    // returns to the original value. Never classify that as a different channel.
    let rates = differences(&a.rates, &b.rates);
    seen.extend(&rates);
    let roots = differences(&a.roots, &b.roots);
    let n = a.rates.len();
    let sensors = differences(&a.spikes[..n], &b.spikes[..n]);
    let outside = |ids: &[usize]| ids.iter().filter(|i| !seen.contains(i)).count();
    let times = if seen.len() == 1 {
        let i = *seen.first().unwrap();
        json!([a.roots[i], b.roots[i]])
    } else {
        Value::Null
    };
    json!({
        "changed_rates":rates, "root_trains":roots.len(), "sensor_trains":sensors.len(),
        "root_outside":outside(&roots), "sensor_outside":outside(&sensors), "single_channel_us":times,
        "core_trains":differences(&a.spikes[n..n+core], &b.spikes[n..n+core]).len(),
        "motor_trains":differences(&a.spikes[n+core..], &b.spikes[n+core..]).len(),
        "motor_counts":differences(&a.motor,&b.motor).len(), "keys":[a.keys,b.keys]
    })
}

fn pixel_control(frame: &Frame, [x, y]: [usize; 2]) -> Result<Frame> {
    if x >= frame.width() || y >= frame.height() {
        return Err("pixel outside frame".into());
    }
    let mut rgb = frame.rgb().to_vec();
    let offset = 3 * (y * frame.width() + x);
    let value = if rgb[offset] < 128 { 255 } else { 0 };
    rgb[offset..offset + 3].fill(value);
    Frame::new(frame.width(), frame.height(), rgb)
}

fn panel(base: &Model, pairs: &[Pair], pixel: Option<[usize; 2]>) -> Result<Value> {
    let n = base.sensor_config().channels();
    let core = base.processing_ids().len();
    let mut arms = vec!["original", "frozen", "selected", "neighbor", "blind"];
    let late = pairs.iter().rposition(|p| p.left != p.right).map(|i| i + 1);
    if pixel.is_none() && late.is_some_and(|i| i < pairs.len()) {
        arms.extend(["late_frozen", "late_selected"]);
    }
    let mut visual: Vec<_> = base
        .network()
        .synapses()
        .filter(|s| s.is_enabled() && s.pre().0 < n as u64)
        .map(|s| (s.pre().0 as usize, s.id()))
        .collect();
    let mut affected = BTreeSet::new();
    let mut results = json!({});
    for arm in arms {
        let mut a = base.diagnostic_fork()?;
        let mut b = base.diagnostic_fork()?;
        let mut seen = BTreeSet::new();
        let mut rows = vec![];

        // The size control disconnects the same number of other visual edges.
        // For a single affected bin, start with the preceding bin.
        let first = affected.first().copied().unwrap_or(0);
        let selected = visual.iter().filter(|(i, _)| affected.contains(i)).count();
        if arm == "neighbor" {
            if selected > visual.len() - selected {
                return Err("too few unaffected edges for the matched control".into());
            }
            visual.sort_by_key(|(i, _)| (first + n - i) % n);
        }
        let freeze_at = match arm {
            "original" => None,
            "late_frozen" | "late_selected" => late,
            _ => Some(0),
        };
        let blocked: Vec<_> = match arm {
            "selected" | "late_selected" => visual
                .iter()
                .filter(|(i, _)| affected.contains(i))
                .map(|(_, id)| *id)
                .collect(),
            "neighbor" => visual
                .iter()
                .filter(|(i, _)| !affected.contains(i))
                .take(selected)
                .map(|(_, id)| *id)
                .collect(),
            "blind" => visual.iter().map(|(_, id)| *id).collect(),
            _ => vec![],
        };
        for (i, pair) in pairs.iter().enumerate() {
            if Some(i) == freeze_at {
                for model in [&mut a, &mut b] {
                    model.freeze()?;
                    model.diagnostic_block_synapses(&blocked)?;
                }
            }
            let left = Frame::read_ppm(&pair.left)?;
            let right = match pixel {
                Some(xy) if i == 0 => pixel_control(&left, xy)?,
                Some(_) => left.clone(),
                None => Frame::read_ppm(&pair.right)?,
            };
            if left.width() != right.width() || left.height() != right.height() {
                return Err("unmatched screen size".into());
            }
            let x = read(&mut a, &left, &pair.feedback)?;
            let y = read(&mut b, &right, &pair.feedback)?;
            let mut row = compare(&x, &y, core, &mut seen);
            if arm == "original" {
                row["motor"] = json!([x.motor, y.motor]);
                row["pixels"] = json!(
                    left.rgb()
                        .as_chunks::<3>()
                        .0
                        .iter()
                        .zip(right.rgb().as_chunks::<3>().0)
                        .filter(|(u, v)| u != v)
                        .count()
                );
            }
            rows.push(row);
        }
        if arm == "original" {
            affected = seen;
        } else if seen != affected {
            return Err("intervention changed the sensory contrast".into());
        }
        results[arm] = json!({"blocked":blocked.len(), "steps":rows});
    }
    Ok(results)
}

fn main() -> Result<()> {
    let plan: Experiment = serde_json::from_reader(std::io::stdin().lock())?;
    if plan.pairs.is_empty() {
        return Err("empty contrast".into());
    }
    let mut base = plan.settings.build()?;
    let mut history = vec![];
    for input in plan.history {
        base.record_executed_keys(&feedback(&input.feedback)?)?;
        let step = base.step(&Frame::read_ppm(&input.frame)?)?;
        let motor: Vec<_> = base
            .config()
            .keyboard
            .keys()
            .iter()
            .map(|k| step.motor_counts[k.channel() as usize])
            .collect();
        let keys: Vec<_> = step.keys.iter().map(|k| k.qcode()).collect();
        history.push(json!({"keys":keys,"motor":motor}));
    }
    base.enable_audit(AuditOptions {
        input_spikes: true,
        raw_events: false,
    });
    let mut result = json!({"history":history,"recorded":panel(&base,&plan.pairs,None)?});
    if plan.pixel.is_some() {
        result["pixel"] = panel(&base, &plan.pairs, plan.pixel)?;
    }
    println!("{result}");
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    use nerva_vm::model::{KeyboardLayout, ModelConfig, SensorConfig};

    #[test]
    fn one_pixel_changes_only_its_root_and_retains_its_phase() -> Result<()> {
        let mut base = Model::with_sensor(
            ModelConfig {
                seed: 54,
                processing_neurons: 32,
                keyboard: KeyboardLayout::Ad,
                distributed_io: true,
                ..ModelConfig::default()
            },
            SensorConfig {
                resolution: 8,
                ..SensorConfig::default()
            },
        )?;
        let frame = Frame::new(8, 8, vec![192; 8 * 8 * 3])?;
        let other = pixel_control(&frame, [1, 1])?;
        assert!(pixel_control(&frame, [8, 0]).is_err());
        base.step(&frame)?;
        base.freeze()?;
        base.enable_audit(AuditOptions {
            input_spikes: true,
            raw_events: false,
        });
        let edges: Vec<_> = base
            .network()
            .synapses()
            .filter(|s| s.pre().0 == 9)
            .map(|s| s.id())
            .collect();
        assert_eq!(edges.len(), 4);
        for blocked in [false, true] {
            let mut a = base.diagnostic_fork()?;
            if blocked {
                a.diagnostic_block_synapses(&edges)?;
            }
            let mut b = a.diagnostic_fork()?;
            let mut seen = BTreeSet::new();
            for (i, stimulus) in [&other, &frame].into_iter().enumerate() {
                let x = read(&mut a, &frame, &[])?;
                let y = read(&mut b, stimulus, &[])?;
                let diff = compare(&x, &y, 32, &mut seen);
                assert_eq!(
                    diff["changed_rates"],
                    if i == 0 { json!([9]) } else { json!([]) }
                );
                assert_eq!(diff["root_trains"], 1);
                assert_eq!(diff["root_outside"], 0);
                assert_eq!(diff["sensor_outside"], 0);
                if blocked {
                    assert_eq!(diff["core_trains"], 0);
                    assert_eq!(diff["motor_trains"], 0);
                    assert_eq!(x.motor, y.motor);
                    assert_eq!(x.keys, y.keys);
                }
            }
        }
        Ok(())
    }
}
