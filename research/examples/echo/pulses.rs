//! Timed sensory and efference-copy events for an existing circuit.
//! A copied physical event arrives before its delayed visual consequence.
//! No symbol, episode boundary, goal, transition list or trial position.
use super::*;
use std::ffi::OsString;

const THRESHOLD: f32 = 0.25;
const FEEDBACK_LAG: u64 = 8_000;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Pulse {
    before: PathBuf,
    after: PathBuf,
    copy: Option<usize>,
    span: u64,
}

impl Circuit {
    #[cfg(test)]
    fn pulse(&mut self, active: &[usize], copy: Option<usize>, span: u64) -> Result<Value> {
        self.timed(active, copy, span, false)
    }

    pub(super) fn timed(
        &mut self,
        active: &[usize],
        copy: Option<usize>,
        span: u64,
        context: bool,
    ) -> Result<Value> {
        let delay = if context { 20 } else { 10 };
        if !(delay + 1..=WINDOW).contains(&span) || copy.is_some_and(|p| p >= self.cfg.ports) {
            return Err("invalid duration or port".into());
        }
        let start = self.start;
        let old = self.sim.network().synapse_count();
        if let Some(port) = copy {
            self.sim
                .schedule_external_input(SimTime(start), id(COPY + port), 1.2)?;
        }
        let visual = start + if copy.is_some() { FEEDBACK_LAG } else { 0 };
        for &i in active {
            self.sim
                .schedule_external_input(SimTime(visual), id(i), 1.2)?;
        }
        let sample = SimTime(start + delay);
        self.sim.run_until(sample)?;
        let (drive, peak) = self.readout(sample)?;
        let choice = peak.filter(|&p| drive[p] > THRESHOLD);
        self.start += span;
        let mut row = self.finish(start, active, old, drive, choice)?;
        let extra = COPY + 2 * self.cfg.ports;
        let net = self.sim.network();
        let mut routes = 0;
        let mut learned = 0;
        for s in net.synapses().filter(|s| s.is_enabled() && s.is_plastic()) {
            let source = s.pre().0 as usize;
            routes += usize::from((COPY..COPY + self.cfg.ports).contains(&source));
            learned += usize::from(source >= extra);
        }
        row["routes"] = json!(routes);
        if context {
            row["hidden"] = json!(net.neuron_count() - extra);
            row["context_edges"] = json!(learned);
        }
        Ok(row)
    }

    fn freeze_pulses(&mut self, block: Option<&str>) -> Result<()> {
        self.sim.freeze_learning();
        self.testing = true;
        if let Some(kind) = block {
            if !matches!(kind, "motor" | "visual" | "context") {
                return Err("unknown intervention".into());
            }
            let ids: Vec<_> = self
                .sim
                .network()
                .synapses()
                .filter(|s| {
                    s.is_plastic()
                        && match kind {
                            "context" => s.pre().0 as usize >= COPY + 2 * self.cfg.ports,
                            "visual" => s.pre().0 < COPY as u64,
                            _ => s.pre().0 as usize >= COPY,
                        }
                })
                .map(|s| s.id())
                .collect();
            self.sim.disable_synapses_and_cancel_arrivals(&ids)?;
        }
        Ok(())
    }
}

pub(super) fn run(
    mut args: impl Iterator<Item = OsString>,
    lines: impl Iterator<Item = io::Result<String>>,
    context: bool,
) -> Result<()> {
    let mut circuit = Circuit::load(args.next().ok_or("missing initial state")?.into())?;
    if circuit.testing
        || !circuit.sim.learning_enabled()
        || circuit.start / WINDOW < circuit.cfg.noise_steps
    {
        return Err("expected plastic state after exploration".into());
    }
    let save: Option<PathBuf> = match args.next() {
        Some(flag) if flag == "--save" => Some(args.next().ok_or("missing output state")?.into()),
        Some(flag) if flag == "--freeze" => {
            let block = args
                .next()
                .map(|x| x.into_string().map_err(|_| "invalid intervention"))
                .transpose()?;
            circuit.freeze_pulses(block.as_deref())?;
            None
        }
        None => None,
        _ => return Err("expected --save PATH or --freeze [motor|visual]".into()),
    };
    if args.next().is_some() || save.as_ref().is_some_and(|path| path.exists()) {
        return Err("extra option or output state already present".into());
    }
    let mut out = io::stdout().lock();
    for line in lines {
        let input: Pulse = serde_json::from_str(&line?)?;
        let active = retina::encode(
            &Frame::read_ppm(&input.before)?,
            &Frame::read_ppm(&input.after)?,
            true,
        )?;
        let row = circuit.timed(&active, input.copy, input.span, context)?;
        serde_json::to_writer(&mut out, &row)?;
        writeln!(out)?;
        out.flush()?;
    }
    if let Some(path) = save {
        if circuit.start % WINDOW != 1 {
            return Err("save only at a complete window boundary".into());
        }
        checkpoint::save(&path, *b"NERVA-E2", 1, &circuit)?;
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    fn empty() -> Result<Circuit> {
        Circuit::new(Settings {
            ports: 4,
            arm: Arm::Plastic,
            depression: 0.0004,
            noise_seed: None,
            noise_steps: 0,
        })
    }

    #[test]
    fn timing_controls_recall_without_a_new_learning_rule() -> Result<()> {
        for (lag, block, expected) in [
            (600, None, Some(3)),
            (600, Some("visual"), Some(3)),
            (600, Some("motor"), None),
            (800, None, None),
            (1200, None, None),
        ] {
            let mut net = empty()?;
            for _ in 0..8 {
                net.pulse(&[], Some(1), lag)?;
                net.pulse(&[], Some(3), WINDOW - lag)?;
            }
            net.freeze_pulses(block)?;
            let first = net.pulse(&[], Some(1), WINDOW)?;
            assert_eq!(first["choice"], json!(expected));
            assert_eq!(net.pulse(&[], Some(3), WINDOW)?["choice"], Value::Null);
            assert_eq!(net.pulse(&[], None, WINDOW)?["choice"], Value::Null);
        }
        Ok(())
    }

    #[test]
    fn delayed_visual_input_and_numeric_port_are_the_only_feedback() -> Result<()> {
        let mut net = empty()?;
        let packet = net.pulse(&[0], Some(2), 600)?;
        let next = net.pulse(&[30], Some(1), WINDOW - 600)?;
        assert_eq!(packet["spikes"], json!([[1, COPY + 2]]));
        assert_eq!(
            next["spikes"],
            json!([[601, COPY + 1], [8001, 0], [8601, 30]])
        );
        assert!(net.pulse(&[], Some(4), WINDOW).is_err());
        assert!(net.pulse(&[], None, 10).is_err());
        assert!(
            serde_json::from_str::<Pulse>(
                r#"{"before":"a","after":"b","copy":null,"span":50000,"expected":"c"}"#
            )
            .is_err()
        );
        Ok(())
    }
}
