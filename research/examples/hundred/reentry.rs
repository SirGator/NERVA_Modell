// H135. Included by both private builds. All ports and all pixels follow
// the same rule. No task, region of interest or label is passed here.
use super::{Frame, N, Neuron, P, Result, SimTime, V, neuron};
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};

const WIDTH: usize = 1280;
const HEIGHT: usize = 800;
const D: usize = 1024;
pub const CONTACTS: usize = P * (D + 1 + 8);

#[derive(Serialize, Deserialize)]
pub struct Field {
    last: Vec<u8>,
    weights: Vec<Vec<u8>>,
    cells: Vec<Neuron>,
}

fn patterns(last: &[u8], now: &[u8], width: usize) -> [bool; D] {
    let mut active = [false; D];
    if last.is_empty() {
        return active;
    }
    assert_eq!(last.len(), now.len());
    let stride = width + 2;
    let mut fields = vec![[0u16; 2]; (last.len() / width + 2) * stride];
    for (i, (&a, &b)) in last.iter().zip(now).enumerate() {
        if a.abs_diff(b) < 72 {
            continue;
        }
        let sign = usize::from(a > b);
        let corner = (i / width) * stride + i % width;
        for bit in 0..9 {
            fields[corner + (2 - bit / 3) * stride + (2 - bit % 3)][sign] |= 1 << bit;
        }
    }
    for line in fields.chunks_exact(stride).skip(1).take(now.len() / width) {
        for &[on, off] in &line[1..=width] {
            active[on as usize] = true;
            active[512 + off as usize] = true;
        }
    }
    active[0] = false;
    active[512] = false;
    active
}

impl Field {
    pub fn new() -> Result<Self> {
        Ok(Self {
            last: Vec::new(),
            weights: vec![vec![0; D]; P],
            cells: (0..P)
                .map(|p| neuron(N + V + 2 * P + p))
                .collect::<Result<_>>()?,
        })
    }

    pub fn valid(&self) -> bool {
        self.last.len() == WIDTH * HEIGHT
            && self.last.iter().all(|&v| v <= 153)
            && self.weights.len() == P
            && self.cells.len() == P
            && self
                .weights
                .iter()
                .all(|w| w.len() == D && w.iter().all(|&x| x <= 4))
    }

    pub fn sample(&mut self, frame: &Frame) -> Result<[bool; D]> {
        if frame.rgb().iter().any(|&v| v > 51) {
            return Err("unattenuated screen".into());
        }
        let now: Vec<u8> = frame
            .rgb()
            .chunks_exact(3)
            .map(|c| c[0] + c[1] + c[2])
            .collect();
        let x = patterns(&self.last, &now, WIDTH);
        self.last = now;
        Ok(x)
    }

    pub fn integrate(
        &mut self,
        x: &[bool; D],
        copy: &[bool; P],
        at: SimTime,
        learn: bool,
        coupled: bool,
    ) -> Result<([bool; P], Value)> {
        let active: Vec<usize> = (0..D).filter(|&j| x[j]).collect();
        let mut drive = [0i32; P];
        let mut fired = [false; P];
        let (mut up, mut down, mut formed, mut removed, mut contacts) = (0, 0, 0, 0, 0);
        for i in 0..P {
            let w = &mut self.weights[i];
            let mut size = w.iter().filter(|&&v| v > 0).count() as i32;
            let excitation = 32 * active.iter().filter(|&&j| w[j] > 0).count() as i32;
            let inhibition = 16 * size + 15 * active.len() as i32;
            drive[i] = excitation - inhibition;
            // Each neuron receives its entire volley once per 320 ms. Center
            // threshold between adjacent integer levels. Even a maximal
            // preceding negative volley decays below half a step in 16 tau.
            let pos = (excitation as f32 + 0.5) * 0.125;
            let neg = inhibition as f32 * 0.125;
            fired[i] = self.cells[i]
                .integrate_input_with_components(at, pos - neg, pos + neg, neg)?
                .is_some();
            if fired[i] != (drive[i] >= 8) {
                return Err("unexpected residual or invalid local state".into());
            }
            // Only a spike from the existing physical feedback cell opens
            // plasticity here. Read the old synapses before publishing changes.
            if learn && copy[i] {
                for (strength, &pre) in w.iter_mut().zip(x) {
                    if pre && *strength < 4 {
                        up += 1;
                        if *strength == 0 {
                            formed += 1;
                            size += 1;
                        }
                        *strength += 1;
                    } else if !pre && *strength > 0 {
                        down += 1;
                        *strength -= 1;
                        if *strength == 0 {
                            removed += 1;
                            size -= 1;
                        }
                    }
                }
            }
            contacts += size;
        }
        let ports: Vec<_> = (0..P).filter(|&i| fired[i]).collect();
        Ok((
            fired,
            json!({"active":active, "drive":drive, "fired":ports, "coupled":coupled,
            "up":up, "down":down, "formed":formed, "removed":removed, "contacts":contacts}),
        ))
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn raster_reference_and_translation() {
        let (h, w) = (31, 29);
        let input: Vec<u8> = (0..w * h)
            .map(|i| (super::super::mix(i as u64) % 154) as u8)
            .collect();
        let mut want = [false; D];
        for i in 0..h * w {
            let mut code = [0; 2];
            for bit in 0..9 {
                let x = i % w + bit % 3;
                let y = i / w + bit / 3;
                if x == 0 || y == 0 || x > w || y > h {
                    continue;
                }
                let v = input[(y - 1) * w + x - 1];
                if v >= 149 {
                    code[0] |= 1 << bit;
                }
                if v <= 5 {
                    code[1] |= 1 << bit;
                }
            }
            if code[0] != 0 {
                want[code[0]] = true;
            }
            if code[1] != 0 {
                want[512 + code[1]] = true;
            }
        }
        assert_eq!(want, patterns(&vec![77; h * w], &input, w));
        let blank = vec![0; h * w];
        let mut a = blank.clone();
        a[300..306].fill(72);
        let first = patterns(&blank, &a, w);
        a.rotate_right(3 * w + 1);
        assert_eq!(first, patterns(&blank, &a, w));
    }

    #[test]
    fn no_recall_before_learning_and_no_updates_in_hold() -> Result<()> {
        let mut f = Field::new()?;
        let mut x = [false; D];
        x[1..9].fill(true);
        let mut own = [false; P];
        own[11] = true;
        let (hits, a) = f.integrate(&x, &own, SimTime(10_000), true, true)?;
        assert_eq!(hits, [false; P]);
        assert_eq!(a["formed"], 8);
        let (hits, b) = f.integrate(&x, &[false; P], SimTime(330_000), true, false)?;
        assert_eq!(hits, own);
        assert_eq!(b["up"], 0);
        x[1] = false;
        let (hits, c) = f.integrate(&x, &own, SimTime(650_000), false, true)?;
        assert_eq!(hits, [false; P]);
        assert_eq!(c["contacts"], 8);
        assert_eq!(c["down"], 0);
        Ok(())
    }
}
