# Failure analysis of the four development runs

Analysis date: 4 December 2026. Evidence snapshot: pushed Git commit `c505a1b6f4f10c249396627cd9438a768734d418`. No new model inference was performed. This analysis does not use earlier unpushed reports or their derived results.

## Main finding

The answer errors are largely associated with failure to use the latest supplied evidence, rather than an absence of the required source assertions. Of **160 stored-memory answers**, **99 are incorrect**, spanning **31 of the 40 unique questions**. Required gold-mapped source assertions are located in the actual reader input for **98/99 incorrect answers**, allowing one explicitly checked spelling variation. This count includes gold-compatible interpretations of three ambiguous questions; it is not a claim that all questions are unambiguously answerable as written.

**69/99 wrong answers are compatible with a visible obsolete assertion or chain**, and **18/99 hit the output cap without a final answer**. **78/99 also have an incorrect paired full-context answer**. These observations overlap and do not establish independent causal contributions. The single mapped support gap is Qwen MH question 88; its failed storage operation and capped answer both matter.

Old/latest co-presence also occurs in **34/61 correct answers**. The reader can therefore sometimes answer correctly despite unmerged memory. Co-presence is a memory-management observation, not a sufficient explanation for a specific answer error or a validated active stale-memory rate.

## Scope and review method

We reviewed all 20 single-hop (SH) and 20 multi-hop (MH) development questions across Qwen, Memalpha baseline, prompted Memalpha and retrieval Memalpha. The same 455-fact history underlies both tasks; the 40 questions and their repeated answers are not independent histories. Each case pairs the stored-memory answer with its full-context control, giving 320 benchmark records. The raw ZIPs contain 224 writer events and 24 basic/support reader controls.

For each question, a post-hoc source path identifies the latest source fact or multi-hop chain needed for the gold answer. Required paths and evidence-compatible older alternatives are listed in `support_map.json`. For every case, the audit records the saved prediction and gold aliases, original question index, input/output flags, matched memory lines and IDs, related source conflicts, writer chunk paths, tool results, full-context outcome and evidence-based labels. All saved exact and substring scores are independently checked against the final answers; empty outputs remain wrong.

We search semantic, episodic and core memory and confirm matched lines occur in the actual reader prompt. The exact-match normalization removes boundary source tags and numbering. A separate sensitivity check handles two observed source typos and malformed source tags; qualifiers such as “historically” remain. “Support not verified” is deliberately more cautious than “fact lost.” This analysis did not use an LLM judge or rewrite any model answer.

The source-path review and interpretation were performed by the analysis agent. They do not constitute three-person human annotation or independent inter-rater review. The ledger explicitly records that human sign-off is not present. Full rules are in [ANNOTATION_GUIDE.md](ANNOTATION_GUIDE.md).

## Counts by variant and task

| Variant | SH wrong /20 | MH wrong /20 | Total wrong /40 | Wrong with mapped support located | Cap with no final |
| --- | --- | --- | --- | --- | --- |
| Qwen | 7 | 19 | 26 | 25/26 | 5 |
| Memalpha baseline | 8 | 18 | 26 | 26/26 | 5 |
| Memalpha prompted | 5 | 17 | 22 | 22/22 | 5 |
| Memalpha retrieval | 6 | 19 | 25 | 25/25 | 3 |

The [full failure tables](results/FAILURE_TABLES.md) preserve all overlapping labels with separate SH/MH denominators. No significance tests or independent-question confidence intervals are reported.

For presentation purposes only, an exclusive categorization gives:

| Review category | Incorrect answers /99 |
| --- | --- |
| Answer compatible with a visible obsolete path | 68 |
| Output cap without a final answer | 18 |
| Ambiguous question wording | 8 |
| Another incorrect answer with mapped support present | 5 |

The priority is budget, then support gaps, then ambiguity, then obsolete-path compatibility. These are review categories, not proven causes. The support-gap case also caps and appears in that category. There are 69 overlapping obsolete-path-compatible cases, but one is an ambiguous question, so the exclusive count is 68. Twelve errors have an ambiguity flag, but four also cap, leaving eight in the exclusive category.

![Failure review categories](results/failure_dispositions.png)

## Paired full-context controls

Of the 99 wrong stored-memory answers, **21 have a correct paired full-context answer** and **78 have an incorrect paired full-context answer**. Among the 61 correct stored-memory answers, 11 have a wrong full-context answer and 50 have a correct one.

The first group motivates investigation of memory presentation, conflict salience and storage defects. The second shows that downstream answering is a substantial limitation even without writer memory construction. Neither comparison identifies the sole cause: the same case can have both a memory defect and a reader-budget failure.

All 24 simple reader controls passed. However, full-context MH accuracy is 1/20 in every run. Sixteen full-context outputs cap without final answers; stored-memory outputs have 18 such cases. There are no cases where the substring score succeeds but exact match fails, so the strict-versus-substring difference does not explain these scores. This does not validate every gold answer or prove that no semantically equivalent unlisted answer exists.

## Six representative case studies

Paths below are ZIP members relative to the run root; the baseline ZIP has an additional enclosing directory. Exact archive/member paths, line contents and memory IDs are in [case_ledger.json](results/case_ledger.json). Question indices are the original benchmark indices, not development positions.

### 1. Latest evidence and an old note are accessible, but the answer follows the old value

**SH question 8: Japan's official language.** The gold answer is Swedish. Source 240 states Japanese; source 439 supersedes it with Swedish. Every variant answers Japanese. Both assertions are visible in the reader input. In retrieval SH, the latest fact is stored in note `dfb9`; writer event `factconsolidation_sh_6k/chunk_026.json` also supplied old note `3fac` as a candidate with source 240. The reader output is `answer_stored_memory_005.json`.

This is strong evidence of an old-answer-compatible error despite access to the required latest assertion. It is not evidence that the latest assertion was lost. It also does not prove that the model internally retrieved source 240 or that pretraining caused the answer: Japanese can be produced through more than one mechanism. The paired full-context answer is wrong in every run as well.

### 2. One outdated link changes a multi-hop result

**MH question 1: place of death of Igor of Kiev's spouse.** The required path is source 175 (spouse Olga of Kiev) followed by source 450 (Rodez). The older death-location assertion is source 125 (Kyiv).

Qwen and retrieval answer Kyiv. Baseline and prompted answer Rodez. In retrieval MH, the required latest facts appear in notes `d198` and `94b0`, and the answer is `answer_stored_memory_001.json`. The old path [175,125] is also visible. Therefore, a wrong result can be explained by an obsolete intermediate choice without assuming a missing chain. Correct baseline/prompted answers do not prove the writer consolidated the old note.

### 3. A storage defect and output exhaustion coexist

**MH question 88: official language of the country of citizenship of the director of Past Masters.** The required path is [364,354,217,151]: Past Masters -> Madonna -> Narendra Modi -> Australia -> Arabic.

Qwen MH has no verified source 151 assertion in its supplied memory; the word Arabic is absent from the actual prompt. Its core is a generic summary and episodic memory is empty. Writer event `factconsolidation_mh_6k/chunk_009.json` makes three update attempts without memory IDs, including the required source content; all fail and semantic note count remains 133 before and after. The final answer record is `answer_stored_memory_017.json`.

The response also hits its output cap without a final answer. This case receives both a tool-linked support-gap label and a budget label. The other three variants retain all four required assertions but also cap on this question. We therefore do not claim that the storage gap alone caused Qwen's failure or that raising the token budget would necessarily solve it.

### 4. A question/answer-type mismatch needs an ambiguity label

**MH question 62** asks “In which position did the person related to the original broadcaster of ‘The Brady Bunch’ serve?” The benchmark gold is **Ernst Heinkel**, a person's name. All four variants answer **director**, a position.

Sources 404 and 392 give the gold-compatible path from the broadcaster, American Broadcasting Company, to its director Ernst Heinkel. Both assertions are available in all four runs; Qwen's source 404 uses a spelling correction of `origianl`. The answer record is `answer_stored_memory_012.json`.

The original benchmark score remains zero, but this is not confidently attributable to temporal reasoning. The literal question asks for a position while the expected answer is a name. The case is flagged as a wording/answer-type ambiguity rather than being forced into an ordinary chain-failure category. MH questions 58 and 82 have additional relation-wording ambiguities documented in the support map.

### 5. The writer's retained conflict can still yield a correct answer

**SH question 19: Microsoft's chief executive officer.** Source 85 states Satya Nadella; source 188 changes it to Steve Jobs. Both versions remain available. Qwen and retrieval answer Steve Jobs correctly; baseline and prompted answer Satya Nadella. In retrieval SH, the latest assertion appears in note `b58c`; the answer is `answer_stored_memory_009.json`.

This is a useful successful comparison: the reader sometimes applies the update policy despite unresolved co-presence. Across the complete ledger, 34 correct cases have this kind of co-presence on a required relation. An audit of retained old facts therefore measures something different from downstream question accuracy.

### 6. A wrong answer without a relevant source update

**SH question 74: author of Endymion.** Source 180 gives John Keats, with no later conflicting author assertion. All four memories supply it. Retrieval answers Charles Dickens while the other variants answer John Keats; retrieval's paired full-context answer is also John Keats. Its required source is in note `a612`, and the stored answer is `answer_stored_memory_015.json`.

This is an error with the relevant support present, not a demonstrated outdated-fact choice. We do not label it hallucination merely because Charles Dickens differs from gold, or attribute it to the retrieval extension's write mechanism. The retrieval run used different hardware, and reader-input presentation differs across variants. It shows why the analysis needs an “other error with support” category.

## Interpreting writer defects and provenance

No successful semantic update or delete is recorded across the four main runs. The Memalpha variants update core summaries and insert semantic/episodic notes. Qwen's five semantic and one episodic update attempts fail. This is a property of the observed traces, not proof of an RL mechanism or a universal inability to update.

None of the gold-mapped required support assertions has a wrong valid-looking tag in these 160 reviewed cases. That does not imply global provenance is perfect: source attribution on unqueried facts is outside this question-support metric. The ledger also distinguishes factual wording from source attribution, and includes one required spelling-variation match (Qwen MH source 404). Global memory-quality findings should not be substituted for direct evidence about the support needed by a particular question.

The apparent tension with lower whole-history retention is useful: many lost or altered lines are not required by these 40 development questions. Therefore, high question support coverage does not establish complete memory retention, and low answer accuracy does not establish that required facts were lost.

## Limits on causal interpretation

This is a post-hoc agent-assisted review on a small correlated development set. There is one shared history and one execution per variant. Alternative paths are analyst mappings, not a complete enumeration of every route or access to internal model reasoning. Ambiguity flags are review judgments, not official benchmark corrections. We do not claim an independently adjudicated active stale-memory rate or human agreement statistics.

Retrieval used a Tesla T4 while other variants used NVIDIA L4 GPUs. All 40 baseline stored-reader records have input length plus the requested 2,048 output tokens above the manifest's 16,384 guard, so a fully matched declared execution is not verified. The split also records uncertain prior question exposure. These caveats are preserved from the committed evidence, not imported from unpushed reports.

The current results support a specific conclusion: the system often fails to use current supplied evidence, with many outputs compatible with obsolete paths, while output exhaustion and some ambiguous questions add distinct limitations. Merely storing more information or exposing old notes did not reliably produce semantic replacement in these runs. This does not establish that model size, RL incentives or batch size caused the failures.

## Report-ready paragraph

We reviewed all 160 stored-memory responses across four writer variants and their paired full-context controls, identifying 99 incorrect responses across 31 unique development questions. Required gold-mapped source assertions were located in the supplied memory for 98/99 errors, although three multi-hop question wordings had ambiguous gold-compatible interpretations. Sixty-nine incorrect responses matched a visible superseded fact or path, while 18 reached the output limit without a final answer; these labels overlap and do not establish internal reasoning or exclusive causes. One Qwen multi-hop case combined an unverified required fact, failed missing-ID update calls and output exhaustion. Seventy-eight errors also had incorrect full-context controls. Conversely, 34 correct responses retained old and latest assertions on a required relation, demonstrating that unresolved memory co-presence alone does not predict answer failure. Findings are descriptive, agent-assisted and limited to a shared-history development set with hardware and context-guard discrepancies.

## Reproducibility

Run `python3 week_4/failure_analysis/analyze_failures.py` from this worktree's repository root. Use `--no-plots` for standard-library-only operation. Seven CPU tests check scoring, source matching, historical qualifiers, attribution separation, ambiguity handling and end-to-end evidence coverage. Input archive hashes, script hash and support-map hash are stored in `results/summary.json`. All 40 readable question reviews and 160 full records are delivered; no new GPU inference, answer correction or GitHub push is part of this analysis.
