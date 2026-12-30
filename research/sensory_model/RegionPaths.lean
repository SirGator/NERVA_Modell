import Std

/-! Structural claims only. No assumption about rates, thresholds or task accuracy.
    The Python audit checks the graph hypotheses on each recorded session. -/
namespace RegionPaths
variable {V : Type} {E : V → V → Prop}

/-- A directed walk with exactly n edges. -/
inductive Walk (E : V → V → Prop) : V → V → Nat → Prop where
  | start (x : V) : Walk E x x 0
  | step {x y z : V} {n : Nat} : Walk E x y n → E y z → Walk E x z (n+1)

/-- Each step stays in this part or advances by one. Different local tissue
    patterns and unequal part sizes are allowed. -/
theorem ring {H : Nat} {part : V → Nat}
    (inside : ∀ x, part x < H)
    (allowed : ∀ x y, E x y → part y = part x ∨ part y = (part x + 1) % H)
    {x y : V} {n : Nat} (w : Walk E x y n) :
    ∃ b ≤ n, part y = (part x + b) % H := by
  induction w with
  | start => exact ⟨0, Nat.le_refl _, (Nat.mod_eq_of_lt (inside x)).symm⟩
  | @step y z n _ edge ih =>
    obtain ⟨b, hb, eq⟩ := ih
    rcases allowed y z edge with same | next
    · exact ⟨b, Nat.le.step hb, same.trans eq⟩
    · refine ⟨b+1, Nat.succ_le_succ hb, ?_⟩
      rw [next, eq, Nat.mod_add_mod, Nat.add_assoc]

/-- At least H-1 hops from the first to the preceding part of the ring. -/
theorem predecessor {H : Nat} {part : V → Nat}
    (inside : ∀ x, part x < H)
    (allowed : ∀ x y, E x y → part y = part x ∨ part y = (part x + 1) % H)
    {x y : V} {n : Nat} (w : Walk E x y n)
    (first : part x = 0) (last : part y = H - 1) : H - 1 ≤ n := by
  obtain ⟨b, hb, eq⟩ := ring inside allowed w
  rw [first, Nat.zero_add, last] at eq
  rw [eq]
  exact Nat.le_trans (Nat.mod_le b H) hb

theorem endpoints {x y : V} {n : Nat} (w : Walk E x y n) (positive : 0 < n) :
    (∃ z, E x z) ∧ (∃ z, E z y) := by
  induction w with
  | start => omega
  | @step y z n prev edge ih =>
    refine ⟨?_, y, edge⟩
    cases n with
    | zero => cases prev; exact ⟨z, edge⟩
    | succ n => exact (ih (Nat.succ_pos n)).1

def product (a b : List V) := a.flatMap fun x => b.map (fun y => (x,y))

theorem product_length (a b : List V) : (product a b).length = a.length * b.length := by
  induction a with
  | nil => simp [product]
  | cons x xs ih =>
    simp only [product, List.flatMap_cons, List.length_append, List.length_map,
      List.length_cons, Nat.succ_mul] at *
    rw [ih, Nat.add_comm]

/-- A reachable ordered pair requires a source with outgoing contact and a
    destination with incoming contact. This bound allows diagonal pairs. -/
theorem bound (sources targets : List V)
    (outgoing : ∀ x y, E x y → x ∈ sources)
    (incoming : ∀ x y, E x y → y ∈ targets)
    (pairs : List (V × V)) (unique : pairs.Nodup)
    (reachable : ∀ p ∈ pairs, ∃ n, 0 < n ∧ Walk E p.1 p.2 n) :
    pairs.length ≤ sources.length * targets.length := by
  rw [← product_length]
  apply unique.length_le_of_subset
  intro p hp
  obtain ⟨n, pos, w⟩ := reachable p hp
  obtain ⟨⟨a, edgeA⟩, ⟨b, edgeB⟩⟩ := endpoints w pos
  exact List.mem_flatMap.mpr ⟨p.1, outgoing _ _ edgeA,
    List.mem_map.mpr ⟨p.2, incoming _ _ edgeB, rfl⟩⟩

/-- A quota of disjoint sources for each of 105 motors, drawn from 205 cells. -/
theorem motor_quota (slots : Nat) (budget : 105 * slots ≤ 205) : slots ≤ 1 := by
  omega

/-- Under a fixed neighborhood rule, a deleted out-of-range contact cannot
    reappear at its original endpoints. A different indirect route is possible. -/
theorem no_regrowth (edge : Nat → V → V → Prop) (near : V → V → Prop)
    (localGrowth : ∀ t x y, edge (t+1) x y → edge t x y ∨ near x y)
    {x y : V} {t : Nat} (outside : ¬ near x y) (gone : ¬ edge t x y)
    (steps : Nat) : ¬ edge (t+steps) x y := by
  induction steps with
  | zero => exact gone
  | succ k ih =>
    intro h
    exact (localGrowth (t+k) x y h).elim ih outside

end RegionPaths
