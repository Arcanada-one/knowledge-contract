import Lean
import Counting
import Bytes
/-! Looks at every constant of the two proof modules, listed by `#print axioms` or not.
Refuses a declared axiom and any axiom outside the three standard ones (`sorryAx` and the
axiom made by `native_decide` are outside). -/
open Lean Elab Command

run_cmd do
  let env ← getEnv
  let allowed : List Name := [``propext, ``Classical.choice, ``Quot.sound]
  let mut seen := 0
  let mut bad : Array String := #[]
  for (name, info) in env.constants.toList do
    let some idx := env.getModuleIdxFor? name | continue
    let module := env.header.moduleNames[idx.toNat]!
    unless module == `Counting || module == `Bytes do continue
    seen := seen + 1
    if info matches .axiomInfo _ then
      bad := bad.push s!"declared axiom {name}"
    for used in (← liftCoreM <| collectAxioms name) do
      unless allowed.contains used do
        bad := bad.push s!"{name} uses {used}"
  if seen < 40 then
    throwError "AUDIT: only {seen} constants seen"
  unless bad.isEmpty do
    throwError "AUDIT REFUSED: {bad.toList}"
  logInfo m!"AUDIT OK: {seen} constants"
