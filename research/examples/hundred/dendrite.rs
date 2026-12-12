//! H149. Per-contact integer statistics for a bounded observational assay.
use super::{GRID, P, Result};
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};

pub const CONTACTS: usize = P * GRID;
const LIMIT: i64 = 256;
const X: i64 = 255;
const Z: i64 = 1024;

#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Memory {
    n: i64,
    sx: Vec<i64>,
    sz: [i64; P],
    sxz: Vec<i64>,
}

impl Memory {
    pub fn new() -> Self {
        Self {
            n: 0,
            sx: vec![0; GRID],
            sz: [0; P],
            sxz: vec![0; CONTACTS],
        }
    }

    pub fn valid(&self, images: u32) -> bool {
        let n = self.n;
        (0..=LIMIT.min(i64::from(images))).contains(&n)
            && self.sx.len() == GRID
            && self.sxz.len() == CONTACTS
            && self.sx.iter().all(|v| (0..=X * n).contains(v))
            && self.sz.iter().all(|v| (0..=Z * n).contains(v))
            && self.sxz.iter().enumerate().all(|(i, &v)| {
                let a = Z * self.sx[i % GRID];
                let b = X * self.sz[i / GRID];
                (0.max(a + b - X * Z * n)..=a.min(b)).contains(&v)
            })
    }

    pub fn sample(&mut self, gray: &[f32], z: [i64; P], learn: bool) -> Result<([u32; P], Value)> {
        if gray.len() != GRID
            || !gray.iter().all(|v| (0.0..=1.0).contains(v))
            || !z.iter().all(|v| (0..=Z).contains(v))
            || (learn && self.n >= LIMIT)
        {
            return Err("invalid dendritic input or full assay".into());
        }
        let x: Vec<_> = gray.iter().map(|v| (v * 255.0) as i64).collect();
        let n = self.n;
        // CheckDendriticCovariance.summe_sicher bounds every partial sum.
        // Each cell reads its own old state. No cross-cell normalization.
        let mut current = [0i64; P];
        for (p, row) in self.sxz.chunks_exact_mut(GRID).enumerate() {
            for ((xz, &sx), &v) in row.iter_mut().zip(&self.sx).zip(&x) {
                current[p] += (n * *xz - sx * self.sz[p]) * (n * v - sx);
                if learn {
                    *xz += v * z[p];
                }
            }
            if learn {
                self.sz[p] += z[p];
            }
        }
        if learn {
            for (sx, v) in self.sx.iter_mut().zip(x) {
                *sx += v;
            }
            self.n += 1;
        }
        let decay = current.map(|v| if v < 0 { 56 } else { 63 });
        Ok((decay, json!({"n": n, "excitation":z, "current":current})))
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn read_before_learning_and_local_signs() -> Result<()> {
        let mut d = Memory::new();
        let (lo, hi) = (vec![0.; GRID], vec![1.; GRID]);
        let mut z = [0; P];
        z[0] = 3;
        assert_eq!(d.sample(&lo, z, true)?.0, [63; P]);
        z[0] = 1;
        z[1] = 4;
        assert_eq!(d.sample(&hi, z, true)?.0, [63; P]);
        let (k, obs) = d.sample(&hi, [0; P], false)?;
        assert_eq!(obs["current"][0], -2 * X * X * GRID as i64);
        assert_eq!(&k[..3], &[56, 63, 63]);
        assert_eq!(&d.sample(&lo, z, false)?.0[..3], &[63, 56, 63]);
        assert!(d.valid(2));
        assert!(!d.valid(1));
        assert_eq!(d.n, 2);
        Ok(())
    }

    #[test]
    fn reject_invalid_or_exhausted_history() {
        let mut d = Memory::new();
        d.sxz[0] = 1;
        assert!(!d.valid(1));
        d.sxz[0] = 0;
        d.n = LIMIT;
        let x = vec![1.; GRID];
        assert!(d.sample(&x, [Z; P], true).is_err());
        assert!(d.sample(&x, [Z + 1; P], false).is_err());
        assert!(d.sample(&x, [Z; P], false).is_ok());
    }
}
