use serde_json::{Value, json};

const MAX_REQUEST: u64 = 1 << 20;

#[derive(Deserialize)]
#[serde(tag = "op", rename_all = "snake_case", deny_unknown_fields)]
enum DurableRequest {
    Init {
        seed: u64,
        learning: bool,
        #[serde(default = "enabled")]
        trace_enabled: bool,
        #[serde(default)]
        collapsed_delays: bool,
        motor_groups: Binding,
    },
    Experience {
        sequence: u64,
        episode: Episode,
    },
    Probe {
        goal: Goal,
    },
    Save {
        path: PathBuf,
        expected_next: Option<u64>,
    },
    Resume {
        path: PathBuf,
        motor_groups: Binding,
        expected_hash: Option<String>,
    },
    Verify {
        path: PathBuf,
        expected_hash: Option<String>,
    },
    Status,
}

#[derive(Default)]
struct Durable {
    stream: Stream,
    identity: Option<Identity>,
}

fn stamp(reply: Reply, identity: &Identity) -> Result<Value> {
    let mut result = serde_json::to_value(reply)?;
    result["next_sequence"] = json!(identity.next_sequence()?);
    Ok(result)
}

fn report(
    op: &str,
    identity: &Identity,
    sim: &Tissue,
    bytes: u64,
    checkpoint_hash: &str,
) -> Result<Value> {
    Ok(json!({
        "op": op,
        "completed": identity.completed,
        "next_sequence": identity.next_sequence()?,
        "time_us": sim.current_time().0,
        "cells": sim.network().neuron_count(),
        "contacts": sim.network().synapse_count(),
        "graph": identity.graph,
        "wiring": identity.wiring,
        "motor_groups": identity.binding,
        "quorum": QUORUM,
        "bytes": bytes,
        "checkpoint_hash": checkpoint_hash,
    }))
}

impl Durable {
    fn request(&mut self, input: DurableRequest) -> Result<Value> {
        match input {
            DurableRequest::Init {
                seed,
                learning,
                trace_enabled,
                collapsed_delays,
                motor_groups,
            } => {
                let reply = self.stream.request(Request::Init {
                    seed,
                    learning,
                    trace_enabled,
                    collapsed_delays,
                    motor_groups: motor_groups.groups(),
                })?;
                let Reply::Init { graph, wiring, .. } = &reply else {
                    return Err("unexpected native initialization response".into());
                };
                let identity = Identity {
                    seed,
                    learning,
                    trace_enabled,
                    collapsed_delays,
                    binding: motor_groups,
                    completed: 0,
                    graph: *graph,
                    wiring: *wiring,
                };
                let output = stamp(reply, &identity)?;
                self.identity = Some(identity);
                Ok(output)
            }
            DurableRequest::Experience { sequence, episode } => {
                let identity = self
                    .identity
                    .as_mut()
                    .ok_or("initialize or resume a session first")?;
                let next = identity.next_sequence()?;
                if sequence != next {
                    return Err(
                        format!("expected experience sequence {next}, got {sequence}").into(),
                    );
                }
                sequence
                    .checked_add(1)
                    .ok_or("experience sequence exhausted")?;
                let reply = self.stream.request(Request::Experience { episode })?;
                identity.completed = sequence;
                stamp(reply, identity)
            }
            DurableRequest::Probe { goal } => {
                let identity = self
                    .identity
                    .as_ref()
                    .ok_or("initialize or resume a session first")?;
                stamp(self.stream.request(Request::Probe { goal })?, identity)
            }
            DurableRequest::Save {
                path,
                expected_next,
            } => {
                if self.stream.interrupted {
                    return Err("cannot save a session after an incomplete experience".into());
                }
                let identity = self
                    .identity
                    .as_ref()
                    .ok_or("initialize or resume a session first")?;
                let session = self
                    .stream
                    .session
                    .as_ref()
                    .ok_or("missing native session")?;
                if expected_next.is_some_and(|v| identity.next_sequence().ok() != Some(v)) {
                    return Err("save request refers to a different experience sequence".into());
                }
                if !identity.binding.matches(&session.groups) {
                    return Err("saved motor groups differ from the live session".into());
                }
                let (data, hash) = pack(identity, &session.sim)?;
                save_new(&path, &data)?;
                report("save", identity, &session.sim, data.len() as u64, &hash)
            }
            DurableRequest::Resume {
                path,
                motor_groups,
                expected_hash,
            } => {
                if self.stream.session.is_some() {
                    return Err("resume requires a fresh process".into());
                }
                motor_groups.groups().validate()?;
                let saved = load_checkpoint(&path, expected_hash.as_deref())?;
                if saved.identity.binding != motor_groups {
                    return Err(
                        "resume request does not match checkpoint motor-port binding".into(),
                    );
                }
                let output = report(
                    "resume",
                    &saved.identity,
                    &saved.sim,
                    saved.bytes,
                    &saved.checkpoint_hash,
                )?;
                let groups = saved.identity.binding.groups();
                self.stream.session = Some(Session {
                    sim: saved.sim,
                    groups,
                });
                self.identity = Some(saved.identity);
                Ok(output)
            }
            DurableRequest::Verify {
                path,
                expected_hash,
            } => {
                let saved = load_checkpoint(&path, expected_hash.as_deref())?;
                report(
                    "verify",
                    &saved.identity,
                    &saved.sim,
                    saved.bytes,
                    &saved.checkpoint_hash,
                )
            }
            DurableRequest::Status => {
                let identity = self
                    .identity
                    .as_ref()
                    .ok_or("initialize or resume a session first")?;
                let session = self
                    .stream
                    .session
                    .as_ref()
                    .ok_or("missing native session")?;
                Ok(json!({
                    "op": "status",
                    "next_sequence": identity.next_sequence()?,
                    "completed": identity.completed,
                    "time_us": session.sim.current_time().0,
                    "interrupted": self.stream.interrupted,
                }))
            }
        }
    }
}

pub(crate) fn serve_durable(mut input: impl BufRead, mut output: impl Write) -> Result<()> {
    let mut state = Durable::default();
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
        let result = if line.len() as u64 > MAX_REQUEST {
            if !line.ends_with(b"\n") {
                input.skip_until(b'\n')?;
            }
            Err("request line exceeds 1 MiB".into())
        } else {
            serde_json::from_slice::<DurableRequest>(&line)
                .map_err(Into::into)
                .and_then(|request| state.request(request))
        };
        let reply =
            result.unwrap_or_else(|error| json!({"op":"error", "message":error.to_string()}));
        serde_json::to_writer(&mut output, &reply)?;
        writeln!(output)?;
        output.flush()?;
    }
    Ok(())
}

#[cfg(test)]
mod checkpoint_tests {
    use super::*;
    use std::fs;

    #[test]
    fn rejects_a_validly_framed_but_rewired_checkpoint() -> Result<()> {
        let mut sim = build(93531, false)?;
        let (_, _, graph, wiring) = inventory(&sim);
        let identity = Identity {
            seed: 93531,
            learning: true,
            trace_enabled: true,
            collapsed_delays: false,
            binding: Binding {
                a: (0..8).collect(),
                b: (8..16).collect(),
            },
            completed: 0,
            graph,
            wiring,
        };
        sim.update_synapse(SynapseId(0), |edge| edge.set_delay_us(9_200))?;
        let (data, sum) = pack(&identity, &sim)?;
        let dir =
            std::env::temp_dir().join(format!("nerva-checkpoint-test-{}", std::process::id()));
        fs::create_dir(&dir)?;
        let path = dir.join("trace.bin");
        let test = (|| -> Result<()> {
            save_new(&path, &data)?;
            let Err(error) = load_checkpoint(&path, Some(&sum)) else {
                return Err("a validly framed altered graph was restored".into());
            };
            assert_eq!(
                error.to_string(),
                "checkpoint contact differs from the native template"
            );
            Ok(())
        })();
        fs::remove_dir_all(dir)?;
        test
    }
}
