import Std

/-! Identification of a task-by-region interaction. These are mathematical
    controls, not measured effects or a model of the NERVA simulator. -/
namespace RegionEffects

/-- Larger impairment of one resource cannot reduce the cost of a lesion. -/
def IncreasingCost (f : Nat → Nat) : Prop :=
  ∀ x y, x ≤ y → f x ≤ f y

/-- The order of two lesions cannot strictly reverse across tasks when both
    costs are nondecreasing functions of one scalar in this network. -/
theorem no_reversal {v a : Nat → Nat} (hv : IncreasingCost v) (ha : IncreasingCost a)
    (x y : Nat) : ¬ (v x > v y ∧ a x < a y) := by
  intro h
  rcases Nat.le_total x y with hxy | hyx
  · exact (Nat.not_lt_of_ge (hv _ _ hxy)) h.1
  · exact (Nat.not_lt_of_ge (ha _ _ hyx)) h.2

-- Costs for impairment 0, 1, 2, 3 or higher. These are the same in both runs.
def forecast (n : Nat) : Nat :=
  if n ≤ 1 then n else if n = 2 then 9 else 10

def choice (n : Nat) : Nat :=
  if n ≤ 2 then n else 10

/-- The two runs have lesion severities (2,1) and (2,3) respectively.
    Summed costs reverse order. Equal sample counts make the same reversal
    hold for the arithmetic means. Neither individual run can show it. -/
theorem pooled_reversal :
    IncreasingCost forecast ∧ IncreasingCost choice ∧
    forecast 2 + forecast 2 > forecast 1 + forecast 3 ∧
    choice 2 + choice 2 < choice 1 + choice 3 := by
  refine ⟨?_, ?_, by decide, by decide⟩
  · intro x y le
    unfold forecast
    repeat' first | omega | split
  · intro x y le
    unfold choice
    split <;> split <;> omega

end RegionEffects
