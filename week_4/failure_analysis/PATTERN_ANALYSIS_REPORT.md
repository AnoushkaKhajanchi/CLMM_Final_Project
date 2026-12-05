# Which kinds of questions fail more often

Completed 5 December 2026 on the local `failure-analysis` branch. This extends the review of the four pushed development archives at commit `c505a1b`. No new model inference was performed. The 40 unique questions are repeated across four variants, giving 160 answer records from one shared history. The counts below describe these records; they are not independent-sample estimates of general model behavior.

## Findings that the data support

The strongest observed patterns concern **whether a required relation changed, whether changes affect earlier links in a reasoning chain, and how many relations changed**. The data provide less support for a general subject-matter weakness or a monotonic effect of update distance. These are associations among different questions, not controlled experiments that isolate each feature.

“Obsolete-compatible” means an incorrect final answer matches a visible, manually mapped older assertion or chain. It does not establish which facts the model used internally. Rates use all answer records in the category as the denominator, unless explicitly stated otherwise. Caps are retained as incorrect answers.

## 1. Questions requiring an update are much harder than unchanged single-hop questions

| Single-hop category | Unique questions | Incorrect answers | Obsolete-compatible answers |
| --- | --- | --- | --- |
| No change to required relation | 7 | 1/28 (3.6%) | 0/28 |
| Required relation changes | 13 | 25/52 (48.1%) | 20/52 (38.5%) |

This association is present in every variant. On unchanged SH questions, Qwen, Memalpha baseline and prompted Memalpha each answer 7/7 correctly; retrieval answers 6/7. On changed SH questions, their scores are 6/13, 5/13, 8/13 and 8/13 respectively. This contrast supports focusing on adaptation to changed facts rather than claiming a general inability to extract simple facts. The two groups still contain different entities and questions, so the comparison does not isolate the causal effect of inserting a conflict.

## 2. Multi-hop questions are harder, but error rate does not increase monotonically with chain length

| Required links | Unique questions | Incorrect | Obsolete-compatible | Caps without final |
| --- | --- | --- | --- | --- |
| 1 | 20 | 26/80 (32.5%) | 20/80 (25.0%) | 4 |
| 2 | 13 | 46/52 (88.5%) | 33/52 (63.5%) | 5 |
| 3 | 5 | 20/20 (100%) | 13/20 (65.0%) | 5 |
| 4 | 2 | 7/8 (87.5%) | 3/8 (37.5%) | 4 |

Three MH questions have ambiguous wording. Excluding them leaves 38/44 incorrect two-link responses, 16/16 incorrect three-link responses and 7/8 incorrect four-link responses. The strong SH/MH difference remains. There are only two four-link questions, so we cannot establish that adding a link always makes failure more likely. Four-link obsolete-compatible frequency also falls partly because half of those responses cap without producing an answer, rather than demonstrating better conflict resolution.

Pooling MH, 49/80 responses are obsolete-compatible, versus 20/80 SH responses. Among errors only, however, the fractions are 49/73 (67.1%) for MH and 20/26 (76.9%) for SH. Multi-hop has more wrong answers overall and additional failure types, so the denominator matters.

## 3. Earlier changes in a chain are associated with especially poor answers

Here “upstream” means a supporting relation before the final relation that yields the requested value. For example, a changed author changes which person's place of death should be looked up. “Terminal” means the final relation in the gold-compatible path. These labels describe where the source history has conflicts, not a directly observed internal model mistake.

The primary comparison below excludes the three ambiguous MH questions:

| Location of changed relations | Unique questions | Incorrect | Obsolete-compatible |
| --- | --- | --- | --- |
| Terminal only | 5 | 14/20 (70.0%) | 13/20 (65.0%) |
| Upstream only | 3 | 11/12 (91.7%) | 10/12 (83.3%) |
| Upstream and terminal | 9 | 36/36 (100%) | 25/36 (69.4%) |

The full MH set gives the same qualitative pattern: terminal-only 18/24 wrong, upstream-only 11/12 wrong, and upstream-plus-terminal 44/44 wrong. Categories differ in topic, chain length and number of updates, so their effects cannot be separated here.

For the 48 obsolete-compatible MH errors without wording ambiguity, a visible older path can be aligned with the gold path. In **34/48**, its first divergence is at an upstream update; in **14/48**, it is at the final relation. This is a more specific finding than simply saying “multi-hop fails”: many outputs are compatible with following the wrong entity early in the chain. The path alignment remains an explanation compatible with the evidence, not an internal reasoning trace.

Example: MH 30 requires Blood on the Tracks -> Lou Reed -> Fordham University -> New York City, sources [181,399,101]. All four variants answer Minneapolis, compatible with the older performer/education path [52,148,9] through Bob Dylan and University of Minnesota. By contrast, MH 69 keeps the author John Keats fixed but returns his old death location Rome instead of Leipzig. It is compatible with a terminal-step freshness failure.

## 4. Several changed relations are associated with universal failure in this sample

Excluding ambiguous MH questions:

| Changed relations on required path | Unique questions | Incorrect | Obsolete-compatible |
| --- | --- | --- | --- |
| 1 | 7 | 21/28 (75.0%) | 19/28 (67.9%) |
| 2 | 6 | 24/24 (100%) | 21/24 (87.5%) |
| 3 | 3 | 12/12 (100%) | 8/12 (66.7%) |
| 4 | 1 | 4/4 (100%) | 0/4 |

All 10 unambiguous MH questions requiring at least two changed relations fail in every variant (40/40 answers). All four four-conflict responses cap, so their zero obsolete-compatible count is not evidence of successful freshness handling. This pattern motivates a future controlled comparison that changes one link at a time while holding the question and chain fixed.

## 5. Topic differences are much less secure

We classify each question by the final supporting relation, not by isolated keywords in the wording. Categories are post-hoc and explicitly defined in the code; geography includes citizenship and country of origin. These broad labels combine different semantics and should not be treated as an established benchmark taxonomy.

Each SH family happens to contain five unique questions:

| Terminal relation family | Incorrect answers | Obsolete-compatible |
| --- | --- | --- |
| Geography or citizenship | 9/20 (45%) | 8/20 (40%) |
| Culture, language or education | 7/20 (35%) | 5/20 (25%) |
| People or organizations | 5/20 (25%) | 4/20 (20%) |
| Sports | 5/20 (25%) | 3/20 (15%) |

This initially suggests geography is harder. But all five geography questions require updated relations, while the other families include unchanged questions. Restricting to changed SH questions yields culture/language/education 7/12 wrong (58.3%; three questions), people/organizations 4/8 (50%; two), geography/citizenship 9/20 (45%; five), and sports 5/12 (41.7%; three). The ordering changes. **We therefore cannot claim a reliable geography-specific weakness.**

The MH topic distribution is even less balanced: 14 of the 20 questions end in a geography/citizenship relation. The three people/organization questions are exactly the three with ambiguity flags. Excluding ambiguity removes that entire MH family, so its apparent 100% error rate is not a clean topic comparison.

Narrow relation results can identify examples, but most have one question. Japan's official-language question produces the outdated answer in 4/4 variants; that does not establish a general language-question weakness. Country-of-origin MH questions have 12/12 errors across three questions, nine obsolete-compatible. Death-location MH questions have 11/16 errors across four questions, all 11 obsolete-compatible. These are useful candidate patterns to test on new histories, not reliable rankings of relation difficulty.

## 6. Larger old-to-new gaps do not show a reliable monotonic pattern

Distances use **source fact positions**, not timestamps, calendar time or an experimentally varied delay. For each required changed relation we use the most recent older conflicting source. For an MH question, the table uses the maximum such gap along its gold path. Writer-chunk distances are also recorded per relation in `question_patterns.json`.

To reduce the obvious SH/MH confound, compare changed SH questions separately:

| Old-to-new source gap | Unique SH questions | Incorrect | Obsolete-compatible |
| --- | --- | --- | --- |
| 0–99 positions | 5 | 9/20 (45.0%) | 7/20 (35.0%) |
| 100–199 positions | 7 | 13/28 (46.4%) | 10/28 (35.7%) |
| 200+ positions | 1 | 3/4 (75.0%) | 3/4 (75.0%) |

The first two groups are almost the same. The long-gap group is just the University of Bucharest headquarters question, so it cannot establish a long-gap effect. In MH, maximum-gap groups of 100–199 and 200+ have 36/40 versus 37/40 errors and 24/40 versus 25/40 obsolete-compatible answers, also nearly identical.

The bins are fixed width for readability, chosen without searching for the largest accuracy difference. They are post-hoc presentation bins, not preregistered experimental conditions. Timing causality would require varying spacing for the same updates/questions across runs.

## 7. Recent updates are not automatically easier

Define update age as the number of source facts after a required updated assertion until the history ends at source 454. SH changed questions contain one such assertion. MH uses the oldest required update along the chain, which is different from the age of the final answer fact and is explicitly recorded.

| Update age for changed SH questions | Unique questions | Incorrect | Obsolete-compatible |
| --- | --- | --- | --- |
| 0–99 positions before end | 4 | 12/16 (75%) | 12/16 (75%) |
| 100–199 positions before end | 5 | 9/20 (45%) | 4/20 (20%) |
| 200+ positions before end | 4 | 4/16 (25%) | 4/16 (25%) |

This sample does not show a simple recency benefit. The newest group contains difficult Japan-language, rap-rock-origin, Past-Masters-performer and Bucharest-headquarters questions. The middle group includes all four SH output caps. These compositional differences preclude concluding that newer updates are intrinsically harder, that older updates are safer, or that recency is ignored by the model in general. MH update-age rates are also nonmonotonic, available in the full tables.

## What this adds to the project conclusion

The supported extension to the failure analysis is: **errors concentrate on questions requiring changed relations, and multi-hop questions are especially difficult when changes affect earlier links or several relations.** Many wrong outputs match a coherent older chain. The evidence does not establish a consistent topic ranking, a monotonic chain-length effect within MH, or a reliable update-distance effect.

An informative next experiment would keep a question and support chain fixed while independently varying (a) whether the update is upstream or terminal, (b) the number of changed links, and (c) old-to-new spacing. A reader test with the correctly resolved chain could separate freshness selection from chain execution. These are future experiments, not additional results claimed here.

## Report-ready paragraph

Post-hoc stratification showed that changed-relation single-hop questions produced 25/52 incorrect responses (13 unique questions), compared with 1/28 on unchanged relations (seven questions). On unambiguous multi-hop questions, terminal-only conflicts produced 14/20 errors, upstream-only conflicts 11/12, and conflicts at both upstream and terminal positions 36/36. All 40 responses to the 10 unambiguous MH questions requiring at least two changed relations were incorrect. Among 48 obsolete-compatible unambiguous MH errors, 34 had a visible older path whose first divergence was upstream. Topic rankings changed when restricted to changed questions, and old-to-new spacing showed no reliable monotonic pattern. These associations use repeated variants of a shared-history development set and do not isolate causal effects of conflict position, topic, chain length or spacing.

## Reproduction and limitations

Run `python3 week_4/failure_analysis/analyze_patterns.py` after the base failure audit; use `--no-plots` if matplotlib is unavailable. Outputs are [all stratified tables](results/PATTERN_TABLES.md), [features and per-variant counts](results/question_patterns.json), and [figure](results/question_patterns.png). Every category includes unique-question counts, answer counts, original question keys, per-variant breakdowns and counts of questions missed by all four variants.

All labels are post-hoc analyst features. Gold-support maps are not official benchmark reasoning traces and include explicit ambiguity flags. The same entities and terminal facts can recur across questions; the 160 records are not independent. Topic, chain complexity, number of conflicts and temporal spacing are confounded. Full-context MH performance remains poor; these tables do not identify writer-only effects. Retrieval ran on T4 versus L4 for the others, and the baseline archive conflicts with its declared context guard. No significance, causal training explanation, universal model tendency or unseen-history generalization is claimed. Earlier review status remains agent-assisted without independent human sign-off.
