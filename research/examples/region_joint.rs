//! Paired transfer experiment in the same NERVA model used by the desktop.
//! The network sees pixels and its executed A/D channel. All scoring is offline.
use nerva::core::{NeuronId, SynapseId};
use nerva_qemu::{
    capture::Frame,
    keyboard::Key,
    motor_decoder::{AdRule, decode_ad},
};
use nerva_vm::{
    Result,
    model::{
        KeyboardLayout, LearningRule, Model, ModelConfig, SensorConfig, SpikeCoding, Step,
        audit::AuditOptions, hemispheres::Hemispheres,
    },
};
use serde_json::{Value, json};

const REFERENCE: u8 = 16;
const COPIES: u8 = 1;
const OPPONENT: u8 = 2;
const RELAY: u8 = 4;
const LOOP: u8 = 8;
const EXPOSURE: [bool; 8] = [false, true, true, false, true, false, false, true];

struct Circuit {
    model: Model,
    receiver: Vec<NeuronId>,
    strong_bridges: [usize; 2],
}

fn construct(seed: u64, arm: u8) -> Result<Circuit> {
    if arm > REFERENCE {
        return Err("invalid transfer arm".into());
    }
    let layout = Hemispheres::balanced(256, 4, 1)?;
    let config = ModelConfig {
        seed,
        keyboard: KeyboardLayout::Ad,
        development: false,
        homeostasis: false,
        motor_competition: true,
        motor_inhibition_weight: if arm & OPPONENT != 0 { 2.0 } else { 0.0 },
        action_copy_weight: if arm == REFERENCE {
            0.9
        } else if arm & COPIES != 0 {
            1.5
        } else {
            0.0
        },
        ..ModelConfig::default()
    };
    let sensor = SensorConfig {
        resolution: 16,
        coding: SpikeCoding::Deterministic,
        max_rate_hz: 200.,
        ..SensorConfig::default()
    };
    let mut model = Model::with_hemispheres(config, sensor, LearningRule::PairStdp, &layout)?;
    let parts = layout.members(model.processing_ids(), seed)?;
    let net = model.network();
    // Reject graphs without the complete four-slot scaffold.
    if net.neuron_count() != 518
        || net.synapse_count() != 2080
        || model.core_synapse_count() != 1024
    {
        return Err("unexpected cell or synapse budget".into());
    }
    let mut strong_bridges = [0; 2];
    let mut edits = Vec::new();
    if arm != REFERENCE {
        for p in 0..2 {
            for (rank, &source) in parts[p].iter().enumerate() {
                let mut local = Vec::new();
                let mut bridge = Vec::new();
                for e in net.outgoing_synapses(source)? {
                    if parts[p].contains(&e.post()) {
                        local.push(e.id());
                    }
                    if parts[p + 1].contains(&e.post()) {
                        bridge.push(e.id());
                    }
                }
                if local.len() != 3 || bridge.len() != 1 {
                    return Err("unexpected recurrent slots".into());
                }
                local.sort_unstable();
                let transmit = match p {
                    0 if arm & RELAY != 0 => true,
                    1 if arm & LOOP != 0 => false,
                    _ => rank % 2 == 0,
                };
                strong_bridges[p] += usize::from(transmit);
                let (high, low) = if transmit {
                    (bridge[0], local[0])
                } else {
                    (local[0], bridge[0])
                };
                edits.push((high, low));
            }
        }
        // Only at construction time, before the first event or learning trace.
        let settings = model.plasticity();
        model.freeze()?;
        for (high, low) in edits {
            model.diagnostic_synapse_weight(high, 0.85)?;
            model.diagnostic_synapse_weight(low, 0.18)?;
        }
        model.set_plasticity(settings)?;
    }
    Ok(Circuit {
        model,
        receiver: parts[1].clone(),
        strong_bridges,
    })
}

fn rectangle(x: usize, y: usize, w: usize, h: usize) -> Result<Frame> {
    let mut pixels = vec![0; 16 * 16 * 3];
    for j in y..y + h {
        pixels[3 * (j * 16 + x)..3 * (j * 16 + x + w)].fill(255);
    }
    Frame::new(16, 16, pixels)
}

fn cue(right: bool, row: usize) -> Result<Frame> {
    rectangle(if right { 10 } else { 0 }, row, 6, 12)
}

fn experience(model: &mut Model, blank: &Frame, query: &Frame) -> Result<usize> {
    let initial: Vec<_> = model
        .network()
        .synapses()
        .map(|e| (e.id(), e.weight()))
        .collect();
    for right in EXPOSURE {
        let response = model.step(&cue(right, 2)?)?;
        model.record_executed_keys(&response.keys)?;
        model.step_for(blank, 16_000)?;
        model.step(query)?;
        model.step(blank)?;
        model.step(blank)?;
    }
    Ok(initial
        .iter()
        .filter(|(id, w)| model.network().synapse(*id).unwrap().weight() != *w)
        .count())
}

fn output(step: &Step) -> Result<Value> {
    let action = decode_ad(
        &step.motor_events,
        step.start_us,
        step.end_us,
        AdRule::CountThenFirstSpike,
        0,
    )?;
    if action != step.action
        || step.weight_changes != 0
        || step.homeostasis_changes != 0
        || !step.formed.is_empty()
        || !step.pruned.is_empty()
    {
        return Err("decoder mismatch or learning during probe".into());
    }
    Ok(json!({"choice":action.map(Key::channel),
        "pulses":step.motor_events.iter().map(|e|(e.channel,e.at_us-step.start_us)).collect::<Vec<_>>()}))
}

#[derive(Clone, Copy, PartialEq, Debug)]
enum Pause {
    Same,
    Slow,
    LocalSlow,
    RemoteSlow,
    Dispersed,
    Receiver,
    Remote,
}

impl Pause {
    fn parse(name: &str) -> Result<Self> {
        match name {
            "same" => Ok(Self::Same),
            "slow" => Ok(Self::Slow),
            "local" => Ok(Self::LocalSlow),
            "distant" => Ok(Self::RemoteSlow),
            "dispersed" => Ok(Self::Dispersed),
            "receiver" => Ok(Self::Receiver),
            "remote" => Ok(Self::Remote),
            _ => Err("unknown pause condition".into()),
        }
    }

    fn slow_cells(self, model: &Model, parts: &[Vec<NeuronId>]) -> Vec<NeuronId> {
        match self {
            Self::Slow => model.processing_ids().to_vec(),
            Self::LocalSlow => parts[1].clone(),
            Self::RemoteSlow => parts[3].clone(),
            Self::Dispersed => parts.iter().flat_map(|p| p[..16].iter().copied()).collect(),
            _ => vec![],
        }
    }

    fn local_weights(self, model: &Model, seed: u64) -> Result<Vec<(SynapseId, f32)>> {
        let region = match self {
            Self::Receiver => 1,
            Self::Remote => 3,
            _ => return Ok(vec![]),
        };
        let parts = Hemispheres::balanced(256, 4, 1)?.members(model.processing_ids(), seed)?;
        let part = &parts[region];
        let mut weights = Vec::new();
        for &src in part {
            for e in model.network().outgoing_synapses(src)? {
                if part.contains(&e.post()) {
                    weights.push((e.id(), e.weight().get()));
                }
            }
        }
        if weights.len() != 192 {
            return Err("unexpected number of local contacts".into());
        }
        Ok(weights)
    }

    fn run(
        model: &mut Model,
        weights: &[(SynapseId, f32)],
        cells: &[NeuronId],
        blank: &Frame,
        mut us: u64,
    ) -> Result<usize> {
        if !cells.is_empty() {
            model.diagnostic_region_dynamics_at_window_end(cells, 1., 2.)?;
        }
        for &(id, _) in weights {
            model.diagnostic_synapse_weight(id, 0.)?;
        }
        let mut copies = 0;
        while us > 0 {
            let span = us.min(50_000);
            copies += model.step_for(blank, span)?.action_copy_arrivals;
            us -= span;
        }
        if !cells.is_empty() {
            model.diagnostic_region_dynamics_at_window_end(cells, 1., 0.5)?;
        }
        for &(id, w) in weights {
            model.diagnostic_synapse_weight(id, w)?;
        }
        Ok(copies)
    }
}

/// Read at the last simulated microsecond. Cells integrate lazily, so the
/// stored voltage without advancing a private copy can be arbitrarily stale.
fn potentials(model: &Model, receiver: &[NeuronId]) -> Result<Vec<u32>> {
    let at = nerva::core::SimTime(model.next_observation_us() - 1);
    let mut out = Vec::new();
    for &id in receiver {
        let mut cell = model
            .network()
            .neuron(id)
            .ok_or("receiver not found")?
            .clone();
        cell.advance_to(at)?;
        out.push(cell.numerical_state().membrane_potential.to_bits());
    }
    Ok(out)
}

fn experiment(seed: u64, arm: u8, control: Option<(&str, bool)>, all_parts: bool) -> Result<Value> {
    let (name, learn) = control.unwrap_or(("same", true));
    let pause = Pause::parse(name)?;
    let Circuit {
        mut model,
        receiver,
        strong_bridges,
    } = construct(seed, arm)?;
    let blank = rectangle(0, 0, 0, 0)?;
    let query = rectangle(6, 0, 4, 16)?;
    if !learn {
        model.freeze()?;
    }
    let changed = experience(&mut model, &blank, &query)?;
    let weights = pause.local_weights(&model, seed)?;
    let parts = Hemispheres::balanced(256, 4, 1)?.members(model.processing_ids(), seed)?;
    let slow = pause.slow_cells(&model, &parts);
    model.freeze()?;
    let mut trials = Vec::new();
    let mut reference = None;
    for row in [2, 1, 3] {
        for right in [false, true] {
            let mut shown = model.diagnostic_fork()?;
            let stimulus = shown.step(&cue(right, row)?)?;
            let immediate = output(&stimulus)?;
            shown.record_executed_keys(&stimulus.keys)?;
            for gap_ms in [16, 80] {
                let mut trial = shown.diagnostic_fork()?;
                let copies = Pause::run(&mut trial, &weights, &slow, &blank, gap_ms * 1000)?;
                let voltage = control.map(|_| potentials(&trial, &receiver)).transpose()?;
                trial.enable_audit(AuditOptions {
                    input_spikes: true,
                    raw_events: false,
                });
                let probe = trial.step(&query)?;
                let input = trial
                    .take_audit()
                    .ok_or("missing input audit")?
                    .input_spikes
                    .into_iter()
                    .map(|s| (s.channel.0, s.at.0 - probe.start_us, s.amplitude.to_bits()))
                    .collect::<Vec<_>>();
                if input.is_empty() || reference.get_or_insert_with(|| input.clone()) != &input {
                    return Err("the common image produced different visual events".into());
                }
                let mut counts = [0u32; 256];
                for (id, at) in &probe.core_events {
                    if *at < probe.start_us + 20_000 {
                        counts[(*id - 256) as usize] += 1;
                    }
                }
                let signals: Vec<_> = receiver
                    .iter()
                    .map(|n| counts[(n.0 - 256) as usize])
                    .collect();
                let mut result = json!({"row":row,"right":right,"gap_ms":gap_ms,"copies":copies,
                    "immediate":immediate,"query":output(&probe)?,"receiver":signals});
                if all_parts {
                    result["parts"] = json!(
                        parts
                            .iter()
                            .map(|p| p
                                .iter()
                                .map(|n| counts[(n.0 - 256) as usize])
                                .collect::<Vec<_>>())
                            .collect::<Vec<_>>()
                    );
                }
                if let Some(v) = voltage {
                    result["voltage"] = json!(v);
                }
                trials.push(result);
            }
        }
    }
    let mut result = json!({"seed":seed,"arm":arm,"strong_bridges":strong_bridges,
        "cells":model.network().neuron_count(),"contacts":model.network().synapse_count(),
        "changed":changed,"input":reference,"trials":trials});
    if all_parts {
        result["slow_cells"] = json!(
            parts
                .iter()
                .map(|p| p.iter().filter(|n| slow.contains(n)).count())
                .collect::<Vec<_>>()
        );
    }
    if control.is_some() {
        result["pause"] = json!(name);
        result["learn"] = json!(learn);
        result["blocked"] = json!(weights.len());
    }
    Ok(result)
}

fn main() -> Result<()> {
    let mut args = std::env::args().skip(1);
    let seed = args.next().ok_or("expected seed")?.parse()?;
    let arm = args.next().ok_or("expected arm")?.parse()?;
    let name = args.next();
    let control = if let Some(mode) = name.as_deref() {
        Some((mode, args.next().ok_or("expected learning flag")?.parse()?))
    } else {
        None
    };
    let tail = args.next();
    if !matches!(tail.as_deref(), None | Some("parts")) || args.next().is_some() {
        return Err("expected seed, arm and optionally pause, learning flag and parts".into());
    }
    println!("{}", experiment(seed, arm, control, tail.is_some())?);
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn interventions_preserve_endpoints_and_delays() -> Result<()> {
        let c = construct(32599, 0)?;
        let all = construct(32599, 15)?;
        let reference = construct(32599, REFERENCE)?;
        assert_eq!(c.strong_bridges, [32, 32]);
        assert_eq!(all.strong_bridges, [64, 0]);
        assert_eq!(c.receiver, all.receiver);
        assert!(construct(32599, 17).is_err());
        for e in c.model.network().synapses() {
            for new in [&all, &reference] {
                let other = new.model.network().synapse(e.id()).unwrap();
                assert_eq!(
                    (e.pre(), e.post(), e.delay_us(), e.is_plastic()),
                    (
                        other.pre(),
                        other.post(),
                        other.delay_us(),
                        other.is_plastic()
                    )
                );
            }
        }
        for &n in c.model.processing_ids() {
            let budget = |c: &Circuit| {
                c.model
                    .network()
                    .outgoing_synapses(n)
                    .unwrap()
                    .map(|e| f64::from(e.weight().get()))
                    .sum::<f64>()
            };
            assert_eq!(budget(&c), budget(&all));
        }
        Ok(())
    }

    #[test]
    fn pause_interventions_restore_all_weights_and_time_constants() -> Result<()> {
        let mut circuit = construct(32599, 15)?;
        circuit.model.freeze()?;
        circuit.model.step(&cue(true, 2)?)?;
        let blank = rectangle(0, 0, 0, 0)?;
        for pause in [
            Pause::Same,
            Pause::Slow,
            Pause::Receiver,
            Pause::Remote,
            Pause::LocalSlow,
            Pause::RemoteSlow,
            Pause::Dispersed,
        ] {
            let mut probe = circuit.model.diagnostic_fork()?;
            let weights = pause.local_weights(&probe, 32599)?;
            assert_eq!(
                weights.len(),
                if matches!(pause, Pause::Receiver | Pause::Remote) {
                    192
                } else {
                    0
                }
            );
            let parts = Hemispheres::balanced(256, 4, 1)?.members(probe.processing_ids(), 32599)?;
            let slow = pause.slow_cells(&probe, &parts);
            Pause::run(&mut probe, &weights, &slow, &blank, 80_000)?;
            for e in circuit.model.network().synapses() {
                assert_eq!(
                    probe.network().synapse(e.id()).unwrap().weight(),
                    e.weight()
                );
            }
            for &id in probe.processing_ids() {
                assert_eq!(
                    probe.network().neuron(id).unwrap().params().membrane_tau_us,
                    20_000.
                );
            }
        }
        Ok(())
    }

    #[test]
    fn sham_replays_primary_and_fixed_weights_stay_fixed() -> Result<()> {
        let primary = experiment(32599, 15, None, false)?;
        let mut sham = experiment(32599, 15, Some(("same", true)), false)?;
        for t in sham["trials"].as_array_mut().unwrap() {
            let v = t.as_object_mut().unwrap().remove("voltage").unwrap();
            assert_eq!(v.as_array().unwrap().len(), 64);
        }
        assert_eq!(primary["trials"], sham["trials"]);
        assert_eq!(primary["changed"], sham["changed"]);
        let fixed = experiment(32599, 15, Some(("slow", false)), false)?;
        assert_eq!(fixed["changed"], 0);
        Ok(())
    }
}
