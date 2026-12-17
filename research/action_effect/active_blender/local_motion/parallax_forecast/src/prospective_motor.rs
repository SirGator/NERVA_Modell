use std::io::{BufRead, Read, Write};
use std::ops::Range;

use nerva::{
    core::{Network, NeuronId, Polarity, SimTime, SynapseId},
    math::Position3D,
    runtime::{ObservationEvent, Simulation},
};
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};

use crate::cohort::{Graph, PORTS, banked_fields};
use crate::evidence;
use crate::feature_graph::Pulse;
use crate::graph::{WINDOW_US, neuron, neuron_with_polarity, schedule_prefix, wire};
use crate::{Control, Cut, Result, Triple};

const READ_US: u64 = 43_000;
const LEAD_US: u64 = 50;
const MAX_REQUEST: u64 = 64 * 1024 * 1024;

#[derive(Clone, Copy, Debug, Default, Deserialize, Eq, PartialEq, Serialize)]
#[serde(rename_all = "snake_case")]
pub(crate) enum Readout {
    #[default]
    #[serde(skip)]
    Original,
    Balanced,
    Or,
    ExcitationOnly,
}

impl Readout {
    fn uses_low_gain(self) -> bool {
        matches!(self, Self::Balanced | Self::ExcitationOnly)
    }
}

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

#[derive(Clone, Copy, Debug, Default, PartialEq, Serialize)]
struct Arrivals {
    excitation: f64,
    inhibition: f64,
    excitatory_arrivals: usize,
    inhibitory_arrivals: usize,
}

#[derive(Debug, PartialEq, Serialize)]
struct Proposal {
    action: Motor,
    prepared_us: [Option<u64>; PORTS],
    ready_us: [Option<u64>; PORTS],
    quorum_us: [Option<u64>; PORTS],
    route_spikes: [usize; PORTS],
    #[serde(skip_serializing_if = "Option::is_none")]
    readiness_input: Option<[Arrivals; PORTS]>,
    #[serde(skip_serializing_if = "Option::is_none")]
    banked_fields: Option<[banked_fields::BankTrace; 2]>,
}

pub(crate) struct Bridge {
    copy: usize,
    routes: Range<usize>,
    classes: usize,
    ready: usize,
    vote: usize,
    forecast_edges: Vec<SynapseId>,
    readout: Readout,
}

impl Bridge {
    pub(crate) fn append(
        net: &mut Network,
        copy: usize,
        routes: Range<usize>,
        classes: usize,
        readout: Readout,
    ) -> Result<Self> {
        let ready = net.neuron_count();
        let vote = ready + PORTS;
        let threshold = if readout.uses_low_gain() { 0.18 } else { 1. };
        for _ in ready..vote {
            neuron(net, Position3D::new(0.16, 0.10, 0.16), threshold)?;
        }
        for _ in vote..vote + PORTS {
            neuron(net, Position3D::new(0.16, 0.10, 0.16), 1.)?;
        }
        let mut bridge = Self {
            copy,
            routes,
            classes,
            ready,
            vote,
            forecast_edges: Vec::new(),
            readout,
        };
        for port in 0..PORTS {
            wire(net, ready + port, vote + port, 1.25, 1_600, false)?;
            wire(net, copy + port, vote + port, 1.25, 18_000, false)?;
        }
        let excitation = if readout.uses_low_gain() { 0.125 } else { 1.25 };
        for route in bridge.routes.clone() {
            let port = bridge.route_port(route);
            bridge
                .forecast_edges
                .push(wire(net, route, ready + port, excitation, 200, false)?);
            if readout != Readout::Original {
                let position = net
                    .neuron(NeuronId(route as u64))
                    .ok_or("missing prospective route")?
                    .position();
                let mirror = net.neuron_count();
                neuron_with_polarity(net, position, 1., Polarity::Inhibitory)?;
                bridge
                    .forecast_edges
                    .push(wire(net, route, mirror, 1.25, 100, false)?);
                for other in (0..PORTS).filter(|&other| other != port) {
                    let edge = wire(net, mirror, ready + other, 0.125, 100, false)?;
                    if readout != Readout::Balanced {
                        net.synapse_mut(edge)
                            .ok_or("missing new inhibitory mirror contact")?
                            .set_enabled(false);
                    }
                }
            }
        }
        Ok(bridge)
    }

    fn route_port(&self, cell: usize) -> usize {
        (cell - self.routes.start) / self.classes % PORTS
    }

    fn preview(
        &self,
        graph: &Graph,
        tissue: &Simulation<evidence::Rule>,
        base: u64,
        prefix: &Triple,
        ports: &[usize],
        cut: bool,
    ) -> Result<Proposal> {
        let mut fork = tissue.diagnostic_fork()?;
        fork.freeze_learning();
        if cut {
            fork.disable_synapses_and_cancel_arrivals(&self.forecast_edges)?;
        }
        schedule_prefix(&mut fork, base, prefix, self.copy, ports)?;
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
            readiness_input: (self.readout != Readout::Original)
                .then_some([Arrivals::default(); PORTS]),
            banked_fields: graph.banked.as_ref().map(banked_fields::Fields::trace),
        };
        for event in fork.drain_event_log().into_events() {
            match event {
                ObservationEvent::WeightChanged { .. } => {
                    return Err("a preparation fork changed learning weights".into());
                }
                ObservationEvent::SpikeEmitted(spike) => {
                    let cell = spike.neuron_id.0 as usize;
                    let at = spike.time.0 - base;
                    if let Some((banks, traces)) =
                        graph.banked.as_ref().zip(out.banked_fields.as_mut())
                    {
                        banks.observe(graph, traces, cell, at)?;
                    }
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
                ObservationEvent::SynapticArrival {
                    time,
                    target,
                    amplitude,
                    ..
                } if (self.ready..self.vote).contains(&(target.0 as usize)) => {
                    if time.0 - base != 20_400 {
                        return Err("unmatched prospective excitation or inhibition arrival".into());
                    }
                    if let Some(entries) = &mut out.readiness_input {
                        let input = &mut entries[target.0 as usize - self.ready];
                        if amplitude > 0. {
                            input.excitation += f64::from(amplitude);
                            input.excitatory_arrivals += 1;
                        } else if amplitude < 0. {
                            input.inhibition -= f64::from(amplitude);
                            input.inhibitory_arrivals += 1;
                        }
                    }
                }
                _ => {}
            }
        }
        if let Some(traces) = &mut out.banked_fields {
            banked_fields::Fields::finish(traces);
        }
        for port in 0..PORTS {
            let has_support = out.route_spikes[port] > 0 && !cut;
            let ready = out.ready_us[port].is_some();
            if out.prepared_us[port].is_some() != ports.contains(&port)
                || out.quorum_us[port].is_some() != ports.contains(&port)
                || (ready && !has_support)
                || (!self.readout.uses_low_gain() && ready != has_support)
            {
                return Err("inconsistent prepared or transmitted motor activity".into());
            }
        }
        // Existing motor boundary: a unique native quorum with the required lead.
        if let &[a, b] = ports {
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
        }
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
        #[serde(default)]
        motor_readout: Readout,
        bank_fields: Option<banked_fields::Mode>,
        training: Vec<Triple>,
    },
    Probe {
        a: Vec<Pulse>,
        b: Vec<Pulse>,
        #[serde(default)]
        cut: bool,
        prepare_port: Option<usize>,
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
    fn init(
        ports: [usize; 2],
        control: Control,
        training: Vec<Triple>,
        readout: Readout,
        bank_fields: Option<banked_fields::Mode>,
    ) -> Result<(Self, Value)> {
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
        let (graph, mut tissue) =
            Graph::build_prospective(readout, bank_fields.map(|mode| (ports, mode)))?;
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
        let mut reply = json!({"op":"init", "completed":session.completed, "ports":ports,
            "cells":session.tissue.network().neuron_count(), "contacts":session.tissue.network().synapse_count(),
            "regions":session.graph.field_count(), "training_observations":training_observations,
            "training_changes":training_changes});
        if readout != Readout::Original {
            reply["motor_readout"] = json!(readout);
        }
        if let Some(mode) = bank_fields {
            reply["bank_fields"] = json!(mode);
        }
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
        self.prepare_ports(triple, cut, &self.ports)
    }

    fn prepare_ports(&self, triple: &Triple, cut: bool, ports: &[usize]) -> Result<Proposal> {
        self.graph
            .motor
            .as_ref()
            .ok_or("missing motor bridge")?
            .preview(&self.graph, &self.tissue, self.base()?, triple, ports, cut)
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
            Request::Probe {
                a,
                b,
                cut,
                prepare_port,
            } => {
                if self.pending.is_some() {
                    return Err("acknowledge the pending motor proposal first".into());
                }
                let triple = prefix(a, b)?;
                let result = if let Some(port) = prepare_port {
                    if self.graph.banked.is_none() || !self.ports.contains(&port) {
                        return Err(
                            "single-port preparation requires an available banked port".into()
                        );
                    }
                    self.prepare_ports(&triple, cut, &[port])?
                } else {
                    self.prepare(&triple, cut)?
                };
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
                        motor_readout,
                        bank_fields,
                        training,
                    } = request
                    else {
                        return Err("initialize a session first".into());
                    };
                    let (running, reply) =
                        Session::init(ports, control, training, motor_readout, bank_fields)?;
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

    fn motifs(columns: &[usize]) -> Vec<Pulse> {
        (0..5)
            .flat_map(|y| {
                columns
                    .iter()
                    .map(move |x| (500, (y * WIDTH + x) * CHANNELS))
            })
            .collect()
    }

    fn frame(slow: usize, fast: usize) -> Vec<Pulse> {
        motifs(&[slow, fast])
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
        let (mut original, inventory) =
            Session::init([0, 1], Control::Intact, train(0), Readout::Original, None)?;
        let (reversed, _) =
            Session::init([0, 1], Control::Intact, train(1), Readout::Original, None)?;
        let (frozen, frozen_inventory) =
            Session::init([0, 1], Control::Frozen, train(0), Readout::Original, None)?;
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

    #[test]
    fn balanced_arrivals_resolve_two_learned_forecasts_and_abstain_on_ties() -> Result<()> {
        let past = prefix(motifs(&[4, 12, 20]), motifs(&[5, 13, 22]))?;
        let full = motifs(&[6, 14, 24]);
        let partial = motifs(&[5, 13, 24]);
        let near_tie = motifs(&[6, 13, 24]);
        let train = |stronger, weaker: &Vec<Pulse>| {
            (0..3)
                .flat_map(|_| {
                    [
                        Triple {
                            c: Some(full.clone()),
                            motor: Some(stronger),
                            ..past.clone()
                        },
                        Triple {
                            c: Some(weaker.clone()),
                            motor: Some(1 - stronger),
                            ..past.clone()
                        },
                    ]
                })
                .collect()
        };
        let run = |readout, stronger, weaker, control| {
            let (session, inventory) =
                Session::init([0, 1], control, train(stronger, weaker), readout, None)?;
            Ok::<_, Box<dyn std::error::Error>>((session.prepare(&past, false)?, inventory))
        };
        let (balanced, budget) = run(Readout::Balanced, 0, &partial, Control::Intact)?;
        let (reversed, _) = run(Readout::Balanced, 1, &partial, Control::Intact)?;
        let (saturated, saturation_budget) = run(Readout::Or, 0, &partial, Control::Intact)?;
        let (tied, _) = run(Readout::Balanced, 0, &full, Control::Intact)?;
        let (one_extra, near_tie_budget) = run(Readout::Balanced, 0, &near_tie, Control::Intact)?;
        let (unopposed, ablation_budget) =
            run(Readout::ExcitationOnly, 0, &near_tie, Control::Intact)?;
        let (frozen, _) = run(Readout::Balanced, 0, &partial, Control::Frozen)?;
        let (session, _) = Session::init(
            [0, 1],
            Control::Intact,
            train(0, &partial),
            Readout::Balanced,
            None,
        )?;
        let cut = session.prepare(&past, true)?;

        for key in [
            "cells",
            "contacts",
            "regions",
            "training_changes",
            "training_observations",
        ] {
            assert_eq!(budget[key], saturation_budget[key]);
            assert_eq!(near_tie_budget[key], ablation_budget[key]);
        }
        assert_eq!(balanced.action, Motor::Port(0), "{balanced:?}");
        assert_eq!(reversed.action, Motor::Port(1), "{reversed:?}");
        assert_eq!(balanced.quorum_us[..2], [Some(22_000), Some(38_000)]);
        assert_eq!(reversed.quorum_us[..2], [Some(38_000), Some(22_000)]);
        assert_eq!(balanced.route_spikes[0], reversed.route_spikes[1]);
        assert_eq!(balanced.route_spikes[1], reversed.route_spikes[0]);
        assert!(balanced.route_spikes[1] > 0);
        assert_eq!(balanced.route_spikes, saturated.route_spikes);
        assert_eq!(balanced.route_spikes, cut.route_spikes);
        assert_eq!(saturated.action, WAIT);
        assert_eq!(saturated.quorum_us[..2], [Some(22_000), Some(22_000)]);
        let arrivals = balanced.readiness_input.unwrap();
        assert_eq!(arrivals[0].excitatory_arrivals, balanced.route_spikes[0]);
        assert_eq!(arrivals[0].inhibitory_arrivals, balanced.route_spikes[1]);
        assert_eq!(arrivals[1].excitatory_arrivals, balanced.route_spikes[1]);
        assert_eq!(arrivals[1].inhibitory_arrivals, balanced.route_spikes[0]);
        assert_eq!(arrivals[0].excitation, arrivals[1].inhibition);
        assert_eq!(arrivals[0].inhibition, arrivals[1].excitation);
        assert!(arrivals[0].excitation - arrivals[0].inhibition > 0.18);
        assert_eq!(one_extra.route_spikes[0], one_extra.route_spikes[1] + 1);
        assert_eq!(one_extra.route_spikes, unopposed.route_spikes);
        assert_eq!(unopposed.quorum_us[..2], [Some(22_000), Some(22_000)]);
        assert_eq!(unopposed.action, WAIT);
        for (paired, excitatory) in one_extra
            .readiness_input
            .unwrap()
            .iter()
            .zip(unopposed.readiness_input.unwrap())
        {
            assert_eq!(paired.excitation, excitatory.excitation);
            assert_eq!(excitatory.inhibitory_arrivals, 0);
        }
        assert_eq!(tied.route_spikes[0], tied.route_spikes[1]);
        assert!(tied.route_spikes[0] > 0);
        assert_eq!(frozen.route_spikes, [0; PORTS]);
        assert_eq!(cut.readiness_input, Some([Arrivals::default(); PORTS]));
        for idle in [&tied, &one_extra, &frozen, &cut] {
            assert_eq!(idle.quorum_us[..2], [Some(38_000), Some(38_000)]);
            assert_eq!(idle.action, WAIT);
        }
        Ok(())
    }

    #[test]
    fn simultaneous_ports_preserve_their_amount_and_carry_fields() -> Result<()> {
        use banked_fields::Mode::{Isolated, Pooled};

        let ports = [1, 3];
        let past = prefix(frame(4, 20), frame(5, 22))?;
        let examples = [
            Triple {
                c: Some(frame(6, 24)),
                motor: Some(ports[0]),
                ..past.clone()
            },
            Triple {
                c: Some(frame(4, 20)),
                motor: Some(ports[1]),
                ..past.clone()
            },
        ];
        let build = |control, mode| {
            let training = examples.iter().cloned().cycle().take(6).collect();
            Session::init(ports, control, training, Readout::Balanced, mode)
        };
        let baseline = build(Control::Intact, None)?.0.prepare(&past, false)?;
        let (isolated_budget, isolated_joint) = {
            let (mut session, inventory) = build(Control::Intact, Some(Isolated))?;
            let mut joint = session.prepare(&past, false)?;
            let partitioned = joint
                .banked_fields
                .take()
                .expect("two physical forecast banks");
            assert_eq!(joint, baseline);
            for (i, port) in ports.into_iter().enumerate() {
                let expected_sign = if i == 0 { 1 } else { -1 };
                let bank = &partitioned[i];
                assert_eq!(bank.port, port);
                for path in [&bank.amount, &bank.carry] {
                    assert!(!path.forecast.is_empty());
                    assert!(
                        path.forecast
                            .iter()
                            .all(|feature| feature.dx.signum() == expected_sign)
                    );
                }
                let single = session.request(Request::Probe {
                    a: past.a.clone(),
                    b: past.b.clone(),
                    cut: false,
                    prepare_port: Some(port),
                })?;
                assert_eq!(single["completed"], 6);
                let fields = &single["proposal"]["banked_fields"];
                assert_eq!(fields[i], json!(bank));
                for name in ["amount", "carry"] {
                    assert_eq!(
                        fields[1 - i][name],
                        json!(crate::cohort::ParallelTrace::default())
                    );
                }
            }
            (inventory, partitioned)
        };
        {
            let (session, inventory) = build(Control::Intact, Some(Pooled))?;
            for key in [
                "cells",
                "contacts",
                "regions",
                "training_changes",
                "training_observations",
            ] {
                assert_eq!(isolated_budget[key], inventory[key]);
            }
            let mut pooled = session.prepare(&past, false)?;
            let banks = pooled.banked_fields.take().expect("pooled bank footprints");
            assert_eq!(pooled, baseline);
            assert_eq!(banks[0].amount, banks[1].amount);
            assert_eq!(banks[0].carry, banks[1].carry);
            assert_ne!(banks[0].amount, isolated_joint[0].amount);
            assert_ne!(banks[0].carry, isolated_joint[0].carry);
            let single = session
                .prepare_ports(&past, false, &ports[..1])?
                .banked_fields
                .unwrap();
            assert_eq!(single[0].amount, isolated_joint[0].amount);
            assert_eq!(single[1].amount, isolated_joint[0].amount);
            assert_eq!(single[1].carry, isolated_joint[0].carry);
        }
        for control in [Control::Frozen, Control::CutReceipt] {
            let silent = build(control, Some(Isolated))?.0.prepare(&past, false)?;
            for bank in silent.banked_fields.unwrap() {
                assert_eq!(bank.amount, crate::cohort::ParallelTrace::default());
                assert_eq!(bank.carry, crate::cohort::ParallelTrace::default());
            }
        }
        Ok(())
    }
}
