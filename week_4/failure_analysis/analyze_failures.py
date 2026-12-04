"""CPU-only evidence audit. Reads ZIP bytes from the pinned PUSHED Git commit.

python3 week_4/failure_analysis/analyze_failures.py [--no-plots]
No inference, network, archived-code execution or changes to input evidence.
"""
import argparse
from collections import Counter, defaultdict
import hashlib
import io
import itertools
import json
import os
from pathlib import Path
import re
import string
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
BASE = 'c505a1b6f4f10c249396627cd9438a768734d418'
VARIANTS = ['qwen_baseline','memalpha_baseline','memalpha_prompted','memalpha_retrieval']
NAMES = ['Qwen','Memalpha baseline','Memalpha prompted','Memalpha retrieval']
TASKS = ['factconsolidation_sh_6k','factconsolidation_mh_6k']
sys.path.insert(0, str(ROOT/'week_2/scripts'))
from count_conflicts import split_fact


def normalize_answer(s):
    s = ''.join(c for c in s.lower() if c not in string.punctuation)
    return ' '.join(re.sub(r'\b(a|an|the)\b',' ',s).split())


def score(pred, gold):
    return int(any(normalize_answer(pred)==normalize_answer(a) for a in gold))


def normalize_fact(s, tolerant=False):
    s=re.sub(r'^\s*\[source_fact_id=\d+\]\s*','',s)
    s=re.sub(r'\s*\[source_fact_id=\d+\]\s*$','',s)
    if tolerant:
        # Explicit sensitivity check for observed malformed tags and source typos.
        s=re.sub(r'\s*\[source_fact[^\]]*\]\s*$','',s)
        s=s.replace('univeristy','university').replace('origianl','original')
    s=re.sub(r'^\s*\d+\.\s*','',s)
    return s.strip(" .'\"").lower()


def memory_lines(state):
    rows=[]
    for kind in ['semantic','episodic']:
        for entry in state[kind]:
            for mid,text in entry.items():
                for line in text.splitlines():
                    if line.strip():rows.append({'kind':kind,'memory_id':mid,'line':line})
    rows += [{'kind':'core','memory_id':None,'line':s} for s in state['core'].splitlines() if s.strip()]
    return rows


def support_evidence(sid, source, rows, prompt):
    exact=[r for r in rows if normalize_fact(r['line'])==normalize_fact(source[sid])]
    tolerant=[r for r in rows if normalize_fact(r['line'],True)==normalize_fact(source[sid],True)]
    found=exact or tolerant
    for r in found:
        assert r['line'] in prompt, 'Matched memory line is absent from actual reader prompt'
    attribution=[]
    for r in found:
        tags=[int(x) for x in re.findall(r'\[source_fact_id=(\d+)\]',r['line'])]
        leading=re.match(r'^\s*(\d+)\.\s',r['line'])
        attribution.append({'memory_id':r['memory_id'],'tags':tags,
                            'leading_number':int(leading[1]) if leading else None,
                            'wrong_tag':bool(tags) and tags != [sid]})
    return {'source_id':sid,'source_text':source[sid],
            'status':'exact' if exact else 'spelling_or_tag_variation' if tolerant else 'not_verified',
            'matches':found,'attribution':attribution,
            'warning':'Not verified means no matching whole assertion; summaries or paraphrases may still carry partial information.'}


def wrong_disposition(c):
    if c['correct']:return 'correct'
    if c['capped'] and c['missing_final']:return 'budget_no_final'
    if c['support_gaps']:return 'support_not_verified'
    if c['question_ambiguity']:return 'question_ambiguous'
    if c['visible_obsolete_answer_paths']:return 'obsolete_path_compatible'
    return 'other_reader_error_with_support'


def analyze():
    spec=json.loads((HERE/'support_map.json').read_text())
    def git(*args):return subprocess.check_output(['git',*args],cwd=ROOT)
    paths=git('ls-tree','-r','--name-only',BASE,'week_4/zipped_run_folders').decode().splitlines()
    runs={};all_cases=[];question_records={};shared_examples=None
    for path in paths:
        if not path.endswith('.zip'):continue
        blob=git('show',BASE+':'+path)
        with zipfile.ZipFile(io.BytesIO(blob)) as z:
            assert z.testzip() is None
            root=next(n[:-len('manifest.json')] for n in z.namelist() if n.endswith('manifest.json'))
            records={n[len(root):]:json.loads(z.read(n)) for n in z.namelist() if n.startswith(root) and n.endswith('.json')}
        manifest=records['manifest.json'];settings=manifest['settings']
        v='qwen_baseline' if settings['writer']=='Qwen/Qwen3-4B' else 'memalpha_'+settings['condition']
        assert v not in runs
        examples=records['selected_examples.json']
        if shared_examples is None:shared_examples=examples
        assert examples==shared_examples
        assert examples[0]['context']==examples[1]['context']
        split=records['question_split.json']
        info={'archive':path,'archive_root':root,'sha256':hashlib.sha256(blob).hexdigest(),
              'manifest':manifest,'hardware':records['hardware.json'],'tasks':{},
              'exposure_status':split['exposure_status']}
        runs[v]=info
        controls=records['reader_controls.json']+records['reader_support_only_controls.json']
        assert len(controls)==6 and all(score(a['generation']['text'],a['answers'])==a['exact_match']==1 for a in controls)
        for ex in examples:
            task=ex['id'];sh=task==TASKS[0]
            source={int(n):f for n,f in re.findall(r'^(\d+)\. (.+)$',ex['context'],re.M)}
            assert len(source)==455
            groups=defaultdict(list)
            for sid,text in source.items():
                key,value=split_fact(text);groups[key].append((sid,text,value))
            evs=[records[f'{task}/chunk_{i:03d}.json'] for i in range(28)]
            assert ''.join(e['input_chunk'] for e in evs)==ex['context']
            for left,right in zip(evs,evs[1:]):assert left['after']==right['before']
            for e in evs:
                if e['retrieved_candidates']:
                    assert json.dumps(e['retrieved_candidates'],ensure_ascii=False) in e['rendered_prompt']
            final=records[f'{task}/memory_final.json'];assert final==evs[-1]['after']
            rows=memory_lines(final)
            chunk_for={int(sid):e for e in evs for sid in re.findall(r'^(\d+)\. ',e['input_chunk'],re.M)}
            ti={'successful_operations':dict(Counter(c['call']['name']+':'+c['call']['arguments'].get('memory_type','?') for e in evs for c in e['calls'] if not c['error'])),
                'tool_errors':[{'file':f"{task}/chunk_{e['chunk_index']:03d}.json",'call':c} for e in evs for c in e['calls'] if c['error']]}
            info['tasks'][task]=ti
            for pos,(qid,q,gold) in enumerate(zip(ex['question_indices'],ex['questions'],ex['answers'])):
                assert qid==split['tasks'][task]['development'][pos]
                ids=spec['single_hop' if sh else 'multi_hop'][str(qid)]
                assert all(sid==max(f[0] for f in groups[split_fact(source[sid])[0]]) for sid in ids), 'Support path uses outdated fact'
                terminal=split_fact(source[ids[-1]])[1]
                assert any(normalize_answer(a) in normalize_answer(terminal) for a in gold), 'Path does not terminate in gold'
                if len(ids)>1 and not (not sh and str(qid) in spec['ambiguous_questions']):
                    # Check entity continuity. Source 82 role wording has explicit ambiguity.
                    for l,r in zip(ids,ids[1:]):
                        assert split_fact(source[l])[1].removesuffix('.') in source[r],(qid,l,r)
                key=f'{"SH" if sh else "MH"}:{qid}'
                qr=question_records.setdefault(key,{'question_key':key,'task':task,'question_index':qid,'question':q,'gold':gold,
                    'support_path':[{'source_id':sid,'text':source[sid]} for sid in ids],
                    'question_ambiguity':None if sh else spec['ambiguous_questions'].get(str(qid)), 'variants':{}})
                stored=records[f'{task}/answer_stored_memory_{pos:03d}.json']
                control=records[f'{task}/answer_full_context_control_{pos:03d}.json']
                for a in [stored,control]:
                    assert a['question_index']==qid and a['question']==q and a['answers']==gold
                    assert score(a['generation']['text'],gold)==a['exact_match']
                    assert int(any(normalize_answer(a0) in normalize_answer(a['generation']['text']) for a0 in gold))==a['substring_exact_match']
                    g=a['generation'];raw=g['raw_text'];extracted=raw.split('</think>',1)[1].strip() if '</think>' in raw else ''
                    assert g['text']==extracted and g['missing_final_answer']==('</think>' not in raw)
                gen=stored['generation'];ctrl=control['generation'];prompt=gen['rendered_prompt']
                evidence=[support_evidence(sid,source,rows,prompt) for sid in ids]
                gaps=[e['source_id'] for e in evidence if e['status']=='not_verified']
                conflicts=[];alternatives=[];writers=[]
                for sid in ids:
                    relation,value=split_fact(source[sid])
                    older=[old for old,txt,val in groups[relation] if old<sid and val!=value]
                    newev=next(e for e in evidence if e['source_id']==sid)
                    oldev=[support_evidence(old,source,rows,prompt) for old in older]
                    conflicts.append({'latest_source_id':sid,'older':oldev,
                        'co_present':newev['status']!='not_verified' and any(o['status']!='not_verified' for o in oldev)})
                    if sh:
                        for old in older:
                            value=split_fact(source[old])[1]
                            # The existing relation parser falls back to the last 'is'
                            # for headquarters questions, leaving this phrase in value.
                            value=value.removeprefix('located in the city of ')
                            alternatives.append({'answer':value,'ids':[old]})
                    e=chunk_for[sid];old_norms={normalize_fact(source[old],True) for old in older}
                    candidates=[{'memory_type':x['memory_type'],'memory_id':x['memory_id'],
                                 'matched_old_ids':[old for old in older if any(normalize_fact(line,True)==normalize_fact(source[old],True) for line in x['content'].splitlines())]}
                                for x in e['retrieved_candidates']]
                    candidates=[x for x in candidates if x['matched_old_ids']]
                    call_errors=[c for c in e['calls'] if c['error'] and normalize_fact(source[sid],True) in normalize_fact(c['call']['arguments'].get('new_content',c['call']['arguments'].get('content','')),True)]
                    writers.append({'source_id':sid,'file':f"{task}/chunk_{e['chunk_index']:03d}.json",
                         'chunk_index':e['chunk_index'],
                         'operations':dict(Counter(c['call']['name']+':'+c['call']['arguments'].get('memory_type','?') for c in e['calls'])),
                         'old_candidates':candidates,'linked_failed_calls':call_errors,
                         'incoming_source_text':source[sid],
                         'source_ids_in_chunk':[int(x) for x in re.findall(r'^(\d+)\. ',e['input_chunk'],re.M)]})
                if not sh:alternatives=spec['multi_hop_alternative_paths'].get(str(qid),[])
                compatible=[]
                for alt in alternatives:
                    if normalize_answer(gen['text'])!=normalize_answer(alt['answer']):continue
                    alt_ev=[support_evidence(i,source,rows,prompt) for i in alt['ids']]
                    # A verified alternative must use at least one superseded assertion.
                    obsolete=[i for i in alt['ids'] if i!=max(f[0] for f in groups[split_fact(source[i])[0]])]
                    assert obsolete
                    compatible.append({**alt,'path':[{'source_id':i,'text':source[i]} for i in alt['ids']],
                                       'obsolete_source_ids':obsolete,'all_visible':all(e['status']!='not_verified' for e in alt_ev),
                                       'evidence':alt_ev})
                c={'question_key':key,'variant':v,'task':task,'question_index':qid,'development_position':pos,
                   'question':q,'gold':gold,'prediction':gen['text'],'correct':bool(stored['exact_match']),
                   'substring_correct':bool(stored['substring_exact_match']),
                   'stored_file':f'{root}{task}/answer_stored_memory_{pos:03d}.json',
                   'full_context_file':f'{root}{task}/answer_full_context_control_{pos:03d}.json',
                   'archive':path,'full_context_prediction':ctrl['text'],'full_context_correct':bool(control['exact_match']),
                   'capped':gen['hit_output_limit'],'missing_final':gen['missing_final_answer'],
                   'full_context_capped':ctrl['hit_output_limit'],'full_context_missing_final':ctrl['missing_final_answer'],
                   'input_tokens':gen['input_tokens'],'output_tokens':gen['output_tokens'],
                   'manifest_guard_exceeded':gen['input_tokens']+settings['answer_tokens']>settings['max_input_plus_output'],
                   'support':evidence,'support_gaps':gaps,'support_conflicts':conflicts,
                   'wrong_support_tags':[e['source_id'] for e in evidence if any(x['wrong_tag'] for x in e['attribution'])],
                   'obsolete_answer_paths':compatible,'visible_obsolete_answer_paths':[a for a in compatible if a['all_visible']],
                   'writer_events':writers,'question_ambiguity':qr['question_ambiguity'],
                   'review_method':'Agent-assisted source-path review plus deterministic trace checks; no independent human sign-off.',
                   'human_signoff':'not_recorded'}
                labels=[]
                if any(x['co_present'] for x in conflicts):labels.append('old_and_latest_co_present')
                if gaps:labels.append('support_not_verified')
                if c['wrong_support_tags']:labels.append('wrong_support_source_tag')
                if any(e['linked_failed_calls'] and e['source_id'] in gaps for e in writers):labels.append('tool_error_linked_to_support_gap')
                if qr['question_ambiguity']:labels.append('question_wording_ambiguous')
                if not c['correct']:
                    if c['capped'] and c['missing_final']:labels.append('budget_no_final')
                    elif not gen['text'].strip():labels.append('empty_final_without_cap')
                    if c['visible_obsolete_answer_paths']:labels.append('obsolete_path_compatible')
                    if not gaps:
                        labels.append('incorrect_with_support_available')
                        if not sh and not qr['question_ambiguity']:labels.append('multihop_incorrect_with_chain_available')
                    if not c['full_context_correct']:labels.append('paired_full_context_incorrect')
                    if c['substring_correct']:labels.append('format_review_candidate')
                c['labels']=labels;c['disposition']=wrong_disposition(c)
                all_cases.append(c);qr['variants'][v]=c
    assert set(runs)==set(VARIANTS) and len(all_cases)==160 and len(question_records)==40
    wrong=[c for c in all_cases if not c['correct']]
    summary={'base_commit':BASE,'scope':'40 unique development questions, four variants; one shared source history; 160 stored + 160 paired full-context answers.',
             'runs':runs,'question_count':40,'case_count':160,'incorrect_count':len(wrong),'correct_count':160-len(wrong),
             'unique_questions_with_error':len({c['question_key'] for c in wrong}),
             'labels_overlap':True,'human_annotation':'not performed; agent-assisted analysis',
             'by_variant_task':{},'pairs':{},'primary_dispositions':dict(Counter(c['disposition'] for c in wrong))}
    for v in VARIANTS:
        summary['by_variant_task'][v]={}
        for t in TASKS:
            cs=[c for c in all_cases if c['variant']==v and c['task']==t];ws=[c for c in cs if not c['correct']]
            summary['by_variant_task'][v][t]={'n':20,'correct':20-len(ws),'incorrect':len(ws),
                'full_context_correct':sum(c['full_context_correct'] for c in cs),
                'failure_labels':dict(Counter(label for c in ws for label in c['labels'])),
                'all_case_observations':dict(Counter(label for c in cs for label in c['labels'])),
                'dispositions':dict(Counter(c['disposition'] for c in ws)),
                'paired_outcomes':dict(Counter(('stored_correct' if c['correct'] else 'stored_wrong')+' / '+('full_correct' if c['full_context_correct'] else 'full_wrong') for c in cs))}
    for l,r in itertools.combinations(VARIANTS,2):
        summary['pairs'][l+' vs '+r]={}
        for t in TASKS:
            qs=[q for q in question_records.values() if q['task']==t]
            summary['pairs'][l+' vs '+r][t]={'left_only_correct':[q['question_index'] for q in qs if q['variants'][l]['correct'] and not q['variants'][r]['correct']],
                'right_only_correct':[q['question_index'] for q in qs if q['variants'][r]['correct'] and not q['variants'][l]['correct']]}
    return summary,all_cases,list(question_records.values())


def md(s):return str(s).replace('|','\\|').replace('\n',' ')
def table(headers,rows):
    return '\n'.join(['| '+' | '.join(headers)+' |','| '+' | '.join(['---']*len(headers))+' |']+['| '+' | '.join(md(x) for x in row)+' |' for row in rows])


def write_outputs(summary,cases,questions):
    out=HERE/'results';out.mkdir(exist_ok=True)
    summary['analysis_script_sha256']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    summary['support_map_sha256']=hashlib.sha256((HERE/'support_map.json').read_bytes()).hexdigest()
    for name,data in [('summary',summary),('case_ledger',cases),('question_ledger',questions)]:
        (out/(name+'.json')).write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n')
    text='# Failure counts\n\nAll cases are development observations from one shared source history. Counts are descriptive; overlapping labels are not causal percentages.\n\n'
    rows=[]
    for v,name in zip(VARIANTS,NAMES):
        for task,short in zip(TASKS,['SH','MH']):
            s=summary['by_variant_task'][v][task];f=s['failure_labels']
            rows.append([name,short,s['incorrect'],f.get('budget_no_final',0),f.get('support_not_verified',0),
                f.get('wrong_support_source_tag',0),f.get('tool_error_linked_to_support_gap',0),
                f.get('obsolete_path_compatible',0),f.get('incorrect_with_support_available',0),f.get('question_wording_ambiguous',0)])
    text+=table(['Variant','Task','Wrong /20','Cap + no final','Support unverified','Wrong support tag','Tool-linked gap','Obsolete path compatible','Wrong with support','Ambiguous question'],rows)
    text+='\n\nEach label uses the incorrect answers in that row as its denominator. Support/unresolved-conflict observations for correct cases are retained separately in summary.json.\n\n## Paired controls\n\n'
    for v,name in zip(VARIANTS,NAMES):
        text+='### '+name+'\n\n'+table(['Task','Stored wrong / full correct','Both wrong','Stored correct / full wrong','Both correct'],[[short]+[summary['by_variant_task'][v][task]['paired_outcomes'].get(k,0) for k in ['stored_wrong / full_correct','stored_wrong / full_wrong','stored_correct / full_wrong','stored_correct / full_correct']] for task,short in zip(TASKS,['SH','MH'])])+'\n\n'
    text+='## Exclusive review dispositions\n\nThese prioritize budget failure, then unverified support, then question ambiguity, then an obsolete-path-compatible answer, then another incorrect answer with support. They describe review triage, not proven root causes.\n\n'+table(['Disposition','Count among incorrect answers'],summary['primary_dispositions'].items())+'\n'
    (out/'FAILURE_TABLES.md').write_text(text)
    text='# All 40 development questions\n\nAgent-assisted review of all four variants per question, including successful comparison cases. No human sign-off is claimed. File paths in case_ledger.json identify exact archive members. Empty means the saved final answer is empty.\n\n'
    for q in sorted(questions,key=lambda q:(q['task'],q['question_index'])):
        text+=f"## {q['question_key']} — {q['question']}\n\nExpected: {', '.join(q['gold'])}.\n\n"
        text+='Required source path'+(' (ambiguous question; gold-compatible interpretation)' if q['question_ambiguity'] else '')+':\n\n'
        for s in q['support_path']:text+=f"- **{s['source_id']}**: {s['text']}\n"
        if q['question_ambiguity']:text+='\nQuestion warning: '+q['question_ambiguity']+'\n'
        text+='\n'+table(['Variant','Stored final answer','EM','Full-context final answer','EM'],[[name,q['variants'][v]['prediction'] or '(empty)',int(q['variants'][v]['correct']),q['variants'][v]['full_context_prediction'] or '(empty)',int(q['variants'][v]['full_context_correct'])] for v,name in zip(VARIANTS,NAMES)])+'\n\n'
        for v,name in zip(VARIANTS,NAMES):
            c=q['variants'][v]
            text+=f"**{name}: {c['disposition']}**. "
            text+='Supporting facts: '+', '.join(str(e['source_id'])+'='+e['status'] for e in c['support'])+'. '
            text+='Wrong tags: '+str(c['wrong_support_tags'])+'. '
            text+='Observed labels: '+(', '.join(c['labels']) or 'none')+'.\n\n'
            text+='Writer trace: '+', '.join(str(e['source_id'])+' in '+e['file'] for e in c['writer_events'])+'.\n\n'
            for alt in c['visible_obsolete_answer_paths']:
                text+='The answer is compatible with visible older path '+str(alt['ids'])+'; this does not prove the reader followed that path internally.\n\n'
    (out/'QUESTION_REVIEW.md').write_text(text)


def plot(summary):
    os.environ.setdefault('MPLCONFIGDIR','/tmp/clmm-failure-mpl')
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    cats=[('budget_no_final','Output cap, no final'),('support_not_verified','Required support unverified'),
          ('obsolete_path_compatible','Obsolete path compatible'),('other_reader_error_with_support','Other error with support'),('question_ambiguous','Question ambiguity')]
    fig,ax=plt.subplots(figsize=(10,5.7));bottom=[0]*4
    for key,label in cats:
        values=[sum(summary['by_variant_task'][v][t]['dispositions'].get(key,0) for t in TASKS) for v in VARIANTS]
        ax.bar(range(4),values,bottom=bottom,label=label,width=.62)
        bottom=[a+b for a,b in zip(bottom,values)]
    for i,n in enumerate(bottom):ax.text(i,n+.3,f'{n}/40 wrong',ha='center')
    ax.set(xticks=range(4),xticklabels=['Qwen','Memalpha\nbaseline','Memalpha\nprompted','Memalpha\nretrieval'],ylabel='Incorrect stored-memory answers',ylim=(0,35),title='Failure review dispositions across the development questions')
    ax.spines[['top','right']].set_visible(False)
    ax.legend(loc='upper center',bbox_to_anchor=(.5,-.16),ncol=2,frameon=False)
    fig.text(.5,.015,'Exclusive triage categories, not causal attributions. One shared history; GPU and guard caveats apply.',ha='center',fontsize=9)
    fig.tight_layout(rect=(0,.07,1,1))
    for ext in ['png','svg']:fig.savefig(HERE/'results'/('failure_dispositions.'+ext),dpi=180,bbox_inches='tight')
    plt.close(fig)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--no-plots',action='store_true');args=p.parse_args()
    summary,cases,questions=analyze();write_outputs(summary,cases,questions)
    if not args.no_plots:plot(summary)
    print(json.dumps({k:summary[k] for k in ['base_commit','case_count','incorrect_count','unique_questions_with_error','primary_dispositions']},indent=2))
