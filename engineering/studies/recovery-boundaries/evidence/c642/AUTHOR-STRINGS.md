# C642 author strings

Author-prepared strings for the existing publication task; RU and zh-Hans cards remain **unreviewed**. H3 native task ID and cost: **NOT_MEASURED**.

## Roadmap correction

**Source:** knowledge-contract `8c49c74b2a759156a857c9d3061a1f96fbb9f0d6`, Chinese blob `0840c25fcbd52ea4cdd44cfce00d34eac2988e11`. The English source is repository-root `ROADMAP.md`; the requested `roadmap/ROADMAP.md` is absent at that pin.

**2026-12-09.** 工程进展：6 项产出中已有 1 项通过验收。两个代理通过 Custodium 读取各自在 Mailbox 中身份的有限试点，已有脱敏的请求与结果证据、实现版本引用及预期行为检查。其余五项工程产出和全部五项科学假设仍未完成。这并不证明 Mailbox 的完整功能，也不证明已达到模型参与运行比例为 5% 的目标。

| Paragraph | UTF-8 bytes, excluding newline | SHA-256 |
| --- | ---: | --- |
| Before | 406 | `38b552136c1e5d434dd8352dada9903e48fe24c53fa9030e361c9fc17b46c24e` |
| After | 405 | `9b024837ce5b4b57b6df344f9d9416fa947114e050046ff42fa158da00a53750` |

Only the first status sentence changes, from Chinese numeral words to `6` and `1` with spacing. Existing `其余五项` and `全部五项` remain. Programme definitions and all remaining paragraph bytes stay unchanged.

The newly authored finite comparison finds the same status-number multiset `{1: 1, 5: 1, 6: 1}` in English, Russian and corrected Chinese; original Chinese lacks `1` and `6`. All four have the same ISO date tokens. **This is not a native localization or build check.**

## H3 names and cards

### en

**Short title:** Recovery Boundaries

**Subtitle:** evidence-guided retries after uncertain external effects

**Card summary:** This study describes a conditional recovery model that admits retries under explicit idempotency guarantees or evidence of no effect with closure of every prior attempt, applies current authority separately to action, lookup and result release, and reports bounded author observations without claiming production validation or independent acceptance.

### ru

**Short title:** Границы восстановления

**Subtitle:** Повторные попытки на основании свидетельств при неизвестном исходе внешних действий

**Card summary:** Исследование описывает условную модель восстановления, допускающую повторы при явных гарантиях идемпотентности либо при подтверждённом отсутствии эффекта и невозможности позднего выполнения всех предыдущих попыток, отдельно учитывает текущие полномочия на действие, сверку состояния и выдачу результата и приводит ограниченные авторские наблюдения без заявления о производственной проверке или независимой приёмке.

### zh-Hans

**Short title:** 恢复边界

**Subtitle:** 外部操作结果不确定时基于证据的重试

**Card summary:** 本研究提出有条件的恢复模型：重试须有明确的幂等保证，或有证据证明此前所有尝试均未产生效果且不可能在之后执行，同时分别检查操作、状态核查和结果交付的当前权限；证据限于作者开展的有限检查，不构成生产验证或独立验收。

## Integration boundaries

- Replace the one exact Chinese roadmap status paragraph against the pinned source blob; preserve all other bytes and existing programme definitions.
- Add names_json_row to the existing naming registry under the selected slug; no new naming schema.
- Integrate RU and zh-Hans card strings under existing publication-localization.json with status unreviewed and the final source hash.
- Retain the Russian abstract as evidence, not a full rendition, and retain Chinese as a card only.
- Run the native localization/build checks in the authorized KC-SWE environment after integration; the finite comparison here does not replace them.

RU has an existing abstract only; zh-Hans has a card only. Neither implies a translated full body. The cards contain no scenario/control counts, make closure cover every previous attempt, and keep current action, lookup and release authority separate. Production validation and independent acceptance are not claimed.

The JSON contains exact before/after strings and diff, source blobs, semantic review, observed finite-comparison results, registry row and card payloads.
