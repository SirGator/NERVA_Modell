//! Structured M2 transitions and autonomous feedback over the physical output ports.
//! The wire format is fixed. No transition table is kept outside the synapses.
use super::{Circuit, Coincidence, Result, Rule, choose};
use serde::Deserialize;
use serde_json::{Value, json};

const STATES: usize = 12;
const SOURCES: usize = STATES + 2;
const FEATURES: usize = SOURCES * (SOURCES + 1) / 2;

#[derive(Clone, Copy, PartialEq, Deserialize)]
#[serde(rename_all = "snake_case")]
enum Mode {
    Delta,
    Add,
    Frozen,
    Linear,
    OpenLoop,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Request {
    stream: String,
    mode: Mode,
}

fn state(c: u8) -> Result<usize> {
    match c {
        b'A'..=b'L' => Ok(usize::from(c - b'A')),
        _ => Err("expected one state A through L".into()),
    }
}

struct Machine {
    pair: Coincidence,
    memory: Circuit,
    mode: Mode,
}

impl Machine {
    fn new(mode: Mode) -> Result<Self> {
        Ok(Self {
            pair: Coincidence::new(SOURCES, FEATURES)?,
            memory: Circuit::new(FEATURES, STATES)?,
            mode,
        })
    }

    fn fire(&mut self, current: usize, op: u8) -> Result<Vec<usize>> {
        let control = match op {
            b'0' => STATES,
            b'1' => STATES + 1,
            _ => return Err("unknown input digit".into()),
        };
        let mut cue = vec![current, control];
        if self.mode != Mode::Linear {
            self.pair.expand(&mut cue)?;
            if cue.len() != 3 {
                return Err("expected a single coincident response".into());
            }
            // In this variant only second-layer neurons project to the output.
            cue.drain(..2);
        }
        Ok(cue)
    }

    fn observe(&mut self, line: &[u8]) -> Result<Value> {
        let &[start, b' ', op, b' ', end] = line else {
            return Err("malformed observation".into());
        };
        let cue = self.fire(state(start)?, op)?;
        let rule = match self.mode {
            Mode::Frozen => Rule::Frozen,
            Mode::Add => Rule::Add,
            _ => Rule::Delta,
        };
        let before = self.memory.write(&cue, state(end)?, rule)?;
        let after = self.memory.measure(&cue)?;
        Ok(json!({"active": cue,"before":before,"after":after}))
    }

    fn respond(&mut self, line: &[u8]) -> Result<Value> {
        let &[initial, b' ', ref commands @ ..] = line else {
            return Err("malformed query".into());
        };
        if commands.is_empty()
            || commands.len() > 256
            || commands.iter().any(|b| !matches!(b, b'0' | b'1'))
        {
            return Err("invalid command string".into());
        }
        let mut current = state(initial)?;
        let mut answer = String::new();
        let mut steps = Vec::new();
        for &op in commands {
            let cue = self.fire(current, op)?;
            let potentials = self.memory.measure(&cue)?;
            let choice = choose(&potentials);
            steps.push(json!({"active":cue,"scores":potentials,"port":choice}));
            let Some(port) = choice else {
                break;
            };
            answer.push((b'A' + port as u8) as char);
            if self.mode != Mode::OpenLoop {
                current = port;
            }
        }
        Ok(json!({"answer":answer,"steps":steps}))
    }
}

pub(super) fn evaluate(input: Request) -> Result<Value> {
    if input.stream.len() > 65536 || !input.stream.is_ascii() {
        return Err("invalid M2 stream".into());
    }
    let body = input
        .stream
        .strip_prefix("Rules\n")
        .ok_or("missing header")?;
    let (observations, queries) = body.split_once("\nQueries\n").ok_or("missing queries")?;
    if !(1..=512).contains(&observations.lines().count())
        || !(1..=128).contains(&queries.lines().count())
    {
        return Err("invalid episode length".into());
    }
    let mut machine = Machine::new(input.mode)?;
    let mut training = Vec::new();
    for row in observations.lines() {
        training.push(machine.observe(row.as_bytes())?);
    }
    let mut output = Vec::new();
    for row in queries.lines() {
        output.push(machine.respond(row.as_bytes())?);
    }
    Ok(json!({"training":training,"output":output}))
}

#[cfg(test)]
mod tests {
    use super::*;
    fn run(steps: &str, mode: Mode) -> Result<Value> {
        evaluate(Request {
            stream: steps.into(),
            mode,
        })
    }

    #[test]
    fn correction_and_feedback_change_an_unseen_path() -> Result<()> {
        let text = "Rules\nA 0 B\nA 1 C\nB 1 D\nC 1 E\nA 0 C\nQueries\nA 01\nB 1\nA 1\nL 0";
        let res = run(text, Mode::Delta)?;
        for (i, key) in ["CE", "D", "C", ""].iter().enumerate() {
            assert_eq!(res["output"][i]["answer"], *key);
        }
        assert_eq!(run(text, Mode::OpenLoop)?["output"][0]["answer"], "CC");
        assert_eq!(run(text, Mode::Add)?["output"][0]["answer"], "");
        assert_eq!(run(text, Mode::Frozen)?["output"][0]["answer"], "");
        Ok(())
    }

    #[test]
    fn malformed_streams_and_leaked_answers_are_rejected() {
        for text in [
            "Rules\nA 0 B\nQueries\nA 0 B",
            "Rules\nA 2 B\nQueries\nA 0",
            "Rules\nA 0 B\nQueries\nM 1",
            "Rules\nA 0 B\nQueries\nA 02",
        ] {
            assert!(run(text, Mode::Delta).is_err());
        }
    }
}
