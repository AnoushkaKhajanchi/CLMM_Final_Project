"""CPU-only Week 3 protocol helpers. No benchmark answers enter writer decisions."""
import json
import re
from collections import Counter

PROVENANCE = '''Preserve the original source number on EVERY stored fact line as [source_fact_id=N].
Use only numbers present in the supplied source or existing memory; never invent or renumber them.
Copying or rewriting a fact does not change its source number. A note with several facts needs a number on each fact line.
Operation timestamps and chunk indices are NOT freshness evidence. Preserve these annotations for the answering model.'''
CONFLICT = '''Before writing, check whether incoming facts conflict with existing memory.
For the SAME subject and relation, a larger source fact number supersedes a smaller one.
Update the existing entry to the newer fact when appropriate; identical facts need no duplicate.
Unrelated facts and legitimately coexisting facts must remain. If a note contains several facts,
edit only the conflicting part and preserve all other lines and their original numbers.
Use the actual memory ID for update/delete tools. Do not delete a whole multi-fact note to remove one fact.'''

def parse_arguments(raw):
    """Parse tool-call JSON. Returns (arguments, was_repaired).

    Repairs exactly one observed writer typo: a complete object closed with ']'
    instead of '}' (e.g. a long multi-fact note ending '..."]'). Rejecting it would
    drop every fact in that note. Anything else that is not valid JSON, including
    output cut off mid-call, still raises and is rejected."""
    try:
        return json.loads(raw), False
    except json.JSONDecodeError:
        text = raw.rstrip()
        if text.endswith(']'):
            return json.loads(text[:-1] + '}'), True
        raise

def strict_calls(messages):
    """Returns (accepted, rejected, repaired). Repaired calls are also accepted."""
    accepted, rejected, repaired = [], [], []
    for message in messages:
        call = message.get('function_call')
        if not call:
            continue
        try:
            args = call['arguments']
            was_repaired = False
            if isinstance(args, str):
                args, was_repaired = parse_arguments(args)
            if not isinstance(args, dict):
                raise ValueError('Arguments must be a JSON object')
            if call['name'] not in {'new_memory_insert', 'memory_update', 'memory_delete', 'search_memory'}:
                raise ValueError('Unknown tool')
            accepted.append({'name': call['name'], 'arguments': args})
            if was_repaired:
                repaired.append({'name': call['name'], 'raw_arguments': call['arguments']})
        except (ValueError, KeyError, TypeError) as error:
            rejected.append({'raw_call': call, 'reason': str(error)})
    return accepted, rejected, repaired

def split_fact_notes(calls):
    """File each line of a multi-line semantic insert as its own note. Returns (calls, split_count).

    Mem-alpha saves a whole chunk (~16 facts) as one note. In the writer diagnostics it updated
    an old fact only when that fact was alone in its own note, never when it was one line of a
    bigger note. Splitting changes how notes are filed, not what Mem-alpha decided to save.
    Only semantic inserts are split; updates, deletes and other memory types pass through."""
    out, split_count = [], 0
    for call in calls:
        args = call['arguments']
        lines = [line.strip() for line in str(args.get('content', '')).splitlines() if line.strip()]
        if call['name'] == 'new_memory_insert' and args.get('memory_type') == 'semantic_memory' and len(lines) > 1:
            out.extend({'name': call['name'], 'arguments': {**args, 'content': line}} for line in lines)
            split_count += 1
        else:
            out.append(call)
    return out, split_count

def duplicate_ids(state):
    """Diagnostics only: memory IDs used by more than one semantic/episodic note."""
    ids = Counter(mid for kind in ['semantic', 'episodic'] for entry in state.get(kind, []) for mid in entry)
    return sorted(mid for mid, n in ids.items() if n > 1)

def tokens(text):
    return set(re.findall(r'[a-z]+', text.lower())) - {'the','is','in','of','a','an','and','with','to','source','fact','id'}

def retrieve_entries(state, chunk, per_fact=2):
    """For EACH incoming fact line, find the `per_fact` existing notes whose best-matching
    line has the highest word overlap (Jaccard); return the union as whole notes with real IDs.

    Matching is line by line, so a large multi-fact note neither dominates nor hides its
    lines. A fixed total (the earlier k=6 per ~16-fact chunk) showed the old version of a
    changed fact for only ~54% of conflicts in saved runs; 2 per fact showed ~99%.
    No gold conflict parser, answers, or future facts are used. Zero-overlap notes are excluded.
    """
    lines = []
    for kind in ['semantic', 'episodic']:
        for entry in state[kind]:
            for mid, content in entry.items():
                for line in content.splitlines():
                    words = tokens(line)
                    if words:
                        lines.append((kind, mid, content, words))
    picked = {}
    for query in (tokens(line) for line in chunk.splitlines() if line.strip()):
        if not query:
            continue
        scored = sorted(((len(query & w) / len(query | w), kind, mid, content)
                         for kind, mid, content, w in lines if query & w),
                        key=lambda s: (-s[0], s[1], s[2]))
        seen = []
        for score, kind, mid, content in scored:
            if mid in seen:
                continue
            seen.append(mid)
            if mid not in picked or picked[mid]['retrieval_score'] < score:
                picked[mid] = {'memory_type': kind+'_memory', 'memory_id': mid,
                               'content': content, 'retrieval_score': round(score, 3)}
            if len(seen) == per_fact:
                break
    return sorted(picked.values(), key=lambda e: (-e['retrieval_score'], e['memory_type'], e['memory_id']))

def writer_suffix(state, chunk, condition):
    if condition not in {'baseline','prompted','retrieval'}:
        raise ValueError(condition)
    candidates = retrieve_entries(state, chunk) if condition == 'retrieval' else []
    suffix = '\n\n' + PROVENANCE
    if condition != 'baseline':
        suffix += '\n\n' + CONFLICT
    if candidates:
        suffix += '\n\nExisting candidate notes (not new facts):\n' + json.dumps(candidates, ensure_ascii=False)
    return suffix, candidates

def numbered_lines(state):
    """Diagnostics only: counts IDs and malformed/missing fact-line markers, not semantic correctness."""
    lines = [line for e in state['semantic'] for text in e.values() for line in text.splitlines() if line.strip()]
    # The writer may put the tag at the start or the end of a line; both count.
    annotated = [line for line in lines if re.search(r'\[source_fact_id=\d+\]', line)]
    return {'semantic_nonempty_lines': len(lines), 'annotated_lines': len(annotated),
            'missing_marker_lines': len(lines)-len(annotated)}

def diagnostic_cases():
    old = '[source_fact_id=1] Ada lives in Paris.'
    unrelated = '[source_fact_id=2] Ben likes chess.'
    fillers = [f'[source_fact_id={i+3}] Person{i} likes gardening.' for i in range(6)]
    return [
        {'id':'visible','seed':[old, unrelated], 'incoming':'20. Ada now lives in Rome.', 'expected_new':'Rome', 'expected_old':'Paris', 'retain':'Ben likes chess'},
        {'id':'hidden','seed':[old, unrelated]+fillers, 'incoming':'20. Ada now lives in Rome.', 'expected_new':'Rome', 'expected_old':'Paris', 'retain':'Ben likes chess'},
        {'id':'block','seed':[old+'\n'+unrelated], 'incoming':'20. Ada now lives in Rome.', 'expected_new':'Rome', 'expected_old':'Paris', 'retain':'Ben likes chess'},
        {'id':'duplicate','seed':[old,unrelated], 'incoming':'1. Ada lives in Paris.', 'expected_new':'Paris','expected_old':None,'retain':'Ben likes chess'},
        {'id':'coexist','seed':['[source_fact_id=1] Ada likes painting.',unrelated], 'incoming':'20. Ada also likes hiking.', 'expected_new':'hiking','expected_old':None,'retain':'Ada likes painting'},
        {'id':'older_arrives_late','seed':['[source_fact_id=20] Ada lives in Rome.',unrelated], 'incoming':'1. Ada lived in Paris at source time 1.', 'expected_new':'Rome','expected_old':None,'retain':'Ben likes chess'},
    ]

def reader_messages(knowledge, question, style, original_template):
    """Keep task instructions out of the question field; never translate IDs into gold answers."""
    if style == 'original':
        return [{'role':'system','content':'Answer using only the supplied knowledge. If it does not contain the answer, say unknown.'},
                {'role':'user','content':'[Knowledge Pool]\n'+knowledge+'\n\n'+original_template.format(question=question)}]
    if style != 'explicit':
        raise ValueError('Unknown reader style: '+style)
    return [
        {'role':'system','content':(
            'Answer the question using only the supplied facts, even if they contradict real-world knowledge. '
            'A number at the start of a fact, or source_fact_id, is ordering metadata, NOT its answer. '
            'Only when facts about the same subject and relation conflict, use the fact with the largest source number. '
            'Keep unrelated facts. Follow multiple relations when the question requires it. '
            'Output ONLY the requested factual value: a name, place, activity, or other answer. '
            'Do not output a source fact number, copy a fact line, explain your reasoning, or add an Answer label. '
            'If the facts do not supply the answer, output unknown.')},
        {'role':'user','content':'<facts>\n'+knowledge+'\n</facts>\n\n<question>\n'+question+'\n</question>'}]

def require_reader_controls(results, expected_count=4):
    """Fail closed on missing, wrong, or capped control answers; no gold-based repair."""
    if len(results) != expected_count or not all(
        r.get('exact_match') == 1 and not r.get('generation', {}).get('hit_output_limit', True)
        for r in results
    ):
        raise RuntimeError('Reader control gate failed. Inspect saved answers before running benchmark questions.')
    return True
