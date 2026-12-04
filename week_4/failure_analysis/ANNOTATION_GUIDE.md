# Evidence and annotation rules

Unit of analysis: one original question index, task and writer variant. There are 160 stored-memory cases, grouped into 40 questions, with a paired full-context answer for each case. Record the exact source archive member to avoid confusing original question index with its position in the selected development list.

## Source and support review

The 40 source paths were mapped post hoc by the analysis agent from the numbered source history and question wording. Each unambiguous chain is checked for entity continuity, latest-source selection and termination in a gold answer. The map is analysis metadata and was never supplied to the writer or reader. Alternative paths were selected to explain evidence-compatible wrong answers, not to discover or prove internal model reasoning.

Three question indices require caution: MH 58, 62 and 82. Their gold-compatible paths do not unambiguously follow the literal wording. These flags do not change benchmark scoring. Such cases are excluded from the unambiguous multi-hop-chain-failure label. They can still receive objective labels such as output cap or support co-presence.

Search final semantic, episodic and core components, and verify any matched line appears in the actual rendered reader prompt. Exact matching removes leading numbering and a boundary source tag. A separate, explicitly marked sensitivity check handles the observed `univeristy`/`origianl` typos and malformed trailing source tags. Historical qualifiers are never stripped. A mismatch is “support not verified,” not automatic proof that information is absent under every paraphrase. Wrong source tags are evaluated separately from factual content presence.

## Labels and what they mean

| Label | Rule | Interpretation limit |
| --- | --- | --- |
| `old_and_latest_co_present` | A required latest assertion and at least one older different assertion are both in supplied memory | Does not prove the old fact is treated as currently true, nor that it caused an error |
| `support_not_verified` | A gold-mapped supporting assertion cannot be located as a whole fact, including the explicit sensitivity check | Does not automatically exclude summaries/paraphrases or partial information |
| `wrong_support_source_tag` | A matched required assertion has a valid-looking tag pointing to another source | Not equivalent to an absent factual assertion; leading numbering may still be right |
| `tool_error_linked_to_support_gap` | A required assertion is unverified and its introducing event contains a failed call whose content includes it | Association with a gap, not proof of the sole cause of the final error |
| `obsolete_path_compatible` | Wrong final answer exactly matches the terminal value of a manually mapped older path, with every path assertion visible | Not an internal-reasoning attribution; particularly fragile for generic values |
| `incorrect_with_support_available` | Incorrect answer despite all gold-mapped assertions located in the actual supplied memory | Does not establish whether instruction following, reasoning, salience or capacity caused it |
| `multihop_incorrect_with_chain_available` | Previous label for an MH question without a wording-ambiguity flag | Not a uniquely diagnosed reasoning mechanism |
| `budget_no_final` | Saved output hits its cap and lacks a completed final-answer section | No counterfactual claim that a larger budget would yield correctness |
| `paired_full_context_incorrect` | Paired full-context answer is also wrong | Does not rule out a concurrent memory defect |
| `question_wording_ambiguous` | Analyst identifies the specified wording/answer mismatch | Gold scores remain unchanged; not a claimed official benchmark correction |
| `format_review_candidate` | Substring score succeeds while normalized exact match fails | Requires manual interpretation before calling it semantically correct; none occurred here |

Labels overlap. Counts use incorrect stored-memory answers per variant/task as denominators. An all-case observation ledger separately retains labels on correct answers. There is no automatic “hallucination” label merely because an answer is not gold.

## Exclusive review dispositions

For a readable plot, assign the first applicable category: correct; budget/no-final; unverified support; ambiguous question; obsolete-path-compatible; another error with support. This priority is display triage, not causal ranking. For example, Qwen MH 88 has a missing support fact and caps, so its exclusive category is budget/no-final but both observations remain in its overlapping labels. MH 82 Qwen is compatible with an old path but its exclusive category is question ambiguity.

## Review status

All 40 source mappings and the four variant outcomes for each question were inspected by the analysis agent. Numeric labels and trace links are generated deterministically from the pinned evidence. This is agent-assisted, with no independent human sign-off or inter-rater statistics. A teammate may later check a case and add their actual review; do not fill review records for work they have not done.

Any disagreement should retain the original prediction, score, source IDs and archive path. Change the interpretation with a justification rather than rewriting raw evidence or silently removing difficult cases.
