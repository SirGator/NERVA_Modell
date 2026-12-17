use std::io::{BufRead, Read, Write};
use std::ops::Range;

use nerva::{
    core::{Network, SimTime, SynapseId},
    math::Position3D,
    runtime::{ObservationEvent, Simulation},
};
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};

use crate::cohort::{Graph, PORTS};
use crate::evidence;
use crate::feature_graph::Pulse;
use crate::graph::{WINDOW_US, neuron, schedule_prefix, wire};
use crate::{Control, Cut, Result, Triple};

const READ_US: u64 = 43_000;
const LEAD_US: u64 = 50;
const MAX_REQUEST: u64 = 64 * 1024 * 1024;

#[derive(Clone, Copy, Debug, Deserialize, Eq, PartialEq, Serialize)]
#[serde(rename_all = "snake_case")]
enum Idle {
    Wait,
}

#[derive(Clone, Copy, Debug, Deserialize, Eq, PartialEq, Serialize)]
#[serde(untagged)]
enum Motor {
    Port(usize),
    Idle(Idle),
}

const WAIT: Motor = Motor::Idle(Idle::Wait);

impl Motor {
    fn port(self) -> Option<usize> {
        match self {
            Self::Port(port) => Some(port),
            Self::Idle(_) => None,
        }
    }
}

#[derive(Debug, Eq, PartialEq, Serialize)]
struct Proposal {
    action: Motor,
    prepared_us: [Option<u64>; PORTS],
    ready_us: [Option<u64>; PORTS],
    quorum_us: [Option<u64>; PORTS],
    route_spikes: [usize; PORTS],
}

pub(crate) struct Bridge {
    copy: usize,
    routes: Range<usize>,
    classes: usize,
    ready: usize,
    vote: usize,
    forecast_edges: Vec<SynapseId>,
}

impl Bridge {
    pub(crate) fn append(
        net: &mut Network,
        copy: usize,
        routes: Range<usize>,
        classes: usize,
    ) -> Result<Self> {
        let ready = net.neuron_count();
        let vote = ready + PORTS;
        for _ in ready..vote + PORTS {
            neuron(net, Position3D::new(0.16, 0.10, 0.16), 1.)?;
        }
        let mut bridge = Self {
            copy,
            routes,
            classes,
            ready,
            vote,
            forecast_edges: Vec::new(),
        };
        for port in 0..PORTS {
            wire(net, ready + port, vote + port, 1.25, 1_600, false)?;
            wire(net, copy + port, vote + port, 1.25, 18_000, false)?;
        }
        for route in bridge.routes.clone() {
            let port = bridge.route_port(route);
            bridge
                .forecast_edges
                .push(wire(net, route, ready + port, 1.25, 200, false)?);
        }
        Ok(bridge)
    }

    fn route_port(&self, cell: usize) -> usize {
        (cell - self.routes.start) / self.classes % PORTS
    }

    fn preview(
        &self,
        tissue: &Simulation<evidence::Rule>,
        base: u64,
        prefix: &Triple,
        ports: [usize; 2],
        cut: bool,
    ) -> Result<Proposal> {
        let mut fork = tissue.diagnostic_fork()?;
        fork.freeze_learning();
        if cut {
            fork.disable_synapses_and_cancel_arrivals(&self.forecast_edges)?;
        }
        schedule_prefix(&mut fork, base, prefix, self.copy, &ports)?;
        fork.run_until(SimTime(base + READ_US))?;
        if fork.next_event_time().is_some() {
            return Err("unfinished native prospective motor window".into());
        }
        let mut out = Proposal {
            action: WAIT,
            prepared_us: [None; PORTS],
            ready_us: [None; PORTS],
            quorum_us: [None; PORTS],
            route_spikes: [0; PORTS],
        };
        for event in fork.drain_event_log().into_events() {
            match event {
                ObservationEvent::WeightChanged { .. } => {
                    return Err("a preparation fork changed learning weights".into());
                }
                ObservationEvent::SpikeEmitted(spike) => {
                    let cell = spike.neuron_id.0 as usize;
                    let at = spike.time.0 - base;
                    if (self.copy..self.copy + PORTS).contains(&cell) {
                        if at != 20_000 {
                            return Err("mistimed preparation".into());
                        }
                        out.prepared_us[cell - self.copy].get_or_insert(at);
                    } else if self.routes.contains(&cell) {
                        if at != 20_200 {
                            return Err("mistimed prospective route".into());
                        }
                        out.route_spikes[self.route_port(cell)] += 1;
                    } else if (self.ready..self.vote).contains(&cell) {
                        if at != 20_400 {
                            return Err("mistimed readiness output".into());
                        }
                        out.ready_us[cell - self.ready].get_or_insert(at);
                    } else if (self.vote..self.vote + PORTS).contains(&cell) {
                        if at != 22_000 && at != 38_000 {
                            return Err("mistimed motor quorum".into());
                        }
                        out.quorum_us[cell - self.vote].get_or_insert(at);
                    }
                }
                _ => {}
            }
        }
        for port in 0..PORTS {
            if out.prepared_us[port].is_some() != ports.contains(&port)
                || out.quorum_us[port].is_some() != ports.contains(&port)
                || out.ready_us[port].is_some() != (out.route_spikes[port] > 0 && !cut)
            {
                return Err("inconsistent prepared or transmitted motor activity".into());
            }
        }
        // Existing motor boundary: a unique native quorum with the required lead.
        let [a, b] = ports;
        out.action = match (out.quorum_us[a], out.quorum_us[b]) {
            (Some(first), Some(second)) if first.saturating_add(LEAD_US) <= second => {
                Motor::Port(a)
            }
            (Some(first), Some(second)) if second.saturating_add(LEAD_US) <= first => {
                Motor::Port(b)
            }
            (Some(_), None) => Motor::Port(a),
            (None, Some(_)) => Motor::Port(b),
            _ => WAIT,
        };
        Ok(out)
    }
}

#[derive(Deserialize)]
#[serde(tag = "op", rename_all = "snake_case", deny_unknown_fields)]
enum Request {
    Init {
        ports: [usize; 2],
        #[serde(default)]
        control: Control,
        training: Vec<Triple>,
    },
    Probe {
        a: Vec<Pulse>,
        b: Vec<Pulse>,
        #[serde(default)]
        cut: bool,
    },
    Propose {
        a: Vec<Pulse>,
        b: Vec<Pulse>,
    },
    Feedback {
        motor: Motor,
        c: Vec<Pulse>,
    },
    Status,
}

struct Session {
    graph: Graph,
    tissue: Simulation<evidence::Rule>,
    ports: [usize; 2],
    control: Control,
    completed: u64,
    pending: Option<(Motor, Triple)>,
    previous: Option<(Vec<Pulse>, Vec<Pulse>)>,
    failed: bool,
}

fn prefix(a: Vec<Pulse>, b: Vec<Pulse>) -> Result<Triple> {
    let triple = Triple {
        a,
        b,
        c: None,
        motor: None,
        cut: Cut::None,
    };
    triple.validate(PORTS)?;
    Ok(triple)
}

impl Session {
    fn init(ports: [usize; 2], control: Control, training: Vec<Triple>) -> Result<(Self, Value)> {
        if ports[0] == ports[1] || ports.iter().any(|&port| port >= PORTS) || training.len() > 512 {
            return Err("expected two available ports and at most 512 acquisition episodes".into());
        }
        for triple in &training {
            triple.validate(PORTS)?;
            if !matches!(triple.cut, Cut::None)
                || triple.c.is_none()
                || triple.motor.is_some_and(|p| !ports.contains(&p))
            {
                return Err(
                    "training requires observed feedback and an available motor copy".into(),
                );
            }
        }
        let (graph, mut tissue) = Graph::build_prospective()?;
        tissue.set_learning_enabled(control.learns());
        let mut session = Self {
            graph,
            tissue,
            ports,
            control,
            completed: 0,
            pending: None,
            previous: None,
            failed: false,
        };
        let mut training_observations = vec![0; PORTS];
        let mut training_changes = 0;
        for triple in &training {
            let trace = session.advance(triple)?;
            if let Some(port) = triple.motor {
                training_observations[port] += trace.receipt_count;
            }
            training_changes += trace.weight_changes;
        }
        let reply = json!({"op":"init", "completed":session.completed, "ports":ports,
            "cells":session.tissue.network().neuron_count(), "contacts":session.tissue.network().synapse_count(),
            "regions":session.graph.field_count(), "training_observations":training_observations,
            "training_changes":training_changes});
        Ok((session, reply))
    }

    fn base(&self) -> Result<u64> {
        self.completed
            .checked_add(1)
            .and_then(|n| n.checked_mul(WINDOW_US))
            .map(|end| end - WINDOW_US)
            .ok_or("simulation time exhausted".into())
    }

    fn advance(&mut self, triple: &Triple) -> Result<crate::Trace> {
        let base = self.base()?;
        let before = self.tissue.plasticity_rule().counts();
        let receipts = !matches!(self.control, Control::CutReceipt);
        let result = self
            .graph
            .episode_with(&mut self.tissue, base, triple, receipts);
        self.failed = result.is_err();
        let mut trace = result?;
        trace.local_evidence = Some(self.tissue.plasticity_rule().counts().since(before));
        self.completed += 1;
        Ok(trace)
    }

    fn prepare(&self, triple: &Triple, cut: bool) -> Result<Proposal> {
        self.graph
            .motor
            .as_ref()
            .ok_or("missing motor bridge")?
            .preview(&self.tissue, self.base()?, triple, self.ports, cut)
    }

    fn request(&mut self, request: Request) -> Result<Value> {
        if self.failed {
            return Err("the previous physical acknowledgement failed in the simulation".into());
        }
        match request {
            Request::Init { .. } => Err("initialize a new process for a new session".into()),
            Request::Status => Ok(
                json!({"op":"status", "completed":self.completed, "pending":self.pending.is_some()}),
            ),
            Request::Probe { a, b, cut } => {
                if self.pending.is_some() {
                    return Err("acknowledge the pending motor proposal first".into());
                }
                let result = self.prepare(&prefix(a, b)?, cut)?;
                Ok(json!({"op":"probe", "completed":self.completed, "proposal":result}))
            }
            Request::Propose { a, b } => {
                if self.pending.is_some() {
                    return Err("acknowledge the pending motor proposal first".into());
                }
                let triple = prefix(a, b)?;
                if self
                    .previous
                    .as_ref()
                    .is_some_and(|(a, b)| a != &triple.a || b != &triple.b)
                {
                    return Err(
                        "proposal prefix must continue the actual two preceding frames".into(),
                    );
                }
                let result = self.prepare(&triple, false)?;
                self.pending = Some((result.action, triple));
                Ok(json!({"op":"propose", "completed":self.completed, "proposal":result}))
            }
            Request::Feedback { motor, c } => {
                let (requested, same_prefix) =
                    self.pending.as_ref().ok_or("missing pending proposal")?;
                if motor != *requested && motor != WAIT {
                    return Err(
                        "feedback must acknowledge the proposed port or report no execution".into(),
                    );
                }
                let triple = Triple {
                    c: Some(c),
                    motor: motor.port(),
                    ..same_prefix.clone()
                };
                triple.validate(PORTS)?;
                let trace = self.advance(&triple)?;
                self.previous = Some((triple.b, triple.c.expect("actual feedback frame")));
                self.pending = None;
                Ok(
                    json!({"op":"feedback", "completed":self.completed, "motor":motor, "trace":trace}),
                )
            }
        }
    }
}

pub(crate) fn serve(mut input: impl BufRead, mut output: impl Write) -> Result<()> {
    let mut session = None::<Session>;
    let mut line = Vec::new();
    loop {
        line.clear();
        if input
            .by_ref()
            .take(MAX_REQUEST + 1)
            .read_until(b'\n', &mut line)?
            == 0
        {
            break;
        }
        let response = if line.len() as u64 > MAX_REQUEST {
            if !line.ends_with(b"\n") {
                input.skip_until(b'\n')?;
            }
            Err("request line exceeds 64 MiB".into())
        } else {
            serde_json::from_slice::<Request>(&line)
                .map_err(Into::into)
                .and_then(|request| {
                    if let Some(active) = &mut session {
                        return active.request(request);
                    }
                    let Request::Init {
                        ports,
                        control,
                        training,
                    } = request
                    else {
                        return Err("initialize a session first".into());
                    };
                    let (running, reply) = Session::init(ports, control, training)?;
                    session = Some(running);
                    Ok(reply)
                })
        };
        serde_json::to_writer(
            &mut output,
            &response.unwrap_or_else(|error| json!({"op":"error", "message":error.to_string()})),
        )?;
        writeln!(output)?;
        output.flush()?;
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::feature_graph::{CHANNELS, WIDTH};

    fn frame(slow: usize, fast: usize) -> Vec<Pulse> {
        (0..5)
            .flat_map(|y| [slow, fast].map(move |x| (500, (y * WIDTH + x) * CHANNELS)))
            .collect()
    }

    #[test]
    fn physically_confirmed_forecasts_move_an_opaque_native_motor_quorum() -> Result<()> {
        let a = frame(4, 20);
        let b = frame(5, 22);
        let c = frame(6, 24);
        let past = prefix(a.clone(), b.clone())?;
        let train = |effective| {
            (0..3)
                .flat_map(|_| {
                    [
                        Triple {
                            c: Some(c.clone()),
                            motor: Some(effective),
                            ..past.clone()
                        },
                        Triple {
                            c: Some(b.clone()),
                            motor: Some(1 - effective),
                            ..past.clone()
                        },
                    ]
                })
                .collect()
        };
        let (mut original, inventory) = Session::init([0, 1], Control::Intact, train(0))?;
        let (reversed, _) = Session::init([0, 1], Control::Intact, train(1))?;
        let (frozen, frozen_inventory) = Session::init([0, 1], Control::Frozen, train(0))?;
        for key in ["cells", "contacts", "regions"] {
            assert_eq!(inventory[key], frozen_inventory[key]);
        }
        let left = original.prepare(&past, false)?;
        let right = reversed.prepare(&past, false)?;
        let cut = original.prepare(&past, true)?;
        let without_learning = frozen.prepare(&past, false)?;
        assert_eq!(left.prepared_us[..2], [Some(20_000), Some(20_000)]);
        assert_eq!(left.prepared_us, right.prepared_us);
        assert_eq!(left.prepared_us, cut.prepared_us);
        assert_eq!(left.prepared_us, without_learning.prepared_us);
        assert_eq!(left.action, Motor::Port(0));
        assert_eq!(right.action, Motor::Port(1));
        assert_eq!(left.quorum_us[..2], [Some(22_000), Some(38_000)]);
        assert_eq!(right.quorum_us[..2], [Some(38_000), Some(22_000)]);
        assert_eq!(left.route_spikes[0], right.route_spikes[1]);
        assert!(left.route_spikes[0] > 0);
        assert_eq!(left.route_spikes[1], 0);
        assert_eq!(right.route_spikes[0], 0);
        assert_eq!(left.route_spikes, cut.route_spikes);
        assert_eq!(without_learning.route_spikes, [0; PORTS]);
        for idle in [&cut, &without_learning] {
            assert_eq!(idle.quorum_us[..2], [Some(38_000), Some(38_000)]);
            assert_eq!(idle.action, WAIT);
        }
        assert_eq!(original.prepare(&past, false)?, left);
        let output = original.request(Request::Propose {
            a: a.clone(),
            b: b.clone(),
        })?;
        assert_eq!(output["proposal"]["action"], 0);
        assert_eq!(original.completed, 6);
        assert!(
            original
                .request(Request::Feedback {
                    motor: Motor::Port(1),
                    c: c.clone()
                })
                .is_err()
        );
        assert_eq!(original.completed, 6);
        let feedback = original.request(Request::Feedback {
            motor: Motor::Port(0),
            c: c.clone(),
        })?;
        assert_eq!(feedback["completed"], 7);
        assert_eq!(feedback["trace"]["copies"], json!([[20_000, 0]]));
        assert!(feedback["trace"]["weight_changes"].as_u64().unwrap() > 0);
        assert!(
            original
                .request(Request::Propose { a, b: b.clone() })
                .is_err()
        );
        let continued = original.request(Request::Propose { a: b, b: c })?;
        assert_eq!(continued["completed"], 7);
        Ok(())
    }
}
