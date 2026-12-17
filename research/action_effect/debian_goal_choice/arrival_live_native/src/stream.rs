use nerva::learning::{ArrivalConfirmationConfig, ArrivalConfirmationSite};
use std::io::{BufRead, Write};

#[derive(Clone, Copy, Deserialize, PartialEq)]
#[serde(rename_all = "snake_case")]
enum Mode {
    Pair,
    Confirmed,
    Disconnected,
    Frozen,
}

#[derive(Deserialize)]
#[serde(tag = "op", rename_all = "snake_case", deny_unknown_fields)]
enum Request {
    Init {
        seed: u64,
        mode: Mode,
        motor_groups: MotorGroups,
    },
    Experience {
        episode: Episode,
    },
    Probe {
        goal: Goal,
    },
}

#[derive(Serialize)]
#[serde(tag = "op", rename_all = "snake_case")]
enum Reply {
    Init {
        cells: usize,
        contacts: usize,
        graph: u64,
        quorum: usize,
    },
    Experience {
        trace: Trace,
    },
    Probe {
        decision: Decision,
    },
    Error {
        message: String,
    },
}

// Matches arrival/src/main.rs. Archive replay checks each condition against
// the unchanged batch source on its full experimental histories.
fn condition(mut source: Tissue, mode: Mode) -> Result<Tissue> {
    if mode == Mode::Pair {
        return Ok(source);
    }
    let network = source.network().clone();
    let mut sites = Vec::new();
    for port in 0..MOTORS {
        let target = NeuronId((PLAN + port) as u64);
        let observation = SynapseId(port as u64);
        let synapse = network.synapse(observation).ok_or("missing motor trace")?;
        if synapse.pre() != NeuronId(port as u64)
            || synapse.post() != target
            || synapse.is_plastic()
        {
            return Err("invalid local motor trace".into());
        }
        let candidates = network
            .incoming_synapse_ids(target)
            .iter()
            .copied()
            .filter(|&id| network.synapse(id).is_some_and(Synapse::is_plastic))
            .collect();
        sites.push(ArrivalConfirmationSite {
            target,
            observation,
            candidates,
        });
    }
    let rule =
        source
            .plasticity_rule()
            .clone()
            .with_arrival_confirmation(ArrivalConfirmationConfig {
                window_us: 8_000,
                potentiation: 0.030,
                depression: 0.022,
                sites,
            })?;
    source = GraphBuilder::new(network, rule, RuntimeConfig::default(), 5.).build()?;
    if mode == Mode::Disconnected {
        for port in 0..MOTORS {
            source.update_synapse(SynapseId(port as u64), |s| {
                s.set_enabled(false);
                Ok(())
            })?;
        }
    }
    source.set_learning_enabled(mode != Mode::Frozen);
    Ok(source)
}

struct Session {
    sim: Tissue,
    groups: MotorGroups,
}

#[derive(Default)]
struct Stream {
    session: Option<Session>,
    interrupted: bool,
}

impl Stream {
    fn request(&mut self, input: Request) -> Result<Reply> {
        if self.interrupted {
            return Err("runtime stopped after an incomplete experience".into());
        }
        match input {
            Request::Init {
                seed,
                mode,
                motor_groups,
            } => {
                if self.session.is_some() {
                    return Err("a session is already initialized".into());
                }
                motor_groups.validate()?;
                let source = build(seed)?;
                let (cells, contacts, graph) = inventory(&source);
                self.session = Some(Session {
                    sim: condition(source, mode)?,
                    groups: motor_groups,
                });
                Ok(Reply::Init {
                    cells,
                    contacts,
                    graph,
                    quorum: QUORUM,
                })
            }
            Request::Experience { episode } => {
                let session = self.session.as_mut().ok_or("initialize a session first")?;
                validate_ports(&episode.motor_ports)?;
                validate_sensor(&episode.pulses, episode.feedback_us)?;
                let result = frame(
                    &mut session.sim,
                    &episode.motor_ports,
                    &episode.pulses,
                    episode.feedback_us,
                );
                // Validation precedes mutation, but a failed simulation can
                // leave scheduled arrivals partway through its current frame.
                self.interrupted = result.is_err();
                result.map(|trace| Reply::Experience { trace })
            }
            Request::Probe { goal } => {
                let session = self.session.as_ref().ok_or("initialize a session first")?;
                validate_sensor(&goal.pulses, goal.feedback_us)?;
                let decision = probes(&session.sim, &[goal], &session.groups)?
                    .pop()
                    .ok_or("empty native probe response")?;
                Ok(Reply::Probe { decision })
            }
        }
    }
}

fn validate_sensor(pulses: &[Pulse], feedback: u64) -> Result<()> {
    if feedback > FRAME - 10_000
        || pulses.windows(2).any(|p| p[0] >= p[1])
        || pulses
            .iter()
            .any(|&(offset, address)| offset > 3_000 || address >= ADDRESSES)
    {
        return Err(
            "invalid feedback timing or unsorted, repeated, or invalid sensor pulse".into(),
        );
    }
    Ok(())
}

pub(super) fn serve(input: impl BufRead, mut output: impl Write) -> Result<()> {
    let mut stream = Stream::default();
    for line in input.split(b'\n') {
        let line = line?;
        let reply = serde_json::from_slice::<Request>(&line)
            .map_err(Into::into)
            .and_then(|request| stream.request(request))
            .unwrap_or_else(|error| Reply::Error {
                message: error.to_string(),
            });
        serde_json::to_writer(&mut output, &reply)?;
        writeln!(output)?;
        output.flush()?;
    }
    Ok(())
}

#[cfg(test)]
mod stream_tests {
    use super::*;
    use serde_json::{Value, json};

    fn run(lines: &[&[u8]]) -> Result<Vec<Value>> {
        let mut output = Vec::new();
        serve(&lines.join(&b'\n')[..], &mut output)?;
        Ok(output
            .as_slice()
            .split(|&b| b == b'\n')
            .filter(|line| !line.is_empty())
            .map(serde_json::from_slice)
            .collect::<std::result::Result<_, _>>()?)
    }

    const INIT: &[u8] = br#"{"op":"init","seed":93601,"mode":"confirmed","motor_groups":{"a":[0,1,2,3,4,5,6,7],"b":[8,9,10,11,12,13,14,15]}}"#;
    const EXPERIENCE: &[u8] = br#"{"op":"experience","episode":{"motor_ports":[0,1,2,3,4,5,6,7],"pulses":[[1175,342],[1248,344]],"feedback_us":25000}}"#;
    const PROBE: &[u8] =
        br#"{"op":"probe","goal":{"pulses":[[1175,342],[1248,344]],"feedback_us":25000}}"#;

    #[test]
    fn rejected_lines_and_probe_leave_the_continued_state_intact() -> Result<()> {
        let clean = run(&[INIT, EXPERIENCE, PROBE, EXPERIENCE, PROBE])?;
        let mixed = run(&[
            PROBE,
            INIT,
            EXPERIENCE,
            PROBE,
            b"\xFF",
            br#"{"op":"experience","episode":{"motor_ports":[0,0],"pulses":[],"feedback_us":25000}}"#,
            br#"{"op":"experience","episode":{"motor_ports":[3],"pulses":[[1175,384]],"feedback_us":25000}}"#,
            br#"{"op":"probe","goal":{"motor_ports":[8],"pulses":[],"feedback_us":25000}}"#,
            INIT,
            PROBE,
            EXPERIENCE,
            PROBE,
        ])?;
        for index in [0, 4, 5, 6, 7, 8] {
            assert_eq!(mixed[index]["op"], "error");
        }
        for (index, expected) in [1, 2, 3, 10, 11].into_iter().zip(&clean) {
            assert_eq!(mixed[index], *expected);
        }
        assert_eq!(mixed[9], clean[2]);
        assert_eq!(clean[0]["contacts"], 14_608);
        assert_eq!(clean[0]["cells"], 1_952);
        assert_eq!(clean[2]["decision"]["changes"], 0);
        assert_eq!(clean[2]["decision"]["motors"], json!([]));
        Ok(())
    }

    #[test]
    fn malformed_initialization_does_not_create_a_session() -> Result<()> {
        let replies = run(&[
            br#"{"op":"init","seed":93601,"mode":"candidate","motor_groups":{"a":[],"b":[]}}"#,
            br#"{"op":"init","seed":93601,"mode":"frozen","motor_groups":{"a":[],"b":[]}}"#,
            EXPERIENCE,
            INIT,
            EXPERIENCE,
        ])?;
        let ops: Vec<_> = replies.iter().map(|message| &message["op"]).collect();
        assert_eq!(ops, ["error", "error", "error", "init", "experience"]);
        Ok(())
    }
}
