---
title: "Knowledge Roadmap: Publications, Research and Practical Validation"
sources: none
status: repository-editorial-proposal
updated: 2026-12-03
---

# Knowledge Roadmap: Publications, Research and Practical Validation

[Русская дорожная карта](roadmap/ROADMAP.ru.md) · [All document names](DOCUMENTS.md) · [Detailed work packages](roadmap/TASKS.md) · [Dependencies](roadmap/dependencies.json)

## Custodium and Code A: research and engineering programme {#custodium-code-a}

Updated: 2026-12-03. Status: proposed research and engineering programme.

When a method is already known and checked, why ask a model to choose operations and write the same code again? This programme investigates reuse of admitted programs with new parameters and data, the current agent identity and fresh authorization checks.

An agent submits its need to a resolver. The resolver searches for suitable authorized data, skills, blueprints or programs. When new work is required, it delegates to a specialist worker and returns the result through the same interface. When the method itself is missing, a separate investigation produces and tests a candidate. Generated drafts do not automatically become executable programs.

Talomnia connects roles, competencies and blueprints; Custodium provides authorized operations and program execution. What is retained is the method, not yesterday’s permissions or the contents of a previous result.

### Planned scientific work {#custodium-code-a-science}

**H1. Reuse and total cost.** Determine when an existing typed program preserves quality and reduces model work after preparation, validation and maintenance are included.

**H2. Invalidation.** Define responses to changes in APIs, schemas, data, versions, identity and permissions, including release of stored results.

**H3. Recovery after failure.** Establish when retrying is justified and when an unknown outcome requires reconciliation to avoid repeated side effects.

**H4. Candidate validation.** Separate semantic similarity from actual compatibility between the task, program and authorization.

**H5. Skill acquisition.** Study the transition from missing knowledge to a validated method, its subsequent use and conditions for withdrawal.

Each study has planned definitions, counterexamples, a protocol and a report. Negative or inconclusive findings can complete a study when the method and limitations are disclosed. H1–H5 label hypotheses, not new tasks.

### Planned engineering outputs {#custodium-code-a-engineering}

The programme calls for six outputs: an admitted program description; a resolver with specialist workers; current identity and permission checks; reproducible comparisons; counterexample and recovery tests; and a bounded live pilot with published evidence.

The first planned live test reads each agent’s own Mailbox identity through Custodium, using two distinct agents. It examines identity correspondence and access separation for that operation. The “weekly report to Google Drive” scenario illustrates the approach; operational readiness of that integration is not asserted.

**2026-12-09.** Engineering progress: 1 of 6 outputs accepted. The bounded two-agent Mailbox identity pilot through Custodium has sanitized request/outcome evidence, implementation references and expected-behavior checks. Five engineering outputs and all five scientific hypotheses remain open. This does not establish complete Mailbox functionality or the 5% model-participation target.

### Single-MCP hybrid discovery and MCP-vs-A2A efficiency {#custodium-code-a-smcp}

**Question.** Over catalogs of 100 to 10,000+ operations, when does a fixed 3-method Single-MCP gateway (`search`, `describe`, `execute`) backed by hybrid retrieval (BM25/IDF lexical matching, dense embeddings, and bounded capability-graph expansion with authority-first pre-filtering) strictly outperform flat eager MCP and vector-only Tool-RAG on context tokens, tool-selection accuracy, prerequisite-chain closure, latency, and least-privilege security — and how does vertical Single-MCP compare against horizontal Agent-to-Agent (`A2A` v1.0) delegation?

**Planned hypotheses (`S1`–`S6`).**

- **S1 (Token economics and break-even $N^*$):** Derive and test the catalog size $N^*$ above which fixed 3-method progressive disclosure saves context tokens and preserves prompt prefix-cache stability over flat schema injection.
- **S2 (Hybrid retrieval scaling):** Compare flat MCP, lexical-only gateway search, vector-only Tool-RAG, and hybrid lexical + embedding + graph retrieval across 100 to 10,000 tools on `Recall@k`, `MRR`, and tie-induced ambiguity.
- **S3 (Graph prerequisite closure):** Test whether bounded 1-hop typed dependency expansion (`requires`, `precedes`) recovers mandatory prerequisite clusters while preserving H4's separation of semantic similarity from compatibility and authority.
- **S4 (Least-privilege discovery):** Verify that authority-first pre-filtering and on-demand `describe` reduce unauthorized tool exposure and tool-poisoning surface.
- **S5 (Latency and conditional `describe`):** Quantify the trade-off between lower LLM prefill latency and extra discovery round-trips, including H2-fenced conditional `describe` caching.
- **S6 (Single-MCP vs. A2A v1.0):** Characterize the efficiency crossover between vertical Single-MCP (deterministic tool/script calls), horizontal A2A v1.0 (multi-domain stateful delegation), and their orthogonal hybrid composition.

**Status (`NOT_MEASURED`).** Planned and in active formalization; live LLM tool-selection accuracy, real neural embeddings on public API catalogs, production gateway latency, real token billing, and live A2A v1.0 vs. Single-MCP workload traces are `NOT_MEASURED`. No production efficiency gains are claimed yet.

### How the 5% target will be evaluated {#custodium-code-a-measurement}

LLM participation in approximately 5% of familiar task runs is a **target, not an achieved result**. The metric divides runs with a model call anywhere in the complete chain by **all prespecified familiar, eligible runs**. Accounting includes request interpretation, the resolver, workers, retries and model-based validation. **Failed runs remain in the denominator and report.** Incomplete traces mean unknown participation, not zero; forbidden tasks are not added to improve the metric.

Equivalent tasks are compared across a model loop, fresh code generation, an admitted program and an ordinary handwritten workflow under the same rules. Evaluation includes quality, correct refusals, tokens, total cost and latency alongside model participation. Novel and deliberately incompatible tasks are analyzed separately. The protocol fixes task boundaries and evaluation conditions before experiments begin.

### Sequence and responsibilities {#custodium-code-a-delivery}

Progress depends on outputs: definitions and protocol, experiments and counterexamples, a bounded pilot, then further research and use. Known components may advance in parallel; one successful run does not validate the whole programme.

KC-Brain leads the scientific work, Agent-Brain develops agent integration, Custodium-Brain and Arcana-SWE handle runtime implementation and experiments, and Talomnia connects blueprints and skills. The programme continues existing work rather than creating a parallel task registry. These responsibilities do not assert that particular tasks have been accepted or completed.

Independent validation, achievement of 5%, total savings and production integration remain **NOT_MEASURED**. Publication of this plan is not publication of completed studies.

[Read the full programme: hypotheses, work, acceptance and sources](https://github.com/Arcanada-one/knowledge-contract/blob/main/roadmap/custodium-code-a/PROGRAMME.md)

[English](https://github.com/Arcanada-one/knowledge-contract/blob/main/roadmap/custodium-code-a/PROGRAMME.md) · [Русский](https://github.com/Arcanada-one/knowledge-contract/blob/main/roadmap/custodium-code-a/PROGRAMME.ru.md) · [简体中文](https://github.com/Arcanada-one/knowledge-contract/blob/main/roadmap/custodium-code-a/PROGRAMME.zh-Hans.md)

## Data Compression {#data-compression}

Compression makes data smaller. There are two kinds, and they promise different things.

**Lossless compression** gives back every byte of the original. It is right for programs, documents, logs and archives. One check decides whether it worked: the restored file is identical to the original.

**Lossy compression** gives back something close to the original. It is used for photographs, sound and video. Here "how small" means nothing without "how close", so every size must stand beside a measure of quality.

No lossless method can make every file smaller. There are fewer short files than long ones, so a lossless method that makes some files shorter must make others longer. A useful method fits the data that people really have.

This section studies both kinds: what can be proved, what must be measured, and how to compare methods fairly.

### What a fair comparison needs {#data-compression-comparison}

1. Count the whole file: header, palette, tables and side data included.
2. Decode with a separate program that receives only the compressed file, and any model it needs. State the size of that model.
3. Use test data that is public, named and fixed before the run. Never test on data the method was trained on.
4. Name version and settings of every tool.
5. Report time and memory beside size.
6. For lossy methods, compare at equal size or at equal quality, with more than one quality measure.
7. Write down before the run which result would refute the claim.
8. Publish losses as well as wins.

### Roadmap {#data-compression-roadmap}

| Direction | Work | State |
| --- | --- | --- |
| Study | Introduction to lossless and lossy compression | this page |
| Scientific works | How to compare a learned image codec fairly | planned |
| Scientific works | Limits of compact image descriptions | planned |
| Proofs | The counting argument: no lossless method shortens every file | planned |
| Proofs | The statements of "Limits of compact image descriptions" | planned |
| Engineering | A test procedure for image codecs that follows the eight rules | planned |
| Benchmarks | Lossless results on public data sets, published on [cubrim.com](https://cubrim.com/en/evolution/benchmark) | partly available |
| Benchmarks | Lossy image results | planned |

Proofs are written in Lean and published beside the work they belong to. Results of experiments are called measured, never proved.

## 1. What this roadmap covers

This is the complete reading map of the current agreed publication and research programme, not a claim that every future question has been anticipated. It covers the English corpus, readable naming, Russian and Simplified Chinese editions, primary-source assessment, the foundations sequence, evidence recovery and practical validation. Muneral remains the execution authority; these files define outputs and acceptance criteria, not a second task system.

The source baseline is [a0450428](https://github.com/Arcanada-one/knowledge-contract/tree/a0450428704fcd41b411203f2fc88c06c779610b), publication edition 1.1. The historical accepted catalogue at this source baseline contains 30 documents: nine papers, eleven specifications, six studies, a glossary, a bibliography and two appendices. The source snapshot checked on 14 November, [6a6f202f](https://github.com/Arcanada-one/knowledge-contract/tree/6a6f202f7f70be2ad3aea3369e45409761708596), contains 31 documents, including the Meaning Geometry research draft already integrated at `0892eeb1`; the historical 30-document baseline remains pinned. Meaning Bridge also remains `research-draft`. Site PR33 merged `f4b0eab1` and deployed the 31-document reader; neither site delivery nor source merge proves index admission. The two additional documents proposed in PR105 are outside this pinned inventory; a later integration requires a new source snapshot and denominator.

**Current direction (11 November 2026):** the operator restored engineering capacity. [Active Work](roadmap/EXECUTION_STATUS.md) governs autonomous scientific and engineering activity under existing review, CI, access and deployment gates. New paid experiments or widened permissions still need distinct authorization.

**Priority update (14 November 2026):** the operator prioritizes knowledge algebra, meaning geometry, meaning algebra, meaning theory and agent state. The [five-direction plan](roadmap/PRIORITIES_20261114.md) links each to existing work, executable increments and finite completion criteria. This explicitly authorizes coordinated parallel development instead of the earlier default manuscript sequence.

## 2. A finite release and an open research programme

A release is a finite selected set of exact documents and explicit limitations. Research can continue indefinitely without keeping that release permanently unfinished. The accepted English baseline is distinct from candidate revisions, runtime implementation, site deployment and index admission. A title-only correction changes bytes but not automatically the scientific argument or its epistemic status.

Default foundations preparation proceeds through Meaning Bridge, Semantic Bridge, Transformation Algebra, Semantic Geometry, Semantic Verification and Meaning Controls. The existing [foundations plan](roadmap/FOUNDATIONS_RELEASE_PLAN.md) retains the detailed per-unit acceptance and review obligations. Its six-unit reviewable package is a threshold for the default new foundations programme, not a new retroactive prohibition on later explicitly authorized paper revisions, material-error correction, the first-two-paper review or roadmap publication. The baseline exact-consumer pilot does not inherit advanced geometry prerequisites. A new costly run needs separate authorization and a prepared protocol.

## 3. Active work under the existing gates

| Workstream | Current artifact boundary | Next output | Acceptance boundary |
| --- | --- | --- | --- |
| Clear Names | The 31-document source snapshot at `6a6f202f` | Short names plus explanatory subtitles in English, Russian and Chinese; coherent source headers and catalogue | Unique accurate names, stable paths, explicit old-title mapping, unchanged scientific bodies |
| Russian and Chinese Editions | Source `6a6f202f` contains 26 body files per language, 52 of 62 slots; five are absent per language. The sidecar contains eight entries with recorded agent reviews, a separate count. | Author the remaining ten body files, then assess all 62 slots; preserve the historical PR76 checkpoint and count ancillary public text separately | Exact-source bindings, full sections, formulas, numbers, negations, tables and links; separately scoped fidelity review; file presence is not native review or website delivery |
| Source Audit | Historical bibliography screening is not full primary reading | Read sources supporting actual current claims and document novelty boundaries | Exact cited basis, explicit unavailable material, no borrowed claim presented as original |
| [Semantic Bridge](engineering/specifications/semantic-bridge/SPECIFICATION.md) | Bounded engineering draft in source main; broader review and runtime evidence remain separate | Define supported representations, protected observations, alternatives, loss and refusal | Bounded domains and interpretable positive/adverse cases |
| Transformation Algebra | Existing conditional paper, incomplete planned extension | Extend that same paper with typed profiles and countermodels | Precise assumptions and reconstruction limits; no parallel competing article |
| Semantic Geometry | Research draft in source main `0892eeb1` and deployed site `f4b0eab1`; index admission remains separate | Maintain bounded representations, distance/similarity, context and failures | No inference of truth, equivalence or authority from proximity alone |
| [Semantic Verification](engineering/specifications/semantic-verification/SPECIFICATION.md) | Research draft prepared; whole-specification review pending | Link claims, assumptions, exact versions, methods and observed outcomes | Proof, model check, implementation test and empirical comparison remain separate |
| Meaning Controls | New study planned | Derive examples now; report runs only when actually executed | Rights-cleared inputs, declared oracles, denominators, failures and limitations |
| Open Review | Existing contribution rules | Clear public guidance for humans and agents to submit version-specific objections | A reproducible objection can change or retract a claim; agreement count is not evidence |

See [Translations](roadmap/TRANSLATIONS.md) for exact coverage and [Work packages](roadmap/TASKS.md) for the retained detailed obligations. Their readable names take precedence in navigation; older F/RM labels remain compatibility identifiers only.

## 4. The full research work map

The [workstream register](roadmap/workstreams.json) names all 25 existing directions. The [detailed work packages](roadmap/TASKS.md) retain each gap, deliverable, adversarial control and acceptance criterion. The dependency graph retains its 25 nodes, 45 required-output edges and four advisory links. Readable labels do not create new tasks or modify that graph.

<!-- WORKSTREAM_TABLE -->

| Workstream | Artifact observation |
| --- | --- |
| [Claim Atlas](roadmap/TASKS.md#rm-01) | A selected corpus map exists; it is not an exhaustive accounting of historical claims. |
| [Verification Records](roadmap/TASKS.md#rm-02) | Bounded checker reports exist; a complete reviewed passport set is not established. |
| [Roadmap Publication](roadmap/TASKS.md#rm-03) | Roadmap source 161a01af was deployed through site main 1d29084a; KC-SWE reported served EN/RU/zh-Hans readback. Later source changes need a new build and review. |
| [Workgraph Reconciliation](roadmap/TASKS.md#rm-04) | Previously reported bindings are not a fresh Muneral reconciliation. |
| [Meaning Bridge](roadmap/TASKS.md#rm-05) | The complete foundations introduction is in the catalogue with research-draft status. |
| [Source Audit](roadmap/TASKS.md#rm-06) | PR67 contains historical bibliography triage; triage is not full reading of all primary sources. |
| [Semantic Bridge](roadmap/TASKS.md#rm-07) | The bounded [Semantic Bridge](engineering/specifications/semantic-bridge/SPECIFICATION.md) engineering draft is in source main; broader review and runtime evidence remain separate. |
| [Transformation Algebra](roadmap/TASKS.md#rm-08) | The transformation paper has conditional results; the planned algebra extension is not thereby complete. |
| [Meaning Cases](roadmap/TASKS.md#rm-09) | Analytic and synthetic examples exist; a new independent benchmark is not established. |
| [Falsification Register](roadmap/TASKS.md#rm-10) | Scoped reviews and counterexamples exist; no complete project-wide falsification register is claimed. |
| [Scaled Checks](roadmap/TASKS.md#rm-11) | Existing finite checks do not establish production or arbitrary-scale correctness; further checks require a matching authorized task, predeclared protocol and measured evidence. |
| [Semantic Geometry](roadmap/TASKS.md#rm-12) | The current Meaning Geometry manuscript is a research draft on source main; independent full-package review and held-out geometry evaluation remain open. |
| [Geometry Evaluation](roadmap/TASKS.md#rm-13) | No new held-out geometry result is claimed. |
| [Hybrid Retrieval](roadmap/TASKS.md#rm-14) | Architecture candidates do not establish a completed integrated consumer. |
| [Theory Traceability](roadmap/TASKS.md#rm-15) | The published claim-evidence index is bounded; a complete theory-to-live-code matrix remains open. |
| [Runtime Conformance](roadmap/TASKS.md#rm-16) | No all-system production conformance verdict; bounded verification may proceed only under the matching task, current authority and actual execution gates. |
| [Extraction Fidelity](roadmap/TASKS.md#rm-17) | The transcription study does not measure unrestricted semantic extraction accuracy. |
| [Agent Application](roadmap/TASKS.md#rm-18) | Agent Situation and Context Controls are research-draft artifacts in an Agent Application subprogramme. Finite checks, the draft engineering design, the planned LLM trial and production use have separate evidence boundaries. Advanced retrieval work remains separate from the baseline exact-consumer pilot. |
| [Current Authority](roadmap/TASKS.md#rm-19) | Policies and candidate controls are not proof of a live authorization boundary. |
| [Practical Utility](roadmap/TASKS.md#rm-20) | Six bounded studies are published; no general superiority or universal savings follows. |
| [Cross-Language Meaning](roadmap/TASKS.md#rm-21) | Body translation drafts and a semantic cross-language benchmark are distinct deliverables. |
| [Evidence Recovery](roadmap/TASKS.md#rm-22) | Retained evidence and documented historical recovery gaps coexist. |
| [Editorial Evaluation](roadmap/TASKS.md#rm-23) | The published single-section pilot reports a tie, not a measured general benefit. |
| [Corpus Integration](roadmap/TASKS.md#rm-24) | Typed reading maps exist; links are not proof and proposal pins are not a coherent release. |
| [Editorial Release](roadmap/TASKS.md#rm-25) | The current ten-paper reading inventory comprises eight baseline papers and two foundations research drafts; historical editorial-pass counts remain distinct. |

<!-- /WORKSTREAM_TABLE -->

A required edge means that the reviewed prerequisite output is needed for dependent acceptance or execution. It does not prohibit exploratory analysis. An advisory link informs work but never becomes a mandatory release gate. Output dependencies must be read by their names, not guessed from a numerical label.

### Agent Situation within Agent Application

The [Agent Situation](papers/agent-situation/PAPER.md) research draft examines initialization, changes of situation and bounded context. The separate [Context Controls](engineering/studies/agent-situation-controls/STUDY.md) research-draft study reports only the finite checks actually executed in its named scope. The [draft engineering design](roadmap/agent-situation/ENGINEERING.md) remains nonnormative, and the [LLM experiment plan](roadmap/agent-situation/EXPERIMENT.md) remains an unexecuted protocol until an authorized run produces its own evidence. The current candidate reading inventory contains 36 works, also including Semantic Bridge, Source Rule Checks and the Semantic Verification research-draft specification; the earlier pinned counts above retain their historical scope.

This subprogramme belongs to Agent Application and does not add a new roadmap identity. It does not replace that workstream's required outputs or declare its acceptance complete. Its exploratory finite checks do not impose new prerequisites on the baseline exact-consumer pilot. The research question is how an agent can expose the available, missing, changing and task-relevant parts of its situation without treating a compact context as complete knowledge or authority.

### Coordinated Work within Agent Application

The [Coordinated Work programme](https://github.com/Arcanada-one/knowledge-contract/blob/1e9aba657a580535cea4487c87fede13dff28c92/roadmap/coordinated-work/README.md), prepared on 18 November 2026, investigates organizational needs, competencies, work networks, resource constraints and evidence-backed agent decisions. It extends the organizational domain profile of Agent Situation and Context Assembly; it does not introduce a competing agent-startup theory or a new native artifact kind.

The initial evidence register retains 1,176 bibliographic records: 157 checked primary records and 1,019 citation candidates extracted from two older personnel-scheduling bibliographies. No complete critical full-text appraisal is claimed. Identity review retains 26 same-title/year groups and four near-title pairs; the number of unique scholarly works remains unresolved. The programme defines sixteen possible paper boundaries and seventy-two deliverable steps across nine phases. These are research-plan entries, not created or assigned Muneral tasks.

The first reproducible demonstration contains ten deterministic flow cases, one hundred case-period observations and 190 elementary checks. It distinguishes customer shipments, work in process and unmet demand, and does not validate an agent, a hiring policy or a real organization. The programme is repository-only preparation: publication documents, independent review, corpus admission and website delivery require their own later evidence and decisions.

The [execution programme](roadmap/coordinated-work/plan/PROGRAMME.md) expands these source steps into epics, task contracts, and a typed dependency graph. Its first epic covers announcements in the Journal, the three-language roadmap, repository navigation, and reconciliation with existing Muneral work. Source review, models, and domain stands may proceed in parallel after their specific inputs are accepted. The original seventy-two rows remain a provenance baseline; proposed tasks, dependencies, and owners do not establish native registration or execution status.

## 5. Practical validation under current authorization and evidence gates

| Capability | Content to prepare or verify | Evidence required for bounded authorized engineering |
| --- | --- | --- |
| Observable agent runs | Specify the exact subject, attempted operation and required observations | Real run records and a useful positive control; a screenshot or schema alone is insufficient |
| Faithful export | Define preservation of meaning-bearing fields, qualifiers and media | Tests of actual converter/renderer output, including omissions and unsafe structure |
| Source addressing | Define stable source/object/representation identity | Exact-source and locator readback, not a title or retrieval hit |
| Durable reading evidence | Specify retained bytes and complete append/write behavior | Corruption, malformed JSON, symlink, incomplete-write and crash-boundary tests |
| Required context | Distinguish preserving an obligation, discharging its prerequisites and current authority | Tests at actual model/tool dispatch; no execution from an obligation string alone |
| Safe routing | Specify profile support and permitted consumer capabilities | Unsupported-reader and wrong-recipient controls on actual routes |
| Recovery | Define what must survive interruption and restart | Retained history, correct continuation and no duplicate external effect |
| Resource boundaries | Define complete budgets and stopping behavior | Measured limits, positive completion and explicit exhausted-budget outcomes |
| Joint readiness | Define compatible source, reader, implementation and policy versions | A coherent end-to-end snapshot rather than several unrelated green checks |
| Storage integrity | Separate file digest, package-tree digest, registry pin and authority | Actual authenticated storage readback; synthetic fixtures remain synthetic |
| Cross-package relations | Specify typed evidence-backed endpoints and required dependencies from trusted requirements | Missing-obligation, changed-requirements, withdrawn-source and conflicting-relation controls |
| Source influence | Specify a comparison that changes the relevant source while controlling other inputs | Observed changes in the intended result; no inference of use from mere retrieval |

These streams refine Theory Traceability, Runtime Conformance, Agent Application, Current Authority and Corpus Integration. They summarize existing integration questions, not a second executable work graph. Candidate schemas, receipts and validators in open PRs remain candidates until their own review and acceptance. An unavailable engineering operation does not block independent content analysis.

## 6. Repository completion and later website handoff

Repository completion for this editorial pass means: all catalogue titles follow the naming canon; the complete reading list exists; all old canonical paths remain valid; roadmap deliverables are understandable; translation counts and remaining work are explicit; and checks report what they actually tested. It does not mean that all planned research is finished.

The later site handoff uses the accepted source SHA, not a mutable branch name. It must update cards, navigation, page titles, alternate-language labels, downloads, search metadata and roadmap links coherently. Compare actual served text, formulas, tables, source pins and mobile/desktop rendering. Do not reinterpret a title translation as a body translation. The [handoff specification](roadmap/SITE_DELIVERY.md) follows the currently authorized engineering work under explicit publication and deployment gates.

## 7. Sources, review and state

The catalogue, canonical documents, [claim-evidence index](engineering/studies/evidence-index.json), [historical recovery gaps](engineering/studies/historical-recovery-gaps.json), [foundations map](reference/foundations/README.md), existing roadmap definitions and exact linked PRs support the artifact inventory. This is an author-maintained editorial projection, not a fresh audit of all Muneral statuses. Report discrepancies rather than fabricating IDs or silently closing tasks.

Preserve negative results, comparator ties, unknowns and draft labels. Separate author checks from Agent-Brain's recorded review and from external human peer review. Any claimed completion must identify its subject, exact revision, evidence and limits. Future research is not an unbounded blocker to publishing a precise limited result.
