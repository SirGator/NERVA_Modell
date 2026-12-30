//! Examine the recipient in both directions. The matched donor receives no probe.

use super::{fresh_copy, panel};
use nerva::core::NeuronRole;
use nerva_qemu::capture::Frame;
use nerva_vm::{
    Result,
    model::{Model, sensory::cell_transfer::CellTransfer::*},
};
use serde_json::{Value, json};

fn probes(recipient: &Model, donor: &Model, pictures: &[Frame]) -> Result<Value> {
    let mut values = serde_json::Map::new();
    for (name, part) in [
        ("aligned", Aligned),
        ("voltage", CoreVoltage),
        ("burst", Burst),
        ("adaptation", Adaptation),
        ("threshold", ThresholdAdaptation),
        ("intrinsic", Intrinsic),
        ("core", Core),
        ("motor", MotorVoltage),
        ("all", CoreAndMotor),
    ] {
        let copy = recipient.diagnostic_cell_fork(donor, part)?;
        if !copy.network().synapses().eq(recipient.network().synapses()) {
            return Err("cell transfer changed a contact".into());
        }
        let mut states = Vec::new();
        for cell in copy.network().neurons() {
            if !matches!(
                cell.role(),
                Some(NeuronRole::Processing | NeuronRole::Motor)
            ) {
                if Some(cell) != recipient.network().neuron(cell.id()) {
                    return Err("changed visual or feedback cell".into());
                }
                continue;
            }
            let v = cell.numerical_state();
            if v.last_update.0 != copy.next_observation_us() - 1 {
                return Err("different time at transfer".into());
            }
            states.push((
                cell.id().0,
                [
                    v.membrane_potential,
                    v.burst_drive,
                    v.adaptation_drive,
                    v.rebound_drive,
                    v.threshold_adaptation,
                ]
                .map(f32::to_bits),
            ));
        }
        values.insert(
            name.to_owned(),
            json!({"trials":panel(&copy,pictures)?,"states":states}),
        );
    }
    Ok(Value::Object(values))
}

fn pair(a: &Model, b: &Model, pictures: &[Frame]) -> Result<Value> {
    let before_a = a.diagnostic_fork()?;
    let before_b = b.diagnostic_fork()?;
    let mut result = json!({});
    result["frozen"] = probes(a, b, pictures)?;
    result["reset"] = probes(b, a, pictures)?;
    if !a.same_replay_state(&before_a) || !b.same_replay_state(&before_b) {
        return Err("parent changed on transfer".into());
    }
    Ok(result)
}

pub(super) fn observe(a: &Model, b: &Model, pictures: &[Frame]) -> Result<Value> {
    let mut result = json!({});
    result["observed"] = pair(a, b, pictures)?;
    result["fresh"] = pair(&fresh_copy(a)?.0, &fresh_copy(b)?.0, pictures)?;
    Ok(result)
}
