# Tools

Bounded repository checks and fixtures. They are author-side engineering
controls: they are not independent scientific review, production verification,
or a substitute for manuscript peer review.

## Cross-package overlay preparation

`cross_package_overlay.py` is a **bounded producer-side preparation** for the
G11 draft model in `reference/relations/CROSS-PACKAGE-OVERLAY.md` section 3. It
evaluates one candidate overlay over **exactly two distinct canonical English
packages**, with endpoint identity = the complete eight-part tuple from overlay
§2.

**Fail closed (default deny).** A passing/inspectable status is returned only
after every A10 condition is affirmatively established:

- **R1 endpoint identity.** Each endpoint requires `package_id`,
  `package_manifest_digest`, `release_id`, `component_id`, `object_id`,
  `representation_id`, `representation_digest`, and `source_anchor`. Digests use
  `algorithm == "sha256"`, `value` 64 lowercase hex, and non-empty string
  `byte_domain` / `source_revision`. The endpoint's `package_manifest_digest`
  must equal its package (A or B) digest; a valid-but-different sha256 refuses
  (`endpoint_digest_mismatch`). `representation_digest.source_revision` must
  equal the endpoint `release_id`. **Representation binding (KC-SWE reading of
  overlay §2, pending KC-Brain confirmation):** each package requires a
  non-empty `representations` map
  `representation_id -> {representation_digest, language}`. The endpoint's
  `representation_id` must be a key in its package map and
  `representation_digest` must equal the declared digest on all four fields
  (`representation_identity_mismatch` otherwise). Declared representation
  `language` must be `"en"`; if `endpoint.language` is present it must equal
  that declared language (`rendition_endpoint_refused`). The fixture id
  `canonical-en` is not a rule — only a test label.
- **Packages.** `language == "en"` and `canonical is True` on both packages;
  `from`/`to` pins match packages A/B; `grounding.from_anchor` /
  `grounding.to_anchor` equal the endpoint `source_anchor` values.
- **Permissions.** Current `permitted: true`, `accessible: true` and
  `revoked: false` (all three present booleans) on both request pins.
- **R2 review binding.** `overlay_revision` and `relation.relation_id` must each
  be a non-empty string before any equality (`malformed_input` otherwise; no
  default revision and no inference from the A/B release pair). Among reviews
  whose release pins equal the request pins, select those whose
  `relation_id` and `reviewed_edge_revision` are also non-empty strings and
  equal those overlay identities (order-independent). A review missing a typed
  identity never binds. With none, refuse (`review_edge_mismatch` /
  `review_missing`) or, on the A5 unresolved path, `no_bound_edge_review`. With
  more than one bound review that disagree on `verdict`, refuse
  (`review_verdict_conflict`). The selected review requires non-empty string
  `reviewer` distinct from relation / package authors, `verdict == "accepted"`,
  non-empty string `scope` compatible with assessment scope, and
  `pin_manifest_digests` equal to package A/B manifest bytes.
- **Review / result boundary (Round 9).** Independent-review selection returns a
  tagged `ReviewSelection` (`refusal` **or** `review`); callers never infer the
  kind from a caller-controlled key such as `status`. Every emitted report is
  built by `outcome()` / `seal_report()` with `effects_authorized`,
  `execution_granted`, and `proof_promoted` fixed `false` by the evaluator. An
  input review object is never returned or merged into a report. Pin-matching
  reviews that carry output-reserved keys (`status`, `reason_code`,
  `also_reason_code`, `effects_authorized`, `execution_granted`,
  `proof_promoted`, `bounded_preparation`, `released_schema`) are refused as
  `malformed_input`; those keys never shape the verdict.
- **R3 comparability.** For `compares_with`, all four `PREMISE_OVERLAP_FIELDS`
  pairs (units, quantifier scope, conditions, valid time) must be present
  **non-empty strings** and equal — the same constant as the A5 path.
  Missing/empty/non-string on either side → `inspectable_unresolved` /
  `unit_scope_unresolved` (never counts as equal). Unequal time/conditions →
  `conditions_incompatible`. Unequal units/scope or `unit_scope_aligned is not
  True` → `unit_scope_unresolved`. `unit_scope_aligned` does not waive any
  missing field.
- **A3 / A9 order.** Unresolved mandatory dependencies are evaluated before the
  copied-support early return. A3 and A5 early returns keep
  `unresolved_mandatory` when an incomplete closure exists (primary reason
  `use_closure_incomplete` / more precise A9 codes).
- **A5 contradiction (KC-Brain / Agent-Brain Round 7).** Metadata equality plus
  `harmonized: true` is **not** proof of contradiction. Retention requires all
  of: (1) non-empty relation `common_assumption` (assertions or grounding; KC-SWE
  field map — **not** `conditions`, which remains one of the four overlap pairs);
  (2) affirmative equal peer overlap fields; (3) an R2-bound accepted review
  whose non-empty `evidence` string records why both propositions cannot hold in
  that domain. The evaluator validates **record presence and bindings only**; it
  does **not** prove natural-language incompatibility (`nl_incompatibility_proven:
  false` on retention). Missing/empty `common_assumption` →
  `inspectable_unresolved` / `common_assumption_missing`. Missing overlap →
  `premise_overlap_unproven`. Unequal overlap → `premise_alignment_unsupported`
  (unresolved, both statements retained — **not** `conditions_incompatible`
  refusal). Missing bound review → `no_bound_edge_review`. Bound review without
  non-empty `evidence` → `no_bound_incompatibility_assessment`. Missing/revoked
  access and malformed identity keep their refusals.
- **A9 completeness bound to trusted requirements (Round 7).** Caller
  `mandatory_dependencies` with every `discharged: true` is **not** enough for
  `prerequisite_closure_complete`. Closure requires `context.task_requirements`
  with non-empty `revision` R and `members` (qualified id strings; duplicates in
  `members` → `malformed_input`). Each member must appear exactly once among
  discharges; each `discharged: true` needs a non-empty `witness_ref` (a recorded
  reference, **not** proof of admission — admission remains NOT_MEASURED).
  Missing R → `requirements_revision_missing`; omitted member →
  `use_closure_incomplete`; duplicate discharge aliases →
  `requirements_member_duplicate_discharge`; unknown extra →
  `requirements_unknown_member`; discharged without witness →
  `discharge_witness_missing`. **Absent set** = no `task_requirements` key.
  **Explicit empty set** = `members: []` with non-empty
  `empty_set_justification` (and no discharge members).

Missing fields, non-string `path` when present, `rendition_of` relation edges,
path segments named `translations` (any case), and same `package_id` on both
sides are typed refusals (exit 1). Malformed shapes yield `malformed_input`;
`evaluate()` and the CLI never crash without a JSON refusal report. Input is
read at most `MAX_INPUT_BYTES+1` bytes.

It is **not** independent scientific review, production validation,
authorization, an execution grant, or a released wire schema. `book-package/2`
stays unchanged. Unknown overlay profile versions fail closed.

```sh
python3 -B tools/cross_package_overlay.py --input /path/to/document.json
python3 -B -m unittest tools.test_cross_package_overlay -v
```

Exit codes:

| Code | Meaning |
| --- | --- |
| `0` | Accepted/complete inspectable outcome (`inspectable`, `prerequisite_closure_complete`, `accepted`) |
| `1` | Typed refusal (always with a JSON report) |
| `2` | Usage error |
| `3` | Incomplete-but-inspectable (`inspectable_unresolved`, e.g. A2 unit/scope, A5 alignment/evidence gaps, or A9 use-closure) |

A missing report must never be read as pass. `request_pins` and matching review
pins must contain exactly keys `A` and `B` selecting the overlay package
releases. Permission flags `permitted` / `accessible` / `revoked` must all be
present real booleans with the affirmative A10 values above; A9 `discharged`
must be a real boolean. Duplicate JSON keys are refused at load. This
preparation never sets `effects_authorized: true`.

### NOT_MEASURED

- live Muneral producer package admission or KCLIVE-08 task closure
- independent scientific peer review of candidate relations
- production authorization, delivery or durable effect identity
- rendition/K8 sidecar endpoint verification
- overlays beyond exactly two canonical English packages
- released `cross-package-relations` wire schema registration

## Assessed-coverage finite oracle (Layer S)

`assessed_coverage_oracle.py` is a **network-free finite semantic/structural
oracle** for the Agent-Brain assessed-coverage acceptance packet (PR comment
6734249466 / Muneral e445c6a4). It evaluates one trusted fixture snapshot:
binding `B0`, derived mandatory set `R*`, member rules (conjunctions and
independence), evidence provenance/origin, assessments, NA decisions,
conflicts, evaluation time, revocation/validity, and unavailable/denied
service markers.

**Fail closed for untrusted premises.** Only fixture fields marked
`trusted_test_premise: true` count as premises. A caller boolean such as
`trusted=true` is never a premise. Every report is built through `outcome()` /
`seal_report()` with `effects_authorized: false` and
`scope: synthetic_semantics_only`. Input must not supply evaluator output keys.

Fixtures live under `tools/fixtures/assessed-coverage/` — one concrete variant
per file (`S01.json`, `S08a-absent.json`, …, Round-2 `K01`–`K10` bypass
closures, Round-3 `K11`–`K16` order/trust/NA/boolean, Round-4 `K17`/`K17b`
support-time and `K18`/`K18b` NA+wrong-bound pins, Round-5 `K19`–`K21e`
identity/applicability pins, Round-6 `K22`–`K22f` NA-must-not-mask
established-violation pins). Each file pins an `expected` block (verdict +
reason codes) before execution; the runner never chooses fail vs unknown.
Member definitions and NA decisions require `trusted_test_premise: true` and a
B0 binding object on each NA; assessments require a B0 binding and a checked
member-specific entailment; document `reviewer_revision` / `rule_revision` are
pinned; current-use signals and RFC 3339 offset times are required;
trusted-premise booleans must be exact JSON booleans; malformed collection /
inventory shapes and conflicting evidence identities fail closed.
Assessment-discharged members require demonstrated `support_time` (common
snapshot; mixed/absent ⇒ `temporal_support_unverified`); NA-discharged members
are exempt from the common-snapshot obligation, but a trusted B0-bound
`applicability_violation_established: true` still forces FAIL (F3). Assessment
integrity is evaluated before NA discharge. List order — including candidates
within a member and NA decisions — does not change the closure. See
`assessed-coverage-oracle-report.md`.

```sh
python3 -B tools/assessed_coverage_oracle.py --input tools/fixtures/assessed-coverage/S01.json
python3 -B -m unittest tools.test_assessed_coverage_oracle -v
```

Exit codes: `0` pass, `1` fail, `3` unknown, `2` usage. Layer N (N01–N06) is
**NOT_MEASURED**. This oracle is not production trust, admission or authority.

## RM-04 workgraph reconcile harness

`reconcile_workgraph.py` is an **isolated replay / dry-run** that compares a
roadmap definition (`roadmap/dependencies.json` shape) with a synthetic tracker
snapshot (`rm04-tracker-snapshot/1`). It reports bindings, unbound RMs,
missing / excess / reversed edges, external edges and typed disagreements. It
never repairs state, never calls Muneral or a tracker API, and never merges
conflicting statuses. Reports carry `disagreement_detected` (bool) and
`effects: "none"` (dry-run marker; never a permission). There is no
`execution_authority` field.

Advisory `informs_not_blocks` links keep the ordered source pair
(`from` informs `to` but does not block `to`). Snapshot / CLI option
`related_to_orientation` is `ordered` (exact from→to; reverse → exactly one
`reversed_edge` for that expected pair, without a duplicate `missing_edge`;
pair not matched; raw observed from/to kept in the detail; absent in both
directions → `missing_edge`) or `unverified` (default: reverse →
`advisory_direction_unverified`, exit non-zero / hold; not matched and not an
accepted reversal; already non-duplicating vs `missing_edge`). A reversal is
never an equivalent/undirected match in any mode. The 45 `depends_on`
comparisons stay ordered; external `related_to` edges stay separate. Status
conflict is the union of per-RM `tasks[].status` and `status_records[].status`
(more than one distinct value → `conflicting_status`, no selected status).

```sh
python3 -B tools/reconcile_workgraph.py \
  --definition roadmap/dependencies.json \
  --snapshot /path/to/synthetic-snapshot.json
python3 -B tools/reconcile_workgraph.py \
  --definition roadmap/dependencies.json \
  --snapshot /path/to/synthetic-snapshot.json \
  --related-to-orientation ordered
python3 -B -m unittest tools.test_reconcile_workgraph -v
```

Exit codes: `0` agreement, `1` disagreement / typed refusal (JSON report always),
`2` usage or unreadable input. Reason codes include `duplicate_rm_binding`,
`alias_conflict` (both `rm_label` and `binding` present and disagree; neither
selected; identical dual keys are accepted), `conflicting_status`,
`reversed_edge`, `advisory_direction_unverified`, `missing_edge`,
`excess_edge`, `external_depends_on`, `unknown_rm_label`, `unbound_rm`.

## Retrieval-context checker

`verify_retrieval_context.py` binds the accepted retrieval-and-context paper
bytes (`PAPER_SHA256` and `PROTECTED` digests) and runs finite abstract
selection/delivery controls. CI must invoke it explicitly; a green
publication-integrity job that never ran the checker is not a pass for this
control.

Title-only projection (`--title-only-against <git-blob-or-path>`) proves that a
candidate differs from pinned accepted bytes only in a constrained title shape:
front-matter `title` may change; `subtitle` / `short_title` may be added or
changed; `previous_title` may be added and must equal the accepted title;
before the H1 at most the MD033 markdownlint comment, an `<a id>` whose id is
the GitHub slug of the accepted H1, and one blank line; the H1 must equal a
hash-space prefix plus the new title text. Every other byte must stay
identical. It does not judge the new name. Any other change refuses with a
typed reason and a non-zero exit.

```sh
python3 -B tools/verify_retrieval_context.py \
  --paper papers/retrieval-and-context-composition/PAPER.md
python3 -B tools/verify_retrieval_context.py \
  --paper papers/retrieval-and-context-composition/PAPER.md \
  --title-only-against 9311c0d157d5a926e3c08f6a087a53866064f4e0
python3 -B -m unittest tools.test_verify_retrieval_context -v
```

## Pinned-link reachability (warn-only)

`pinned_link_reachability.py` lists every `https://github.com/<owner>/<repo>/(blob|tree|commit)/<sha>` link in the
tracked tree. For each linked commit it reports whether the commit is on main, is present but off main, is ambiguous,
or is absent. With `--against <dir> <owner/repo>[@ref]` it checks links that point into another repository. Exit codes:
0 when every link is on main, 1 when any link is not, 2 on a usage error.

This file is a vendored copy, byte for byte, of the KC-Brain tool in the collective mailbox
(`docs/knowledge-collective/roles/KC-Brain/topics/legacy-pr-disposition/pinned_link_reachability.py`, git blob
`21c6f427258bbbd9195b80bd3082db6e5059ffbd`). Its sha256 is checked in CI. A change reaches this repository only through
a new pinned copy.

CI runs it on every push to main in the job `pinned-link-reachability`. The job is warn-only (C658): the JSON goes to
the step summary, and a result outside the baseline (below) raises a warning, not a failure. It never calls the GitHub API (`--pulls` is
not used).

The baseline `tools/pinned_link_baseline.json` lists the accepted links (KC-Brain ruling, collective mailbox service
message 12578). `check_pinned_link_baseline.py` compares each report with it. It warns on a finding outside the baseline,
on a new citing path or a changed state for a listed commit, and on a stale entry: a listed commit that is on main now,
or that no tracked file links to any more. An entry is added only by a KC-Brain ruling cited in `ruled_by`. Anyone may
remove an entry, in the same commit that makes it stale. The baseline is refused if any entry lacks a full 40-hex sha,
state, citing paths, reason, pull request number, merge commit or ruling.

Baseline on 7657ff5b: three pre-squash commits of merged pull requests #113 (`dec63e46`, off main) and #86 (two absent
commits). The pull request of each commit was checked through the GitHub commits API before the entry was written.
Promotion to blocking needs a KC-Brain ruling after 10 consecutive pushes with no finding outside the baseline and no
stale entry.
