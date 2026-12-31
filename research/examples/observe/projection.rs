use nerva::core::Polarity;
use nerva_qemu::Result;
use nerva_vm::model::Model;
use serde_json::{Value, json};

pub(super) fn statistics(m: &Model) -> Result<Value> {
    let net = m.network();
    let mut contacts = [0usize; 4];
    let mut weights = [0.0f64; 4];
    let mut below = 0;
    for e in net.synapses().filter(|e| e.is_enabled()) {
        let a = e.pre().0;
        let b = e.post().0;
        let w = f64::from(e.weight().get());
        let index = match (a, b) {
            (0..256, 256..512) => {
                below += usize::from(w < 0.01);
                0
            }
            (256..512, 256..512) => {
                let sign = net.neuron(e.pre()).ok_or("missing source")?.polarity();
                if sign == Polarity::Inhibitory { 2 } else { 1 }
            }
            (256..512, 512..617) => 3,
            _ => continue,
        };
        contacts[index] += 1;
        weights[index] += w;
    }
    if contacts[0] != 1024
        || contacts[3] != 105
        || contacts[1] + contacts[2] + 1759 != net.synapse_count()
    {
        return Err("unexpected projection inventory".into());
    }
    Ok(json!({"contacts":contacts,"weights":weights,"visual_below_0_01":below}))
}
