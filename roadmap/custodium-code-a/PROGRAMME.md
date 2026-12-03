---
title: "Custodium and Code A: research and engineering programme"
language: en
status: proposed-research-programme
updated: 2026-12-03
---

# Custodium and Code A: research and engineering programme

[English](PROGRAMME.md) · [Русский](PROGRAMME.ru.md) · [简体中文](PROGRAMME.zh-Hans.md)

Date: 2026-12-03. Status: proposed programme of research and experiments.

**Objective:** establish which familiar tasks agents can execute through validated programs and explicit rules while preserving quality, current data and access restrictions. The target is LLM participation in approximately 5% of familiar task runs. Achievement of that target, total savings and independent validation of results: **NOT_MEASURED**.

Publishing this programme makes its questions, planned work and evaluation criteria available. It does not establish that the studies are complete or that every integration is operational.

## What we intend to change

When a suitable method already exists and has been checked, an agent should not need to choose operations and generate calling code again. It submits its need to a resolver. The resolver searches for authorized data, skills, blueprints or programs, checks applicability and arranges the result.

A sufficient existing method requires no generative worker. A request for new writing, additional information or new development can be assigned to a specialist worker, with the result returned through the same interface. The requesting agent does not have to choose a model.

A missing method starts a separate research process: find sources, compare approaches, prepare a candidate, test its boundaries and admit a suitable artifact for reuse. A generated answer does not automatically become an executable method.

Talomnia connects roles, competencies and blueprints. Custodium provides authorized access to operations and execution of admitted programs. The method is reused; parameters, data, caller identity and permissions belong to the current run.

## Scientific work: five hypotheses

### H1. An existing method reduces repeated model work

For a predefined class of typed tasks, an admitted program can preserve result quality while reducing model participation and total cost.

The planned study defines applicability, parameterization and cost boundaries. It compares execution of an existing method with repeated planning and code generation, accounting separately for preparation, validation, maintenance and subsequent runs.

Its outputs are definitions, a comparison protocol and a report of applicable conditions. The hypothesis fails if savings depend on omitted requirements, degraded quality or model calls hidden in other components.

### H2. Reuse requires timely invalidation

A successful previous run does not establish suitability after changes to an API, schema, data, program version, identity or permissions.

We will describe invalidation and readmission conditions. Permission checks at discovery, before target actions and before release of stored results will be examined, including results derived from several steps. Guarantees across service boundaries must state their assumptions.

The outputs are a change model and testable properties with counterexamples. Acceptance requires identifying detected changes, necessary refusals and unresolved cases. Data freshness and authorization remain separate checks.

### H3. Recovery must not repeat an unknown effect

After a response is lost, the system may not know whether an external action occurred. Running the program again does not resolve that uncertainty.

The study examines intent, execution, acknowledgement and redelivery. For each operation it identifies when a retry is justified, when reconciliation with the target service is necessary and when the outcome must remain uncertain.

Outputs include a recovery model and fault injection experiments. Tests look for unjustified repeated effects and false success reports. Properties depend on the target API; no universal exactly-once guarantee is assumed.

### H4. Retrieval proposes candidates; validation permits use

Textual or semantic similarity may locate a program without establishing matching intent, types, project or permissions.

We will examine candidate retrieval followed by explicit applicability validation, including ambiguous matches, stale descriptions, competing skills and similarly worded requests with different meanings.

Outputs are selection rules, failure examples and retrieval evaluation. Acceptance measures both missed suitable programs and incorrect admissions. Missing authorization must not become a request for a worker to find a workaround.

### H5. Investigating a gap produces a reusable skill

A separate investigation and admission process can turn unfamiliar tasks into reliable methods when its cost is justified by subsequent use.

The study describes the transitions from a gap to a candidate, testing, admission, observation and withdrawal. Transfer between compatible tasks and projects is evaluated without transferring individual permissions.

Outputs include the skill lifecycle and an evaluation of later use. Measurements cover time to admission, preparation and maintenance costs, reuse success and reasons for withdrawal. A catalogue entry alone does not demonstrate usefulness.

## Engineering work: six observable outputs

### 1. Describe an admitted program

Prepare consistent descriptions of versions, parameters, results, applicability conditions, required operations and resources, provenance and tests. Extend existing contracts without introducing a competing catalogue.

Acceptance: incompatible versions or parameters are rejected; drafts cannot execute as admitted programs; supporting evidence can be traced.

### 2. Implement the resolver and specialist worker path

Support selection of existing methods, ambiguous requests, worker waiting and result delivery. Distinguish missing data, missing methods, missing permissions and technical failures. Retain one logical request through immediate, pending and final replies; a pending reply is waiting, not a successful outcome.

Acceptance: the known typed path contains no hidden model call; new methods pass a separate admission process; denied access does not trigger generation of a bypass.

### 3. Preserve current identity and permissions

Check caller identity, operations, project and resources throughout execution. Releasing a stored result also requires current authorization.

Acceptance: reusing a program does not inherit another agent’s identity or old permissions. Tests cover changed bindings, revoked access and results produced by multiple steps.

### 4. Build comparison experiments and complete accounting

Provide reproducible tasks, initial states, result criteria and traces of all child calls. Account for models, tools, retries, validation and worker waiting.

Acceptance: each approach receives equivalent conditions; missing telemetry is marked unknown; input versions and rerun instructions are available.

### 5. Test counterexamples and recovery

Exercise API and schema changes, stale data, incompatible requests, lost responses, redelivery and partial completion.

Acceptance: an incorrect match is not presented as success; uncertain effects retain that status until reconciled; conclusions disclose target service limitations.

### 6. Run a live pilot and publish verifiable evidence

The first planned live test is authorized reading of each agent’s own Mailbox identity through Custodium, using two distinct agents. It checks identity correspondence, access separation and repeated execution with current bindings.

Acceptance requires sanitized request and outcome evidence, an implementation version and expected-behavior checks. This does not establish all mail operations. “Weekly report to Google Drive” remains an illustration until that integration is independently evidenced.

## How the approaches will be compared

Equivalent tasks will be run through four approaches:

- a model chooses actions on every run;
- a model generates fresh calling code on every run;
- a resolver selects a previously admitted program;
- an ordinary handwritten workflow governed by the same authorization and validation requirements.

The handwritten comparator tests the contribution of selection, transfer and knowledge management beyond an existing script.

Before experiments, the protocol fixes tasks, versions, permissions, quality criteria and failure handling. Familiar, novel and deliberately incompatible requests are reported separately. Repeated trials assess consistency; trial counts and uncertainty estimates are specified in advance.

The target metric is the number of familiar, eligible task runs containing at least one LLM call anywhere in the complete chain, divided by **all prespecified runs in that cohort**. Input interpretation, the resolver, workers, retries and model-based checking all count. **Failed runs remain in both the denominator and the report.** Forbidden tasks are not added to improve the percentage. Incomplete traces are marked unknown; they cannot be treated as zero model involvement or used to claim that the target has been achieved. Request-triggered research remains in the task chain even when labelled offline. Unknown participation is reported with explicit lower and upper bounds. Production execution and evaluation costs are reported separately, counting each cost once.

Alongside participation, report result correctness, correct refusals, call and token counts, total cost, median latency and tail latency. Program preparation and maintenance appear separately and contribute to total cost over a prespecified reuse horizon.

The protocol separates initial preparation from reuse of an already prepared method. Held-out task families are reserved in advance for transfer evaluation and are not used to develop programs or tune selection. Expected results and external effects are checked against independent expected states and observations, not only an LLM’s opinion. Result caching, semantic candidate selection and program reuse are evaluated separately so that the benefit of one mechanism is not attributed to another. Reproducible orchestration does not imply unchanged external data.

## Progress depends on outputs

**First: definitions and protocol.** Task boundaries, comparison approaches, quality requirements and accounting rules become available for review.

**Next: experiments and counterexamples.** Instrumentation works and both ordinary and failure scenarios have been exercised. Reports distinguish properties of a model from observed implementation behavior.

**Then: a bounded live pilot.** Evidence exists for two agents and the selected operation. Expansion follows demonstrated conditions rather than a single successful example.

**Afterward: further research and use.** Errors and operational observations refine hypotheses, programs and admission rules. Positive, negative and inconclusive findings receive the same reporting discipline.

## Responsibilities and evidence status

KC-Brain leads scientific framing, protocol development and interpretation. Agent-Brain develops agent contracts and integration. Custodium-Brain and Arcana-SWE handle runtime implementation and engineering checks. Talomnia connects competencies, blueprints and suitable programs.

The programme connects to the existing roadmap areas Theory Traceability (RM15), Runtime Conformance (RM16), Current Authority (RM19) and Practical Utility (RM20). H1–H5 label hypotheses, not new tasks. These are areas of responsibility, not assertions that particular tasks have been accepted; existing tasks and documents retain their identifiers.

Independent validation, achievement of 5%, production benefit and complete integration remain **NOT_MEASURED** until relevant evidence is available.

## Primary sources and applicability limits

- [Cloudflare Code Mode](https://blog.cloudflare.com/code-mode-mcp/) describes API search and execution of calling code. It informs one comparator, not our 5% target.
- [Zanzibar](https://research.google/pubs/zanzibar-googles-consistent-global-authorization-system/) studies consistent authorization amid permission and object changes. Equivalent Custodium properties require their own model and tests.
- [AWS: Making retries safe with idempotent APIs](https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/) examines request intent, retries and side effects. Applicability depends on the target operation’s contract.
- [Voyager](https://arxiv.org/abs/2305.16291) studies an executable skill library in Minecraft. It provides a reuse example; its results do not establish performance on workplace APIs.
- [τ-bench](https://arxiv.org/abs/2406.12045) evaluates tasks involving tools, policies and repeated trials. Its approach informs evaluation, while this programme needs its own task set.
- [Canon’s nanoimprint announcement](https://global.canon/en/news/2023/20231013.html) supplies the analogy in “Agents without LLMs: 14-nanometre technology.” Changing a manufacturing method is an analogy, not evidence for this agent architecture.

[Return to the roadmap](https://contract.place/en/roadmap/#src-custodium-code-a)
