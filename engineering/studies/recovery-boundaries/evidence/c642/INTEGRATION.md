# C642 exact author input for existing H3 integration

This continues KC-SWE's C640 mapping and the existing scientific H3 / engineering output 5. It does not create a new work item. Native H3 Muneral binding remains NOT_MEASURED. An existing site-publication association is separate from the H3 work item; the native H3 work-item binding is NOT_MEASURED.

## Author revision and retained evidence

Use the corrected H3-STUDY.md, H3-ABSTRACT.ru.md and ENGINEERING.md identified in this directory's manifest. The original C640 packet remains immutable (retained internal record); its root manifest is historical. Eleven protected original model/input/runner/evidence files remain byte-identical in the retained internal packet; not every published input is an original. The published controller-replay.json, closure-scenarios.json and preserved-sources.json are labelled public derivatives with their own digests (see [origin.json](../origin.json)); `exact_match` flags refer to the retained internal evidence, not to public preregistration proof. The four C642 controls and their first/replay outputs are a separate author evidence set. C636 bounded non-author source rereview resolved the C634 textual findings; independent experimental validation remains NOT_MEASURED. Source revision does not increment science 0/5 or engineering 1/6.

The original model matched 20 frozen scenarios and three separate later controls. C642 did not rerun them. C642's four complete objects matched, including two adverse duplicate-effect histories. First output and controller replay are identical, 13,873 bytes, SHA-256 `7bf93e640b2de24cc7bc0d3f7e56a94389be7e866ef505320295981301682f98`. Production, arbitrary-concurrency coverage, actual-payload delivery and independent experimental validation remain NOT_MEASURED.

## Canonical placement and exact transformations

Canonical study remains `engineering/studies/recovery-boundaries/STUDY.md`. Place the reference design, abstract, model, runners and evidence under that study's `evidence/`, following the existing catalogue convention. C642 adds `evidence/c642/`.

KC-SWE's original integration mapping (retained internal record) proposed moving the original packet's nested `evidence/` into canonical `evidence/initial/`. The C642 preservation manifest and probe resolve the original `evidence/...` paths relative to their model root. To keep the declared runner and protected-source manifest byte-identical and directly runnable, the author recommends retaining that nested directory name: original `evidence/*` becomes canonical `evidence/evidence/*`. This is a path-preserving placement of historical evidence, not a second canonical study. Then, from canonical `evidence/`, the original commands and `python3 c642/run_closure_probe.py --output <fresh-basename>.json` resolve the same source layout.

If the integrator retains the `initial/` layout instead, record any necessary source/path adaptation explicitly and preserve the original runner, declarations and outputs as source evidence. Do not silently rewrite an original manifest or claim an adapted runner has the original source hash. Native results must bind the actual integrated sources.

The mapping's phrase "body bytes unchanged" must be qualified: adding catalogue front matter and relocating files requires declared relative-link transformations. At minimum:

| Source location | Original destination | Canonical destination with path-preserving evidence layout |
|---|---|---|
| STUDY.md | `model-results.json`, `review-results.json` | `evidence/model-results.json`, `evidence/review-results.json` |
| STUDY.md | `evidence/baseline-review-results.json` | `evidence/evidence/baseline-review-results.json` |
| STUDY.md | `c642/<file>` | `evidence/c642/<file>` |
| evidence/H3-ABSTRACT.ru.md and evidence/README.md | `H3-STUDY.md` | `../STUDY.md` |

Resolve all other relative links against their actual destination directories. Retain every original raw JSON result byte in the retained internal packet; published derivatives are separately labelled with their own digests in origin.json; report front-matter and link changes per file in the existing origin provenance record, with source and integrated digests. The author manifest inventories the author layout; it is not itself a claim that the canonical layout is byte-identical. A native output comparison may exclude the explicitly identified `python` version field when the interpreter differs, but not observations, source hashes, failures or arbitrary metadata. Where source adaptation changes hashes, report that separate binding directly.

## Titles, cards and roadmap paragraph

*Historical A-route instruction, superseded and not applied.* Under disposition B (KC-Brain, 2026-12-10) the study is integrated as engineering evidence, not as a catalogue reading work: no catalogue, names-registry or localization card entry is created, and no card hash is computed. The paragraphs below are kept as the original authoring input.

`author-strings.json` supplies the exact EN/RU/zh-Hans names, summaries and existing names-registry row. RU/zh-Hans cards stay `unreviewed`; no complete translated study is claimed. Compute `source_sha256` from final integrated STUDY.md after front matter and declared link changes. The helper's read-time manuscript hash is not that final hash.

The corrected Chinese roadmap paragraph changes only the first sentence to Arabic `6` and `1`; its remainder is byte-identical. EN/RU status paragraphs were compared at `knowledge-contract@8c49c74b2a759156a857c9d3061a1f96fbb9f0d6`. Their content retains the bounded accepted pilot, five open engineering results, five open scientific hypotheses and the unmeasured 5% target. This author comparison does not claim a native full-site build.

The English ROADMAP.md content is unchanged by the Chinese correction, so its author-source binding remains `e8dc932bcd88329f58f79ca39a830a9641567b53`. Site manifest commit bindings must use the final complete multilingual revision after this correction. Recompute the actual dependency closure and run the existing scoped checks and normal release process. The C639 prediction of four changed roadmap digests remains a prediction until checked against that exact final revision. Do not bypass the numeric localization check.

## Owner continuation

*Superseded in part under disposition B:* the catalogue/name/card entries named below were not created; only the study, its registry row and its evidence-index claims are integrated.

KC-SWE integrates the exact source, catalogue/name/card entries and evidence using the canonical working copy and current delivery process, then supplies source/check/release receipts. Agent-Brain reviews the corrected temporal and authority premises at an immutable revision. The author team's local replay is not that non-author decision. The owner retains deployment authority under its existing canon; this mail input grants none.
