import Std

/-! Conditional results for NERVA's simulated lamp task and its regular core.
Check with: lean +leanprover/lean4:v4.36.0 sensory_model/Cerebellum.lean

All four signed vote differences use lamp 0 minus lamp 1 in world 0.
For world 1, negate all four differences first. Times are in microseconds.
These theorems do not assert that a biological wiring pattern is necessary.
-/

namespace NervaLamp

def contrast (d00 d01 d10 d11 : Int) : Int :=
  d00 - d01 - d10 + d11

def passesGaps (a b c d : Int) : Prop :=
  2 ≤ a ∧ b ≤ -2 ∧ c ≤ -2 ∧ 2 ≤ d

theorem necessaryContrast (a b c d : Int)
    (h : passesGaps a b c d) : 8 ≤ contrast a b c d := by
  unfold passesGaps at h
  unfold contrast
  omega

theorem contrastNotSufficient :
    8 ≤ contrast 8 0 0 0 ∧ ¬ passesGaps 8 0 0 0 := by
  unfold passesGaps contrast
  omega

theorem additiveFails (u v x y : Int) :
    ¬ passesGaps (u+x) (u+y) (v+x) (v+y) := by
  unfold passesGaps
  omega

-- At least one integer residual has magnitude >= 2 for any additive fit.
theorem additiveResidual (u v x y a b c d : Int) (h : passesGaps a b c d) :
    2 ≤ a - (u+x) ∨ 2 ≤ (u+y) - b ∨
    2 ≤ (v+x) - c ∨ 2 ≤ d - (v+y) := by
  unfold passesGaps at h
  omega

-- A monotone winner rule with any positive lead cannot recover a tie or a reversal.
theorem wrongOrTie (good bad minimum gap : Nat) (h : good ≤ bad) (hp : 0 < gap) :
    ¬ (minimum ≤ good ∧ bad + gap ≤ good) := by
  omega

-- Before 3300, the only path from the current trigger to the forecast
-- goes through its movement copy, a relay cell and the lamp cell.
theorem deadline (trigger delay copy relay lamp : Nat)
    (toCopy : trigger + delay ≤ copy) (toRelay : copy + 400 ≤ relay)
    (toLamp : relay + 350 ≤ lamp) (inTime : lamp ≤ 3300) :
    trigger + delay ≤ 2550 := by
  omega

theorem lateCopyCannotArrive (trigger copy relay lamp : Nat)
    (toCopy : trigger + 10400 ≤ copy) (toRelay : copy + 400 ≤ relay)
    (toLamp : relay + 350 ≤ lamp) : 3300 < lamp := by
  omega

-- The current layout requires an integral number of cells per layer in each part.
theorem sumDivisible (s : List Nat)
    (h : ∀ n ∈ s, 3 ∣ n) : 3 ∣ s.sum := by
  induction s with
  | nil => simp
  | cons n rest ih =>
    rw [List.sum_cons]
    exact Nat.dvd_add (h n (by simp))
      (ih (fun m hm => h m (by simp [hm])))

theorem noThreeLayers (s : List Nat)
    (h : ∀ n ∈ s, 3 ∣ n) : s.sum ≠ 256 := by
  have hh := sumDivisible s h
  omega

end NervaLamp
