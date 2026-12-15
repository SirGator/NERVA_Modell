//! Minimal host for trusted local JSON plans. It never writes the input document.
use nerva::{
    NervousSystem, RegionConfig, RegionId, SystemConfig,
    core::SimTime,
    framework::{
        Observe, RegionalRelations, Registry, Step, TissuePlan,
        relations::{Constraint, Formula, Metric, Mode, Relation},
    },
};
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};

type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;

#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct Scenario {
    plan: TissuePlan,
    relations: RegionalRelations,
    horizon_us: u64,
    inputs: Vec<Input>,
}

#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct Input {
    cohort: RegionId,
    index: usize,
    at_us: u64,
    amplitude: f32,
}

fn template() -> Scenario {
    let a = RegionId(0);
    let b = RegionId(1);
    let mut left = RegionConfig::new(16);
    left.geometry.center.x = -0.5;
    let mut right = left;
    right.geometry.center.x = 0.5;
    let plan = TissuePlan::new(SystemConfig {
        seed: 75,
        fan_in: 3,
        ..Default::default()
    })
    .with(Step::Spawn(vec![left, right]))
    .with(Step::Learning(true));
    let relations = RegionalRelations(vec![
        Relation {
            name: "example-size".into(),
            target: Metric::Births(b),
            constraint: Constraint::Equal {
                expected: Formula::Power {
                    source: Metric::Births(a),
                    factor: 2.,
                    exponent: 0.8,
                },
                tolerance: 0.5,
            },
            mode: Mode::Experiment,
        },
        Relation {
            name: "overlap".into(),
            target: Metric::Mass(b),
            constraint: Constraint::Between {
                lower: Formula::Constant(0.),
                upper: Formula::Sum(vec![Metric::Births(a), Metric::Births(b)]),
            },
            mode: Mode::Reference,
        },
    ]);
    Scenario {
        plan,
        relations,
        horizon_us: 2_000,
        inputs: vec![Input {
            cohort: a,
            index: 0,
            at_us: 10,
            amplitude: 25.,
        }],
    }
}

impl Scenario {
    fn run(&self, plan: &TissuePlan, registry: &Registry) -> Result<(NervousSystem, Value)> {
        let mut system = plan.build(registry)?;
        for input in &self.inputs {
            if input.at_us > self.horizon_us {
                return Err("input beyond run horizon".into());
            }
            // Site-relative anchors remain stable if an earlier cohort is resized.
            let &cell = system
                .region(input.cohort)
                .and_then(|r| r.neurons.get(input.index))
                .ok_or("missing input anchor")?;
            system.schedule_external_input(SimTime(input.at_us), cell, input.amplitude)?;
        }
        let report = system.advance(SimTime(self.horizon_us))?.report;
        let readings = self.relations.observe(&system, registry)?.iter().map(|r| {
            json!({"name": r.name, "at_us": r.at.0, "mode": r.mode, "target": r.target,
                "measured": r.measured, "lower": r.lower, "upper": r.upper, "satisfied": r.satisfied()})
        }).collect::<Vec<_>>();
        let output = json!({"cells": system.network().neuron_count(), "contacts": system.network().synapse_count(),
            "spikes": report.spikes_emitted, "readings": readings});
        Ok((system, output))
    }

    fn study(&self, limit: Option<u32>) -> Result<Value> {
        let registry = Registry::default();
        let (source, observed) = self.run(&self.plan, &registry)?;
        let mut output = json!({"baseline": observed});
        if let Some(max_births) = limit {
            let alternative = self
                .relations
                .experimental_plan(&self.plan, &source, &registry, max_births)?;
            let (_, result) = self.run(&alternative, &registry)?;
            output["experiment"] = result;
            output["experimental_plan"] = serde_json::to_value(alternative)?;
        }
        Ok(output)
    }
}

fn main() -> Result<()> {
    let args: Vec<_> = std::env::args().skip(1).collect();
    let result = match args.as_slice() {
        [cmd] if cmd == "--template" => serde_json::to_value(template())?,
        [cmd] if cmd == "--observe" => {
            serde_json::from_reader::<_, Scenario>(std::io::stdin().lock())?.study(None)?
        }
        [cmd, limit] if cmd == "--experiment" => {
            let max_births = limit.parse()?;
            serde_json::from_reader::<_, Scenario>(std::io::stdin().lock())?
                .study(Some(max_births))?
        }
        _ => return Err("use --template, --observe or --experiment MAX_BIRTHS".into()),
    };
    println!("{}", serde_json::to_string_pretty(&result)?);
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn sizing_is_an_explicit_separate_arm_and_reference_is_the_default() -> Result<()> {
        let mut json = serde_json::to_value(template())?;
        let study: Scenario = serde_json::from_value(json.clone())?;
        let baseline = study.study(None)?;
        assert!(baseline.get("experiment").is_none());
        let pair = study.study(Some(34))?;
        assert_eq!(baseline["baseline"], pair["baseline"]);
        assert_eq!(pair["baseline"]["cells"], 32);
        assert_eq!(pair["experiment"]["cells"], 34);
        assert_eq!(pair["experiment"]["readings"][0]["satisfied"], true);
        assert!(study.study(Some(33)).is_err());
        json["relations"][0].as_object_mut().unwrap().remove("mode");
        let reference: Scenario = serde_json::from_value(json)?;
        let pair = reference.study(Some(32))?;
        assert_eq!(pair["baseline"], pair["experiment"]);
        Ok(())
    }
}
