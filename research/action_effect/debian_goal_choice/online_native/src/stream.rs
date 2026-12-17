use std::io::{BufRead, Write};

#[derive(Deserialize)]
#[serde(tag = "op", rename_all = "snake_case", deny_unknown_fields)]
enum Request {
    Init {
        seed: u64,
        learning: bool,
        #[serde(default = "enabled")]
        trace_enabled: bool,
        #[serde(default)]
        collapsed_delays: bool,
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
        wiring: u64,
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
                learning,
                trace_enabled,
                collapsed_delays,
                motor_groups,
            } => {
                if self.session.is_some() {
                    return Err("a session is already initialized".into());
                }
                motor_groups.validate()?;
                let mut sim = build(seed, collapsed_delays)?;
                let (cells, contacts, graph, wiring) = inventory(&sim);
                if !trace_enabled {
                    for port in 0..MOTORS {
                        sim.update_synapse(SynapseId(port as u64), |s| s.set_weight(Weight::ZERO))?;
                    }
                }
                sim.set_learning_enabled(learning);
                self.session = Some(Session {
                    sim,
                    groups: motor_groups,
                });
                Ok(Reply::Init {
                    cells,
                    contacts,
                    graph,
                    wiring,
                    quorum: QUORUM,
                })
            }
            Request::Experience { episode } => {
                let session = self.session.as_mut().ok_or("initialize a session first")?;
                validate_ports(&episode.motor_ports)?;
                validate_sensor(&episode.pulses, episode.feedback_us)?;
                // Invalid input was rejected before touching the network. A
                // runtime error can leave scheduled events partway through a
                // frame, so this session cannot accept further transitions.
                let result = frame(
                    &mut session.sim,
                    &episode.motor_ports,
                    &episode.pulses,
                    episode.feedback_us,
                );
                self.interrupted = result.is_err();
                result.map(|trace| Reply::Experience { trace })
            }
            Request::Probe { goal } => {
                let session = self.session.as_ref().ok_or("initialize a session first")?;
                validate_sensor(&goal.pulses, goal.feedback_us)?;
                let mut results = probes(&session.sim, &[goal], &session.groups)?;
                let decision = results.pop().ok_or("empty native probe response")?;
                Ok(Reply::Probe { decision })
            }
        }
    }
}

fn validate_sensor(pulses: &[Pulse], feedback_us: u64) -> Result<()> {
    if feedback_us > FRAME - 10_000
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

pub(crate) fn serve(input: impl BufRead, mut output: impl Write) -> Result<()> {
    let mut stream = Stream::default();
    for line in input.lines() {
        let line = line?;
        let reply = serde_json::from_str::<Request>(&line)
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
