/-
Counting argument for lossless compression (S5a-S5d). Plain Lean 4, no Mathlib.
A bit string is `List Bool`. See STATEMENTS.md and CORRESPONDENCE.md.
Written by one author; NOT yet reviewed against a paper text by a second role.
-/
set_option exponentiation.threshold 5000

namespace Counting

/-- `f` is injective on the bit strings of length `B`. -/
def InjOnLen (B : Nat) (f : List Bool → List Bool) : Prop :=
  ∀ x y, x.length = B → y.length = B → f x = f y → x = y

/-- All bit strings of length `n`. -/
def allLen : Nat → List (List Bool)
  | 0 => [[]]
  | n+1 => (allLen n).map (List.cons false) ++ (allLen n).map (List.cons true)

/-- All bit strings of length at most `d`. -/
def upTo : Nat → List (List Bool)
  | 0 => allLen 0
  | d+1 => upTo d ++ allLen (d+1)

theorem mem_allLen (n : Nat) (x : List Bool) : x ∈ allLen n ↔ x.length = n := by
  induction n generalizing x with
  | zero => simp [allLen]
  | succ n ih =>
    cases x with
    | nil => simp [allLen]
    | cons b t => cases b <;> simp [allLen, ih]

theorem length_allLen (n : Nat) : (allLen n).length = 2^n := by
  induction n with
  | zero => rfl
  | succ n ih => simp [allLen, ih, Nat.pow_succ]; omega

theorem mem_upTo (d : Nat) (x : List Bool) : x ∈ upTo d ↔ x.length ≤ d := by
  induction d with
  | zero => simp [upTo, allLen]
  | succ d ih => simp [upTo, ih, mem_allLen]; omega

theorem length_upTo (d : Nat) : (upTo d).length = 2^(d+1) - 1 := by
  induction d with
  | zero => rfl
  | succ d ih =>
    have h1 : 0 < 2^(d+1) := Nat.two_pow_pos _
    have h2 : 2^(d+1+1) = 2 * 2^(d+1) := by rw [Nat.pow_succ]; omega
    simp [upTo, ih, length_allLen]; omega

/-- Pigeonhole: a duplicate-free list inside `m` is not longer than `m`. -/
theorem nodup_length_le {α : Type} [BEq α] [LawfulBEq α] (l m : List α)
    (hn : l.Nodup) (hs : ∀ x ∈ l, x ∈ m) : l.length ≤ m.length := by
  induction l generalizing m with
  | nil => simp
  | cons a t ih =>
    have ⟨ha, ht⟩ := List.nodup_cons.mp hn
    have ham : a ∈ m := hs a (by simp)
    have hsub : ∀ x ∈ t, x ∈ m.erase a := by
      intro x hx
      have hne : x ≠ a := fun e => ha (e ▸ hx)
      exact (List.mem_erase_of_ne hne).mpr (hs x (by simp [hx]))
    have := ih (m.erase a) ht hsub
    have hlen := List.length_erase_of_mem ham
    have hpos : 0 < m.length := List.length_pos_of_mem ham
    simp; omega

theorem nodup_map_on {α β : Type} (f : α → β) (l : List α) (hn : l.Nodup)
    (hf : ∀ x ∈ l, ∀ y ∈ l, f x = f y → x = y) : (l.map f).Nodup := by
  induction l with
  | nil => simp
  | cons a t ih =>
    have ⟨ha, ht⟩ := List.nodup_cons.mp hn
    rw [List.map_cons, List.nodup_cons]
    refine ⟨?_, ih ht (fun x hx y hy => hf x (by simp [hx]) y (by simp [hy]))⟩
    intro h
    obtain ⟨y, hy, e⟩ := List.mem_map.mp h
    have : y = a := hf y (by simp [hy]) a (by simp) e
    exact ha (this ▸ hy)

/-- The core: an injective image of a duplicate-free list inside `m`. -/
theorem inj_length_le (f : List Bool → List Bool) (l m : List (List Bool)) (hn : l.Nodup)
    (hf : ∀ x ∈ l, ∀ y ∈ l, f x = f y → x = y) (hm : ∀ x ∈ l, f x ∈ m) :
    l.length ≤ m.length := by
  have h := nodup_length_le (l.map f) m (nodup_map_on f l hn hf) (by
    intro z hz
    obtain ⟨x, hx, e⟩ := List.mem_map.mp hz
    exact e ▸ hm x hx)
  simpa using h

theorem nodup_allLen (n : Nat) : (allLen n).Nodup := by
  induction n with
  | zero => simp [allLen]
  | succ n ih =>
    have h : ∀ b : Bool, ((allLen n).map (List.cons b)).Nodup := fun b =>
      nodup_map_on _ _ ih (fun x _ y _ e => (List.cons.inj e).2)
    rw [allLen, List.nodup_append]
    refine ⟨h false, h true, ?_⟩
    intro a ha b hb e
    obtain ⟨x, _, ex⟩ := List.mem_map.mp ha
    obtain ⟨y, _, ey⟩ := List.mem_map.mp hb
    rw [← ex, ← ey] at e
    exact Bool.noConfusion (List.cons.inj e).1

/-! ## S5b -/

theorem s5b (B d : Nat) (f : List Bool → List Bool) (hf : InjOnLen B f)
    (l : List (List Bool)) (hn : l.Nodup)
    (hl : ∀ x ∈ l, x.length = B ∧ (f x).length ≤ d) : l.length ≤ 2^(d+1) - 1 := by
  rw [← length_upTo d]
  exact inj_length_le f l (upTo d) hn
    (fun x hx y hy e => hf x y (hl x hx).1 (hl y hy).1 e)
    (fun x hx => (mem_upTo d _).mpr (hl x hx).2)

/-- The number of strings of length `B` whose image has at most `d` bits. -/
def countShort (B d : Nat) (f : List Bool → List Bool) : Nat :=
  ((allLen B).filter (fun x => decide ((f x).length ≤ d))).length

theorem s5b_count (B d : Nat) (f : List Bool → List Bool) (hf : InjOnLen B f) :
    countShort B d f ≤ 2^(d+1) - 1 := by
  apply s5b B d f hf
  · exact (nodup_allLen B).filter _
  · intro x hx
    have h := List.mem_filter.mp hx
    exact ⟨(mem_allLen B x).mp h.1, of_decide_eq_true h.2⟩

/-! ## S5a (for every `B`; `B ≥ 1` is not needed) -/

theorem s5a (B : Nat) :
    ¬ ∃ f : List Bool → List Bool, InjOnLen B f ∧ ∀ x, x.length = B → (f x).length < B := by
  intro ⟨f, hf, hs⟩
  cases B with
  | zero => exact Nat.not_lt_zero _ (hs [] rfl)
  | succ d =>
    have h := s5b (d+1) d f hf (allLen (d+1)) (nodup_allLen _) (fun x hx => by
      have hx' := (mem_allLen _ x).mp hx
      exact ⟨hx', Nat.le_of_lt_succ (hs x hx')⟩)
    rw [length_allLen] at h
    have : 0 < 2^(d+1) := Nat.two_pow_pos _
    omega

/-- The form asked for in the task. -/
theorem s5a_task (B : Nat) (_ : 1 ≤ B) :
    ¬ ∃ f : List Bool → List Bool, InjOnLen B f ∧ ∀ x, x.length = B → (f x).length < B :=
  s5a B

/-! ## S5c -/

theorem s5c (f : List Bool → List Bool) (hf : ∀ x y, f x = f y → x = y)
    (h : ∃ x, (f x).length < x.length) : ∃ y, y.length < (f y).length := by
  obtain ⟨x, hx⟩ := h
  apply Classical.byContradiction
  intro hno
  have hle : ∀ y, (f y).length ≤ y.length := fun y =>
    Nat.le_of_not_lt (fun hlt => hno ⟨y, hlt⟩)
  -- `x` together with all strings of length ≤ |f x| is mapped into the latter.
  have nd : ∀ d, (upTo d).Nodup := by
    intro d
    induction d with
    | zero => exact nodup_allLen 0
    | succ d ih =>
      rw [upTo, List.nodup_append]
      refine ⟨ih, nodup_allLen _, ?_⟩
      intro a ha b hb e
      have h1 := (mem_upTo d a).mp ha
      have h2 := (mem_allLen _ b).mp hb
      rw [e] at h1; omega
  have hxn : x ∉ upTo (f x).length := by
    intro hm; have := (mem_upTo _ x).mp hm; omega
  have := inj_length_le f (x :: upTo (f x).length) (upTo (f x).length)
    (List.nodup_cons.mpr ⟨hxn, nd _⟩) (fun a _ b _ e => hf a b e) (by
      intro a ha
      apply (mem_upTo _ _).mpr
      rcases List.mem_cons.mp ha with e | hm
      · rw [e]; exact Nat.le_refl _
      · exact Nat.le_trans (hle a) ((mem_upTo _ a).mp hm))
  simp at this
  omega

/-! ## S5d -/

/-- At most `2^257 - 1` of the 4096-bit strings have a descriptor of at most 256 bits. -/
theorem s5d (f : List Bool → List Bool) (hf : InjOnLen 4096 f) :
    countShort 4096 256 f ≤ 2^257 - 1 := s5b_count 4096 256 f hf

theorem s5d_total : (allLen 4096).length = 2^4096 := length_allLen 4096

theorem s5d_share_below : (2^257 - 1) * 10^1155 < 2^4096 := by decide
theorem s5d_share_above : 2^4096 < (2^257 - 1) * 10^1156 := by decide
theorem s5d_share_sharp :
    22 * 2^4096 < (2^257 - 1) * 10^1157 ∧ (2^257 - 1) * 10^1157 < 23 * 2^4096 := by decide

/-- The share statement for an arbitrary injective method, in integers. -/
theorem s5d_share (f : List Bool → List Bool) (hf : InjOnLen 4096 f) :
    countShort 4096 256 f * 10^1155 < (allLen 4096).length := by
  rw [s5d_total]
  exact Nat.lt_of_le_of_lt (Nat.mul_le_mul_right _ (s5d f hf)) s5d_share_below

/-! ## Necessity of the hypotheses -/

/-- S5a, S5b: without injectivity a constant method shortens every file. -/
theorem need_injective :
    (∀ x : List Bool, x.length = 1 → ((fun _ => ([] : List Bool)) x).length < 1) ∧
    ¬ countShort 1 0 (fun _ => []) ≤ 2^(0+1) - 1 := by
  exact ⟨fun _ _ => Nat.zero_lt_one, by decide⟩

/-- S5b: without `Nodup` the list may repeat one string. -/
theorem need_nodup : ∃ (f : List Bool → List Bool) (l : List (List Bool)),
    InjOnLen 0 f ∧ (∀ x ∈ l, x.length = 0 ∧ (f x).length ≤ 0) ∧ ¬ l.length ≤ 2^(0+1) - 1 :=
  ⟨id, [[], []], fun _ _ _ _ e => e, by simp, by decide⟩

/-- S5b: without the bound on the image length. -/
theorem need_short_images : ∃ (l : List (List Bool)),
    l.Nodup ∧ (∀ x ∈ l, x.length = 1) ∧ InjOnLen 1 id ∧ ¬ l.length ≤ 2^(0+1) - 1 :=
  ⟨allLen 1, nodup_allLen 1, fun x hx => (mem_allLen 1 x).mp hx, fun _ _ _ _ e => e, by decide⟩

/-- S5c: without injectivity. -/
theorem s5c_need_injective : ∃ f : List Bool → List Bool,
    (∃ x, (f x).length < x.length) ∧ ¬ ∃ y, y.length < (f y).length :=
  ⟨fun _ => [], ⟨[true], by decide⟩, fun ⟨_, h⟩ => Nat.not_lt_zero _ h⟩

/-- S5c: without a shortened string. -/
theorem s5c_need_shortened : ∃ f : List Bool → List Bool,
    (∀ x y, f x = f y → x = y) ∧ ¬ ∃ y, y.length < (f y).length :=
  ⟨id, fun _ _ e => e, fun ⟨_, h⟩ => Nat.lt_irrefl _ h⟩

/-- S5c: injectivity on one length only is not enough: shorten one file, lengthen none. -/
theorem s5c_need_all_strings : ∃ f : List Bool → List Bool, InjOnLen 1 f ∧
    (∃ x, x.length = 1 ∧ (f x).length < x.length) ∧ ∀ y, y.length = 1 → ¬ y.length < (f y).length := by
  let f : List Bool → List Bool := fun x => if x = [false] then [] else x
  have one : ∀ x : List Bool, x.length = 1 → x = [false] ∨ x = [true] := by
    intro x hx
    have := (mem_allLen 1 x).mpr hx
    simpa [allLen] using this
  refine ⟨f, ?_, ⟨[false], rfl, by decide⟩, ?_⟩
  · intro x y hx hy e
    rcases one x hx with rfl | rfl <;> rcases one y hy with rfl | rfl <;> simp [f] at e ⊢
  · intro y hy
    rcases one y hy with rfl | rfl <;> decide

/-! ## The bound of S5b is reached -/

theorem s5b_tight (B d : Nat) (h : d + 1 ≤ B) :
    ∃ f : List Bool → List Bool, InjOnLen B f ∧ countShort B d f = 2^(d+1) - 1 := by
  have hB : 2^(d+1) ≤ 2^B := Nat.pow_le_pow_right (by decide) h
  have hpos : 0 < 2^(d+1) := Nat.two_pow_pos _
  have hlen : (upTo d).length < (allLen B).length := by
    rw [length_upTo, length_allLen]; omega
  -- the i-th string of length B gets the i-th short string, the rest get a long one
  let f : List Bool → List Bool := fun x =>
    match (upTo d)[(allLen B).idxOf x]? with
    | some s => s
    | none => List.replicate (d+1) true ++ x
  have fshort : ∀ x i, (allLen B).idxOf x = i → (hi : i < (upTo d).length) → f x = (upTo d)[i] := by
    intro x i e hi
    simp only [f, e, List.getElem?_eq_getElem hi]
  have flong : ∀ x, (upTo d).length ≤ (allLen B).idxOf x → f x = List.replicate (d+1) true ++ x := by
    intro x hi
    simp only [f, List.getElem?_eq_none hi]
  have long : ∀ x, (upTo d).length ≤ (allLen B).idxOf x → ¬ (f x).length ≤ d := by
    intro x hi; rw [flong x hi]; simp; omega
  have short : ∀ x, (allLen B).idxOf x < (upTo d).length → (f x).length ≤ d := by
    intro x hi; rw [fshort x _ rfl hi]; exact (mem_upTo d _).mp (List.getElem_mem hi)
  have ndU : (upTo d).Nodup := by
    clear hlen fshort flong long short f h hB hpos
    induction d with
    | zero => exact nodup_allLen 0
    | succ d ih =>
      rw [upTo, List.nodup_append]
      refine ⟨ih, nodup_allLen _, ?_⟩
      intro a ha b hb e
      have h1 := (mem_upTo d a).mp ha
      have h2 := (mem_allLen _ b).mp hb
      rw [e] at h1; omega
  have inj : InjOnLen B f := by
    intro x y hx hy e
    have mx := (mem_allLen B x).mpr hx
    have my := (mem_allLen B y).mpr hy
    by_cases cx : (allLen B).idxOf x < (upTo d).length
    · by_cases cy : (allLen B).idxOf y < (upTo d).length
      · rw [fshort x _ rfl cx, fshort y _ rfl cy] at e
        have i : (allLen B).idxOf x = (allLen B).idxOf y := by
          have a := ndU.idxOf_getElem _ cx
          have b := ndU.idxOf_getElem _ cy
          rw [e] at a; exact a.symm.trans b
        have gx := List.getElem_idxOf (List.idxOf_lt_length_of_mem mx)
        have gy := List.getElem_idxOf (List.idxOf_lt_length_of_mem my)
        rw [← gx, ← gy]; simp only [i]
      · exact absurd (e ▸ short x cx) (long y (Nat.le_of_not_lt cy))
    · by_cases cy : (allLen B).idxOf y < (upTo d).length
      · exact absurd (e.symm ▸ short y cy) (long x (Nat.le_of_not_lt cx))
      · rw [flong x (Nat.le_of_not_lt cx), flong y (Nat.le_of_not_lt cy)] at e
        exact List.append_cancel_left e
  refine ⟨f, inj, Nat.le_antisymm (s5b_count B d f inj) ?_⟩
  -- the first `2^(d+1) - 1` strings of length B are all short
  rw [← length_upTo d]
  have key : ((allLen B).take (upTo d).length).length = (upTo d).length := by
    rw [List.length_take]; omega
  rw [← key]
  refine nodup_length_le _ _ ((nodup_allLen B).sublist (List.take_sublist _ _)) ?_
  intro x hx
  obtain ⟨i, hi, e⟩ := List.mem_iff_getElem.mp hx
  have hi' : i < (upTo d).length := by rw [key] at hi; exact hi
  have hiB : i < (allLen B).length := by omega
  rw [List.getElem_take] at e
  have idx : (allLen B).idxOf x = i := by
    rw [← e]; exact (nodup_allLen B).idxOf_getElem i hiB
  exact List.mem_filter.mpr ⟨e ▸ List.getElem_mem hiB,
    decide_eq_true (short x (idx.symm ▸ hi'))⟩

/-- "`≤ B` instead of `< B`" is false: the identity does it. -/
theorem s5a_le_false (B : Nat) :
    ∃ f : List Bool → List Bool, InjOnLen B f ∧ ∀ x, x.length = B → (f x).length ≤ B :=
  ⟨id, fun _ _ _ _ e => e, fun _ h => Nat.le_of_eq h⟩

/-- The bound `2^(d+1) - 2` is false. -/
theorem s5b_sharper_false (B d : Nat) (h : d + 1 ≤ B) :
    ¬ ∀ f, InjOnLen B f → countShort B d f ≤ 2^(d+1) - 2 := by
  intro all
  obtain ⟨f, hf, e⟩ := s5b_tight B d h
  have a := all f hf
  have : 2 ≤ 2^(d+1) := by
    rw [Nat.pow_succ]; have := Nat.two_pow_pos d; omega
  omega

end Counting

#print axioms Counting.s5a
#print axioms Counting.s5a_task
#print axioms Counting.s5b
#print axioms Counting.s5b_count
#print axioms Counting.s5b_tight
#print axioms Counting.s5c
#print axioms Counting.s5d
#print axioms Counting.s5d_total
#print axioms Counting.s5d_share
#print axioms Counting.s5d_share_below
#print axioms Counting.s5d_share_above
#print axioms Counting.s5d_share_sharp
#print axioms Counting.need_injective
#print axioms Counting.need_nodup
#print axioms Counting.need_short_images
#print axioms Counting.s5c_need_injective
#print axioms Counting.s5c_need_shortened
#print axioms Counting.s5c_need_all_strings
#print axioms Counting.s5a_le_false
#print axioms Counting.s5b_sharper_false
