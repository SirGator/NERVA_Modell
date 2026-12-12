//! Nearest-neighbour PairStdp on a 10 ms grid, with direct f32 publication.
//! Each target owns four magnitudes and five ages. Polarity stays at the source.
use nerva::{learning::WeightBounds, primitives::Weight};
use std::sync::LazyLock;

const TICK_US: u64 = 10_000;
const TAU_US: f32 = 20_000.;
const PLUS: f32 = 0.0001;
const MINUS: f32 = 0.00012;

// Native 100 ms window: the taper starts at 93.75 ms, so the grid samples
// the full kernel at ages 0..=9 and zero from age 10 onwards.
static RULE: LazyLock<(WeightBounds, [f32; 10])> = LazyLock::new(|| {
    let kernel = std::array::from_fn(|age| (-(age as f32 * TICK_US as f32) / TAU_US).exp());
    (WeightBounds::new(0., 2.).unwrap(), kernel)
});

// Five lanes of five bits. The high bit in each lane is scratch space.
const ONE: u32 = 1 | (1 << 5) | (1 << 10) | (1 << 15) | (1 << 20);
const EXPIRED: u32 = 10 * ONE;

#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Plastic {
    pub weights: [f32; 4],
    ages: u32,
}

impl Plastic {
    pub fn new(weights: [f32; 4]) -> Self {
        assert!(weights.iter().all(|w| (0.0..=2.0).contains(w)));
        Self {
            weights,
            ages: EXPIRED,
        }
    }

    /// State before the next tick. Lanes 0..3 are pre, lane 4 is post.
    /// Age 10 denotes no partner with a nonzero kernel, including at startup.
    pub fn clock(&self) -> u32 {
        self.ages
    }

    pub fn restore_clock(&mut self, clock: u32) {
        assert!(
            clock >> 25 == 0 && (0..5).all(|i| (1..=10).contains(&((clock >> (5 * i)) & 31))),
            "invalid PairStdp clock"
        );
        self.ages = clock;
    }

    /// Call once per tick, including silence. Pass only eligible arrivals
    /// (the native runtime excludes inhibitory sources). Count both changes
    /// if a contact depresses and potentiates in one batch.
    #[inline]
    pub fn step(&mut self, pre: [bool; 4], post: bool) -> (u32, u32, f64) {
        let mut ages = self.ages;
        let mut stats = (0, 0, 0.);
        if post || pre != [false; 4] {
            let (bounds, kernel) = &*RULE;
            let mut publish = |weight: &mut f32, delta: f32| {
                let old = *weight;
                *weight = bounds.apply_delta(Weight::new(old).unwrap(), delta).get();
                stats.0 += u32::from(*weight > old);
                stats.1 += u32::from(*weight < old);
                stats.2 += (f64::from(*weight) - f64::from(old)).abs();
            };
            // LTD sees only the previous post. A coincident post then sees
            // the new arrival at age zero, even if LTD changed its weight.
            let last_post = (ages >> 20) as usize;
            for (i, arrived) in pre.into_iter().enumerate() {
                if arrived {
                    if last_post < 10 {
                        publish(&mut self.weights[i], -MINUS * kernel[last_post]);
                    }
                    ages &= !(31 << (5 * i));
                }
            }
            if post {
                for (i, weight) in self.weights.iter_mut().enumerate() {
                    let age = ((ages >> (5 * i)) & 31) as usize;
                    if age < 10 {
                        publish(weight, PLUS * kernel[age]);
                    }
                }
                ages &= (1 << 20) - 1;
            }
        } else if ages == EXPIRED {
            return stats;
        }
        // Add one in parallel except where age + 6 sets the high bit (age 10).
        self.ages = ages + ONE - (((ages + 6 * ONE) >> 4) & ONE);
        stats
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use nerva::{
        config::{LearningConfig, NeuronConfig},
        core::{Neuron, NeuronId, Polarity, SimTime, Synapse, SynapseId},
        learning::{PairStdp, PlasticityRule},
        math::Position3D,
    };

    #[test]
    fn matches_native_at_each_batch() {
        assert_eq!(size_of::<Plastic>(), 20);
        let mut rule = PairStdp::new(&LearningConfig {
            a_plus: PLUS,
            a_minus: MINUS,
            tau_plus_us: TAU_US,
            tau_minus_us: TAU_US,
            max_weight: 2.,
            ..LearningConfig::default()
        });
        let cell = Neuron::new(
            NeuronId(4),
            Position3D::ORIGIN,
            Polarity::Excitatory,
            None,
            NeuronConfig::default(),
            SimTime::ZERO,
        )
        .unwrap();
        let mut compact = Plastic::new([0., 0.000001, 0.6, 2.]);
        let mut edges: [Synapse; 4] = std::array::from_fn(|i| {
            Synapse::new(
                SynapseId(i as u64),
                NeuronId(i as u64),
                cell.id(),
                Weight::new(compact.weights[i]).unwrap(),
                TICK_US,
                true,
            )
            .unwrap()
        });
        let mut tick = 0;
        let mut check = |pre: [bool; 4], post: bool| {
            tick += 1;
            let time = SimTime(tick * TICK_US);
            let mut expected = (0, 0, 0.);
            let mut count = |before: f32, after: f32| {
                expected.0 += u32::from(after > before);
                expected.1 += u32::from(after < before);
                expected.2 += (f64::from(after) - f64::from(before)).abs();
            };
            for (arrived, edge) in pre.into_iter().zip(&mut edges) {
                if arrived {
                    let old = edge.weight().get();
                    rule.on_pre_arrival(edge, &cell, time);
                    count(old, edge.weight().get());
                }
            }
            if post {
                let before = edges.each_ref().map(|edge| edge.weight().get());
                rule.on_post_spike(&cell, &mut edges, time);
                for (old, edge) in before.into_iter().zip(&edges) {
                    count(old, edge.weight().get());
                }
            }
            assert_eq!(compact.step(pre, post), expected, "tick {tick}");
            assert_eq!(
                compact.weights,
                edges.each_ref().map(|edge| edge.weight().get())
            );
            let clock = compact.clock();
            compact = Plastic::new(compact.weights);
            compact.restore_clock(clock);
        };
        for gap in 0..=12 {
            check([true, true, false, true], true);
            for _ in 0..gap {
                check([false; 4], false);
            }
            check([false, true, true, false], true);
        }
        for bits in 0..32 {
            check(
                std::array::from_fn(|i| bits & (1 << i) != 0),
                bits & 16 != 0,
            );
        }
        for _ in 0..256 {
            check([false; 4], false);
        }
        check([true; 4], false);
        check([false; 4], true);
    }

    #[test]
    #[should_panic(expected = "invalid PairStdp clock")]
    fn rejects_corrupt_lane() {
        Plastic::new([1.; 4]).restore_clock(EXPIRED + (1 << 10));
    }
}
