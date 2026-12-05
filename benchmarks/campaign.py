"""Finite public experiments with retained raw records and explicit policy ablations."""
import argparse
from dataclasses import replace
import importlib.metadata
import importlib.util
import json
from pathlib import Path
import platform
import shutil
import sys
import tempfile
import time
from ism.model import digest
from ism.static import inventory
from ism.runtime import LineTrace
from ism.invocation import Session,AdmissionError
from .profiles import pair
import hashlib

ROOT=Path(__file__).resolve().parents[1]

PUBLIC_MODULES=('__init__','model','static','runtime','audit','view','readiness','invocation','conditions','envelope')


def implementation_identity():
    paths=[ROOT/'ism'/f'{name}.py' for name in PUBLIC_MODULES]
    paths+=sorted((ROOT/'benchmarks').rglob('*.py'))
    files={p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    return {'files':files,'digest':digest(files)}


def save(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,indent=2)+'\n',encoding='utf-8')


def challenge(spec,out):
    name=spec['id'];case=out/name;case.mkdir()
    with tempfile.TemporaryDirectory(prefix='ism-public-') as temp:
        root=Path(temp);(root/'src').mkdir();file=root/'src/workflow.py'
        shutil.copyfile(ROOT/'benchmarks/subjects/workflow.py',file)
        module_spec=importlib.util.spec_from_file_location('ism_fixture',file)
        module=importlib.util.module_from_spec(module_spec);module_spec.loader.exec_module(module)
        snap=inventory(root,('src',));m=pair(snap,name='Authored integer workflow',frame='integer-record/1',
            first=('Produce record',('src/workflow.py','produce')),second=('Consume record',('src/workflow.py','consume')),
            meaning='Integer record produced in this invocation',data_type='dict',projection='canonical-json')
        s=Session(root,m,snap,case/'events.jsonl');sessions=[s];extra=[];actual=None;reason=None
        def consume(a,**raw):return s.invoke('P0002',module.consume,bindings={'value':a},raw=raw,output='D0002')
        def independent_call(value):
            with LineTrace(root,m) as t:module.consume(value)
            extra.append(t.result())
        try:
            if name=='foreign_session':
                other=Session(root,m,snap,case/'other-events.jsonl');sessions.append(other)
                value,a=other.invoke('P0001',module.produce,raw={'value':3},output='D0001')
                other.invoke('P0002',module.consume,bindings={'value':a},output='D0002')
            else:value,a=s.invoke('P0001',module.produce,raw={'value':3},output='D0001')
            if name=='equal_independent_outputs':
                _,b=s.invoke('P0001',module.produce,raw={'value':3},output='D0001')
                if a.identity==b.identity or a.payload_hash!=b.payload_hash:raise AssertionError('production identity')
                a=b
            if name=='producer_only':pass
            elif name=='raw_replacement':
                independent_call({'value':3});s.invoke('P0002',module.consume,raw={'value':{'value':3}},output='D0002')
            elif name=='forged_handle':actual,_=consume(replace(a,invocation='invented'))
            elif name=='wrong_data_port':actual,_=consume(replace(a,data='D0002'))
            elif name=='mutated_payload':value['value']=4;independent_call(value);actual,_=consume(a)
            elif name=='argument_override':independent_call({'value':3});actual,_=consume(a,value={'value':3})
            elif name=='unobserved_consumer':
                actual,_=s.invoke('P0002',module.unrelated,bindings={'value':a},output='D0002')
            elif name=='consumer_exception':actual,_=consume(a,fail=True)
            elif name=='truncated_consumer':s.max_lines=1;actual,_=consume(a)
            else:
                actual,_=consume(a,ignore=name=='semantic_ignore')
                if name=='repeat_consumer':actual,_=consume(a)
                if name=='stale_after_execution':
                    with file.open('a',encoding='utf-8') as stream:stream.write('\n# intentional source drift\n')
            audited=s.audit(['E0001']);admitted=audited['status']=='SATISFIED'
            save(case/'audit.json',audited)
        except (AdmissionError,ValueError) as error:
            admitted=False;reason=str(error) if isinstance(error,AdmissionError) else type(error).__name__
        calls=[c for session in sessions for c in session.calls]
        seen={c['process'] for c in calls if any(r['lines'] for r in c.get('regions',[]))}
        for trace in extra:
            for p in m.processes.values():
                if any(r['file']==row['file'] and r['symbol']==row['symbol'] and row['lines'] for r in p['sources'] for row in trace['symbols']):seen.add(p['id'])
        row={'case':name,'expected_handoff':spec['expected_handoff'],'declaration_only':True,
            'aggregate_execution':{'P0001','P0002'}<=seen,'invocation_scoped':admitted,'reason':reason,
            'functional_correct':None if actual is None else actual==6,'actual':actual,
            'expected_functional':spec.get('expected_functional'),'evidence_events':sum(len(t.evidence.events) for t in sessions)}
        save(case/'result.json',row);save(case/'declared.json',m.document);save(case/'calls.json',calls)
        save(case/'untracked-traces.json',extra);save(case/'static.json',snap)
        return row


def public_workflows(protocol,out,guarded=False):
    for package,version in protocol['public_packages'].items():
        if importlib.metadata.version(package)!=version:raise RuntimeError('Pinned distribution required: '+package+'=='+version)
    import packaging,networkx as nx
    from packaging.version import Version
    from packaging.specifiers import SpecifierSet
    rows=[]
    configs=[('packaging',Path(packaging.__file__).resolve().parent.parent,
              ('packaging/version.py','packaging/specifiers.py'),('Parse version',('packaging/version.py','Version.__init__')),
              ('Check version constraint',('packaging/specifiers.py','SpecifierSet.contains')),
              'PEP 440 / packaging 26.2 / prereleases explicitly false','Normalized version value','Version','str(Version)'),
             ('networkx',Path(nx.__file__).resolve().parent.parent,
              ('networkx/generators/classic.py','networkx/algorithms/shortest_paths/generic.py'),
              ('Construct path graph',('networkx/generators/classic.py','path_graph')),
              ('Find path between endpoints',('networkx/algorithms/shortest_paths/generic.py','shortest_path')),
              'NetworkX 3.6.1 / undirected unweighted integer path graph','Nodes and edges of constructed path graph','Graph','sorted nodes and edges; attributes excluded')]
    for name,root,files,first,second,frame,meaning,kind,projection in configs:
        if guarded:
            from ism.conditions import GuardedSession,Condition
            from ism.envelope import source_envelope
            from .oracles import equals_expected
            snap=source_envelope(root,files,(name,))
        else:snap=inventory(root,files)
        m=pair(snap,name=name,frame=frame,first=first,second=second,
            meaning=meaning,data_type=kind,projection=projection)
        folder=out/name;folder.mkdir();save(folder/'static.json',snap);save(folder/'declared.json',m.document)
        cases=protocol['packaging_cases' if name=='packaging' else 'graph_cases']
        for i,case in enumerate(cases):
            s=GuardedSession(root,m,snap,folder/f'case-{i:02d}.jsonl',required={'P0002':['expected-output']}) if guarded else Session(root,m,snap,folder/f'case-{i:02d}.jsonl')
            try:
                if name=='packaging':
                    version,requirement,expected=case
                    _,artifact=s.invoke('P0001',Version,raw={'version':version},output='D0001',project=str,projection=projection)
                    options={'conditions':[(Condition.bind('expected-output',frame,equals_expected),expected)]} if guarded else {}
                    actual,_=s.invoke('P0002',SpecifierSet(requirement).contains,bindings={'item':artifact},raw={'prereleases':False},output='D0002',**options)
                else:
                    size,start,end=case
                    graph_projection=lambda g:{'nodes':sorted(g.nodes),'edges':sorted([sorted(e) for e in g.edges])}
                    _,artifact=s.invoke('P0001',nx.path_graph,raw={'n':size},output='D0001',project=graph_projection,projection=projection)
                    expected=list(range(start,end+(1 if end>=start else -1),1 if end>=start else -1))
                    options={'conditions':[(Condition.bind('expected-output',frame,equals_expected),expected)]} if guarded else {}
                    actual,_=s.invoke('P0002',nx.shortest_path,bindings={'G':artifact},raw={'source':start,'target':end},output='D0002',**options)
                audit=s.audit(['E0001']);save(folder/f'audit-{i:02d}.json',audit)
                row={'subject':name,'case':i,'input':case,'expected':expected,'actual':actual,
                     'functional_correct':actual==expected,'handoff':audit['delivery']['status'] if guarded else audit['status'],
                     'guarded_status':audit['status'] if guarded else 'NOT_REQUESTED','events':len(s.evidence.events)}
            except Exception as e:
                row={'subject':name,'case':i,'input':case,'functional_correct':False,'handoff':'ERROR','error_type':type(e).__name__,
                     'guarded_status':'ERROR','reason':str(e) if isinstance(e,AdmissionError) else 'See recorded call exception type'}
            save(folder/f'result-{i:02d}.json',row);rows.append(row)
    return rows


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output',required=True);args=parser.parse_args()
    out=Path(args.output);out.mkdir(parents=True,exist_ok=False);start=time.perf_counter()
    before=implementation_identity()
    protocol=json.loads((ROOT/'paper/protocol.json').read_text(encoding='utf-8'))
    for name,version in protocol['public_packages'].items():
        if importlib.metadata.version(name)!=version:raise RuntimeError('Pinned distribution required: '+name+'=='+version)
    save(out/'protocol.json',protocol)
    challenges=out/'challenges';challenges.mkdir()
    challenge_rows=[challenge(spec,challenges) for spec in protocol['challenge_cases']]
    workflows=out/'workflows';workflows.mkdir();workflow_rows=public_workflows(protocol,workflows)
    confusion={}
    for policy in protocol['policies']:
        confusion[policy]={k:0 for k in ['TP','TN','FP','FN']}
        for row in challenge_rows:
            expected=row['expected_handoff'];actual=row[policy]
            confusion[policy]['TP' if expected and actual else 'TN' if not expected and not actual else 'FP' if actual else 'FN']+=1
    success=all(r['invocation_scoped']==r['expected_handoff'] for r in challenge_rows) and all(
        r['functional_correct'] and r['handoff']=='SATISFIED' for r in workflow_rows)
    after=implementation_identity();success=success and before==after
    result={'schema':'ism-public-campaign/1','status':'PASS' if success else 'FAIL','protocol_sha256':digest(protocol),
        'implementation_before':before,'implementation_after':after,'implementation_unchanged':before==after,
        'environment':{'python':platform.python_version(),'implementation':platform.python_implementation(),
            'os':platform.system(),'machine':platform.machine(),'dependencies':protocol['public_packages']},
        'harness_source':inventory(ROOT,('ism',))['source_digest'],'seconds':time.perf_counter()-start,
        'challenges':challenge_rows,'confusion':confusion,'workflows':workflow_rows,
        'interpretation':'Finite authored cases and selected API workflows; no population estimate or project-wide audit.'}
    save(out/'summary.json',result);print(json.dumps({'status':result['status'],'confusion':confusion,
        'workflows_passed':sum(r['functional_correct'] and r['handoff']=='SATISFIED' for r in workflow_rows),'workflows_total':len(workflow_rows)}))
    return 0 if success else 1


if __name__=='__main__':raise SystemExit(main())
