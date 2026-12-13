//! A synapse-local change in susceptibility after repeated STDP proposals.
//! Only the native immediate PairStdp configuration below is supported.
//! No task, phase, label, reward or inferred correctness enters the rule.
#[path = "capacity.rs"]
pub(super) mod capacity;
#[path = "focus.rs"]
pub(super) mod focus;
#[path = "hierarchy.rs"]
pub(super) mod hierarchy;

use super::{Result, id};
use nerva::{
    config::{LearningConfig, NeuronConfig, RuntimeConfig},
    core::{Network, Neuron, Polarity, SimTime, Synapse, SynapseId},
    learning::{PairStdp, PlasticityRule},
    math::Position3D,
    primitives::Weight,
    runtime::Simulation,
};
use serde::Deserialize;
use serde_json::{Value, json};
use std::io::{self, BufRead, Write};

const WIDTH: usize = 8;
const DIRECT: usize = 4 * WIDTH;
const PAIRS: [(usize, usize); 6] = [(0, 1), (1, 2), (2, 3), (3, 0), (0, 2), (1, 3)];
const STEP: u64 = 50_000;

#[derive(Clone, Copy, PartialEq, Deserialize, Debug)]
#[serde(rename_all = "snake_case")]
enum Rate {
    Native,
    Quarter,
    Seal,
    Adaptive,
    FastPairs,
    SlowPairs,
    QuarterProtected,
    FastPairsProtected,
    SlowPairsProtected,
}

impl Rate {
    fn factor(self, pair: bool) -> f32 {
        match self {
            Self::Quarter | Self::QuarterProtected => 0.25,
            Self::FastPairs | Self::FastPairsProtected => {
                if pair {
                    0.375
                } else {
                    0.0625
                }
            }
            Self::SlowPairs | Self::SlowPairsProtected => {
                if pair {
                    0.125
                } else {
                    0.4375
                }
            }
            Self::Native | Self::Seal | Self::Adaptive => 1.,
        }
    }

    fn protected(self) -> bool {
        matches!(
            self,
            Self::Adaptive
                | Self::QuarterProtected
                | Self::FastPairsProtected
                | Self::SlowPairsProtected
        )
    }
}

fn native() -> PairStdp {
    PairStdp::new(&LearningConfig {
        a_plus: 0.22,
        a_minus: 0.22,
        stdp_window_us: 6000,
        tau_plus_us: 20_000.,
        tau_minus_us: 20_000.,
        min_weight: 0.,
        max_weight: 1.,
        ..Default::default()
    })
}

// Proposals are already softly bounded by PairStdp. A quarter step is
// a convex combination of the old and proposed weights, not a rescaling
// of the kernel before its nonlinear soft landing.
fn respond(rate: Rate, pair: bool, history: &mut i8, old: f32, proposed: f32) -> f32 {
    if proposed == old || rate == Rate::Native {
        return proposed;
    }
    if rate == Rate::Seal && history.abs() == 3 {
        return old;
    }
    let direction = if proposed > old { 1 } else { -1 };
    let mut factor = rate.factor(pair);
    if rate.protected() && direction * *history <= -2 {
        factor *= 0.25;
    }
    if rate.protected() || rate == Rate::Seal {
        *history = (*history + direction).clamp(-3, 3);
    }
    if factor < 1. {
        old + (proposed - old) * factor
    } else {
        proposed
    }
}

#[derive(Clone)]
struct Regulated {
    base: PairStdp,
    rate: Rate,
    // Fixed topology with dense IDs on the plastic edges only.
    history: Vec<i8>,
    before: Vec<f32>,
}

impl Regulated {
    fn new(rate: Rate, count: usize) -> Self {
        Self {
            base: native(),
            rate,
            history: vec![0; count],
            before: Vec::new(),
        }
    }
    fn publish(&mut self, edge: &mut Synapse, old: f32) {
        let proposed = edge.weight().get();
        if old == proposed {
            return;
        }
        let new = respond(
            self.rate,
            edge.pre().0 >= DIRECT as u64,
            &mut self.history[edge.id().0 as usize],
            old,
            proposed,
        );
        if new != proposed {
            edge.set_weight(Weight::new(new).expect("finite convex combination"))
                .expect("non-negative bounded step");
        }
    }
}

impl PlasticityRule for Regulated {
    fn accepts(&self, edge: &Synapse, sign: Polarity) -> bool {
        self.base.accepts(edge, sign)
    }

    fn on_pre_arrival(&mut self, edge: &mut Synapse, post: &Neuron, time: SimTime) {
        let old = edge.weight().get();
        self.base.on_pre_arrival(edge, post, time);
        self.publish(edge, old);
    }

    fn on_post_spike(&mut self, cell: &Neuron, incoming: &mut [Synapse], time: SimTime) {
        self.before.clear();
        self.before
            .extend(incoming.iter().map(|edge| edge.weight().get()));
        self.base.on_post_spike(cell, incoming, time);
        for (i, edge) in incoming.iter_mut().enumerate() {
            self.publish(edge, self.before[i]);
        }
    }
}

#[derive(Clone, Copy, PartialEq, Deserialize, Debug)]
#[serde(rename_all = "snake_case")]
enum Input {
    Direct,
    Duplicate,
    Coincidence,
}

impl Input {
    fn count(self) -> usize {
        if self == Self::Direct {
            DIRECT
        } else {
            DIRECT + PAIRS.len() * WIDTH * WIDTH
        }
    }
}

type Cue = [usize; 4];

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Observation {
    earlier: usize,
    cue: Cue,
    later: usize,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Study {
    input: Input,
    rate: Rate,
    blocks: Vec<Vec<Observation>>,
    probes: Vec<Cue>,
}

fn network(input: Input) -> Result<Network> {
    let n = input.count();
    let mut net = Network::new();
    for i in 0..n + 2 {
        let cfg = NeuronConfig {
            threshold: if i < n { 1. } else { 32. },
            resting_potential: 0.,
            reset_potential: 0.,
            membrane_tau_us: 300.,
            refractory_period_us: 100,
            ..Default::default()
        };
        net.add_neuron(Neuron::new(
            id(i),
            Position3D::ORIGIN,
            Polarity::Excitatory,
            None,
            cfg,
            SimTime::ZERO,
        )?)?;
    }
    for i in 0..n {
        for j in 0..2 {
            net.add_synapse(Synapse::new(
                SynapseId((2 * i + j) as u64),
                id(i),
                id(n + j),
                Weight::new(0.5)?,
                if i < DIRECT { 20 } else { 10 },
                true,
            )?)?;
        }
    }
    if input != Input::Direct {
        for (p, (left, right)) in PAIRS.iter().copied().enumerate() {
            for a in 0..WIDTH {
                for b in 0..WIDTH {
                    let branch = DIRECT + (p * WIDTH + a) * WIDTH + b;
                    let weights = if input == Input::Coincidence {
                        [0.6, 0.6]
                    } else if a == b {
                        [1.1, 0.2]
                    } else {
                        [0.2, 0.2]
                    };
                    for (k, i) in [left * WIDTH + a, right * WIDTH + b]
                        .into_iter()
                        .enumerate()
                    {
                        let number = 2 * n + 2 * (branch - DIRECT) + k;
                        net.add_synapse(Synapse::new(
                            SynapseId(number as u64),
                            id(i),
                            id(branch),
                            Weight::new(weights[k])?,
                            10,
                            false,
                        )?)?;
                    }
                }
            }
        }
    }
    Ok(net)
}

fn stimulate<R: PlasticityRule>(sim: &mut Simulation<R>, at: u64, cue: Cue) -> Result<()> {
    for (group, x) in cue.into_iter().enumerate() {
        if x >= WIDTH {
            return Err("cue outside its group".into());
        }
        sim.schedule_external_input(SimTime(at - 20), id(group * WIDTH + x), 1.2)?;
    }
    Ok(())
}

fn observe<R: PlasticityRule>(
    sim: &mut Simulation<R>,
    n: usize,
    t: u64,
    row: &Observation,
) -> Result<()> {
    if !matches!((row.earlier, row.later), (0, 1) | (1, 0)) {
        return Err("expected two distinct outcome pulses".into());
    }
    sim.schedule_external_input(SimTime(t - 1000), id(n + row.earlier), 36.)?;
    stimulate(sim, t, row.cue)?;
    sim.schedule_external_input(SimTime(t + 1000), id(n + row.later), 36.)?;
    sim.run_until(SimTime(t + 1000))?;
    Ok(())
}

fn check_activity<R: PlasticityRule>(
    sim: &Simulation<R>,
    n: usize,
    patterns: u64,
    lessons: u64,
) -> Result<()> {
    let spikes = |i| sim.network().neuron(id(i)).unwrap().spike_count();
    if (0..DIRECT).map(spikes).sum::<u64>() != 4 * patterns
        || (DIRECT..n).map(spikes).sum::<u64>() != if n == DIRECT { 0 } else { 6 * patterns }
        || spikes(n) != lessons
        || spikes(n + 1) != lessons
    {
        return Err("unmatched input activity or spurious output spike".into());
    }
    Ok(())
}

fn probe<R: PlasticityRule + Clone>(
    sim: &Simulation<R>,
    n: usize,
    seen: u64,
    cue: Cue,
) -> Result<[f32; 2]> {
    let mut copy = sim.diagnostic_fork()?;
    copy.freeze_learning();
    let at = (seen + 1) * STEP;
    stimulate(&mut copy, at, cue)?;
    copy.run_until(SimTime(at))?;
    check_activity(&copy, n, seen + 1, seen)?;
    let mut result = [0.; 2];
    for (j, v) in result.iter_mut().enumerate() {
        let output = copy.network().neuron(id(n + j)).unwrap();
        *v = output.membrane_potential();
        // The schedule aligns the direct and indirect paths. This audit is
        // independent of the feature layout and of the probe's correct answer.
        let mut expected = 0_f64;
        for i in 0..n {
            let time = at - if i < DIRECT { 20 } else { 10 };
            if copy.network().neuron(id(i)).unwrap().last_spike() == Some(SimTime(time)) {
                let edge = SynapseId((2 * i + j) as u64);
                expected += f64::from(sim.network().synapse(edge).unwrap().weight().get());
            }
        }
        if !v.is_finite() || (f64::from(*v) - expected).abs() > 1e-5 {
            return Err("subthreshold response disagrees with active contacts".into());
        }
    }
    Ok(result)
}

fn measure<R: PlasticityRule + Clone>(task: &Study, rule: R) -> Result<Value> {
    let n = task.input.count();
    let mut sim = Simulation::new(network(task.input)?, rule, RuntimeConfig::default(), 1024.)?;
    let mut seen = 0;
    let mut blocks = Vec::new();
    for observations in &task.blocks {
        for row in observations {
            seen += 1;
            observe(&mut sim, n, seen * STEP, row)?;
        }
        check_activity(&sim, n, seen, seen)?;
        let values = task
            .probes
            .iter()
            .map(|&cue| probe(&sim, n, seen, cue))
            .collect::<Result<Vec<_>>>()?;
        let weights: Vec<_> = (0..2 * n)
            .map(|i| {
                sim.network()
                    .synapse(SynapseId(i as u64))
                    .unwrap()
                    .weight()
                    .get()
            })
            .collect();
        if weights.iter().any(|w| !(0.0..=1.0).contains(w)) {
            return Err("weight escaped the native interval".into());
        }
        blocks.push(json!({"seen":seen,"potentials":values,"weights":weights}));
    }
    Ok(json!({"blocks":blocks,"neurons":n+2,"plastic":2*n,
        "contacts":sim.network().synapses().len(),"active":if n==DIRECT { 4 } else { 10 }}))
}

fn study(task: &Study) -> Result<Value> {
    if !(1..=16).contains(&task.blocks.len())
        || !(1..=256).contains(&task.probes.len())
        || task.blocks.iter().any(|b| b.len() > 4096)
    {
        return Err("invalid experiment dimensions".into());
    }
    if task.rate == Rate::Native {
        measure(task, native())
    } else {
        measure(task, Regulated::new(task.rate, 2 * task.input.count()))
    }
}

pub(super) fn run() -> Result<()> {
    let mut output = io::stdout().lock();
    for line in io::stdin().lock().lines() {
        let task = serde_json::from_str(&line?)?;
        serde_json::to_writer(&mut output, &study(&task)?)?;
        writeln!(output)?;
        output.flush()?;
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    fn observation(reverse: bool) -> Observation {
        Observation {
            earlier: usize::from(reverse),
            cue: [0, 1, 2, 3],
            later: usize::from(!reverse),
        }
    }

    fn example(input: Input, rate: Rate) -> Study {
        Study {
            input,
            rate,
            probes: vec![[0, 1, 2, 3], [4, 5, 6, 7]],
            blocks: vec![
                vec![],
                (0..4).map(|_| observation(false)).collect(),
                vec![observation(true), observation(true)],
                (0..4).map(|_| observation(true)).collect(),
            ],
        }
    }

    #[test]
    fn reversals_release_protection_in_both_directions() {
        for sign in [-1, 1] {
            let mut history = sign * 3;
            let proposed = 0.5 - f32::from(sign) * 0.25;
            for step in 0..3 {
                let expected = 0.5 - f32::from(sign) * if step < 2 { 0.0625 } else { 0.25 };
                assert_eq!(
                    respond(Rate::Adaptive, false, &mut history, 0.5, proposed),
                    expected
                );
            }
            assert_eq!(history, 0);
        }
    }

    #[test]
    fn silent_contacts_do_not_move() {
        for history in -3..=3 {
            for rate in [Rate::Native, Rate::Quarter, Rate::Seal, Rate::Adaptive] {
                let mut state = history;
                assert_eq!(respond(rate, false, &mut state, 0.5, 0.5), 0.5);
                assert_eq!(state, history);
            }
        }
    }

    #[test]
    fn gain_sums_match_before_history() {
        for rate in [
            Rate::Quarter,
            Rate::QuarterProtected,
            Rate::FastPairs,
            Rate::SlowPairs,
            Rate::FastPairsProtected,
            Rate::SlowPairsProtected,
        ] {
            assert_eq!(4. * rate.factor(false) + 6. * rate.factor(true), 2.5);
            for pair in [false, true] {
                let mut history = 3;
                let result = respond(rate, pair, &mut history, 1., 0.);
                assert_eq!(
                    1. - result,
                    rate.factor(pair) * if rate.protected() { 0.25 } else { 1. }
                );
            }
        }
    }

    #[test]
    fn transparent_wrapper_matches_unmodified_simulation() -> Result<()> {
        let task = example(Input::Coincidence, Rate::Native);
        assert_eq!(
            study(&task)?,
            measure(&task, Regulated::new(Rate::Native, 2 * task.input.count()))?
        );
        Ok(())
    }

    #[test]
    fn no_teaching_during_probes_and_no_cross_talk_for_disjoint_keys() -> Result<()> {
        for input in [Input::Direct, Input::Duplicate, Input::Coincidence] {
            let mut task = example(input, Rate::Adaptive);
            let result = study(&task)?;
            let blocks = result["blocks"].as_array().unwrap();
            let score = |i: usize, k: usize| {
                let value = &blocks[i]["potentials"][k];
                value[1].as_f64().unwrap() - value[0].as_f64().unwrap()
            };
            assert_eq!(score(0, 0), 0.);
            assert!(score(1, 0) > 0. && score(2, 0) > 0. && score(3, 0) < 0.);
            for i in 0..4 {
                assert_eq!(score(i, 1), 0.);
            }
            task.probes.reverse();
            let changed = study(&task)?;
            for (i, block) in blocks.iter().enumerate() {
                assert_eq!(block["weights"], changed["blocks"][i]["weights"]);
                assert_eq!(
                    block["potentials"][0],
                    changed["blocks"][i]["potentials"][1]
                );
            }
        }
        Ok(())
    }

    #[test]
    fn a_probe_cannot_carry_an_answer() {
        assert!(
            serde_json::from_value::<Study>(json!({"rate":"native","input":"direct",
            "blocks":[[]],"probes":[[0,1,2,3]],"answers":[0]}))
            .is_err()
        );
    }
}
