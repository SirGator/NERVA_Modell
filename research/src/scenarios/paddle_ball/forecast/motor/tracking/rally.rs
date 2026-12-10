//! Test the learned interception circuit across its own returns and new approaches.
use super::intercept::{PaddleIntercept, Prepared, prepare};
use super::{
    FRAME, Family, ORIGIN, Picture, Playback, Return, SIZE, Tick, fail, motor_contacts, picture,
    routes, starting_courts,
};
use crate::{
    Result, error,
    scenario::{Intervention, Scenario, TrialMetrics},
};
use nerva::{core::SynapseId, learning::PairStdp, runtime::Simulation};
use serde::Serialize;
use serde_json::{Value, json};

pub struct PaddleRally;

pub const RALLY_PARAMETERS: [&str; 2] = ["visual_episodes", "record_neurons"];

#[derive(Clone)]
pub struct RallyConfig {
    visual_episodes: usize,
    record_neurons: bool,
}
const ARM: &str = "paired";
const TARGET: usize = 4;
const MAX_FRAMES: usize = 120;
const METRICS: [&str; 16] = [
    "physical_neurons",
    "visual_contacts",
    "formed_motor_contacts",
    "paired_rallies",
    "predictive_returns",
    "reactive_returns",
    "predictive_first_returns",
    "reactive_first_returns",
    "predictive_completed_rallies",
    "reactive_completed_rallies",
    "checkpoint_pairs",
    "checkpoint_predictive_returns",
    "checkpoint_blocked_returns",
    "checkpoint_predictive_forecasts",
    "predictive_second_returns",
    "reactive_second_returns",
];

#[derive(Serialize)]
struct Flight {
    ticks: Vec<Tick>,
    returns: usize,
}

#[derive(Serialize)]
struct AfterFirst {
    start_frame: usize,
    blocked: Flight,
}

#[derive(Serialize)]
struct Rally {
    family: Family,
    mirrored: bool,
    initial: Picture,
    predictive: Flight,
    reactive: Flight,
    after_first: Option<AfterFirst>,
}

#[derive(Default, Serialize)]
struct Results {
    pairs: usize,
    predictive_returns: usize,
    reactive_returns: usize,
    predictive_first_returns: usize,
    reactive_first_returns: usize,
    predictive_second_returns: usize,
    reactive_second_returns: usize,
    predictive_completed: usize,
    reactive_completed: usize,
    checkpoint_pairs: usize,
    checkpoint_predictive_returns: usize,
    checkpoint_blocked_returns: usize,
    checkpoint_predictive_forecasts: usize,
}

impl Results {
    fn observe(&mut self, rally: &Rally) {
        self.pairs += 1;
        self.predictive_returns += rally.predictive.returns;
        self.reactive_returns += rally.reactive.returns;
        self.predictive_first_returns += usize::from(rally.predictive.returns > 0);
        self.reactive_first_returns += usize::from(rally.reactive.returns > 0);
        self.predictive_second_returns += usize::from(rally.predictive.returns >= 2);
        self.reactive_second_returns += usize::from(rally.reactive.returns >= 2);
        self.predictive_completed += usize::from(rally.predictive.returns == TARGET);
        self.reactive_completed += usize::from(rally.reactive.returns == TARGET);
        if let Some(after) = &rally.after_first {
            self.checkpoint_pairs += 1;
            self.checkpoint_predictive_returns += usize::from(rally.predictive.returns >= 2);
            self.checkpoint_blocked_returns += after.blocked.returns;
            self.checkpoint_predictive_forecasts += usize::from(
                rally.predictive.ticks[after.start_frame..]
                    .iter()
                    .take_while(|tick| tick.contact.is_none())
                    .any(|tick| !tick.forecast_spikes.is_empty()),
            );
        }
    }
}

struct Round {
    base: u64,
    playback: Playback,
}

impl Round {
    fn flight(
        &self,
        mut model: Simulation<PairStdp>,
        mut world: super::Court,
        start: usize,
        target: usize,
        ablate_after_first: Option<&[SynapseId]>,
    ) -> Result<(Flight, Option<AfterFirst>)> {
        let mut ticks = Vec::new();
        let mut returns = 0;
        let mut after_first = None;
        for index in start..MAX_FRAMES {
            let at = self.base + ORIGIN + index as u64 * FRAME;
            let tick = Tick::advance(&mut model, self.base, at, world, &mut world, self.playback)?;
            let contact = tick.contact;
            ticks.push(tick);
            if let Some(contact) = contact {
                returns += usize::from(contact.caught);
                if !contact.caught || returns == target {
                    return Ok((Flight { ticks, returns }, after_first));
                }
                if returns == 1
                    && let Some(afferents) = ablate_after_first
                {
                    let mut branch = model.diagnostic_fork().map_err(fail)?;
                    branch
                        .disable_synapses_and_cancel_arrivals(afferents)
                        .map_err(fail)?;
                    let (blocked, _) = self.flight(branch, world, index + 1, 1, None)?;
                    after_first = Some(AfterFirst {
                        start_frame: index + 1,
                        blocked,
                    });
                }
            }
        }
        Err(error(
            "rally exceeded the first-contact and return-frame bound",
        ))
    }

    fn paired(
        &self,
        model: &Simulation<PairStdp>,
        reactive: &Simulation<PairStdp>,
        afferents: &[SynapseId],
        family: Family,
        mirrored: bool,
        initial: super::Court,
    ) -> Result<Rally> {
        let (predictive, after_first) = self.flight(
            model.diagnostic_fork().map_err(fail)?,
            initial,
            0,
            TARGET,
            Some(afferents),
        )?;
        let (reactive, _) = self.flight(
            reactive.diagnostic_fork().map_err(fail)?,
            initial,
            0,
            TARGET,
            None,
        )?;
        Ok(Rally {
            family,
            mirrored,
            initial: picture(initial)?,
            predictive,
            reactive,
            after_first,
        })
    }
}

impl Scenario for PaddleRally {
    type Config = RallyConfig;

    fn name(&self) -> &'static str {
        "paddle_ball_rally"
    }

    fn default_config(&self) -> RallyConfig {
        RallyConfig {
            visual_episodes: PaddleIntercept.default_config(),
            record_neurons: false,
        }
    }

    fn set_parameter(&self, config: &mut RallyConfig, key: &str, value: &Value) -> Result<()> {
        if key == "record_neurons" {
            config.record_neurons = value
                .as_bool()
                .ok_or_else(|| error("record_neurons must be a boolean"))?;
            return Ok(());
        }
        PaddleIntercept.set_parameter(&mut config.visual_episodes, key, value)
    }

    fn validate(&self, config: &RallyConfig) -> Result<()> {
        PaddleIntercept.validate(&config.visual_episodes)
    }

    fn snapshot(&self, config: &RallyConfig, seed: u64, arm: &Intervention) -> Value {
        let mut base = PaddleIntercept.snapshot(&config.visual_episodes, seed, arm);
        if config.record_neurons {
            base["record_neurons"] = json!(true);
        }
        base["protocol"] = json!("NERVA-Paddle-Ball-Rally/1");
        base["frame_size"] = json!(SIZE);
        base["return_target"] = json!(TARGET);
        base["max_frames"] = json!(MAX_FRAMES);
        base["bounce_modes"] = json!(["mirror", "angled"]);
        base["angle"] = json!("offset divided by 32 toward zero, horizontal speed clamped to ±14");
        base["checkpoint"] = json!(
            "block the visual afferents after the predictive controller's first successful return"
        );
        base["terminal_teacher_enabled"] = json!(false);
        base
    }

    fn interventions(&self) -> Vec<Intervention> {
        vec![Intervention { name: ARM.into() }]
    }

    fn metric_names(&self) -> Vec<&'static str> {
        METRICS.to_vec()
    }

    fn run(&self, config: &RallyConfig, seed: u64, arm: &Intervention) -> Result<TrialMetrics> {
        self.validate(config)?;
        if arm.name != ARM {
            return Err(error("unknown rally intervention"));
        }
        let Prepared {
            mut model,
            base,
            layout,
            initial_network,
            visual_weights,
            seen,
            afferents,
            anchors,
            practice,
            growth,
        } = prepare(config.visual_episodes, seed, false, config.record_neurons)?;
        // A live outgoing ball can occupy the plane on a frame boundary.
        // Its image must never reopen the teaching input during the rally.
        model
            .disable_synapses_and_cancel_arrivals(&anchors)
            .map_err(fail)?;
        let mut reactive = model.diagnostic_fork().map_err(fail)?;
        reactive
            .disable_synapses_and_cancel_arrivals(&afferents)
            .map_err(fail)?;

        let mut combined = Results::default();
        let mut modes = serde_json::Map::new();
        for (name, bounce) in [("mirror", Return::Mirror), ("angled", Return::Angled)] {
            let round = Round {
                base,
                playback: Playback {
                    layout,
                    bounce,
                    record_neurons: config.record_neurons,
                },
            };
            let mut values = Results::default();
            let trials = starting_courts(seed)
                .into_iter()
                .map(|(family, mirrored, initial)| {
                    round.paired(&model, &reactive, &afferents, family, mirrored, initial)
                })
                .collect::<Result<Vec<_>>>()?;
            for rally in &trials {
                values.observe(rally);
                combined.observe(rally);
            }
            modes.insert(name.into(), json!({"summary": values, "rallies": trials}));
        }
        let values = [
            model.network().neuron_count(),
            afferents.len(),
            motor_contacts(&model).len(),
            combined.pairs,
            combined.predictive_returns,
            combined.reactive_returns,
            combined.predictive_first_returns,
            combined.reactive_first_returns,
            combined.predictive_completed,
            combined.reactive_completed,
            combined.checkpoint_pairs,
            combined.checkpoint_predictive_returns,
            combined.checkpoint_blocked_returns,
            combined.checkpoint_predictive_forecasts,
            combined.predictive_second_returns,
            combined.reactive_second_returns,
        ];
        let mut details = json!({"layout": layout.name(), "initial_network": initial_network,
            "visual_weights": visual_weights, "training_stream": seen, "routes": routes(&model),
            "practice": practice, "switched_off_teaching_inputs": anchors.len(), "modes": modes});
        if config.record_neurons {
            details["learning"] = json!(growth);
        }
        Ok(TrialMetrics {
            values: METRICS
                .into_iter()
                .zip(values)
                .map(|(key, value)| (key.into(), value as f64))
                .collect(),
            details,
        })
    }

    fn evaluate(&self, records: &[Value], replay: bool) -> Result<Value> {
        let sum = |metric: &str| {
            records
                .iter()
                .map(|row| row["metrics"][metric].as_f64().unwrap_or_default() as usize)
                .sum::<usize>()
        };
        let pairs = sum("paired_rallies");
        let return_pairs = sum("checkpoint_pairs");
        let active = sum("checkpoint_predictive_returns");
        let blocked = sum("checkpoint_blocked_returns");
        let visual = sum("checkpoint_predictive_forecasts");
        let mut checked = !records.is_empty() && pairs == records.len() * 40;
        for record in records {
            checked &= record["details"]["switched_off_teaching_inputs"] == 5
                && record["metrics"]["formed_motor_contacts"] == 2.0;
        }
        Ok(json!({
            "status": self.name(), "passed": checked && replay,
            "paired": checked, "replay_checked": replay,
            "paired_rallies": pairs, "checkpoint_pairs": return_pairs, "checkpoint_predictive": active,
            "checkpoint_blocked": blocked, "checkpoint_predictive_forecasts": visual,
            "improved_followup": active > blocked,
            "predictive_completed_rallies": sum("predictive_completed_rallies"),
            "reactive_completed_rallies": sum("reactive_completed_rallies"),
        }))
    }
}
