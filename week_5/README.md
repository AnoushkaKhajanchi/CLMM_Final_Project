# Week 5 — Temporal Consistency in Mem-Alpha

## Objective

Investigate the underlying causes of temporal inconsistency
in Mem-Alpha through two exploratory experiments:

1. Writer thinking and generation budget.
2. Memory-management decision granularity.

Both experiments use the conflict-aware prompted Mem-Alpha
4B writer developed in Week 3.

## Experiment 1: Writer Thinking

### Motivation

We investigate whether enabling explicit reasoning during
memory construction improves the resolution of conflicting
and outdated information.

### Experimental Setup

- Writer: Mem-Alpha 4B
- Conflict-aware prompting: enabled
- Writer-side retrieval: disabled
- Chunk token budget: 256
- Thinking: enabled
- Generation budgets: 2048 and 4096 tokens
- Evaluation: first three benchmark chunks

### Results

| Metric | 2048 tokens | 4096 tokens |
|---|---:|---:|
| Incoming facts | 54 | 54 |
| Semantic facts retained | 17 | 19 |
| Fact retention | 31.5% | 35.2% |
| Capped generations | 2/3 | 2/3 |
| Runtime | 7.3 min | 13.3 min |

### Findings

- Enabling thinking introduced repetitive reasoning loops.
- The writer frequently exhausted its generation budget
  before executing memory operations.
- Doubling the generation budget produced only a marginal
  improvement in factual retention.
- Successful conflict resolution was not observed.
- Additional reasoning did not necessarily translate into
  more effective memory management.

One possible explanation is a mismatch between the model's
training configuration and thinking-enabled inference.
This remains an unverified hypothesis.

## Experiment 2: Memory Decision Granularity

### Motivation

We hypothesize that temporal conflict resolution becomes
more difficult when the writer must make multiple memory
management decisions simultaneously.

This experiment investigates whether processing incoming
information atomically improves temporal consistency.

### Experimental Setup

- Writer: Mem-Alpha 4B
- Conflict-aware prompting: enabled
- Thinking: disabled
- Generation budget: 2048 tokens
- Incoming facts: 16
- Conflicting facts: 1
- Batch sizes: 1, 4, and 16
- Identical seeded memory and incoming fact ordering

### Results

| Metric | Batch 1 | Batch 4 | Batch 16 |
|---|---:|---:|---:|
| Incoming fact retention | 100% | 100% | 100% |
| Conflicts resolved | 0/1 | 0/1 | 0/1 |
| Latest fact retained | Yes | Yes | Yes |
| Stale fact retained | Yes | Yes | Yes |
| Protected facts retained | 4/4 | 4/4 | 4/4 |
| Capped generations | 0 | 0 | 0 |
| Memory tool calls | 32 | 20 | 3 |
| Generated tokens | 3351 | 1453 | 786 |
| Runtime (seconds) | 285.7 | 121.9 | 73.2 |

### Findings

- Atomic processing alone did not resolve temporal
  inconsistency.
- All three conditions retained both the outdated and
  updated facts.
- Atomic processing was approximately 3.9 times slower
  than processing all 16 facts in a single batch.
- Inspection of the atomic writer prompt revealed that
  the original conflicting fact was not visible when
  the updated fact arrived.

This suggests that memory accessibility may be an
additional bottleneck alongside decision granularity.

### Scoring Limitation

The original automated scorer incorrectly reports zero
incoming fact retention for batch size 16 because the
writer consolidated multiple facts into a single semantic
memory entry.

Manual inspection confirmed that all 16 incoming facts
were retained. The table above reports the corrected
retention values.

The original experimental outputs are preserved for
reproducibility.

## Experiment 2b: Granularity with the Old Note Visible (Dominick)

### Motivation

In Experiment 2 the old fact ("Ada lives in Paris") was not
visible when the update arrived: the writer only sees its 5
most recent notes. This run repeats Experiment 2 with
writer-side retrieval on, so the old note is shown each time.

### Experimental Setup

- Same notebook (`prompted_granularity.ipynb`) and same case
  (seed 42, 1 conflict, 16 incoming facts, batch 1 / 4 / 16).
- Two changed settings: `RUN_VARIANT = 'memalpha_retrieval'`
  (conflict instruction plus the 2 best-matching existing notes
  per incoming fact, with their memory IDs) and
  `RUN_TAG = 'granularity_retrieval_01'`.
- Thinking off, 2048-token write budget.

### Results

| Metric | Batch 1 | Batch 4 | Batch 16 |
|---|---:|---:|---:|
| Old note shown when update arrived | Yes (top match) | Yes | Yes |
| Conflicts resolved | 0/1 | 0/1 | 0/1 |
| Stale fact retained | Yes | Yes | Yes |
| Protected facts retained | 4/4 | 4/4 | 4/4 |
| Capped generations | 0 | 0 | 0 |
| Runtime (seconds) | 325.6 | 116.0 | 69.0 |

### Findings

- Visibility plus atomic processing still did not produce an
  update. In every batch size the writer inserted "Ada lives in
  Rome" as a new note and left the Paris note unchanged.
- At batch size 1 the writer clearly registered the change: it
  rewrote its core summary to "Ada lives in Rome", yet used
  `new_memory_insert` for the semantic fact instead of
  `memory_update` on the displayed Paris note.
- At batch size 4 the writer stated "No changes needed for
  existing semantic memory entries."
- This points to operation selection (bottleneck 3 below)
  rather than accessibility or granularity.

### Scoring Note

`summary.csv` reports 14/16 incoming facts retained for batch
16. All 16 were saved; the writer swapped the source numbers
of facts 34 and 35 (Rome is tagged 35), so the strict
ID-plus-text scorer misses two of them.

## Overall Findings

The experiments motivate three potential bottlenecks
in temporal memory consolidation:

1. Memory accessibility: whether the writer can access
   the relevant outdated information.
2. Decision granularity: whether the writer can isolate
   individual conflicts.
3. Operation selection: whether the writer correctly
   selects an update rather than an insertion.

Neither unrestricted reasoning nor atomic processing
alone was sufficient to resolve temporal inconsistency
under the tested conditions.

## Future Work

- Introduce oracle-assisted conflict retrieval.
- Compare batch sizes under guaranteed conflict visibility.
- Separate conflict detection from memory modification.
- Investigate selective atomic consolidation, where
  non-conflicting facts are processed in batches and
  conflicting facts are processed individually.
- Introduce explicit temporal provenance and supersession
  relationships between memory entries.
- Improve scoring to accommodate different memory formats.

## Limitations

- The thinking experiments are three-chunk pilots rather
  than complete benchmark evaluations.
- The granularity pilot contains one conflict and one
  fact ordering.
- Memory visibility is not controlled across batch sizes.
- Downstream QA improvements have not been established.
- The results are exploratory and do not establish
  statistical significance.

## Repository Structure

- notebooks/: Experimental implementations.
- results/thinking_2048/: Thinking-enabled pilot.
- results/thinking_4096/: Increased-budget pilot.
- results/granularity/: Batch-size ablation pilot.
- results/granularity_retrieval/: Same pilot with the old
  note visible (writer-side retrieval).

The Nov 24 one-fact-per-note quick test
(`memalpha_retrieval_split`, first 10 batches per set) is in
`week_4/zipped_run_folders/`; its code is in
`week_3/scripts/protocol.py` (`split_fact_notes`).

