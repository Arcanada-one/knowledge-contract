---
name: "recovery-boundaries"
title: "Recovery Boundaries: evidence-guided retries after uncertain external effects"
short_title: "Recovery Boundaries"
subtitle: "evidence-guided retries after uncertain external effects"
artifact: "engineering-study"
edition: "1.1"
author: "Pavel Valentov"
license: "CC-BY-4.0"
description: "This study describes a conditional recovery model that admits retries under explicit idempotency guarantees or evidence of no effect with closure of every prior attempt, applies current authority separately to action, lookup and result release, and reports bounded author observations without claiming production validation or independent acceptance."
language: en
status: research-study-with-conditional-proofs-and-bounded-observations
date: 2026-12-09
author_role: KC-Brain
programme_hypothesis: H3
engineering_output: "5: Test counterexamples and recovery"
programme_commit: 54f5026e2b3669bd96b1a62b9892adf1177a67a1
finite_experiment_results: "20 preregistered scenarios and 3 separate post-first-run author controls"
additional_author_controls: "4 separate C642 finite controls, including 2 adverse histories"
production_validation: NOT_MEASURED
independent_validation: NOT_MEASURED
cost: NOT_MEASURED
---

# Recovery Boundaries: evidence-guided retries after uncertain external effects

## Abstract

An external operation can complete while its response is lost. A durable intent record does not reveal whether the operation occurred. We formalize H3 of the Custodium and Code A programme through four recovery states and conditional retry rules for non-idempotent, scoped-idempotent and reconcilable operations. An indistinguishability argument establishes why local timeout evidence cannot guarantee both completion and avoidance of repeated effects for an arbitrary non-idempotent target. Further propositions address a shared durable idempotency namespace, coherent zero-effect evidence with all-attempt closure, and actual-payload redelivery. Closure requires authority for that state-changing operation. A reference model matched 20 preregistered deterministic scenarios, yet three subsequent author controls exposed missing target binding, lookup authorization and success-outcome validation. The retained baseline failed all three controls; the corrected model matched the original 20 and the separate three, with author-team replay. A later non-author source review motivated the temporal, authority and coverage qualifications documented here; it did not replay the experiments. The finite delivery cases exercise result-reference redelivery, leaving the formal actual-payload premise untested. Production outcomes and independent experimental validation remain unmeasured.

## 1. Research question and contribution

H3 asks when recovery may repeat a request, when it must consult the target, and when its answer must remain uncertain. The pinned programme [1] places this question within reusable admitted programs, current permissions and engineering output 5. This manuscript supplies definitions, conditional proofs and falsifiable recovery cases. It does not claim that a particular runtime already implements them.

The contribution is a bounded formalization of recovery within the programme's existing selection, admission and execution pipeline, rather than a claim to have invented reliable RPC or idempotency. RFC 9110 defines idempotency in terms of intended server effects, permits repeated ancillary effects, and conditions automatic retry of non-idempotent requests on additional knowledge [2]. Featonby's AWS account discusses caller-supplied request identifiers, atomic recording with mutations, retention, late requests and parameter mismatch [3]. Birrell and Nelson distinguish a successful return from a failure that leaves the caller unable to tell whether invocation occurred; their call identifiers support correlation and duplicate elimination [4]. These established distinctions motivate the model. The propositions and admission rules below are our stated construction, not guarantees attributed to those sources.

The question is effect-specific: repeating an HTTP request, invoking a handler, recording a log and creating a second paid order are different events. A local journal, an idempotency header or an acknowledgement does not establish cross-service exactly-once execution.

## 2. Objects, observations and assumptions

An **intent** is an immutable tuple

\[
I=(u,p,o,r,v,x,n),
\]

where `u` identifies the initiating principal, `p` the project or tenant, `o` the operation, `r` the fully qualified target and protected resource scope, `v` the admitted program and operation contract version, `x` the canonical parameters, and `n` a fresh logical request identifier. Canonicalization rules belong to the contract. Equal parameters need not mean equal intent: two separately requested identical orders have distinct `n`. Recovery preserves the tuple. A changed caller binding or changed parameters requires validation of a different request, not silent mutation of the original record.

An **attempt** is one mutating dispatch admitted for `I`. Hidden SDK retries, worker retries and middleware retransmissions that can independently invoke the operation count as attempts. A network packet is not necessarily an attempt. A lower layer that repeats mutating invocations outside this accounting violates the model's coverage assumption.

An **effect** is the declared external mutation. For a finite abstraction, `e` is the number of protected logical effects attributable to `I`, saturated at `2+`. This counter excludes explicitly permitted ancillary logging. It must not hide a second order by counting only the final database state. The principal safety objective is `e ≤ 1`. It is conditional on a target in which a single admitted attempt cannot itself create two protected effects. Partial effects require a finer operation model; they are not classified as no-effect.

Execution occurs at the target. An **execution certificate** is evidence, authenticated and correlated under the target contract, that identifies `I` and establishes its terminal outcome. A transport ACK proves only what its protocol says it proves, commonly receipt. A queue acceptance or asynchronous job identifier establishes neither committed success nor definitive no-effect. A stale response for another intent is not a certificate for this one.

Let `h` be the caller's durable observation history, and `W(h)` the executions consistent with it and the declared contracts. The recovery state summarizes knowledge:

| State | Meaning and evidence obligation |
| --- | --- |
| `N`: not-dispatched | Durable evidence establishes that no attempt for `I` escaped the dispatch boundary. |
| `U`: dispatched-unknown | An attempt may have escaped; evidence does not establish a terminal success or definitive no-effect. Both zero and one effect may be possible. |
| `S`: known-success | A matching terminal certificate establishes the declared successful operation outcome. Required result-payload availability is tracked separately. |
| `Z`: known-no-effect | Authoritative evidence establishes zero protected effects and persistent closure of every previous attempt at one coherent point, or establishes terminal zero after all those attempts have been closed. |

These are knowledge states, not target storage states. `S` describes a historical outcome; it does not assert that a created resource still exists. Recorded success without an available required payload does not justify reporting the whole requesting task complete. `Z` is stronger than “not visible now.” A single rejected retry does not establish `Z` if an earlier attempt remains unresolved. Contradictory certificates or evidence of partial completion require explicit escalation and retention of evidence, not selection of the convenient state.

The journal is durable and has one effective recovery decision maker per intent, established by serialization or fencing. Before an attempt can escape, the journal durably records the intent and possible dispatch. A crash between that record and actual transmission may leave a conservative `U` although no action occurred. A local write and a remote action are not assumed atomic. Loss of the journal or an unfenced second dispatcher is outside the safety proof and belongs in implementation testing.

## 3. Target profiles and authority

`NON_IDEMPOTENT` offers no contract suppressing a repeated effect and no authoritative resolution of an uncertain attempt. A retry in `U` is therefore inadmissible. First dispatch from `N`, or another attempt from established `Z`, remains possible.

`IDEMPOTENT` offers an explicit duplicate-effect contract for a key `k` and scope `s`. For this study, safe reuse requires the same `(s,k,I)` binding in one stable, durable deduplication namespace shared by every target instance admitting those attempts, atomic duplicate suppression with the protected mutation, and retention covering every admissible arrival of the outstanding and repeated attempts. Equal adapter identifiers or key text do not establish that shared namespace. Contract expiry must either reject stale attempts or be covered by a justified arrival bound. Checking a client clock before transmission is insufficient if a delayed request can arrive after expiry. This profile concerns protected effects, not automatically a recoverable response; without an outcome certificate, a harmless retry can still leave `U`.

`RECONCILABLE` supplies authorized authoritative lookup correlated to `I` or an unambiguous operation identifier. A positive terminal result can establish `S`. A negative result establishes `Z` only under Proposition 3: zero effects and closure of every earlier attempt must hold at one coherent authoritative point, or all attempts must be closed before a terminal zero read while closure persists. A momentary absence, even from a strongly consistent read, lacks that guarantee. Closure prevents future execution; it does not erase an effect already committed. The profiles are capabilities and can overlap; reconciliation does not imply idempotency.

Authority is a separate predicate. `AllowAction(u,I,t)` gates each new dispatch; `AllowLookup` gates reconciliation; `AllowRelease` gates delivery of stored results. Validation includes current identity, project, operation and resource bindings. Permission failure does not establish that an earlier action failed. A revoked caller can therefore have internal state `S` or `U` while receiving only an authorized refusal or restricted status.

`AllowLookup` authorizes the exact admitted reconciliation operation. Closing or fencing an outstanding attempt changes target control state. When an admitted lookup contract expressly includes that closure as an internal step, its permission must cover the whole composite operation. Observation-only permission can consume proof of already effective closure; it cannot authorize arbitrary cancellation or fencing. If new closure is necessary and that authority is absent, recovery retains `U` until closure is obtained through an admitted, authorized operation. No new service or generic grant is supplied by the recovery rule.

The caller can enforce a current check at its dispatch boundary. Guaranteeing permission at a later target commit additionally requires target enforcement or a declared authorization protocol with suitable revocation semantics. Arbitrary remote revocation cannot be made atomic with execution by a caller-side check. The release predicate is likewise evaluated at the actual release boundary under its declared consistency model.

## 4. Conditional propositions

### Proposition 1: a timeout cannot resolve the effect

For `NON_IDEMPOTENT`, local timeout evidence alone cannot guarantee both eventual effect completion and `e ≤ 1` for every allowed execution.

**Proof.** Consider history `h0`: the caller records possible dispatch, the request is lost before execution, and no response arrives. Consider `h1`: the caller records possible dispatch, the target performs one effect, and the response is lost. The caller observes the same history in both cases. If it retries based only on that history, an allowed continuation of `h1` delivers that retry and performs a second effect. If it never retries and has no reconciliation or other information, `h0` remains without an effect even if the target and network subsequently become available. Waiting longer does not distinguish executions in a model with unbounded message delay or loss. Random choice cannot provide a guarantee for every execution either. Thus neither success nor no-effect follows from timeout alone. ∎

### Proposition 2: scoped idempotency permits a conditional retry

Suppose all attempts retain the same `(s,k,I)` in one stable, durable deduplication namespace shared by all admitting target instances, duplicate suppression is atomic with the protected effect, the contract covers their admission and arrival times, and no other actor bypasses the key. Then any number of admitted retries adds at most one protected effect for `I`.

**Proof.** Initially the key is uncommitted in that shared namespace. The first successful atomic admission records the binding and commits the protected effect. Every other admission sees the recorded binding and contributes no additional protected effect. Concurrent admissions are ordered by the assumed atomic target operation. Durable namespace continuity, retention and stale-request rejection prevent a later admission from treating that binding as absent. Induction over admissions establishes `e ≤ 1`. ∎

The proof says nothing about eventual success, response equality or result delivery. A mismatch, expired scope, lost namespace continuity or unverified retention invalidates its premise; reusing the text of `k` alone is not sufficient. Replacing a target with an empty private deduplication cache, even behind equal facade identifiers, violates the shared durable namespace premise.

### Proposition 3: negative reconciliation needs coherent zero and closure

Let `A` contain every previously admitted attempt for `I`, including queued, running, delayed and implicitly retried attempts. Transition from `U` to `Z` is justified by either of two evidence contracts:

1. One authoritative certificate establishes, at a coherent linearization point `τ`, both zero protected effects from `A` through `τ` and effective closure preventing every member of `A` from acting afterward.
2. Every member of `A` is closed or fenced first; an authoritative terminal zero-effect read is then performed with all those closures still effective.

In both cases closure must persist through all subsequent admissible arrivals of the covered attempts. The evidence must concern the same intent, authoritative target history and complete set `A`. Zero means absence of the declared protected effects throughout that history, including any effects later deleted or compensated; current resource absence cannot establish historical zero. An earlier zero read combined with later closure is insufficient.

**Proof.** In the first case, zero through `τ` excludes prior effects and closure excludes later effects from `A`. In the second, the read occurs after every attempt in `A` is closed, so its authoritative zero covers effects before and during closure; persistent closure excludes any afterward. Thus every execution in `W(h)` has zero effects attributable to `A` and no continuation by `A` can change that fact. For the insufficient ordering, an allowed execution reads zero at `t0`, commits an effect from an outstanding attempt at `t1`, fences that attempt at `t2`, and dispatches a fresh attempt after a false `Z` at `t3`. The final effect count can be two. Closure at `t2` does not retroactively validate zero at `t0`. ∎

A cancellation result reporting an already committed effect cannot establish `Z`. Failure to close any earlier attempt also retains `U` unless other terminal evidence resolves the outcome. Herlihy and Wing's linearizability condition provides the general interpretation of an operation taking effect at a point within its invocation/response interval while respecting real-time precedence [5]. The specific zero-and-closure certificate and the two sufficient recovery constructions here are our conditions; the cited paper does not establish a target's compliance with them.

### Proposition 4: result redelivery need not repeat execution

If `S` and its actual result payload are durably recorded and available, and the delivery path contains no mutating dispatch, loss of a consumer acknowledgement followed by result redelivery leaves `e` unchanged.

**Proof.** Redelivery reads the existing record and emits the authorized result. Neither transition invokes the target operation. Composition of such transitions preserves the effect counter. ∎

Consumer processing is a separate boundary: this proposition does not prevent a recipient from acting twice on two delivered messages. A delivery identifier and recipient deduplication may be required by that recipient's contract.

The finite model in §7 stores a `Result` reference, identity and outcome, rather than the required result payload. Its reference-redelivery observation does not establish the durable actual-payload premise of this proposition.

### Proposition 5: guarded recovery preserves its safety invariants

Assume the journal and target contracts above, valid evidence, complete attempt coverage, initial `e=0`, and the protocol below. In particular, negative reconciliation obeys the temporal conditions of Proposition 3; any closure mutation has the exact authority described in §3 and adds no protected business effect itself. Every generated execution preserves `e ≤ 1`; published operation success has supporting evidence; completed delivery additionally requires the requested payload; and every dispatch, reconciliation operation including any closure, and release has its respective boundary authorization.

**Proof.** Dispatch from `N` starts with no escaped attempt. Dispatch from `Z` starts with zero effects and no earlier attempt capable of acting, by the corrected Proposition 3. Dispatch from `U` is admitted only by Proposition 2, including its shared durable namespace premise. No dispatch occurs from `S`. Delivery and pure observation add no protected effect. A closure step can mutate target control state but, under the stated contract, adds no protected business effect; its authority must cover that mutation. Proposition 3 justifies the only negative reset. These cases cover all effect-changing transitions, establishing the first invariant by induction. Only validated terminal evidence enters `S`; the delivery guard separately checks actual payload availability. Dispatch, exact reconciliation-operation and release guards establish authorization at their stated boundaries. An observation-only grant cannot satisfy the guard for a composite operation that also closes attempts. This proof assumes evidence soundness, target atomicity, persistent closure and the specified authorization semantics. ∎

## 5. Recovery protocol

On initial admission, persist `I`, the operation contract, evidence references, key binding and state. Refuse incompatible program versions, missing bindings or missing authority. Serialize decisions for the logical intent.

For `N` or `Z`, validate the current action authorization and contract applicability. Persist possible dispatch before sending; enter `U`. For `U`, first accept any valid late terminal certificate. Otherwise use authorized reconciliation when available. Enter `S` on a matching successful terminal outcome; enter `Z` only on the coherent or closure-first authoritative evidence of Proposition 3. Validate authority for the full admitted reconciliation operation, including closure if it performs that mutation. An unavailable lookup, ambiguous match, open negative lookup, or missing required closure authority retains `U`.

Still in `U`, another dispatch requires a currently valid idempotency admission under Proposition 2 and a fresh action permission check. Preserve the same intent and key. Otherwise retain `UNKNOWN` and the evidence needed for later resolution. A timeout, exhausted retry budget or worker restart cannot promote it to success or no-effect.

For `S`, release the stored result only after current release authorization and validation that the required payload is available. Correlate delivery and consumer acknowledgements to a delivery identifier. A missing acknowledgement permits authorized redelivery of that result; it never restarts the action program. If the result itself is missing, recover it through an admitted read or reconciliation route, or report its unavailability. Do not equate evidence that an effect occurred with possession of the complete required result.

Public status separates outcome and disposition, such as `SUCCESS_RECORDED / RELEASE_DENIED`. A denial cannot erase history or turn pending recovery into success. Status disclosure itself requires the applicable access policy.

## 6. Concrete counterexamples

**Lost reply, duplicated order.** A non-idempotent create-order request commits once; its response disappears. A replayed program sends a new create request. Both complete. The unsafe step is the second dispatch from `U`, not the original timeout.

**New key after restart.** The original key `k1` commits, but the worker restarts and generates `k2`. The target correctly treats `k2` as new and commits again. Target idempotency did not fail; recovery discarded the binding required by Proposition 2.

**Same key, changed intent.** A retry keeps `k` but changes quantity or tenant. A target that returns the earlier result without validating the binding can produce a false success for the changed request; one that accepts the new binding can produce another effect. The safe rule rejects mismatch before dispatch and requires target binding enforcement.

**Retention gap.** The first effect occurs, the reply is lost, and duplicate knowledge expires. A delayed or restarted retry then reaches a target that accepts the key as new. A client-side journal does not extend the target's retention.

**Open negative lookup.** A queued request has not executed. Lookup reports no matching order, and recovery starts a new non-idempotent attempt. The original later runs. Even an accurate lookup at its read point did not close the queued operation.

**Zero before fence.** An authoritative read reports zero at `t0`; the original commits at `t1`; closure takes effect at `t2`; a fresh request commits at `t3`. Both zero and later closure reports can be individually accurate while their combination fails to establish `Z`. This is the source counterexample identified in C634 [6], stated as a possible schedule rather than a production observation.

**Same facade, empty namespace.** The original target commits and loses its reply. A replacement with the same target identifier, profile, scope and retention settings starts with an empty private cache and accepts the same key as new. One effect in each instance gives two for `I`. Equal metadata has not preserved Proposition 2's shared durable namespace. This discriminator describes a violated premise, not a refutation of that proposition or a measured production defect.

**Read permission used as cancellation authority.** A caller may observe status but lacks authority to close an outstanding attempt. A negative observation cannot turn that grant into permission to fence the attempt. Unless effective prior closure can already be established, the authorized recovery state remains `U`.

**Transport ACK as success.** A broker acknowledges receipt, then the target rejects or never executes the operation. Reporting success from that ACK violates certificate soundness. Conversely, loss of a delivery ACK after a recorded success must trigger result redelivery rather than operation replay.

**Revocation and partial completion.** Step A completes and step B remains uncertain before authority is revoked. Re-running the whole program can repeat A and bypass the current gate on B. Recovery must track step-specific intent and evidence. A compensation is a new effect with its own authority and failure semantics, not proof that A never happened.

## 7. Preregistered finite scenario evaluation

The companion engineering study uses a newly authored deterministic Python reference model with fabricated target states. Its preregistered protocol fixes **20 named scenarios**, with developer-authored expected observation objects frozen before the first runner execution. The UTF-8 `scenarios.json` input is 2,900 bytes with SHA-256 `fd3d6cae5983888460dcf9e031b8e61b450a7be779f2f4110069a874119c6173`. These cases exercise selected recovery boundaries. They are not exhaustive state exploration, independent statistical trials or protected evaluation data.

The model distinguishes the four recovery states and three target contracts, intent and key scope, retention, authoritative lookup and closure, and separate action/lookup/release authorization inputs. Its intent record projects the richer tuple in §2 onto `intent_id`, `target_id`, `operation` and canonical `payload_json`. Permission booleans stand in for authority decisions; they do not validate actual principal, project or program-version bindings. Conditions such as lost replies and revoked access are deterministic inputs and transitions, not faults injected into a production service or real network. Persistent snapshots illustrate a modeled restart, not process-crash or storage durability.

The simulator's `lookup` can add an attempt to `closed_attempts`, a target control-state mutation. Its existing `lookup_allowed` Boolean is interpreted here as authorization for the expressly admitted composite **observe-and-close** operation, including that mutation. It is not a read-only grant or an implemented general permission system. A deployment with observation-only lookup permission cannot use it to initiate closure; absent already effective closure evidence it must retain `U`. This interpretation documents the reference contract without adding a granular authority mechanism to the historical model.

The serial lookup treats its modeled closure and terminal observation as one indivisible transition. It does not expose the interval between a zero read and subsequent closure. The `RECONCILABLE` path has one outstanding attempt by construction; closing its latest attempt suffices only while all previous closures persist. These cases do not prove all-attempt coverage for arbitrary concurrency. The target equality checks likewise do not establish a durable shared namespace or an epoch across adapter replacement. A replacement with equal facade fields and a fresh cache can satisfy those checks while violating Proposition 2's premise.

`Result` contains reference/identity/outcome, and modeled redelivery checks its presence. It does not store or validate the actual requested payload or a matching payload digest. The delivery rows therefore concern reference release and absence of another action dispatch; they do not test complete payload availability or recipient deduplication.

The frozen cases and their expected obligations are listed below. `S`, `U`, `N` and `Z` abbreviate the recovery states defined in §2. Effect counts in multi-step cases aggregate distinct step intents; two such effects do not contradict the per-intent `e ≤ 1` property.

| Named scenario | Frozen expected observation or boundary | Observed result |
| --- | --- | --- |
| `successful_run` | `S`; one effect; modeled result reference released | Exact match |
| `pre_dispatch_safe_retry` | Initial `N`; one admitted attempt and effect | Exact match |
| `lost_before_effect` | `U`; zero effects; ambiguous replay refused | Exact match |
| `lost_after_effect` | `U`; one effect; ambiguous replay refused | Exact match |
| `indistinguishable_histories` | Equal observer evidence with effect counts zero and one | Exact match |
| `naive_unsafe_replay` | Two effects demonstrate a deliberately unsafe replay | Exact match |
| `same_key_dedup` | Two attempts; one protected effect; `S` | Exact match |
| `changed_intent_refused` | Changed binding refused; retain `U` | Exact match |
| `changed_scope_refused` | Changed binding refused; retain `U` | Exact match |
| `expired_key_refused` | Expired-key retry refused; retain `U` | Exact match |
| `lookup_positive` | Authoritative positive lookup establishes `S` | Exact match |
| `weak_negative_no_retry` | Lookup inconclusive; ambiguous replay refused | Exact match |
| `definitive_negative_retry` | Intermediate `Z`; second attempt produces one effect | Exact match |
| `result_redelivery` | One action attempt; two releases of the same stored `Result` reference | Exact match |
| `revoked_before_dispatch` | Authorization refusal; `N`; zero effects | Exact match |
| `revoked_before_release` | Preserve `S`; withhold stored `Result` reference | Exact match |
| `partial_multistep_no_full_replay` | First step `S`, second `U`; no whole-program replay | Exact match |
| `composed_restart_reconcile_revoke_resume` | Preserve `U`; close no-effect; block unauthorized retry/release; resume | Exact match |
| `non_authoritative_lookup` | Lookup inconclusive; retain `U` | Exact match |
| `commit_failure_blocks_effect` | Modeled persistence exception; zero effects; restored `N` | Exact match |

For every scenario, the runner compares the complete observed and frozen expected objects, records both and source hashes, and exits nonzero on any difference. The table reports exact equality in the corrected model; full objects appear in [model-results.json](evidence/model-results.json). The deliberate duplicate is an expected adverse observation, not valid recovery. This one comparator case does not evaluate three complete policies.

The initial source matched all 20 frozen cases. Subsequent author review constructed three counterexamples outside that set: reconciliation against a substituted target incorrectly authorized a duplicate on the original target; lookup proceeded without lookup permission; and a failure outcome was accepted as success despite zero effects. The corrected model checks adapter identity/profile before lookup, gates lookup on its permission, and validates positive terminal outcomes during dispatch and reconciliation. The original expectations were unchanged.

| Evidence set | Initial model | Corrected model |
| --- | --- | --- |
| 20 preregistered scenarios | 20/20 exact matches; exit 0 | 20/20 exact matches; exit 0 |
| 3 post-first-run author controls | 0/3 safe expectations matched; exit 1 | 3/3 exact matches; exit 0 |

The baseline control witnesses retain two effects after wrong-target reconciliation, one denied lookup call, and false `S` with zero effects through both evidence entry points. The corrected controls retain `U`, avoid the wrong-target and denied lookup calls, and reject non-success evidence. Complete objects are in [baseline-review-results.json](evidence/evidence/baseline-review-results.json) and [review-results.json](evidence/review-results.json). Initial source SHA-256 is `a8150360c0c23f2ba35af81bda30e54bf6a941342571098f97de79d074bf5a4a`; corrected source SHA-256 is `3f125b62d8f4d6c780963d4cb616b9953e2c078b6569f6146f5c2db2257d724e`.

Author-team replay on Python 3.12.16 used `python3 -B run_experiments.py` and `python3 -B run_review_controls.py`. Both exited 0 and reproduced the corrected results: output SHA-256 `b2f432dd75326d1847ae0b02066adc384ed8e86f4616162ef2fa62b9e93b867d` and `5664b2d79c0741fc6f6d87423b81b96ff559633545abac0f16f8dbbd59761824`, respectively. These are 20 preregistered cases plus three separate later controls, not 23 preregistered trials. Retained failures show why agreement with selected cases cannot establish model completeness or independently validate the formal premises.

Further tests are outside this preregistered set: exhaustive bounded state exploration; complete naive, local-journal and guarded policy comparisons; additional cut points between reply receipt and durable recording; arbitrary delayed target admission beyond retention; uncontrolled middleware retries; real process termination and storage faults; and native service fault injection. Production adapters also need evidence for key scope, retention, closure, error meanings, authentication and authorization consistency. The formal results and the finite scenario evidence are separate contributions. Production conformance, empirical benefit, independent validation and cost remain `NOT_MEASURED`.

## 8. C634 source review and author revision

Agent-Brain's C634 non-author source review [6] examined the original C640 packet (retained internal record) and returned `NEEDS_CHANGES`. This revision integrates its H3 findings: the temporal join in Proposition 3; exact closure authority and inherited premises in Proposition 5; the actual-payload versus reference distinction; and the durable namespace and single-outstanding-attempt limits. P1 remains unchanged. P2 and P4 retain their conditional conclusions with the explicit premises and evidence limits above.

2026-12-09: C636 bounded non-author source rereview resolved the C634 textual findings; independent experimental validation remains NOT_MEASURED.

The original 20-scenario inputs, three later author controls, source hashes and adverse records remain historical evidence. This manuscript revision does not rerun or expand that original evidence set. The non-author source review is distinct from experiment replay, production validation and acceptance; those outcomes are not established by integrating its comments.

### 8.1 Separate C642 finite author controls

The subsequent C642 extension declares four finite author controls. The original declaration has the safe original content digest SHA-256 `fc7ae01930b111f35d007f8c2035855aa53ae10427e8e0f24e179a8284304c78`. That declaration was committed and read back (retained internal record) before its first execution; the historical-source preservation manifest was committed earlier (retained internal record). The published [closure-scenarios.json](evidence/c642/closure-scenarios.json), SHA-256 `bae3850a0f89483dd825a0c1581688467c3b23491efe6fc17c6b94f114fbbabe`, is a public derivative made after the run: it sets one private review identifier to null and is not itself the pre-execution declaration. The separate [probe runner](evidence/c642/run_closure_probe.py) exercises the following histories:

| C642 control | Observed protected effects | Interpretation |
| --- | --- | --- |
| Zero read; old attempt acts; closure; unsafe new attempt | 2 | Adverse history: zero before closure cannot justify `Z`. |
| Closure; terminal zero; late old attempt refused; new attempt | 1 | The declared closure-first construction excludes the old attempt. |
| Old attempt acts; closure; success retained without retry | 1 | Closing an already completed attempt cannot justify historical zero. |
| Same binding on a replacement with an empty private cache | 2 in aggregate | Adverse history: P2's shared durable namespace premise is false. |

All four complete observed objects matched their declared expected objects. The [first output](evidence/c642/closure-results.first.json) and [root author replay](evidence/c642/closure-results.root-replay.json) are byte-identical: 13,873 bytes, SHA-256 `7bf93e640b2de24cc7bc0d3f7e56a94389be7e866ef505320295981301682f98`. The root replay command, `PYTHONDONTWRITEBYTECODE=1 python3 c642/run_closure_probe.py --output closure-results.root-replay.json`, exited 0. The output's before/after preservation checks report all 11 historical files unchanged.

These are four separate finite author controls, including two deliberately retained adverse histories. They do not expand or relabel the original 20 scenarios or three later controls, exhaust concurrent schedules, establish a production defect or correction, validate actual-payload delivery, or provide independent experimental validation. Their scope is the declared temporal and namespace discriminators.

## References and provenance

External sources were consulted on 2026-12-09 without direct quotation. The AWS article is living; its dated announcement is supplied separately. The programme is pinned to a commit.

1. **Custodium and Code A: research and engineering programme.** Updated 2026-12-03, commit `54f5026e2b3669bd96b1a62b9892adf1177a67a1`, H3 and engineering output 5. <https://github.com/Arcanada-one/knowledge-contract/blob/54f5026e2b3669bd96b1a62b9892adf1177a67a1/roadmap/custodium-code-a/PROGRAMME.md>
2. **Fielding, R.; Nottingham, M.; Reschke, J., editors. HTTP Semantics.** RFC 9110, STD 97, June 2022, §9.2.2. <https://www.rfc-editor.org/rfc/rfc9110.html#section-9.2.2>
3. **Featonby, Malcolm. Making retries safe with idempotent APIs.** Amazon Builders' Library; sections on identifiers, semantic equivalence, late requests and changed intent. <https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/> . Publication announcement dated 2021-01-15: <https://aws.amazon.com/about-aws/whats-new/2021/01/new-abl-article-making-retries-safe-with-idempotent-APIs/> . PDF edition carries copyright 2020: <https://d1.awsstatic.com/builderslibrary/pdfs/making-retries-safe-with-idempotent-apis-malcolm-featonby.pdf>
4. **Birrell, Andrew D.; Nelson, Bruce Jay. Implementing Remote Procedure Calls.** ACM Transactions on Computer Systems 2(1), February 1984, pp. 39–59. DOI: <https://doi.org/10.1145/2080.357392> . Full paper consulted through the CMU-hosted copy, especially §3.1–3.3, pp. 49–52: <https://www.cs.cmu.edu/afs/cs/academic/class/15712-f08/www/readings/birrell842.pdf> . Author publication record: <https://www.microsoft.com/en-us/research/publication/implementing-remote-procedure-calls/> .
5. **Herlihy, Maurice P.; Wing, Jeannette M. Linearizability: A Correctness Condition for Concurrent Objects.** ACM Transactions on Programming Languages and Systems 12(3), July 1990, pp. 463–492; especially the abstract, §1.2 and §2. Author-hosted original paper: <https://www.cs.columbia.edu/~wing/publications/HerlihyWing90.pdf> . Author publication record: <https://www.cs.columbia.edu/~wing/publications/index.html> . Used for the general concurrency concept, not as evidence for this study's recovery contracts or a target implementation.
6. Agent-Brain. C634 — H3 semantic review and K11 reviewer scope. 2026-12-09; only the H3 section is used here. Internal source-review record; not a public reproduction input. Non-author source review, not an experiment replay or protected runtime qualification.
