//! A persistent visual model. Accepts only pixel frame paths and executed key feedback
//! after construction. The host can replay precisely the same sensory history.
use nerva::{
    core::{NeuronId, Polarity},
    debug::Observer,
    metrics::RegionWindow,
    runtime::ObservationEvent,
};
use nerva_qemu::{Result, capture::Frame, keyboard::Key};
use nerva_vm::model::{
    Architecture, KeyboardLayout, Model, ModelConfig, SensorConfig, SensorMode, Step, WINDOW_US,
};
use serde::Deserialize;
use serde_json::{Value, json};
use std::io::{self, BufRead, Write};
use std::path::PathBuf;
use std::time::Instant;

const GROUPS: usize = 11;
const BINS: usize = 10;
const BIN_US: u64 = WINDOW_US / BINS as u64;
const CELL_CAP: usize = 2048;
const EVENT_CAP: usize = 32768;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Settings {
    seed: u64,
    cells: usize,
    resolution: usize,
    rgb: bool,
    coding: String,
    keyboard: String,
    plastic: bool,
    feedback: bool,
    fanout: usize,
    architecture: String,
    #[serde(default)]
    verify: bool,
    #[serde(default)]
    bare: bool,
}

impl Settings {
    fn build(&self) -> Result<Model> {
        let config = ModelConfig {
            seed: self.seed,
            processing_neurons: self.cells,
            core_fanout: self.fanout,
            learning: self.plastic,
            development: self.plastic,
            homeostasis: self.plastic,
            feedback: self.feedback,
            keyboard: match self.keyboard.as_str() {
                "navigation" => KeyboardLayout::Navigation,
                "full" => KeyboardLayout::Full,
                "ad" => KeyboardLayout::Ad,
                "wasd" => KeyboardLayout::Wasd,
                _ => return Err("unknown keyboard".into()),
            },
            architecture: match self.architecture.as_str() {
                "cortical" => Architecture::Cortical,
                "hippocampal" => Architecture::Hippocampal,
                _ => return Err("unknown architecture".into()),
            },
            ..ModelConfig::default()
        };
        let sensor = SensorConfig {
            resolution: self.resolution,
            mode: if self.rgb {
                SensorMode::Rgb
            } else {
                SensorMode::Pixels
            },
            coding: self.coding.parse()?,
            ..SensorConfig::default()
        };
        Model::with_sensor(config, sensor)
    }
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Input {
    frame: PathBuf,
    feedback: Vec<String>,
}

fn feedback(codes: &[String]) -> Result<Vec<Key>> {
    codes
        .iter()
        .map(|code| {
            Key::ALL
                .iter()
                .copied()
                .find(|k| k.qcode() == code)
                .ok_or_else(|| "invalid executed key".into())
        })
        .collect()
}

/// Populations are physical partitions, never inferred cognitive functions.
/// Region 0 is vision, 1..8 the core octants, 9 motors and 10 action copies.
struct Measurement {
    groups: Vec<u8>,
    inhibitory: Vec<bool>,
    samples: Vec<NeuronId>,
    window: RegionWindow,
    events: Vec<(u64, u64)>,
}

impl Measurement {
    fn new(model: &Model) -> Result<Self> {
        let n = model.network().neuron_count();
        let start = model.sensor_config().channels();
        let end = start + model.processing_ids().len();
        let mut groups = vec![0; n];
        let mut inhibitory = vec![false; n];
        let mut samples = Vec::new();
        let stride = n.div_ceil(CELL_CAP);
        for cell in model.network().neurons() {
            let i = cell.id().0 as usize;
            let p = cell.position();
            groups[i] = if i < start {
                0
            } else if i < end {
                1 + u8::from(p.x >= 0.) + 2 * u8::from(p.y >= 0.) + 4 * u8::from(p.z >= 0.)
            } else if i < end + model.config().keyboard.keys().len() {
                9
            } else {
                10
            };
            inhibitory[i] = cell.polarity() == Polarity::Inhibitory;
            if i.is_multiple_of(stride) || i >= end || i == start {
                samples.push(cell.id());
            }
        }
        let window = RegionWindow::new(groups.clone(), GROUPS, BINS, BIN_US)?;
        Ok(Self {
            groups,
            inhibitory,
            samples,
            window,
            events: Vec::new(),
        })
    }

    fn header(&self, model: &Model) -> Value {
        let mut counts = [0usize; GROUPS];
        for &g in &self.groups {
            counts[g as usize] += 1;
        }
        let positions: Vec<_> = self
            .samples
            .iter()
            .map(|&id| {
                let cell = model.network().neuron(id).unwrap();
                let p = cell.position();
                let i = id.0 as usize;
                (i, self.groups[i], p.x, p.y, p.z, self.inhibitory[i])
            })
            .collect();
        let keys: Vec<_> = model
            .config()
            .keyboard
            .keys()
            .iter()
            .map(|k| k.qcode())
            .collect();
        json!({"groups":counts,"cells":positions,"inhibitory":self.inhibitory.iter().filter(|&&b|b).count(),
               "keys":keys,"bin_us":BIN_US, "window_us":WINDOW_US,
               "initial":self.structure(model)})
    }

    fn structure(&self, model: &Model) -> Value {
        let mut totals = vec![(0u64, 0u64, 0.0f64); GROUPS * GROUPS];
        let mut edges = Vec::new();
        let stride = model.network().synapse_count().div_ceil(1800).max(1);
        for (i, s) in model.network().synapses().enumerate() {
            if !s.is_enabled() {
                continue;
            }
            let a = s.pre().0 as usize;
            let b = s.post().0 as usize;
            let k = self.groups[a] as usize * GROUPS + self.groups[b] as usize;
            totals[k].0 += 1;
            totals[k].1 += u64::from(self.inhibitory[a]);
            totals[k].2 += f64::from(s.weight().get());
            if i.is_multiple_of(stride) {
                edges.push((s.id().0, a, b, s.weight().get(), s.delay_us()));
            }
        }
        json!({"edges":edges,"routes":totals, "synapses":model.network().synapse_count()})
    }

    fn begin(&mut self, start: u64) {
        self.window.begin(start);
        self.events.clear();
    }

    fn observe(&mut self, event: &ObservationEvent) {
        self.window.observe(event);
        if let ObservationEvent::SpikeEmitted(spike) = event
            && self.events.len() < EVENT_CAP
        {
            self.events.push((spike.time.0, spike.neuron_id.0));
        }
    }

    fn report(&self, model: &Model, step: &Step, i: usize) -> Result<Value> {
        let w = &self.window;
        if w.rejected != 0 {
            return Err(format!("{} events outside partition", w.rejected).into());
        }
        let regions: Vec<_> = w
            .regions()
            .iter()
            .map(|r| (r.spikes, r.active, r.first_us, r.homeostasis, &r.bins))
            .collect();
        let routes: Vec<_> = w
            .routes()
            .iter()
            .enumerate()
            .filter(|(_, r)| r.arrivals != 0)
            .map(|(i, r)| (i, r.arrivals, r.positive, r.negative))
            .collect();
        let spikes: u64 = w.regions().iter().map(|r| r.spikes).sum();
        let inhibited: u64 = w
            .active()
            .filter(|(id, _)| self.inhibitory[id.0 as usize])
            .map(|(_, n)| n)
            .sum();
        let readings: Vec<_> = self
            .samples
            .iter()
            .map(|&id| {
                let n = model.network().neuron(id).unwrap();
                (
                    n.membrane_potential(),
                    n.threshold(),
                    n.intrinsic_current(),
                    n.structural_drive(),
                    n.spike_count(),
                )
            })
            .collect();
        let structure = i
            .is_multiple_of(if self.groups.len() > 10000 { 200 } else { 20 })
            .then(|| self.structure(model));
        Ok(json!({
            "regions":regions,"traffic":routes,"spikes":spikes,"active":w.active().len(),
            "inhibitory":inhibited, "events":self.events, "omitted": spikes-self.events.len() as u64,
            "state":readings, "structure":structure,
            "synapses":model.network().synapse_count(),
            "growth":step.formed,"pruned":step.pruned,
            "increase":w.stronger, "decrease":w.weaker,"movement":w.movement,
            "homeostasis":w.regions().iter().map(|r|r.homeostasis).sum::<u64>(),
            "copies":step.action_copy_arrivals,"feedback":step.feedback_arrivals,
        }))
    }
}

fn output(value: &Value) -> Result<()> {
    let mut out = io::stdout().lock();
    serde_json::to_writer(&mut out, value)?;
    writeln!(out)?;
    out.flush()?;
    Ok(())
}

fn main() -> Result<()> {
    let mut lines = io::stdin().lock().lines();
    let config: Settings = serde_json::from_str(&lines.next().ok_or("missing settings")??)?;
    let mut model = config.build()?;
    let mut baseline = if config.verify {
        Some(config.build()?)
    } else {
        None
    };
    let mut measurement = if config.bare {
        None
    } else {
        Some(Measurement::new(&model)?)
    };
    output(
        &measurement
            .as_ref()
            .map(|m| m.header(&model))
            .unwrap_or(json!({})),
    )?;
    for (i, line) in lines.enumerate() {
        let record: Input = serde_json::from_str(&line?)?;
        let frame = Frame::read_ppm(&record.frame)?;
        let executed = feedback(&record.feedback)?;
        let now = Instant::now();
        model.record_executed_keys(&executed)?;
        let step = if let Some(m) = &mut measurement {
            m.begin(model.next_observation_us());
            model.step_observed(&frame, WINDOW_US, |e| m.observe(e))?
        } else {
            model.step(&frame)?
        };
        let elapsed_us = now.elapsed().as_micros();
        let keys: Vec<_> = step.keys.iter().map(|k| k.qcode()).collect();
        let motor: Vec<_> = model
            .config()
            .keyboard
            .keys()
            .iter()
            .map(|k| step.motor_counts[k.channel() as usize])
            .collect();
        let mut row = if let Some(m) = &measurement {
            m.report(&model, &step, i + 1)?
        } else {
            json!({})
        };
        row["model_us"] = json!(elapsed_us);
        row["keys"] = json!(keys);
        row["motor"] = json!(motor);
        row["start"] = json!(step.start_us);
        row["end"] = json!(step.end_us);
        if let Some(original) = &mut baseline {
            original.record_executed_keys(&executed)?;
            let other = original.step(&frame)?;
            if step.keys != other.keys || !model.same_replay_state(original) {
                return Err(format!("observation changed the model at step {i}").into());
            }
            row["identical"] = json!(true);
        }
        output(&row)?;
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn passive_diagnostics_and_journal_restart_match_the_full_model() -> Result<()> {
        for seed in [42, 43] {
            let params = Settings {
                seed,
                cells: 64,
                resolution: 8,
                rgb: true,
                coding: "poisson".into(),
                keyboard: "navigation".into(),
                plastic: true,
                feedback: true,
                fanout: 4,
                architecture: "cortical".into(),
                verify: false,
                bare: false,
            };
            let mut plain = params.build()?;
            let mut observed = params.build()?;
            let mut measures = Measurement::new(&observed)?;
            let mut history = Vec::new();
            for i in 1..=16 {
                let frame = Frame::new(8, 8, [50, i * 14, 230].repeat(64))?;
                let keys = if i % 3 == 0 { vec![Key::Up] } else { vec![] };
                plain.record_executed_keys(&keys)?;
                observed.record_executed_keys(&keys)?;
                let a = plain.step(&frame)?;
                measures.begin(observed.next_observation_us());
                let b = observed.step_observed(&frame, WINDOW_US, |e| measures.observe(e))?;
                let report = measures.report(&observed, &b, i as usize)?;
                assert_eq!(report["spikes"], measures.events.len());
                assert_eq!(a.keys, b.keys);
                assert!(plain.same_replay_state(&observed));
                history.push((frame, keys));
                if i == 8 {
                    let mut restarted = params.build()?;
                    for (f, feedback) in &history {
                        restarted.record_executed_keys(feedback)?;
                        restarted.step(f)?;
                    }
                    assert!(observed.same_replay_state(&restarted));
                    observed = restarted;
                }
            }
        }
        Ok(())
    }
}
