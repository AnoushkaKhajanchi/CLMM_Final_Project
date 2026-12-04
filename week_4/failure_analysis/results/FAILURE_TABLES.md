# Failure counts

All cases are development observations from one shared source history. Counts are descriptive; overlapping labels are not causal percentages.

| Variant | Task | Wrong /20 | Cap + no final | Support unverified | Wrong support tag | Tool-linked gap | Obsolete path compatible | Wrong with support | Ambiguous question |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Qwen | SH | 7 | 2 | 0 | 0 | 0 | 5 | 7 | 0 |
| Qwen | MH | 19 | 3 | 1 | 0 | 1 | 12 | 18 | 3 |
| Memalpha baseline | SH | 8 | 0 | 0 | 0 | 0 | 8 | 8 | 0 |
| Memalpha baseline | MH | 18 | 5 | 0 | 0 | 0 | 12 | 18 | 3 |
| Memalpha prompted | SH | 5 | 1 | 0 | 0 | 0 | 3 | 5 | 0 |
| Memalpha prompted | MH | 17 | 4 | 0 | 0 | 0 | 11 | 17 | 3 |
| Memalpha retrieval | SH | 6 | 1 | 0 | 0 | 0 | 4 | 6 | 0 |
| Memalpha retrieval | MH | 19 | 2 | 0 | 0 | 0 | 14 | 19 | 3 |

Each label uses the incorrect answers in that row as its denominator. Support/unresolved-conflict observations for correct cases are retained separately in summary.json.

## Paired controls

### Qwen

| Task | Stored wrong / full correct | Both wrong | Stored correct / full wrong | Both correct |
| --- | --- | --- | --- | --- |
| SH | 5 | 2 | 1 | 12 |
| MH | 1 | 18 | 1 | 0 |

### Memalpha baseline

| Task | Stored wrong / full correct | Both wrong | Stored correct / full wrong | Both correct |
| --- | --- | --- | --- | --- |
| SH | 6 | 2 | 1 | 11 |
| MH | 1 | 17 | 2 | 0 |

### Memalpha prompted

| Task | Stored wrong / full correct | Both wrong | Stored correct / full wrong | Both correct |
| --- | --- | --- | --- | --- |
| SH | 3 | 2 | 1 | 14 |
| MH | 0 | 17 | 2 | 1 |

### Memalpha retrieval

| Task | Stored wrong / full correct | Both wrong | Stored correct / full wrong | Both correct |
| --- | --- | --- | --- | --- |
| SH | 4 | 2 | 2 | 12 |
| MH | 1 | 18 | 1 | 0 |

## Exclusive review dispositions

These prioritize budget failure, then unverified support, then question ambiguity, then an obsolete-path-compatible answer, then another incorrect answer with support. They describe review triage, not proven root causes.

| Disposition | Count among incorrect answers |
| --- | --- |
| obsolete_path_compatible | 68 |
| budget_no_final | 18 |
| question_ambiguous | 8 |
| other_reader_error_with_support | 5 |
