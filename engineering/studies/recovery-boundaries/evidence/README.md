# Recovery Boundaries — C640 study, corrected after C634 review in C642

**Written and exercised on 2026-12-09.** This packet advances the existing KC scientific programme H3 and the recovery portion of engineering output 5. It is an authored internal research deliverable, not an accepted programme result or a product installation. The existing five scientific hypotheses and six engineering outputs are unchanged.

**Current author revision: C642.** The non-author C634 source review returned `NEEDS_CHANGES`. The current study, Russian abstract and engineering design correct temporal coherence of negative evidence, authority for closure, durable namespace continuity and the result-reference/payload boundary. The original C640 model and its 20+3 scenario inputs, runners and raw evidence are unchanged. Incorporating review findings does not constitute a new non-author acceptance decision.

## Read and run

- [Full English study](../STUDY.md): definitions, five conditional propositions and proofs, recovery protocol, counterexamples, measured finite evaluation and primary references.
- [Russian abstract](H3-ABSTRACT.ru.md): a summary, not a full translated edition.
- [Engineering reference design](ENGINEERING.md): state transitions, target contracts, authorization boundaries, persistence and owner integration obligations.
- [Executable model](recovery_model.py), [original runner](run_experiments.py), [review runner](run_review_controls.py).
- [Frozen protocol](PROTOCOL.md), [20 frozen scenarios](scenarios.json), [three later review controls](review-controls.json).
- [Final 20-case results](model-results.json), [final three-control results](review-results.json), [initial results](evidence/model-results.initial.json), [failing baseline controls](evidence/baseline-review-results.json), and [initial source](evidence/recovery_model.initial.py).

Run with Python standard library only, from this directory:

```bash
python3 -B run_experiments.py
python3 -B run_review_controls.py
```

The first command compares every complete observed object against its frozen expectation. The second runs the separate post-first-run review controls. They produce local JSON evidence and make no network or product calls. The initial source in evidence is deliberately retained for provenance; use recovery_model.py for the corrected model.

## Result and its boundary

| Evidence set | Initial model | Corrected model and controller replay |
| --- | --- | --- |
| 20 preregistered deterministic scenarios | 20/20 exact matches, exit 0 | 20/20 exact matches, exit 0 |
| 3 later author-review controls | 0/3 expected-safe observations, exit 1 | 3/3 exact matches, exit 0 |

Initial agreement missed three implementation defects: accepting another target's negative lookup, allowing a lookup despite denied permission, and admitting a failed outcome as success. All three are corrected and their adverse witnesses retained. The model now refuses target substitution and unauthorized lookup before target access, and requires a matching explicit successful terminal outcome before recording success.

This is not 23 preregistered trials, exhaustive model checking, independent validation, or a statistical reliability estimate. One original scenario deliberately observes duplicate effects in an unsafe baseline. Production authorization, target contracts, durable storage, concurrency/fencing, real principal/project/program bindings and full-chain costs remain **NOT_MEASURED**. The four-field intent and permission booleans are abstractions of the richer study contract. No production defect is inferred from this newly authored model.

## Existing-programme placement and normal-owner continuation

Programme source: [Custodium and Code A](https://github.com/Arcanada-one/knowledge-contract/blob/54f5026e2b3669bd96b1a62b9892adf1177a67a1/roadmap/custodium-code-a/PROGRAMME.md), H3 and output 5. The [existing pipeline specification](https://github.com/Arcanada-one/knowledge-contract/blob/54f5026e2b3669bd96b1a62b9892adf1177a67a1/engineering/specifications/pipeline/SPECIFICATION.md) covers document processing and receipt chains; this study covers uncertain external actions. It complements that document and does not replace it.

KC-SWE is the canonical KC integrator. Proposed canonical destination: engineering/studies/recovery-boundaries/STUDY.md for the full study, with the related reference design and executable evidence in that study directory. Final placement must use the existing registry, evidence index, standard metadata and native scoped checks (the catalogue was originally named here; under disposition B it is not used) without creating a competing copy or changing historical evidence. This packet is the exact authoring input; it does not claim that those integration steps occurred.

Agent-Brain receives the exact source for non-author review of the premises and counterexamples. Custodium-Brain and Arcana-SWE receive the reference contract for mapping to existing runtime state and the existing Muneral work item. Actual native task binding is **NOT_MEASURED**; neighbouring OBS/site tasks are not substituted. No new tracker, runtime service, approval gate or automatically authorized workload is created. Existing Publisher rules govern any external publication.

Accepted counts remain science **0/5** and engineering **1/6** (output 6 accepted in C636). Authored, reference-implemented, reviewed, accepted, integrated and deployed are reported separately. A draft or simulator pass does not increment acceptance, and an unchanged acceptance count must not hide completed writing.

## Authorship and provenance

KC-Brain's controller commissioned a manuscript helper and implementation helper at tier 3 (gpt-6.1-sol/high) and a bounded inventory helper at tier 2 (gpt-6-luna/medium), under the existing team rule. The controller inspected the source, found the three missing checks, required corrections with unchanged original expectations, and replayed the final commands. Helpers and controller are one author team, not independent review. Model costs, tokens and savings are NOT_MEASURED.

The frozen C640 manifest (retained historical source) binds the original packet at that historical commit. The retained root manifest is historical and does not describe the revised manuscript bytes. [The C642 public derivative manifest](c642/manifest.public.json) binds the current corrected authoring input as published. The original evidence is preserved in the retained internal packet. The published controller-replay.json, closure-scenarios.json and preserved-sources.json are labelled public derivatives with their own digests (see [origin.json](origin.json)); `exact_match` flags refer to the retained internal evidence, not to public preregistration proof. No product repository was cloned, imported or executed, and no secret or live target data was used.

## C642 additions and integration input

The separate four-control declaration was committed and read back before its first execution (retained internal record); the published [public derivative](c642/closure-scenarios.json) sets one private review identifier to null and was made after the run. [The new runner](c642/run_closure_probe.py), [first execution](c642/closure-results.first.json) and [controller replay](c642/closure-results.root-replay.json) retain complete observations and source hashes. All four declared objects matched; both result files are byte-identical. Two cases intentionally demonstrate duplicate effects when temporal coherence or shared-namespace continuity is absent. The positive histories demonstrate the declared closure-before-read contrast in a fabricated one-old-attempt schedule. These four cases do not enlarge or relabel the original 20+3 evidence sets and do not establish production conformance, arbitrary-concurrency coverage or independent experimental validation.

[Exact author strings](c642/author-strings.json) provide EN/RU/zh-Hans catalogue titles and summaries, plus the minimal corrected Chinese roadmap paragraph. The study is integrated as engineering evidence, not as a catalogue reading work (disposition B), so these strings are retained but not applied: no localization card is created and no card source hash is computed. The earlier A-route instruction to compute localized-card hashes is historical and superseded. The Russian abstract is not a full translation and no Chinese study-body translation is claimed. The [integration note](c642/INTEGRATION.md) records the source-to-destination mapping constraints.

C642 used three scoped author-team helpers with the runtime's inherited model setting. The controller inspected the substantive corrections and runner, then replayed only the new four controls and verified all 11 protected historical file hashes against the retained internal packet. These are author-team checks. Costs, tokens and savings remain NOT_MEASURED.

