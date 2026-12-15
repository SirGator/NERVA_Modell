//! Local competition, delayed activity, and optical action effects.
//! Only raw frames, externally observed physical keys and experimental
//! switches enter here. The task schedule and scoring stay outside.
#[path = "generalization/effects.rs"]
mod effects;
#[path = "generalization/retina.rs"]
mod retina;

use nerva::development::{Burst, CoincidencePool};
use nerva::learning::SuccessorContact;
use nerva_qemu::{Result, keyboard::Key};
use retina::{Change, Frames};
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use std::{
    collections::{BTreeMap, VecDeque},
    io::{self, BufRead, Write},
    path::PathBuf,
};

const AGREEMENT: f64 = 0.995;

#[derive(Serialize, Deserialize)]
struct Observer {
    field: CoincidencePool,
    effects: CoincidencePool,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    modes: Option<effects::Effects>,
    contacts: BTreeMap<usize, BTreeMap<usize, SuccessorContact>>,
    previous: Option<usize>,
    waiting: VecDeque<usize>,
    pending: Option<usize>,
    inverse: Option<usize>,
    time: u64,
}

impl Default for Observer {
    fn default() -> Self {
        Self {
            field: CoincidencePool::new(64),
            effects: CoincidencePool::new(Key::COUNT),
            modes: None,
            contacts: BTreeMap::new(),
            previous: None,
            waiting: VecDeque::new(),
            pending: None,
            inverse: None,
            time: 0,
        }
    }
}

// Internally tagged requests buffer JSON map keys as strings.
fn counts<'de, D: serde::Deserializer<'de>>(d: D) -> std::result::Result<Burst, D::Error> {
    let v = Value::deserialize(d)?;
    serde_json::from_value(v).map_err(serde::de::Error::custom)
}

#[derive(Deserialize)]
#[serde(tag = "op", rename_all = "snake_case", deny_unknown_fields)]
enum Request {
    Encode {
        frames: Frames,
    },
    Onset {
        #[serde(deserialize_with = "counts")]
        input: Burst,
        threshold: f64,
        plastic: bool,
    },
    Follow {
        #[serde(deserialize_with = "counts")]
        input: Burst,
        plastic: bool,
    },
    Probe {
        #[serde(deserialize_with = "counts")]
        input: Burst,
    },
    Demonstrate {
        cue: Option<Frames>,
        plastic: bool,
    },
    Observe {
        key: String,
        frames: Frames,
        plastic: bool,
    },
    Start {
        cue: Frames,
    },
    Feedback {
        frames: Frames,
    },
    Save {
        path: PathBuf,
    },
}

#[derive(Default)]
struct Intervention {
    disconnect: Option<usize>,
    open_loop: bool,
    reverse: bool,
    modes: bool,
    compete: bool,
    early: bool,
}

fn port(id: usize) -> &'static str {
    Key::ALL[id].qcode()
}

impl Observer {
    fn successor(&self, source: usize, cut: Option<usize>) -> Option<usize> {
        if cut.is_some_and(|cell| source == Key::COUNT + cell) {
            return None;
        }
        let mut targets = self
            .contacts
            .get(&source)?
            .iter()
            .filter(|(_, c)| c.confirmed())
            .map(|(&id, _)| id);
        let first = targets.next()?;
        targets.next().is_none().then_some(first)
    }

    fn advance(&mut self, from: Option<usize>, intervention: &Intervention) {
        self.pending = from.and_then(|id| self.successor(id, intervention.disconnect));
        if self.pending.is_none() {
            self.pending = self
                .waiting
                .pop_front()
                .and_then(|id| self.successor(id, intervention.disconnect));
        }
    }

    fn agreement(&self, input: &Burst, port: usize, mode: &Intervention) -> f64 {
        if mode.modes {
            self.modes
                .as_ref()
                .map_or(0., |m| m.agreement(port, input, mode.compete))
        } else {
            self.effects.response(input)[port]
        }
    }

    fn inverse_port(&self, reversed: &Burst, mode: &Intervention) -> Option<usize> {
        if mode.modes {
            return self.modes.as_ref()?.inverse(reversed, AGREEMENT);
        }
        let candidate = self.effects.winner(reversed, AGREEMENT)?;
        (self.effects.support(candidate)? >= 2).then_some(candidate)
    }

    fn feedback(&mut self, change: Change, intervention: &Intervention) -> Result<Value> {
        let intended = self.pending.ok_or("no outstanding action")?;
        let sent = self.inverse.take().unwrap_or(intended);
        let actual = change.entire(false);
        let agreement = self.agreement(&actual, sent, intervention);
        let terminal = self.successor(intended, intervention.disconnect).is_none();
        let event = if intervention.open_loop || terminal || agreement >= AGREEMENT {
            if sent == intended {
                self.advance(Some(intended), intervention);
                if terminal { "end" } else { "advance" }
            } else {
                "resume"
            }
        } else if actual.is_empty() {
            // The same impulse remains pending, including an omitted inverse.
            if sent != intended {
                self.inverse = Some(sent);
            }
            "silent"
        } else if sent == intended
            && let Some(back) = self.inverse_port(&change.entire(true), intervention)
        {
            self.inverse = Some(back);
            "reverse"
        } else {
            self.pending = None;
            self.waiting.clear();
            "unresolved"
        };
        Ok(
            json!({"event":event, "agreement":agreement, "key":self.inverse.or(self.pending).map(port)}),
        )
    }

    fn request(&mut self, req: Request, mode: &Intervention) -> Result<Value> {
        use Request::*;
        let result = match req {
            Encode { frames } => json!({"burst":Change::read(&frames)?.entire(false)}),
            Onset {
                input,
                threshold,
                plastic,
            } => json!({"cell":self.field.onset(&input,threshold,plastic)}),
            Follow { input, plastic } => json!({"updated":self.field.follow(&input,plastic)}),
            Probe { input } => {
                json!({"activation":self.field.response(&input),"occupied":self.field.occupied()})
            }
            Demonstrate { cue, plastic } => {
                self.previous = match cue {
                    Some(frames) => self
                        .field
                        .onset(&Change::read(&frames)?.entire(false), 0.90, plastic)
                        .map(|cell| cell + Key::COUNT),
                    None => None,
                };
                json!({"source":self.previous})
            }
            Observe {
                key,
                frames,
                plastic,
            } => {
                let id = Key::ALL
                    .iter()
                    .position(|k| k.qcode() == key)
                    .ok_or("unknown physical port")?;
                let input = Change::read(&frames)?.entire(false);
                let predicted = self.agreement(&input, id, mode);
                if plastic {
                    if let Some(pre) = self.previous {
                        self.contacts
                            .entry(pre)
                            .or_default()
                            .entry(id)
                            .or_default()
                            .update(true, true);
                    }
                    self.effects.coincide(id, &input);
                    if mode.modes {
                        self.modes.get_or_insert_with(Default::default).learn(
                            id,
                            &input,
                            AGREEMENT,
                            mode.compete,
                            mode.early,
                        );
                    }
                }
                self.previous = Some(id);
                json!({"agreement_before":predicted,"support":self.effects.support(id)})
            }
            Start { cue } => {
                self.previous = None;
                self.inverse = None;
                let signal = Change::read(&cue)?;
                let cells: Option<Vec<_>> = signal
                    .volleys()
                    .map(|burst| self.field.winner(&burst, 0.50))
                    .collect();
                self.waiting = cells.iter().flatten().map(|&id| id + Key::COUNT).collect();
                if mode.reverse {
                    self.waiting.make_contiguous().reverse();
                }
                self.advance(None, mode);
                json!({"cells":cells,"key":self.pending.map(port)})
            }
            Feedback { frames } => self.feedback(Change::read(&frames)?, mode)?,
            Save { path } => {
                let file = std::fs::File::create_new(path)?;
                serde_json::to_writer(file, &self)?;
                return Ok(json!({"time":self.time,"occupied":self.field.occupied()}));
            }
        };
        self.time += 1;
        Ok(result)
    }
}

fn main() -> Result<()> {
    let mut observer = Observer::default();
    let mut mode = Intervention::default();
    let mut args = std::env::args_os().skip(1);
    while let Some(arg) = args.next() {
        match arg.to_str() {
            Some("--load") => {
                observer = serde_json::from_slice(&std::fs::read(args.next().ok_or("path")?)?)?
            }
            Some("--cut") => {
                mode.disconnect = Some(
                    args.next()
                        .ok_or("index")?
                        .to_str()
                        .ok_or("index")?
                        .parse()?,
                )
            }
            Some("--open-loop") => mode.open_loop = true,
            Some("--early") => {
                mode.modes = true;
                mode.compete = true;
                mode.early = true;
            }
            Some("--compete") => {
                mode.modes = true;
                mode.compete = true;
            }
            Some("--modes") => mode.modes = true,
            Some("--reverse") => mode.reverse = true,
            _ => return Err("unknown option".into()),
        }
    }
    for line in io::stdin().lock().lines() {
        let response = observer.request(serde_json::from_str(&line?)?, &mode)?;
        println!("{response}");
        io::stdout().flush()?;
    }
    Ok(())
}
