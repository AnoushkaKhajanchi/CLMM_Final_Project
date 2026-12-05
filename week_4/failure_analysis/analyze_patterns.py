"""Post-hoc descriptive question-type analysis. CPU only; no model/network use.

python3 week_4/failure_analysis/analyze_patterns.py [--no-plots]
Requires the case ledger produced by analyze_failures.py and the pinned Git ZIPs.
"""
from collections import defaultdict, Counter
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import re
import subprocess
import zipfile
from analyze_failures import HERE, ROOT, BASE, TASKS, VARIANTS, NAMES, split_fact, table


def relation(text):
    # Deterministic labels of the supporting assertion, not inferred model behavior.
    if ' was born in the city of ' in text:return 'birth city'
    if ' died in the city of ' in text:return 'death city'
    if ' worked in the city of ' in text:return 'work city'
    if text.startswith('The headquarters of '):return 'headquarters city'
    if text.startswith('The capital of '):return 'capital city'
    if ' is located in the continent of ' in text:return 'continent'
    if ' is a citizen of ' in text:return 'citizenship'
    if ' was created in the country of ' in text:return 'country of origin'
    if ' is affiliated with the religion of ' in text:return 'religion'
    if ' is associated with the sport of ' in text:return 'associated sport'
    if ' plays the position of ' in text:return 'playing position'
    if ' is famous for ' in text:return 'known work'
    if ' was performed by ' in text:return 'performer'
    if ' was developed by ' in text:return 'developer'
    if text.startswith('The author of '):return 'author'
    if text.startswith('The official language of '):return 'official language'
    if text.startswith('The chief executive officer of '):return 'chief executive'
    if text.startswith('The name of the current head of state in '):return 'head of state'
    if text.startswith('The name of the current head of the '):return 'head of government'
    if text.startswith('The Prime Minister of '):return 'prime minister'
    if ' is married to ' in text:return 'spouse'
    if "'s child is " in text:return 'child'
    if text.startswith('The director of '):return 'director'
    if text.startswith(('The origianl broadcaster of ','The original broadcaster of ')):return 'broadcaster'
    if text.startswith('The univeristy where '):return 'educational institution'
    if ' was founded by ' in text:return 'founder'
    raise ValueError('Unclassified support relation: '+text)


GEO={'birth city','death city','work city','headquarters city','capital city','continent','citizenship','country of origin'}
PEOPLE={'performer','developer','author','chief executive','head of state','head of government','prime minister','spouse','child','director','founder'}


def family(rel):
    if rel in GEO:return 'geography or citizenship'
    if rel in PEOPLE:return 'people or organizations'
    if rel in {'associated sport','playing position'}:return 'sports'
    if rel in {'known work','religion','official language','educational institution'}:return 'culture language or education'
    raise ValueError(rel)


def band(n):return '0–99 source positions' if n<100 else '100–199 source positions' if n<200 else '200+ source positions'


def evidence():
    summary=json.loads((HERE/'results/summary.json').read_text())
    assert summary['base_commit']==BASE
    assert summary['support_map_sha256']==hashlib.sha256((HERE/'support_map.json').read_bytes()).hexdigest()
    archive=summary['runs']['memalpha_retrieval']['archive']
    blob=subprocess.check_output(['git','show',BASE+':'+archive],cwd=ROOT)
    assert hashlib.sha256(blob).hexdigest()==summary['runs']['memalpha_retrieval']['sha256']
    z=zipfile.ZipFile(io.BytesIO(blob));ex=json.loads(z.read('selected_examples.json'))[0]
    src={int(i):f for i,f in re.findall(r'^(\d+)\. (.+)$',ex['context'],re.M)}
    chunks=json.loads(z.read(TASKS[0]+'/chunks.json'))
    chunk_for={int(i):j for j,text in enumerate(chunks) for i in re.findall(r'^(\d+)\. ',text,re.M)}
    assert chunks==json.loads(z.read(TASKS[1]+'/chunks.json'))
    groups=defaultdict(list)
    for i,f in src.items():
        key,val=split_fact(f);groups[key].append((i,val))
    cases=json.loads((HERE/'results/case_ledger.json').read_text());features={}
    for c in cases:
        if c['question_key'] in features:continue
        ids=[e['source_id'] for e in c['support']];hops=len(ids)
        changed=[]
        for pos,sid in enumerate(ids,1):
            key,value=split_fact(src[sid]);olds=[i for i,v in groups[key] if i<sid and v!=value]
            if not olds:continue
            nearest=max(olds)
            changed.append({'hop':pos,'latest_id':sid,'nearest_older_id':nearest,
                            'source_gap':sid-nearest,'chunk_gap':chunk_for[sid]-chunk_for[nearest],
                            'update_age_at_query':454-sid})
        upstream=any(x['hop']<hops for x in changed);terminal=any(x['hop']==hops for x in changed)
        position=('upstream and terminal' if upstream and terminal else 'upstream only' if upstream else 'terminal only' if terminal else 'no changed relation')
        rels=[relation(src[i]) for i in ids]
        f={'question_key':c['question_key'],'task':'SH' if c['task']==TASKS[0] else 'MH',
           'question_index':c['question_index'],'question':c['question'],'support_ids':ids,
           'hops':hops,'terminal_relation':rels[-1],'terminal_family':family(rels[-1]),'path_relations':rels,
           'changed_relations':changed,'conflict_count':len(changed),'conflict_position':position,
           'question_ambiguity':c['question_ambiguity'],
           'source_gap_max':max((x['source_gap'] for x in changed),default=None),
           'chunk_gap_max':max((x['chunk_gap'] for x in changed),default=None),
           'oldest_update_age':max((x['update_age_at_query'] for x in changed),default=None)}
        f['gap_band']='no changed relation' if not changed else band(f['source_gap_max'])
        f['recency_band']='no changed relation' if not changed else band(f['oldest_update_age'])
        features[c['question_key']]=f
    enriched=[]
    for c in cases:
        f=features[c['question_key']]
        # Earliest changed relation on a visible alternative path; a compatible
        # explanation, not a reconstruction of latent reasoning. Avoid ambiguous MH.
        divergences=[]
        if not c['question_ambiguity']:
            for alt in c['visible_obsolete_answer_paths']:
                for pos,(correct,other) in enumerate(zip(f['support_ids'],alt['ids']),1):
                    if correct==other:continue
                    k,v=split_fact(src[correct]);ok,ov=split_fact(src[other])
                    if k==ok and other<correct and ov!=v:
                        divergences.append({'first_divergence_hop':pos,'position':'terminal' if pos==f['hops'] else 'upstream',
                                            'correct_source':correct,'older_source':other,'alternative_ids':alt['ids']})
                    break
        enriched.append({'variant':c['variant'],'features':f,'correct':c['correct'],
            'obsolete_compatible':'obsolete_path_compatible' in c['labels'],
            'capped_no_final':'budget_no_final' in c['labels'],'full_correct':c['full_context_correct'],
            'compatible_first_divergences':divergences})
    return summary,features,enriched


def aggregate(rows,dimension):
    groups=defaultdict(list)
    for r in rows:
        value=r['features'][dimension]
        groups[str(value)].append(r)
    result=[]
    for value,rs in sorted(groups.items()):
        perq=defaultdict(list)
        for r in rs:perq[r['features']['question_key']].append(r)
        n=len(rs);wrong=sum(not r['correct'] for r in rs);old=sum(r['obsolete_compatible'] for r in rs)
        result.append({'category':value,'unique_questions':len(perq),'responses':n,'incorrect':wrong,
            'incorrect_rate':wrong/n,'obsolete_compatible':old,'obsolete_rate':old/n,
            'obsolete_among_errors':old/wrong if wrong else None,'capped_no_final':sum(r['capped_no_final'] for r in rs),
            'full_context_incorrect':sum(not r['full_correct'] for r in rs),
            'all_four_wrong_questions':sum(len(x)==4 and all(not r['correct'] for r in x) for x in perq.values()),
            'all_four_obsolete_questions':sum(len(x)==4 and all(r['obsolete_compatible'] for r in x) for x in perq.values()),
            'question_keys':sorted(perq),
            'by_variant':{v:{'n':len([r for r in rs if r['variant']==v]),
                             'incorrect':sum(not r['correct'] for r in rs if r['variant']==v),
                             'obsolete_compatible':sum(r['obsolete_compatible'] for r in rs if r['variant']==v)} for v in VARIANTS}})
    return result


def display(rows):
    return table(['Category','Unique questions','Answers','Wrong','Obsolete-compatible','Caps','All four wrong questions'],
        [[r['category'],r['unique_questions'],r['responses'],f"{r['incorrect']}/{r['responses']} ({r['incorrect_rate']:.1%})",
          f"{r['obsolete_compatible']}/{r['responses']} ({r['obsolete_rate']:.1%})",r['capped_no_final'],r['all_four_wrong_questions']] for r in rows])


def main(no_plots=False):
    _,features,rows=evidence();out=HERE/'results'
    result={'base_commit':BASE,'method':'Post-hoc descriptive features, repeated questions across four variants; no independent-sample tests or causal claims.',
        'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'case_ledger_sha256':hashlib.sha256((out/'case_ledger.json').read_bytes()).hexdigest(),
        'feature_questions':features,'tables':{}}
    scopes={'all':rows,'SH':[r for r in rows if r['features']['task']=='SH'],
            'MH':[r for r in rows if r['features']['task']=='MH'],
            'MH_unambiguous':[r for r in rows if r['features']['task']=='MH' and not r['features']['question_ambiguity']],
            'SH_changed':[r for r in rows if r['features']['task']=='SH' and r['features']['conflict_count']>0]}
    text='# Finer question-pattern tables\n\nAll categories are post-hoc. Answers repeat the same unique questions across four variants. Percentages are descriptive and no category differences establish causation. Obsolete-compatible means a wrong answer matching a visible mapped older path.\n\n'
    dimensions=['task','hops','terminal_family','terminal_relation','conflict_position','conflict_count','gap_band','recency_band']
    for scope,rs in scopes.items():
        result['tables'][scope]={}
        text+='## '+scope+'\n\n'
        for dim in dimensions:
            if scope!='all' and dim=='task':continue
            vals=aggregate(rs,dim);result['tables'][scope][dim]=vals
            text+='### '+dim+'\n\n'+display(vals)+'\n\n'
    divergence=Counter();detail=[]
    for r in rows:
        if r['features']['task']!='MH' or not r['compatible_first_divergences']:continue
        positions={x['position'] for x in r['compatible_first_divergences']}
        label=next(iter(positions)) if len(positions)==1 else 'mixed compatible paths'
        divergence[label]+=1;detail.append({'variant':r['variant'],'question_key':r['features']['question_key'],
                                           'divergences':r['compatible_first_divergences']})
    result['MH_compatible_first_divergence_counts']=dict(divergence)
    result['MH_compatible_first_divergence_cases']=detail
    (out/'PATTERN_TABLES.md').write_text(text)
    (out/'question_patterns.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n')
    if not no_plots:
        os.environ.setdefault('MPLCONFIGDIR','/tmp/clmm-finer-mpl')
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        fig,axes=plt.subplots(1,2,figsize=(11,4.8))
        for ax,scope,dim,title in [(axes[0],'all','task','Single-hop versus multi-hop'),
                                  (axes[1],'MH_unambiguous','conflict_position','Multi-hop conflict position (unambiguous)')]:
            data=result['tables'][scope][dim]
            for offset,key,label,color in [(-.18,'incorrect_rate','Incorrect','#bc4749'),(.18,'obsolete_rate','Obsolete-compatible','#577590')]:
                ax.bar([i+offset for i in range(len(data))],[100*r[key] for r in data],width=.34,label=label,color=color)
            labels=[r['category'].replace('upstream and terminal','upstream +\nterminal').replace(' only','\nonly')+f"\n{r['unique_questions']} questions" for r in data]
            ax.set(xticks=range(len(data)),xticklabels=labels,ylim=(0,107),title=title)
            ax.spines[['top','right']].set_visible(False)
        axes[0].set_ylabel('Percent of repeated answer records');axes[0].legend(frameon=False,fontsize=9)
        fig.text(.5,.015,'Four variants per question; one shared history. Post-hoc association, not independent replication or causality.',ha='center',fontsize=9)
        fig.tight_layout(rect=(0,.04,1,1))
        for ext in ['png','svg']:fig.savefig(out/f'question_patterns.{ext}',dpi=180)
        plt.close(fig)
    for scope,dim in [('all','task'),('MH','hops'),('SH_changed','gap_band'),('MH_unambiguous','conflict_position'),('SH','terminal_family'),('MH_unambiguous','terminal_family')]:
        print(scope,dim,json.dumps(result['tables'][scope][dim],ensure_ascii=False))
    print('First divergence',dict(divergence))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--no-plots',action='store_true');args=p.parse_args();main(args.no_plots)
