# C640 / C642 / H3 / existing engineering output 5: recovery reference design

Status: newly authored, standalone reference implementation and deterministic fault-injection protocol. This is research and engineering authoring for the programme, not an installed product change. Programme association supplied in the task: `roadmap/custodium-code-a/PROGRAMME.md`, H3 / existing engineering output 5, revision `54f5026e2b3669bd96b1a62b9892adf1177a67a1`. RM16/RM19 are programme associations, not verified task bindings. The exact native task identifier remains **NOT_MEASURED**. No native identifier or task status is inferred from filenames, role labels, or neighbouring publication/OBS tasks.

The engineering deliverable is an executable specification of an existing owner’s recovery behavior. The owner retains its current authorization, target adapter, persistent task state, and result channel. No receipt service, additional approval gate, or new orchestration authority is proposed.

C642 corrects the interpretation and contract after the Agent-Brain C634 internal source review. The C640 research model remains byte-identical at SHA-256 `3f125b62d8f4d6c780963d4cb616b9953e2c078b6569f6146f5c2db2257d724e`, together with both historical declarations, runners, and result sets, in the retained internal packet; the published controller replay is a labelled public derivative. The additions under `c642/` are separate finite controls. This revision supplies no production authorization validator, cancellation service, or new product schema.

## The failure being modeled

A response can disappear on either side of an effect. Consider an owner that commits “attempt dispatched” before invoking a target. In history A, the request disappears before reaching the effect. In history B, the target commits the effect, then its response disappears. Both histories leave exactly the same owner-visible record: one dispatched attempt, no terminal result, and an unknown effect outcome. The target effect count is zero in A and one in B. That hidden ground truth is instrumentation for this study; the owner may not use it to decide a retry.

Repeated dispatch after B can create a second effect. A transport exception, timeout, empty reply, process restart, expired key, or unsuccessful search is not evidence that the first effect did not happen. The model preserves that uncertainty until an applicable target contract supplies evidence. Its intentionally unsafe baseline bypasses the recovery owner once and demonstrates two effects; that baseline is a negative control, not a recommended implementation.

## Types and the owner record

`Intent` is immutable and contains `intent_id`, `target_id`, `operation`, and canonical `payload_json`. `Intent.create` encodes a JSON object with sorted keys, compact separators, and forbidden NaN values. `fingerprint` is SHA-256 over the canonical intent fields, including the logical intent ID. This is a deterministic binding, not a signature, authority proof, or protection against a malicious target. Production adapters must define their own canonicalization for typed amounts, units, defaults, resource versions, and operation semantics. Canonicalization must precede authorization.

`Result` contains `target_id`, `intent_fingerprint`, `reference`, and `outcome`. The simulated target issues a terminal success reference only when it has appended an effect. In normal integration the corresponding evidence must be a matching terminal commit certificate or authoritative terminal response under the adapter’s documented semantics. A random transaction-looking string is insufficient evidence. The corrected model requires the explicit terminal outcome `success` and matching target and intent bindings before changing state to success, both on direct response and positive reconciliation. A failed, pending, or unrecognized outcome retains U; it does not establish Z.

This `Result` object contains reference/identity/outcome metadata only. It has no application payload, payload digest, or payload-availability check. Consequently the finite redelivery control establishes repeated return of the stored reference object without another target execution. It does not establish that a complete result payload is durably available or that consumers perform their actions exactly once. P4's stronger application-result premise requires the actual required payload to be stored durably and available at delivery; an unchanged reference alone cannot satisfy that premise.

| Record field | Meaning | Integration obligation |
|---|---|---|
| `intent` | Immutable desired logical operation | Preserve across process and delivery retries; never substitute a changed payload |
| `profile` | Target capability contract | Bind to a vetted adapter/version; fail closed on capability changes |
| `key`, `scope` | Idempotency identity and deduplication namespace | Same key, same intent, same declared scope; a fresh key is a fresh effect risk |
| `declared_retention` | Contract duration captured at creation | Refuse adapter retention changes; document admission and late-arrival handling |
| `key_valid_until` | Conservative exclusive retry deadline | First dispatch time plus declared duration; retries never extend this local deadline |
| `state` | Effect knowledge, one of four values below | Persist before external dispatch and after new terminal evidence |
| `attempts` | Dispatched attempt count | Production should retain individual attempt identities and closure evidence |
| `reconciliations` | Lookup count | Diagnostic, not proof of absence |
| `result` | Matching terminal evidence, if known | Store durably before any result delivery |
| `releases` | Result release count | Does not count new target effects; does not promise exactly-once consumer receipt |
| `reason` | Last decision explanation | Diagnostic only; never promote an effect state based on prose |

All fields are local research types, not claims about existing product schemas. `Ledger.snapshot` has schema version 1 and `Ledger.restore` refuses other versions. It preserves enum states, immutable intent fields, key lifetime, counters, and result evidence. Snapshot recovery does not consult the target’s hidden instrumentation.

## Four states and evidence requirements

| Symbol | Stored value | Required knowledge | Permitted next effect action |
|---|---|---|---|
| N | `not-dispatched` | Durable evidence that no attempt for this logical intent escaped | Dispatch after fresh effect authorization |
| U | `dispatched-unknown` | At least one escaped or possibly escaped attempt lacks terminal effect evidence | Same-intent dispatch only under a still-valid idempotency contract, or reconciliation |
| S | `known-success` | Matching authoritative terminal commit evidence is durable | No new effect dispatch; authorized result redelivery only |
| Z | `known-no-effect` | A coherent terminal certificate establishes zero effects and effective closure of all prior attempts at one linearization point | Dispatch after fresh effect authorization |

N is not a default for a missing ledger record. `create` is only for a genuinely new logical intent with authoritative creation/uniqueness evidence. A failed storage read, lost record, corrupt snapshot, uncertain ownership, or absent attempt history must stop normal dispatch and preserve uncertainty outside this four-state record until repaired. Re-creating an old request as N would invalidate the design. This reference model does not implement such a repair path.

The allowed transitions are N→U when a dispatch marker is committed; U→S on a matching terminal success response or authoritative positive reconciliation; U→Z on definitive closed-negative reconciliation; Z→U for a newly authorized attempt; and U→U for a permitted idempotent retry or inconclusive observation. S remains S during withholding, redelivery, or a request to dispatch again. A pre-dispatch failure leaves N or Z unchanged. Authorization refusals and expired-key refusals never erase U.

The model has at most one unresolved attempt for a reconciliable request. A U request cannot start its next attempt until Z closes the old one. Consequently closing the last outstanding attempt, together with the prior recorded closures, closes all prior attempts. Production records should represent that proof explicitly rather than infer it from a counter. If an adapter supports concurrent outstanding attempts, it must close the entire set before returning Z.

### Temporal coherence of closed-negative evidence

Let `A` be the complete set of prior escaped or possibly escaped attempts for the exact target and immutable intent. A valid closed-negative certificate must establish both facts at a coherent linearization point `t*`: no attempt in `A` has committed an effect at or before `t*`, and no attempt in `A` can commit an effect after `t*`. The certificate must bind the intent, target, complete attempt set, and effective closure. Two independently true observations at unrelated times do not establish this conjunction.

An equivalent implementation may first close/fence every attempt in `A`, then obtain an authoritative terminal no-effect read while every closure remains effective. That read must include effects committed before closure. A close or cancellation reporting an already committed effect cannot justify Z; matching terminal success evidence supports S instead. Closing future execution never erases a past effect.

The unsafe order is: authoritative zero read; old attempt commits; fence takes effect; retry from a false Z. The two effectful attempts then produce two effects. The corrected contract therefore requires either the single coherent certificate or closure-before-terminal-read ordering. An earlier zero read followed by a later fence is insufficient. The finite C642 histories exercise this distinction; they do not establish a real adapter's atomicity, certificate authenticity, or closure enforcement.

## Adapter profiles and contracts

`NON_IDEMPOTENT` offers no safe replay contract after U. Fresh dispatch from N/Z is possible; U stays U and requires an external authoritative resolution path before any new effect. Changing the key or inventing a new intent ID does not repair ambiguity.

`IDEMPOTENT` permits another dispatch from U only while the original key contract is valid. The owner fixes the key, exact intent, target, namespace, and retention. In the simulator the target caches `(scope, key) → (fingerprint, expiry, terminal result)` and returns the original result for the same binding during retention. A changed intent or scope is refused by the owner; target-side changed-intent detection is an additional check. At the exclusive deadline `now >= key_valid_until`, U remains U and retry is refused. The deadline is set before the first dispatch, so a response lost before target admission does not silently reset the owner’s retention clock.

The declared contract must cover atomic target admission, concurrent duplicates, and late arrivals: an admitted first effect cannot coexist with an independently executed duplicate for the same valid binding. The adapter must define what happens to packets queued across expiration and must fence late attempts if the guarantee would otherwise lapse. A target that merely keeps an opportunistic response cache does not satisfy this profile. The simulator’s calls are serial and instantaneous; its passing dedup scenario does not test a real target’s admission or late-packet behavior. Clock uncertainty must shorten the permitted local window; a production owner must not accept caller-controlled time that extends it. Adapter retention changes are refused.

P2 additionally assumes one durable shared deduplication namespace across every instance that can execute the intent during the retry window. Equal target/profile/key/scope/retention labels do not establish continuity of that namespace. The unchanged owner checks those labels but does not detect replacement by an empty-cache target with identical labels. The C642 replacement control deliberately creates that adverse situation: one effect in the original instance plus one in its replacement. This is outside P2's durable-namespace premise and bounds the model's coverage; it is not a refutation of P2 with its premise satisfied. A production adapter must preserve the namespace through replacement or expose and validate a continuity/epoch contract that stops unsafe retries.

`RECONCILABLE` supports reconciliation by immutable intent identity. Before any target access, the owner requires current authorization for the exact declared operation and verifies that the current adapter target ID and profile exactly match the durable record. A different target’s negative answer cannot close the original target’s attempt. An authoritative positive lookup supplies matching terminal commit evidence with explicit successful outcome and restores S. A weak negative (“not found right now”), an eventually consistent index, an unauthenticated result, a non-success outcome, or a lookup failure leaves U. A definitive negative must satisfy the coherent temporal certificate described above. Only that evidence permits Z and subsequently a newly authorized retry.

`SimulatedTarget.lookup` is a serial composite observe-and-close operation. It reads the intent outcome and, when returning a definitive negative, adds the previous `(fingerprint, attempt)` to a closed-attempt set before returning. Calling that old attempt later raises an error. Because no other target event interleaves inside this serial call, its internal read followed by closure is interpreted as one coherent composite operation; it does not test a real interval between observation and closure. Real closure requires a documented target transaction, fence, or cancellation guarantee satisfying the temporal contract. An owner-side timeout supplies no such guarantee.

The composite operation changes target state. A grant authorizing only observation does not authorize invoking this observe-and-close method. If an adapter instead exposes a pure read operation, that operation may report existing closure evidence, but an open-attempt negative must retain U. Any separate cancellation or fence requires the authority prescribed for that operation, followed by a coherent terminal read. The research model provides neither a separate cancellation implementation nor validation of real production grants.

The model gives each target one principal profile to make the reasoning explicit. A product adapter supporting both idempotency and reconciliation must declare which guarantee authorizes each individual decision and record its evidence. Unsupported lookup does not upgrade a non-idempotent target.

## Dispatch, reconciliation, and result redelivery

These are separate entry points with separate purposes. `dispatch` may cause a target effect. `reconcile` invokes the explicitly authorized composite observe-and-close operation described above. `redeliver` returns the already stored reference/identity/outcome object and never calls target execution. A successful target response is not automatically released by `dispatch`.

Owner integration pseudocode:

```text
claim existing logical intent under durable exclusive ownership / fencing
read and validate complete durable record; uncertain storage => stop
bind canonical intent, target adapter version, key scope, and retention
if effect dispatch is requested:
    obtain fresh effect authorization for this exact intent and action
    if S: return "use result redelivery"
    if U: require still-valid same-binding target idempotency guarantee
    if N or Z: require durable no-escaped / all-attempts-closed evidence
    atomically persist U + new attempt identity before target invocation
    invoke target, retaining U across loss, exception, or uncertain response
    if matching authoritative terminal evidence arrives: persist S + result
if reconciliation is requested:
    obtain fresh authority for this exact composite observe-and-close operation
    observation-only grant is insufficient; denial => no target access, retain U
    verify current adapter target ID and profile match the durable record
    invoke declared composite reconciliation for the exact existing intent
    matching positive terminal evidence with outcome success => persist S + result
    coherent zero-and-closure certificate for all prior attempts => persist Z
    anything weaker => retain U
if result delivery is requested:
    obtain fresh release authorization for this exact result and recipient
    require durable S + matching stored result and the actual required payload
    validate payload availability before releasing it without target invocation
```

Fresh authorization is required immediately before each effect attempt, including a retry from Z, independently before each declared composite reconciliation, and independently before each release. Historical permission is not a reusable grant. The `Permission` booleans (`effect_allowed`, `lookup_allowed`, `release_allowed`) are deterministic stand-ins for decisions from the existing authority. In this model `lookup_allowed` means authorization of **that exact composite observe-and-close operation**, including its target-internal closure. It must not be interpreted as arbitrary observation-only permission. The default true exists for compatibility with the original 20 scenarios; an explicit false prevents lookup and preserves U. The field carries no principal, resource, action scope, signature, or validity interval and validates no production permission. A production authority must bind its decision to the exact canonical intent/action, current principal, resource, recipient, policy version, and validity interval and prevent an authorization/action race under its authority model. No separate authorization service is introduced here.

Revocation before dispatch leaves N and no effect. Revocation after a known effect can withhold the result while preserving S. It cannot retroactively undo a committed effect. Result delivery itself can be lost or repeated; consumers must deduplicate repeated result references or tolerate repeat notification. The ledger counter does not establish exactly-once delivery.

## Persistence, crashes, and ownership

The write-ahead U commit must complete before calling the target. `Ledger.commit` invokes an optional durable snapshot callback synchronously and propagates exceptions. If this commit fails, `dispatch` never calls the target. The injected commit-failure scenario discards the failed in-memory process and restores the last acknowledged durable N snapshot; that scenario therefore has no escaped attempt and no effect. A caller must not continue using the mutated in-memory record after a failed durability operation without reloading authoritative storage.

The default ledger is in memory. Snapshot/restore tests serialization and the recovery protocol; it is not a durable database implementation. A normal owner integration must provide atomic durable commits, crash recovery, authenticated data, monotonically versioned updates, and exclusive ownership or compare-and-swap plus fencing so two owners cannot dispatch the same N concurrently. A successful durable commit followed by a crash before target invocation leaves U, conservatively. A crash after target commit but before the S commit also leaves U. A crash after S commit permits result redelivery subject to current release permission.

No distributed transaction is assumed between owner and target. Safety comes from preserving unknowns and using only the target guarantees that actually exist. Liveness may be lost forever when U cannot be resolved and no usable idempotency contract exists. This is an explicit limitation, not an invitation to erase the record or retry with a fresh identity.

## Partial multi-step operations and consumer invariants

A workflow has one logical intent/record per effectful step and a durable dependency rule. Full workflow replay after partial progress is unsafe. The `partial_multistep_no_full_replay` scenario commits step 1 and loses step 2’s response after its effect. A request to replay step 1 returns `use-result-redelivery`; replay of ambiguous non-idempotent step 2 is refused. The two existing effects remain two. The model does not roll them back or pretend the pair is atomic.

The composed scenario performs step 1, loses step 2 before its effect, serializes/restores the owner, obtains authoritative closed-negative evidence for step 2, refuses a retry while effect permission is revoked, resumes after a new grant, withholds the successful result while release permission is revoked, then releases it after a fresh release grant. It exercises persistence, dependency-aware recovery, closure, two permissions, and result delivery in one history. The runner explicitly orders step 2 after step 1’s S state; scheduling and dependency enforcement remain existing owner responsibilities.

Consumers must maintain these invariants:

1. U never becomes N because of a timeout, process restart, missing response, or weak lookup.
2. S is bound to the exact target and canonical intent and retains its terminal evidence.
3. Z requires coherent zero-effect and all-attempt closure evidence; a zero read followed by later closure does not qualify.
4. Only a documented same-binding, still-valid target contract authorizes retry from U.
5. Dispatch and release each obtain fresh authorization; known effect does not override release revocation.
6. Releasing a stored result never invokes the effect operation.
7. Multi-step recovery resumes at a justified step boundary and never blindly replays a completed prefix.
8. Lost history, ownership uncertainty, and storage errors stop dispatch until authoritative recovery.
9. Reconciliation needs fresh authorization for its exact declared operation, including closure when composite, and exact durable-record/adapter target and profile binding before any target access.
10. Matching identity fields alone do not prove successful completion; both direct and lookup evidence must carry a documented terminal-success outcome.
11. Equal adapter labels do not prove preservation of the durable shared idempotency namespace across target replacement.
12. Returning a stored result reference does not prove complete payload availability or exactly-once consumer actions.

## Preregistered experiments and reproducibility

`scenarios.json` declares 20 scenario IDs and exact expected observations before the first runner execution. `run_experiments.py` reads those expectations and compares each complete observation object for equality. It exits nonzero on any mismatch or scenario exception. `model-results.json` retains each expected object, observed object, match status, Python version, and SHA-256 of the model, runner, and declared scenarios. Assertions are not counted as separate trials, and the 20 scenarios are not independent statistical observations. No general reliability rate, real-system retry rate, benchmark, or target conformance result can be inferred.

Run from this directory:

```bash
python3 run_experiments.py
sha256sum recovery_model.py run_experiments.py scenarios.json model-results.json ENGINEERING.md
```

The model uses only Python standard-library modules, explicit integer time, fixed scenario order, deterministic target references, and no randomness or external I/O beyond the runner’s local source/result files. Identical source files and the same Python version should reproduce the same result bytes. Cross-version JSON formatting or runtime-version metadata can change the result-file hash without changing observations. The result file does not hash itself or this document, avoiding a self-referential digest. The final execution record and all artifact digests are reported by the integrator separately.

The experiments check this small reference model against declared outcomes. They do not execute the product, install an adapter, exercise real networks or concurrent owners, prove target retention or namespace-continuity promises, test storage durability hardware, establish cryptographic certificate validity, validate production authority, or demonstrate production conformance. The programme’s native task ID, installed schema mapping, real target capabilities, permission linearization, storage guarantees, owner fencing, and delivery consumers remain measurements/integration work for the normal owner.

## Source-review defects, preserved baseline, and correction

The initial model (`a8150360c0c23f2ba35af81bda30e54bf6a941342571098f97de79d074bf5a4a`) matched all 20 frozen scenarios on its first execution, completed by the observed clock time 2026-12-09 18:07:50 UTC. Root review nevertheless found three concrete defects, reproduced locally by the observed time 18:11:11 UTC. The original cases were insufficient to detect them. The initial source and results are preserved byte-for-byte in `evidence/recovery_model.initial.py` and `evidence/model-results.initial.json`.

1. Replacing target A with target B during reconciliation allowed B’s closed-negative answer to change A’s U record to Z. Restoring A then allowed a second effect. The baseline witness records one lookup on B and two effects on A. The fix verifies exact target ID and profile before lookup and refuses the mismatch, retaining U.
2. The initial permission type lacked lookup permission. Explicitly attaching `lookup_allowed=False` did not stop a lookup; the baseline records one target lookup despite denial. The fix adds an explicit default-true field and checks it before any lookup.
3. Matching target and intent fields with `outcome="failed"` incorrectly established S on both direct response and positive reconciliation, despite zero effects. The fix requires the explicit terminal-success outcome at both evidence-admission points. Other outcomes retain U and do not invent no-effect evidence.

`review-controls.json` declares exactly three focused post-initial-run controls before their first local execution. They are separate from the preregistered 20. `run_review_controls.py` first ran against the preserved baseline source, exited 1, and matched 0/3 expected-safe observations. Every observed and expected object is retained in `evidence/baseline-review-results.json`, including source hashes. This is an intentionally retained diagnostic failure, not a rewritten preregistered result. The corrected source is then checked against the unchanged 20 scenarios and the three separate review controls; `model-results.json` and `review-results.json` contain their respective final observations and source hashes. Neither set is a statistical sample.

Additional commands for the three controls and preserved-baseline hashes:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 run_review_controls.py
sha256sum evidence/recovery_model.initial.py evidence/model-results.initial.json evidence/baseline-review-results.json
```

Existing records produced by a defective implementation must not be blindly grandfathered as valid S/Z evidence. A normal-owner migration would need to revalidate their target binding, authorization provenance, and explicit terminal-success or all-attempt closure evidence. This standalone authoring does not migrate or access any product records.

## C642 finite temporal and namespace controls

The C634 source review identified a precision gap in the stated P3/P5 premise, the authority scope of composite closure, and the limits of P2/P4 finite coverage. The C642 correction keeps the C640 model and its historical 20+3 observations unchanged. The retained internal C642 declaration fixed four complete expected observation objects, including event histories, before the first execution; it was committed and read back by the root before authorization to run, and any later change to expectations requires a successor declaration. The published `c642/closure-scenarios.json` is a post-run derivative, not the original declaration; it retains the four expected objects. The retained internal protected-source manifest records the SHA-256 digests of all 11 protected historical files; the published `c642/preserved-sources.json` is a labelled public derivative that keeps those 11 digests. See [origin.json](origin.json) for the respective digests.

| Control | Declared observation | Scope |
|---|---|---|
| Zero read, old effect, close, unsafe retry | Two effects | Counterexample to combining a stale zero with later closure |
| Close, zero read, late old attempt, new attempt | Late old attempt refused; one new effect | Finite contrast under enduring closure-before-read |
| Old effect, close, terminal read | Success observed; no retry; one effect | Closure does not undo an existing effect or establish zero |
| Same binding with replacement empty cache | One effect per instance; two aggregate effects | Adverse observation outside P2's durable shared namespace premise |

The first three controls use a small fabricated event scheduler with one old and one possible new attempt. The fourth imports only the original authored research model and creates an empty-cache replacement with identical declared labels. No control imports product source or uses a network. The runner compares complete expected/observed objects, records actual event histories and source hashes, checks all 11 historical hashes before and after execution, and exits nonzero on any unexpected observation or preservation mismatch. Each result path is create-only so failures cannot be overwritten. These controls are author-produced bounded checks, not independent validation, statistical trials, a concurrent-system proof, or a production authorization test.

After the declaration gate, execute from this directory with a fresh result basename:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 c642/run_closure_probe.py --output closure-results.first.json
```

Use a distinct basename for the root replay. Execution outcomes and their digests belong in the separate result artifacts and integrator execution record; the table above states the frozen expectations rather than an invented execution result.
