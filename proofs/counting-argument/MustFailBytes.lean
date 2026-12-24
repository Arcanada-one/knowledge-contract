import Bytes
open Counting
-- Deliberately false: S5c for files without losslessness. Must be refused.
theorem H1 (f : List Bool → List Bool) (hw : ∀ x, 8 ∣ x.length → 8 ∣ (f x).length)
    (h : ∃ x, 8 ∣ x.length ∧ (f x).length < x.length) :
    ∃ y, 8 ∣ y.length ∧ y.length < (f y).length := s5c_bytes f hw (fun _ _ _ _ e => e) h
-- Must be refused: outputs that need not be whole bytes.
theorem H2 (f : List Bool → List Bool) (hf : ∀ x y, 8 ∣ x.length → 8 ∣ y.length → f x = f y → x = y)
    (h : ∃ x, 8 ∣ x.length ∧ (f x).length < x.length) :
    ∃ y, 8 ∣ y.length ∧ y.length < (f y).length := s5c_bytes f (fun _ d => d) hf h
