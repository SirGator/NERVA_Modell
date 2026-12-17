mod graph;
mod outcome;
mod recency;

use graph::{ADDRESSES, COPY_US, FEEDBACK_US, FRAME_US, Layout, Native, READ_US};
use nerva::{core::SimTime, runtime::ObservationEvent};
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use std::io::{BufRead, Write};

type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;
type Pulse = (u64, usize);
const LEAD_US: u64 = 50;

#[derive(Clone, Copy, Debug, Deserialize, Eq, PartialEq, Serialize)]
#[serde(rename_all = "snake_case")]
enum Wait {
    Wait,
}

#[derive(Clone, Copy, Debug, Deserialize, Eq, PartialEq, Serialize)]
#[serde(untagged)]
enum Motor {
    Port(usize),
    Idle(Wait),
}

impl Motor {
    fn port(self) -> Option<usize> {
        match self {
            Self::Port(port) => Some(port),
            Self::Idle(_) => None,
        }
    }

    fn validate(self, ports: usize) -> Result<()> {
        if self.port().is_some_and(|port| port >= ports) {
            return Err("motor outside configured ports".into());
        }
        Ok(())
    }
}

const WAIT: Motor = Motor::Idle(Wait::Wait);

#[derive(Deserialize)]
#[serde(tag = "op", rename_all = "snake_case", deny_unknown_fields)]
enum Request {
    Init {
        seed: u64,
        learning: bool,
        relay: bool,
        #[serde(default = "four_ports")]
        ports: usize,
        #[serde(default)]
        early_vote_requires_forecast: bool,
        outcome: Option<outcome::Mode>,
        recency: Option<recency::Mode>,
        #[serde(default)]
        recency_release: bool,
        #[serde(default)]
        recency_credit: recency::Credit,
    },
    Experience {
        tonic: Vec<Pulse>,
        motor: Motor,
        pulses: Vec<Pulse>,
    },
    Propose {
        tonic: Vec<Pulse>,
    },
    Feedback {
        motor: Motor,
        pulses: Vec<Pulse>,
    },
    Probe {
        tonic: Vec<Pulse>,
        trace: Option<Vec<Pulse>>,
        trace_motor: Option<Motor>,
        relay: Option<bool>,
        #[serde(default)]
        cut_outcome: bool,
        #[serde(default)]
        cut_recency: bool,
    },
}

fn four_ports() -> usize {
    4
}

#[derive(Clone)]
struct Predecessor {
    motor: Motor,
    pulses: Vec<Pulse>,
}

struct Session {
    native: Native,
    pending: Option<Motor>,
    previous: Predecessor,
    opportunity: u64,
    relay: bool,
    failed: bool,
}

fn validate(pulses: &[Pulse]) -> Result<()> {
    if pulses.len() > 2 * ADDRESSES
        || pulses.windows(2).any(|p| p[0] >= p[1])
        || pulses
            .iter()
            .any(|&(at, address)| !(1..=3_000).contains(&at) || address >= ADDRESSES)
    {
        return Err("expected sorted unique sensor pulses in (0, 3000] µs".into());
    }
    Ok(())
}

#[derive(Serialize)]
struct Proposal {
    action: Motor,
    prepared_us: Vec<Option<u64>>,
    quorum_us: Vec<Option<u64>>,
    ready_us: Vec<Option<u64>>,
    forecast: Vec<Vec<Pulse>>,
    opponent_us: Vec<Option<u64>>,
    matches: Vec<Vec<Pulse>>,
    trace_copy: Vec<Pulse>,
    trace_latches: Vec<Pulse>,
    changes: usize,
    #[serde(skip_serializing_if = "Option::is_none")]
    outcome: Option<outcome::Readout>,
    #[serde(skip_serializing_if = "Option::is_none")]
    recency: Option<recency::Readout>,
}

fn choose(votes: &[Option<u64>]) -> Motor {
    let mut ranked: Vec<_> = votes
        .iter()
        .enumerate()
        .filter_map(|(port, time)| time.map(|time| (time, port)))
        .collect();
    ranked.sort_unstable();
    match ranked.as_slice() {
        [(first, port), (second, _), ..] if second - first >= LEAD_US => Motor::Port(*port),
        [(_, port)] => Motor::Port(*port),
        _ => WAIT,
    }
}

fn read(native: &mut Native, start: u64, tonic: &[Pulse], pre: &Predecessor) -> Result<Proposal> {
    let layout = native.layout;
    native.inject(start + 1, 0)?;
    native.pulses(start, layout.tonic, tonic)?;
    if let Some(port) = pre.motor.port() {
        native.inject(start + 1, layout.trace_copy + port)?;
    }
    native.pulses(start, layout.trace, &pre.pulses)?;
    native.tissue.run_until(SimTime(start + READ_US))?;
    let mut proposal = Proposal {
        action: WAIT,
        prepared_us: vec![None; layout.ports],
        quorum_us: vec![None; layout.ports],
        ready_us: vec![None; layout.ports],
        forecast: vec![Vec::new(); layout.ports],
        opponent_us: vec![None; layout.ports],
        matches: vec![Vec::new(); layout.ports],
        trace_copy: Vec::new(),
        trace_latches: Vec::new(),
        changes: 0,
        outcome: native.outcome.as_ref().map(|path| outcome::Readout {
            weights: path.weights(native.tissue.network()),
            ..Default::default()
        }),
        recency: native.recency.as_ref().map(|_| recency::Readout {
            features: 0,
            inhibition: vec![0.; layout.ports],
        }),
    };
    for event in native.tissue.drain_event_log().into_events() {
        match event {
            ObservationEvent::WeightChanged { .. } => proposal.changes += 1,
            ObservationEvent::SpikeEmitted(spike) => {
                let at = spike
                    .time
                    .0
                    .checked_sub(start)
                    .ok_or("earlier queued spike")?;
                let cell = spike.neuron_id.0 as usize;
                if (layout.trace_copy..layout.prep).contains(&cell) {
                    proposal.trace_copy.push((at, cell - layout.trace_copy));
                } else if (layout.prep..layout.copy).contains(&cell) {
                    proposal.prepared_us[cell - layout.prep].get_or_insert(at);
                } else if (layout.trace_flag..layout.trace_flag + ADDRESSES).contains(&cell) {
                    proposal.trace_latches.push((at, cell - layout.trace_flag));
                } else if (layout.forecast..layout.forecast_negative).contains(&cell) {
                    let slot = cell - layout.forecast;
                    proposal.forecast[slot / ADDRESSES].push((at, slot % ADDRESSES));
                } else if (layout.match_sign..layout.opponent).contains(&cell) {
                    let slot = cell - layout.match_sign;
                    proposal.matches[slot / ADDRESSES].push((at, slot % ADDRESSES));
                } else if (layout.opponent..layout.vote).contains(&cell) {
                    proposal.opponent_us[cell - layout.opponent].get_or_insert(at);
                } else if (layout.vote..layout.ready).contains(&cell) {
                    proposal.quorum_us[cell - layout.vote].get_or_insert(at);
                } else if (layout.ready..layout.ready + layout.ports).contains(&cell) {
                    proposal.ready_us[cell - layout.ready].get_or_insert(at);
                } else if let Some(path) = &native.outcome
                    && let Some(port) = path.brake_port(cell, layout)
                {
                    proposal
                        .outcome
                        .as_mut()
                        .expect("registered motor trace")
                        .brake
                        .push((at, port));
                }
                if let Some(path) = &native.recency
                    && path.is_feature(cell)
                {
                    proposal
                        .recency
                        .as_mut()
                        .expect("registered context")
                        .features += 1;
                }
            }
            ObservationEvent::SynapticArrival {
                synapse_id,
                amplitude,
                ..
            } => {
                if let Some(path) = &native.recency
                    && let Some(port) = path.contact_port(synapse_id, layout)
                {
                    proposal
                        .recency
                        .as_mut()
                        .expect("registered context")
                        .inhibition[port] -= amplitude;
                }
            }
            _ => {}
        }
    }
    proposal.action = choose(&proposal.quorum_us);
    Ok(proposal)
}

#[derive(Serialize)]
struct Receipt {
    motor: Motor,
    copy: Vec<Pulse>,
    sensory: Vec<Pulse>,
    changes: usize,
    #[serde(skip_serializing_if = "Option::is_none")]
    outcome_weights: Option<Vec<f32>>,
    #[serde(skip_serializing_if = "Option::is_none")]
    recency: Option<recency::Receipt>,
}

fn finish(native: &mut Native, start: u64, motor: Motor, pulses: &[Pulse]) -> Result<Receipt> {
    let layout = native.layout;
    if let Some(port) = motor.port() {
        native.inject(start + COPY_US, layout.copy + port)?;
    }
    native.pulses(start + FEEDBACK_US, layout.effect, pulses)?;
    native.tissue.run_until(SimTime(start + FRAME_US))?;
    let mut receipt = Receipt {
        motor,
        copy: Vec::new(),
        sensory: Vec::new(),
        changes: 0,
        outcome_weights: native
            .outcome
            .as_ref()
            .map(|path| path.weights(native.tissue.network())),
        recency: native.recency.as_ref().map(|_| recency::Receipt {
            changes: vec![0; layout.ports],
            weight: vec![0.; layout.ports],
        }),
    };
    for event in native.tissue.drain_event_log().into_events() {
        match event {
            ObservationEvent::WeightChanged { synapse_id, .. } => {
                receipt.changes += 1;
                if let Some(path) = &native.recency
                    && let Some(port) = path.contact_port(synapse_id, layout)
                {
                    receipt
                        .recency
                        .as_mut()
                        .expect("registered context")
                        .changes[port] += 1;
                }
            }
            ObservationEvent::SpikeEmitted(spike) => {
                let at = spike
                    .time
                    .0
                    .checked_sub(start)
                    .ok_or("earlier queued spike")?;
                let cell = spike.neuron_id.0 as usize;
                if (layout.copy..layout.tonic).contains(&cell) {
                    receipt.copy.push((at, cell - layout.copy));
                } else if (layout.effect..layout.trace).contains(&cell) {
                    receipt.sensory.push((at, cell - layout.effect));
                }
            }
            _ => {}
        }
    }
    if let Some(path) = &native.recency {
        let report = receipt.recency.as_mut().expect("registered context");
        for &id in path.output_edges() {
            let port = path
                .contact_port(id, layout)
                .expect("registered context output");
            report.weight[port] += native
                .tissue
                .network()
                .synapse(id)
                .expect("registered context contact")
                .weight()
                .get();
        }
    }
    Ok(receipt)
}

impl Session {
    fn start(&self) -> u64 {
        self.opportunity * FRAME_US
    }

    fn finish(&mut self, motor: Motor, pulses: &[Pulse], op: &str) -> Result<Value> {
        let start = self.start();
        let receipt = finish(&mut self.native, start, motor, pulses)?;
        self.previous = Predecessor {
            motor,
            pulses: receipt
                .sensory
                .iter()
                .map(|&(at, address)| (at - FEEDBACK_US, address))
                .collect(),
        };
        self.pending = None;
        self.opportunity += 1;
        tagged(op, self.opportunity, &receipt)
    }
}

fn tagged(op: &str, opportunity: u64, data: &impl Serialize) -> Result<Value> {
    let mut result = serde_json::to_value(data)?;
    result["op"] = json!(op);
    result["opportunity"] = json!(opportunity);
    Ok(result)
}

fn apply_request(current: &mut Option<Session>, request: Request) -> Result<Value> {
    if let Request::Init {
        seed,
        learning,
        relay,
        ports,
        early_vote_requires_forecast,
        outcome,
        recency,
        recency_release,
        recency_credit,
    } = request
    {
        if current.is_some() || !(2..=4).contains(&ports) {
            return Err("init expects an uninitialized host and two to four ports".into());
        }
        if recency_release && (recency.is_none() || !early_vote_requires_forecast) {
            return Err("recency release requires contextual recency and an early forecast".into());
        }
        if !matches!(recency_credit, recency::Credit::Standard) && !recency_release {
            return Err("recency credit controls require contextual release".into());
        }
        let native = Native::build(
            seed,
            Layout::new(ports),
            learning,
            relay,
            early_vote_requires_forecast,
            outcome,
            recency,
            recency_release,
            recency_credit,
        )?;
        let cells = native.tissue.network().neuron_count();
        let contacts = native.tissue.network().synapse_count();
        *current = Some(Session {
            native,
            pending: None,
            previous: Predecessor {
                motor: WAIT,
                pulses: Vec::new(),
            },
            opportunity: 0,
            relay,
            failed: false,
        });
        return Ok(
            json!({"op":"init", "cells":cells, "contacts":contacts, "ports":ports,
                         "read_us":READ_US, "frame_us":FRAME_US}),
        );
    }
    let session = current.as_mut().ok_or("initialize a session first")?;
    if session.failed {
        return Err("session stopped after a failed simulation transition".into());
    }
    let start = session.start();
    match request {
        Request::Init { .. } => unreachable!("handled above"),
        Request::Propose { tonic } => {
            validate(&tonic)?;
            if session.pending.is_some() {
                return Err("finish the pending experience before advancing".into());
            }
            let result = read(&mut session.native, start, &tonic, &session.previous);
            session.failed = result.is_err();
            let proposal = result?;
            session.pending = Some(proposal.action);
            tagged("propose", session.opportunity + 1, &proposal)
        }
        Request::Feedback { motor, pulses } => {
            validate(&pulses)?;
            motor.validate(session.native.layout.ports)?;
            let requested = session
                .pending
                .ok_or("propose before acknowledging an action")?;
            if motor != requested && motor != WAIT {
                return Err(
                    "feedback must acknowledge the proposed port or report no execution".into(),
                );
            }
            let result = session.finish(motor, &pulses, "feedback");
            session.failed = result.is_err();
            result
        }
        Request::Experience {
            tonic,
            motor,
            pulses,
        } => {
            validate(&tonic)?;
            validate(&pulses)?;
            motor.validate(session.native.layout.ports)?;
            if session.pending.is_some() {
                return Err("finish the pending experience before advancing".into());
            }
            let result = (|| {
                let layout = session.native.layout;
                session.native.pulses(start, layout.tonic, &tonic)?;
                if let Some(port) = motor.port() {
                    let at = start + 1 + session.native.prep_delays[port];
                    session.native.inject(at, layout.prep + port)?;
                }
                session.finish(motor, &pulses, "experience")
            })();
            session.failed = result.is_err();
            result
        }
        Request::Probe {
            tonic,
            trace,
            trace_motor,
            relay,
            cut_outcome,
            cut_recency,
        } => {
            validate(&tonic)?;
            if session.pending.is_some() {
                return Err("finish the pending experience before probing".into());
            }
            let pre = if let Some(pulses) = trace {
                validate(&pulses)?;
                let motor = trace_motor.unwrap_or(WAIT);
                motor.validate(session.native.layout.ports)?;
                Predecessor { motor, pulses }
            } else {
                if trace_motor.is_some() {
                    return Err("explicit predecessor copy requires an explicit trace".into());
                }
                session.previous.clone()
            };
            let mut probe = session.native.fork()?;
            if let Some(enabled) = relay
                && enabled != session.relay
            {
                probe.set_relay(enabled)?;
            }
            if cut_outcome {
                probe.cut_outcome_relay()?;
            }
            if cut_recency {
                probe.cut_recency()?;
            }
            let proposal = read(&mut probe, start, &tonic, &pre)?;
            tagged("probe", session.opportunity + 1, &proposal)
        }
    }
}

fn main() -> Result<()> {
    let mut current = None;
    let mut output = std::io::stdout().lock();
    for line in std::io::stdin().lock().lines() {
        let reply = serde_json::from_str(&line?)
            .map_err(Into::into)
            .and_then(|op| apply_request(&mut current, op))
            .unwrap_or_else(|error| json!({"op":"error", "message":error.to_string()}));
        serde_json::to_writer(&mut output, &reply)?;
        writeln!(output)?;
        output.flush()?;
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    fn request(session: &mut Option<Session>, value: Value) -> Value {
        apply_request(session, serde_json::from_value(value).unwrap()).unwrap()
    }

    #[test]
    fn timing_readout_can_wait_and_never_uses_port_order_to_break_ties() {
        assert_eq!(choose(&[None, None]), WAIT);
        assert_eq!(choose(&[Some(100), Some(149)]), WAIT);
        assert_eq!(choose(&[Some(200), Some(150)]), Motor::Port(1));
        assert_eq!(choose(&[Some(35_000), None]), Motor::Port(0));
    }

    #[test]
    fn motor_trace_is_learned_from_missing_confirmation_and_reset_by_real_input() {
        let mut session = None;
        request(
            &mut session,
            json!({"op":"init", "seed":17, "ports":2, "learning":true,
            "relay":true, "early_vote_requires_forecast":true, "outcome":"intact"}),
        );
        let failure = request(
            &mut session,
            json!({"op":"experience", "tonic":[], "motor":0, "pulses":[]}),
        );
        assert!(failure["outcome_weights"][0].as_f64().unwrap() > 1.);
        assert!(failure["outcome_weights"][1].as_f64().unwrap() < 1.);
        let active = request(&mut session, json!({"op":"probe", "tonic":[]}));
        let cut = request(
            &mut session,
            json!({"op":"probe", "tonic":[], "cut_outcome":true}),
        );
        assert_eq!(active["outcome"]["brake"], json!([[421, 0]]));
        assert_eq!(cut["outcome"], active["outcome"]);
        assert_eq!(cut["forecast"], active["forecast"]);
        assert!(active["quorum_us"][0].is_null());
        assert!(cut["quorum_us"][0].is_u64());
        let success = request(
            &mut session,
            json!({"op":"experience", "tonic":[], "motor":0, "pulses":[[1420,0]]}),
        );
        assert_eq!(success["outcome_weights"][0], success["outcome_weights"][1]);
        assert_eq!(
            request(&mut session, json!({"op":"probe", "tonic":[]}))["outcome"]["brake"],
            json!([])
        );
    }

    #[test]
    fn local_recency_credits_only_the_confirmed_context_and_cut_changes_only_the_race() {
        let mut session = None;
        request(
            &mut session,
            json!({"op":"init", "seed":17,"ports":2,"learning":true,
            "relay":true,"early_vote_requires_forecast":true,"outcome":"intact","recency":"intact"}),
        );
        let tonic: Vec<_> = (0..ADDRESSES)
            .step_by(2)
            .map(|address| (1_500, address))
            .collect();
        for port in 0..2 {
            let prior = request(
                &mut session,
                json!({"op":"experience","tonic":tonic,"motor":port,"pulses":[[1420,0]]}),
            );
            assert_eq!(prior["recency"]["weight"], json!([0., 0.]));
        }
        let first = request(&mut session, json!({"op":"propose","tonic":tonic}));
        assert!(first["recency"]["features"].as_u64().unwrap() > 0);
        let port = first["action"].as_u64().unwrap() as usize;
        let seen = request(
            &mut session,
            json!({"op":"feedback","motor":port,"pulses":[[1420,0]]}),
        );
        assert!(seen["recency"]["changes"][port].as_u64().unwrap() > 0);
        assert_eq!(seen["recency"]["changes"][1 - port], json!(0));
        let same = request(&mut session, json!({"op":"probe","tonic":tonic}));
        let cut = request(
            &mut session,
            json!({"op":"probe","tonic":tonic,"cut_recency":true}),
        );
        let empty = request(&mut session, json!({"op":"probe","tonic":[]}));
        assert!(same["recency"]["inhibition"][port].as_f64().unwrap() > 0.);
        assert_eq!(same["recency"]["inhibition"][1 - port], json!(0.));
        assert_eq!(cut["recency"]["inhibition"], json!([0., 0.]));
        assert_eq!(empty["recency"]["features"], json!(0));
        assert_eq!(same["prepared_us"], cut["prepared_us"]);
        assert_eq!(same["forecast"], cut["forecast"]);
        request(&mut session, json!({"op":"propose","tonic":tonic}));
        let waited = request(
            &mut session,
            json!({"op":"feedback","motor":"wait","pulses":[[1420,0]]}),
        );
        assert!(
            waited["recency"]["weight"][port].as_f64().unwrap()
                < seen["recency"]["weight"][port].as_f64().unwrap()
        );
        assert_eq!(waited["recency"]["weight"][1 - port], json!(0.));
    }

    #[test]
    fn frequent_context_arrivals_reduce_only_their_own_new_credit() {
        // Opposite signs on every receptor site activate disjoint triples.
        let familiar: Vec<_> = (0..ADDRESSES).step_by(2).map(|id| (1500, id)).collect();
        let novel: Vec<_> = (1..ADDRESSES).step_by(2).map(|id| (1500, id)).collect();
        let run = |credit: &str, prelude: &[Pulse]| {
            let mut session = None;
            request(
                &mut session,
                json!({"op":"init", "seed":17,"ports":2,"learning":true,
                    "relay":true,"early_vote_requires_forecast":true,"outcome":"intact",
                    "recency":"intact", "recency_release":true, "recency_credit":credit}),
            );
            for _ in 0..8 {
                request(&mut session, json!({"op":"propose","tonic":prelude}));
                let receipt = request(
                    &mut session,
                    json!({"op":"feedback","motor":"wait","pulses":[]}),
                );
                assert_eq!(receipt["recency"]["weight"], json!([0., 0.]));
            }
            let probe = request(&mut session, json!({"op":"probe","tonic":familiar}));
            let proposal = request(&mut session, json!({"op":"propose","tonic":familiar}));
            assert_eq!(probe["quorum_us"], proposal["quorum_us"]);
            let port = proposal["action"].as_u64().unwrap() as usize;
            let receipt = request(
                &mut session,
                json!({"op":"feedback","motor":port,"pulses":[[1420,0]]}),
            );
            assert_eq!(receipt["recency"]["weight"][1 - port], json!(0.));
            receipt["recency"]["weight"][port].as_f64().unwrap()
        };
        let baseline = run("standard", &familiar);
        assert!(baseline > 0.);
        assert_eq!(run("habituating", &novel), baseline);
        let expected = 0.875_f64.powi(8);
        assert!((run("habituating", &familiar) / baseline - expected).abs() < 0.00001);
        assert!((run("attenuated", &familiar) / baseline - 0.25).abs() < 0.00001);
    }
}
