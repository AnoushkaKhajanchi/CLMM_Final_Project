# Failure analysis of all development questions

Completed agent-assisted review of all 40 development questions across four writer variants: **160 stored-memory answers, their 160 paired full-context answers, and all 99 incorrect stored-memory cases**. This work is on the local `failure-analysis` branch. Inputs are read directly from pushed commit `c505a1b6f4f10c249396627cd9438a768734d418`; no earlier unpushed analysis is imported.

Start with the [failure analysis report](FAILURE_ANALYSIS_REPORT.md). For all individual cases use the [40-question review](results/QUESTION_REVIEW.md). The [numeric tables](results/FAILURE_TABLES.md) show denominators and paired controls.

The [finer question-pattern report](PATTERN_ANALYSIS_REPORT.md) compares subject matter, number of links, position/number of changed relations, update spacing and recency. [Pattern tables](results/PATTERN_TABLES.md) and [question features with per-variant counts](results/question_patterns.json) support every comparison. The strongest patterns concern conflict structure; topic and timing effects remain uncertain.

## Main observations

- Required gold-mapped source assertions are present in 98 of the 99 incorrect cases, including one checked spelling variation. Three MH question wordings are ambiguous, so presence is not proof of unambiguous entailment in those cases.
- 69 wrong answers are compatible with a visible superseded fact/path. This is evidence compatibility, not proof of the model's internal reasoning. One belongs to an ambiguous question; exclusive review categories count 68.
- 18 wrong answers hit the output cap without a final answer. One of these also has an independently observed support-storage gap.
- 78 wrong answers also have an incorrect paired full-context answer. This does not rule out concurrent writer defects.
- 34 of the 61 correct stored-memory answers also have old/latest co-presence on a required relation. Co-presence alone is not a sufficient explanation of wrong answers.
- The only required support gap is Qwen MH question 88, source 151. It coincides with missing-ID update errors, and the needed answer `Arabic` is absent from that reader prompt. The response also caps, so no single cause is assigned.

## Files

| File | Purpose |
| --- | --- |
| `FAILURE_ANALYSIS_REPORT.md` | Methods, counts, six representative cases and conclusions |
| `ANNOTATION_GUIDE.md` | Label rules, uncertainty, evidence standards and human-review status |
| `support_map.json` | Post-hoc source chains for all 40 questions, alternative paths, three ambiguity flags |
| `analyze_failures.py` | Reproducible CPU audit reading committed ZIP bytes |
| `test_failures.py` | Seven regression and end-to-end checks |
| `results/QUESTION_REVIEW.md` | Readable review of all questions with four variants side by side |
| `results/case_ledger.json` | All 160 variant/question records: support, note IDs, writer traces, predicted/gold answers, labels |
| `results/question_ledger.json` | Same records grouped by the 40 unique questions |
| `results/summary.json` | Archive/code hashes, metadata, error counts, paired outcomes and comparisons |
| `results/FAILURE_TABLES.md` | Failure counts by variant/task and denominators |
| `results/failure_dispositions.png` / `.svg` | Figure for the report or slides |

## Reproduce on CPU

From the repository root:

```bash
python3 week_4/failure_analysis/analyze_failures.py
python3 week_4/failure_analysis/analyze_patterns.py
python3 -m unittest discover -s week_4/failure_analysis -p 'test_*.py' -v
```

The audit uses Python's standard library and the committed Week 2 relation parser. Matplotlib is required only for the plot; `--no-plots` skips it. No model weights, GPU, network access, external scoring model or paid API is used. The pinned Git objects must be available locally. Raw source archives are not extracted or modified, and archived notebook code is never executed.

The analysis deliberately retains the benchmark's original scores and gold answers, including ambiguous questions. It supplies no “corrected” model answers or new experimental claims. Source histories are shared and results are development-only. Hardware and baseline manifest caveats remain material.

This is an agent-assisted analysis, not three-person human annotation. Every record says human sign-off is not recorded. No inter-rater agreement is claimed. No new GPU run was performed. The report can be used directly as a failure-analysis section, with its qualifications preserved.
