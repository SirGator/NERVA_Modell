use super::*;

// Included alongside the original Baby-1 engine so both executables use the
// same sensor, graph initializer, motor readout, and simulation lifecycle.

const COPY_BASE: usize = CELLS;
const COPY_COUNT: usize = EFFECTORS * PER_ACTION;
const EFFECT_BASE: usize = COPY_BASE + COPY_COUNT;
const COPY_CELLS: usize = EFFECT_BASE + BANK;
const COPY_MAGIC: &[u8] = b"BABY1COPY\x01";

#[derive(Clone, Copy, Default, PartialEq, Eq, Deserialize, Serialize)]
#[serde(rename_all = "lowercase")]
enum CopyPolicy {
    #[default]
    Off,
    Immediate,
    Delayed,
}

impl CopyPolicy {
    fn onset(self) -> Option<u64> {
        match self {
            Self::Off => None,
            Self::Immediate => Some(250),
            Self::Delayed => Some(10_250),
        }
    }
}

#[derive(Clone, Copy, Deserialize, Serialize)]
struct Ticket {
    step: u64,
    action: usize,
    acknowledged: bool,
}

#[derive(Serialize, Deserialize)]
struct AcknowledgedAgent {
    base: Agent,
    policy: CopyPolicy,
    ticket: Option<Ticket>,
    first_copy_edge: usize,
}

impl AcknowledgedAgent {
    fn new(seed: u64, mode: Mode, competition: Competition, policy: CopyPolicy) -> Result<Self> {
        let baseline = Agent::new(seed, mode, competition)?;
        let (mut net, rule, _, _) = baseline.tissue.into_parts();
        let relay = NeuronConfig {
            resting_potential: 0.,
            reset_potential: 0.,
            threshold: 1.,
            membrane_tau_us: 3_000.,
            refractory_period_us: 3_000,
            ..Default::default()
        };
        for i in 0..COPY_COUNT {
            neuron(
                &mut net,
                COPY_BASE + i,
                Position3D::new(
                    (i / PER_ACTION) as f32 / EFFECTORS as f32,
                    (i % PER_ACTION) as f32 / 4.,
                    1.12,
                ),
                Polarity::Excitatory,
                relay.clone(),
            )?;
        }
        let association = (FRONT..MOTOR)
            .map(|id| {
                let cell = net.neuron(nid(id)).ok_or("association cell missing")?;
                Ok((id, cell.position()))
            })
            .collect::<Result<Vec<_>>>()?;
        for i in 0..BANK {
            let from = net
                .neuron(nid(2 * BANK + i))
                .ok_or("receiver cell missing")?
                .position();
            let position = Position3D::new(from.x, from.y, 0.9);
            neuron(
                &mut net,
                EFFECT_BASE + i,
                position,
                Polarity::Excitatory,
                relay.clone(),
            )?;
            connect(&mut net, (2 * BANK + i, EFFECT_BASE + i), 1.25, 550, false)?;
            let &(nearest, _) = association
                .iter()
                .min_by(|(_, p), (_, q)| {
                    position
                        .distance_to(*p)
                        .total_cmp(&position.distance_to(*q))
                })
                .ok_or("absent association field")?;
            connect(&mut net, (EFFECT_BASE + i, nearest), 0.04, 950, false)?;
        }
        let first_copy_edge = net.synapse_count();
        for post in EFFECT_BASE..COPY_CELLS {
            for pre in COPY_BASE..EFFECT_BASE {
                connect(&mut net, (pre, post), 0.06, 600, true)?;
            }
        }
        let mut tissue = GraphBuilder::new(net, rule, RuntimeConfig::default(), 4.).build()?;
        tissue.set_learning_enabled(mode.learns());
        if mode == Mode::JointMotorHomeostasis {
            tissue = configure_motor_homeostasis(tissue)?;
        }
        let base = Agent {
            mode: baseline.mode,
            clock: baseline.clock,
            random: baseline.random,
            blocked_groups: [None; 2],
            motor_regulation_us: Default::default(),
            adapting_receptors: baseline.adapting_receptors,
            tissue,
        };
        Ok(Self {
            base,
            policy,
            ticket: None,
            first_copy_edge,
        })
    }

    fn acknowledge(&mut self, step: u64, action: &str) -> Value {
        let Some(ticket) = self.ticket.as_mut() else {
            return json!({"acknowledged": false, "reason": "no_action"});
        };
        if step != ticket.step || action != ACTIONS[ticket.action] {
            return json!({"acknowledged": false, "reason": "action_mismatch"});
        }
        if ticket.acknowledged {
            return json!({"acknowledged": false, "reason": "duplicate"});
        }
        ticket.acknowledged = true;
        json!({"acknowledged": true})
    }

    fn observe(&mut self, rgb: &[u8], width: usize, height: usize, timing: bool) -> Result<Value> {
        if rgb.len() != Grid::rgb_bytes(width, height)? {
            return Err("invalid RGB byte count".into());
        }
        let origin = self.base.clock.checked_mul(STEP_US).ok_or("frame clock")?;
        let acknowledged = self.ticket.filter(|t| t.acknowledged);
        let scheduled_us = acknowledged.and(self.policy.onset());
        if let Some((ticket, onset)) = acknowledged.zip(scheduled_us) {
            for copy in 0..PER_ACTION {
                let node = COPY_BASE + ticket.action * PER_ACTION + copy;
                self.base.tissue.schedule_external_input(
                    SimTime(origin.checked_add(onset).ok_or("copy time overflow")?),
                    nid(node),
                    1.6,
                )?;
            }
        }
        let (mut copy_spikes, mut effect_spikes) = (Vec::new(), 0);
        let (mut effect_hash, mut copy_hash) = (0xcbf29ce484222325, 0xcbf29ce484222325);
        let (mut changes, mut feedback_arrivals) = (0, 0);
        let first_copy_edge = self.first_copy_edge as u64;
        let mut result = self
            .base
            .observe_with_events(rgb, width, height, timing, |event| match event {
                ObservationEvent::SpikeEmitted(spike) => {
                    let i = spike.neuron_id.0 as usize;
                    if i < COPY_BASE {
                        return false;
                    }
                    let local = spike.time.0 - origin;
                    if i < EFFECT_BASE {
                        copy_spikes.push([local, i as u64]);
                        copy_hash = hash_value(hash_value(copy_hash, i as u64), local);
                    } else {
                        effect_spikes += 1;
                        effect_hash = hash_value(hash_value(effect_hash, i as u64), local);
                    }
                    true
                }
                ObservationEvent::WeightChanged { synapse_id, .. }
                    if synapse_id.0 >= first_copy_edge =>
                {
                    changes += 1;
                    true
                }
                ObservationEvent::SynapticArrival { source, target, .. }
                    if (EFFECT_BASE as u64..COPY_CELLS as u64).contains(&source.0)
                        && (FRONT as u64..MOTOR as u64).contains(&target.0) =>
                {
                    feedback_arrivals += 1;
                    false
                }
                _ => false,
            })?;
        let response = result["action"]
            .as_str()
            .ok_or("missing actuator response")?;
        self.ticket = ACTIONS[..EFFECTORS]
            .iter()
            .position(|&a| a == response)
            .map(|action| Ticket {
                step: self.base.clock,
                action,
                acknowledged: false,
            });
        result["copy"] = json!({
            "mode": self.policy,
            "ack_step": acknowledged.map(|t| t.step),
            "action": acknowledged.map(|t| ACTIONS[t.action]),
            "scheduled_us": scheduled_us,
            "spikes": copy_spikes,
            "hash": copy_hash,
            "effect_spikes": effect_spikes,
            "effect_hash": effect_hash,
            "feedback_arrivals": feedback_arrivals,
            "changes": changes,
        });
        Ok(result)
    }

    fn validate(&self) -> Result<()> {
        self.base.tissue.validate_checkpoint()?;
        if self.base.clock.checked_mul(STEP_US) != Some(self.base.tissue.current_time().0)
            || self.base.tissue.network().neuron_count() != COPY_CELLS
            || self.base.tissue.learning_enabled() != self.base.mode.learns()
            || self.base.tissue.homeostasis_enabled() != (self.base.mode == Mode::JointMotorHomeostasis)
            || self.base.adapting_receptors.is_some() != (self.base.mode == Mode::JointSensoryAdaptation)
            || self.base.tissue.network().synapse_count()
                != self.first_copy_edge + COPY_COUNT * BANK
            || self
                .ticket
                .is_some_and(|t| t.step == 0 || t.step != self.base.clock || t.action >= EFFECTORS)
        {
            return Err("invalid acknowledged Baby-1 state".into());
        }
        Ok(())
    }

    fn save(&self, path: &Path) -> Result<()> {
        self.validate()?;
        let mut payload = postcard::to_stdvec(self)?;
        if matches!(self.base.mode, Mode::JointMotorHomeostasis | Mode::JointSensoryAdaptation) {
            self.base.append_regulation_state(&mut payload)?;
        }
        let mut file = OpenOptions::new().create_new(true).write(true).open(path)?;
        file.write_all(COPY_MAGIC)?;
        file.write_all(&digest(&payload).to_le_bytes())?;
        file.write_all(&payload)?;
        file.sync_all()?;
        Ok(())
    }

    fn resume(path: &Path) -> Result<Self> {
        let bytes = regular(path, MAX_FILE)?;
        let (hash, payload) = bytes
            .strip_prefix(COPY_MAGIC)
            .and_then(|b| b.split_at_checked(8))
            .ok_or("invalid acknowledged Baby-1 checkpoint")?;
        if hash != digest(payload).to_le_bytes() {
            return Err("checkpoint checksum".into());
        }
        let (mut agent, mut tail) = postcard::take_from_bytes::<Self>(payload)?;
        if matches!(agent.base.mode, Mode::JointMotorHomeostasis | Mode::JointSensoryAdaptation) {
            tail = agent.base.restore_regulation_state(tail)?;
        }
        if !tail.is_empty() {
            return Err("checkpoint trailing bytes".into());
        }
        agent.validate()?;
        Ok(agent)
    }
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Ack {
    step: u64,
    action: String,
}

#[derive(Deserialize)]
#[serde(untagged, deny_unknown_fields)]
enum CopyRequest {
    Frame {
        width: usize,
        height: usize,
        path: PathBuf,
        #[serde(default)]
        motor_timing: bool,
    },
    Save {
        save: PathBuf,
    },
    Ack {
        ack: Ack,
    },
}

pub(crate) fn run_with_action_copy() -> Result<()> {
    let args = std::env::args().skip(1).collect::<Vec<_>>();
    let mut agent = match args.as_slice() {
        [kind, seed, _, mode, options @ ..] if kind == "--stream" => {
            if options.len() % 2 != 0 {
                return Err("expected --action-copy MODE or --competition SETTING".into());
            }
            let mut competition = None;
            let mut copy = None;
            for x in options.chunks_exact(2) {
                match x[0].as_str() {
                    "--action-copy" if copy.is_none() => copy = Some(serde_json::from_value(json!(x[1]))?),
                    "--competition" if competition.is_none() => competition = Some(serde_json::from_value(json!(x[1]))?),
                    _ => return Err("unknown or repeated stream option".into()),
                }
            }
            AcknowledgedAgent::new(
                seed.parse()?,
                serde_json::from_value(json!(mode))?,
                competition.unwrap_or_default(),
                copy.unwrap_or_default(),
            )?
        }
        [kind, path] if kind == "--resume" => AcknowledgedAgent::resume(Path::new(path))?,
        _ => return Err("use --stream SEED FAMILY MODE [--action-copy off|immediate|delayed] [--competition SETTING] or --resume FILE".into()),
    };
    let mut out = std::io::stdout().lock();
    for line in std::io::stdin().lock().lines() {
        let answer = match serde_json::from_str::<CopyRequest>(&line?)? {
            CopyRequest::Frame {
                width,
                height,
                path,
                motor_timing,
            } => {
                let bytes = regular(&path, Grid::rgb_bytes(width, height)? as u64)?;
                agent.observe(&bytes, width, height, motor_timing)?
            }
            CopyRequest::Save { save } => {
                agent.save(&save)?;
                json!({"saved": true})
            }
            CopyRequest::Ack { ack } => agent.acknowledge(ack.step, &ack.action),
        };
        writeln!(out, "{answer}")?;
        out.flush()?;
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn action_copy_composes_with_regulation_across_checkpoints() -> Result<()> {
        for mode in [Mode::JointMotorHomeostasis, Mode::JointSensoryAdaptation] {
            let mut agent = AcknowledgedAgent::new(
                90602,
                mode,
                Competition::Baseline,
                CopyPolicy::Immediate,
            )?;
            let mut frame = std::array::from_fn::<_, 192, _>(|index| (123 + index * 87) as u8);
            for value in 80..86 {
                frame[12] = value;
                agent.observe(&frame, 8, 8, false)?;
            }
            assert_eq!(agent.base.tissue.homeostasis_enabled(), mode == Mode::JointMotorHomeostasis);
            agent.base.add_motor_regulation(1, REGULATION_USE_US);
            let path = std::env::temp_dir().join(format!("baby1-copy-regulation-{}.ndm", std::process::id()));
            agent.save(&path)?;
            let result = AcknowledgedAgent::resume(&path);
            std::fs::remove_file(path)?;
            let mut restored = result?;
            assert_eq!(restored.base.motor_regulation_us, agent.base.motor_regulation_us);
            assert_eq!(restored.observe(&frame, 8, 8, false)?, agent.observe(&frame, 8, 8, false)?);
        }
        Ok(())
    }
}
