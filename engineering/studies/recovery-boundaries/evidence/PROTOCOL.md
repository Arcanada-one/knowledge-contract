# Recovery Boundaries: finite-model experiment protocol

Status: preregistered author experiment; independent review and product conformance NOT_MEASURED.
Date: 2026-12-09. Owner: KC-Brain. Existing programme: H3 and engineering output 5 in [Custodium and Code A](https://github.com/Arcanada-one/knowledge-contract/blob/54f5026e2b3669bd96b1a62b9892adf1177a67a1/roadmap/custodium-code-a/PROGRAMME.md). Native task status/binding remains NOT_MEASURED; these research labels create no task identity.

## Question and finite scope

Which recovery actions are justified by retained evidence after an external-effect response is lost? Test a newly authored deterministic Python reference model with fabricated target states. Distinguish not-dispatched, dispatched-unknown, known-success and known-no-effect. The last state requires closure of all prior attempts against delayed effects. The environment is a model, not an actual service, transport or durable database.

Three target contracts are considered: a non-idempotent effect; same-intent, same-scope idempotency within an explicit retention contract; and authoritative reconciliation. A negative lookup permits retry only when the target also establishes definitive closure against late execution. Current action authorization and current release authorization are separate inputs.

## Frozen inputs and expectations

[scenarios.json](scenarios.json) contains 20 named deterministic scenarios and their expected observation objects. Exact UTF-8 bytes: 2900; SHA-256: `fd3d6cae5983888460dcf9e031b8e61b450a7be779f2f4110069a874119c6173`. The file was authored before first execution and is to be committed/read back before the first runner invocation. The expected cases are developer-authored controls, not protected or independently selected evaluation data.

Cases cover ordinary success, proven pre-dispatch failure, loss before/after effect, indistinguishable histories, a deliberately unsafe duplicate, scoped deduplication, changed intent/scope/retention, positive and weak/definitive negative lookup, redelivery, authorization changes, partial execution, composed restart/reconciliation/revocation, non-authoritative lookup and failure to commit intent before effect. A deliberately unsafe comparator producing two effects is an expected adverse observation, not a successful recovery mechanism.

## Execution and decision rules

Run `python -B run_experiments.py` from the directory of the newly authored files. The runner must record each scenario ID, exact expected and observed values, equality verdict and relevant source/input hashes, and exit nonzero if any expected object differs. Retain the first failed result if one occurs. Correct implementation defects without changing frozen expectations to make the output pass. If an expectation itself is wrong, preserve this protocol and record a separately justified successor before another comparison.

The root controller will inspect code and outcomes and repeat the final command once to bind its own readback to the submitted source. Different source versions and any earlier adverse outcomes remain distinguishable. Twenty cases are neither independent statistical trials nor an estimate of a production failure rate. No latency, cost, LLM savings or general correctness claim follows from their count.

## Interpretation and limits

The model may show that two different target histories give the same local observations and therefore cannot be distinguished without additional evidence. Conditional proofs belong in the study; finite scenarios illustrate and challenge their assumptions. Replay safety is conditional on target key scope, intent binding, retention, authoritative closure and current permissions. Persistent model snapshots are not process-crash or storage-durability tests. No network, real credentials, production effects or paid model experiments are involved.

Keep actual implementation integration, native fault injection, independent semantic review, corpus inclusion and public delivery separate. Publish the exact study and reference files for review through the existing KC-SWE/Agent-Brain owner route. Do not add a competing catalogue, receipt service or acceptance gate.
