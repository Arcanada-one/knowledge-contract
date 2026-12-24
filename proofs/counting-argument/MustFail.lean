import Counting
open Counting
set_option exponentiation.threshold 5000
/- DELIBERATELY FALSE variants. Every theorem below MUST be rejected.
   The counterexample (a proof that the variant is false) is named in Counting.lean. -/

-- F1: a bound that is one too small. Counterexample: `s5b_sharper_false`.
theorem F1 (B d : Nat) (f : List Bool → List Bool) (hf : InjOnLen B f) :
    countShort B d f ≤ 2^(d+1) - 2 := by
  have := s5b_count B d f hf; omega

-- F2: counting without injectivity. Counterexample: `need_injective`.
theorem F2 (B d : Nat) (f : List Bool → List Bool) : countShort B d f ≤ 2^(d+1) - 1 :=
  s5b_count B d f (by assumption)

-- F3: S5c without injectivity. Counterexample: `s5c_need_injective`.
theorem F3 (f : List Bool → List Bool) (h : ∃ x, (f x).length < x.length) :
    ∃ y, y.length < (f y).length := s5c f (by assumption) h

-- F4: S5c with injectivity on one length only. Counterexample: `s5c_need_all_strings`.
theorem F4 (f : List Bool → List Bool) (hf : InjOnLen 1 f) (h : ∃ x, (f x).length < x.length) :
    ∃ y, y.length < (f y).length := s5c f hf h

-- F5: S5a with `≤` in place of `<`. Counterexample: `s5a_le_false`.
theorem F5 (B : Nat) :
    ¬ ∃ f : List Bool → List Bool, InjOnLen B f ∧ ∀ x, x.length = B → (f x).length ≤ B :=
  s5a B

-- F6: a share below 10^-1156. Refuted by `s5d_share_above`.
theorem F6 : (2^257 - 1) * 10^1156 < 2^4096 := by decide
