import Counting
/-! S5c for files. A file is a bit string whose length is a multiple of `w` (`w = 8`: whole bytes).
The method is defined, and assumed lossless, on files only. `Counting.lean` is unchanged. -/
namespace Counting

theorem s5c_words (w : Nat) (f : List Bool → List Bool)
    (hw : ∀ x, w ∣ x.length → w ∣ (f x).length)
    (hf : ∀ x y, w ∣ x.length → w ∣ y.length → f x = f y → x = y)
    (h : ∃ x, w ∣ x.length ∧ (f x).length < x.length) :
    ∃ y, w ∣ y.length ∧ y.length < (f y).length := by
  -- continue the method with the identity on strings that are no files
  let F : List Bool → List Bool := fun x => if w ∣ x.length then f x else x
  have pos : ∀ x, w ∣ x.length → F x = f x := fun x hx => if_pos hx
  have neg : ∀ x, ¬ w ∣ x.length → F x = x := fun x hx => if_neg hx
  have inj : ∀ x y, F x = F y → x = y := by
    intro x y e
    by_cases hx : w ∣ x.length <;> by_cases hy : w ∣ y.length
    · rw [pos x hx, pos y hy] at e; exact hf x y hx hy e
    · rw [pos x hx, neg y hy] at e; exact absurd (e ▸ hw x hx) hy
    · rw [neg x hx, pos y hy] at e; exact absurd (e ▸ hw y hy) hx
    · rw [neg x hx, neg y hy] at e; exact e
  obtain ⟨x, hx, hs⟩ := h
  obtain ⟨y, hy⟩ := s5c F inj ⟨x, by rw [pos x hx]; exact hs⟩
  by_cases d : w ∣ y.length
  · exact ⟨y, d, by rw [pos y d] at hy; exact hy⟩
  · rw [neg y d] at hy; exact absurd hy (Nat.lt_irrefl _)

/-- Files as sequences of whole bytes. -/
theorem s5c_bytes (f : List Bool → List Bool)
    (hw : ∀ x, 8 ∣ x.length → 8 ∣ (f x).length)
    (hf : ∀ x y, 8 ∣ x.length → 8 ∣ y.length → f x = f y → x = y)
    (h : ∃ x, 8 ∣ x.length ∧ (f x).length < x.length) :
    ∃ y, 8 ∣ y.length ∧ y.length < (f y).length := s5c_words 8 f hw hf h

/-- Without losslessness it is false: the method that empties every file. -/
theorem bytes_need_lossless : ∃ f : List Bool → List Bool, (∀ x, 8 ∣ x.length → 8 ∣ (f x).length) ∧
    (∃ x, 8 ∣ x.length ∧ (f x).length < x.length) ∧ ¬ ∃ y, 8 ∣ y.length ∧ y.length < (f y).length :=
  ⟨fun _ => [], fun _ _ => ⟨0, rfl⟩, ⟨List.replicate 8 false, ⟨1, rfl⟩, by decide⟩,
    fun ⟨_, _, h⟩ => Nat.not_lt_zero _ h⟩

end Counting
#print axioms Counting.s5c_words
#print axioms Counting.s5c_bytes
#print axioms Counting.bytes_need_lossless
