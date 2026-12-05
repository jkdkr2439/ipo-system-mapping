"""Second, registered campaign: source envelope and finite output-condition gates."""
import argparse
from dataclasses import replace
import importlib.util
import json
from pathlib import Path
import shutil
import tempfile
from ism.conditions import GuardedSession,Condition
from ism.invocation import Artifact,AdmissionError
from ism.envelope import source_envelope
from ism.static import bind_ref,inventory
from ism.model import Architecture,digest
from .campaign import ROOT,save,public_workflows,implementation_identity
from .profiles import pair
from .oracles import equals_expected,raises_error


def case_run(spec,output):
    name=spec['id'];folder=output/name;folder.mkdir()
    with tempfile.TemporaryDirectory(prefix='ism-guard-') as temp:
        root=Path(temp);(root/'src').mkdir();file=root/'src/workflow.py';shutil.copyfile(ROOT/'benchmarks/subjects/workflow.py',file)
        other=root/'src/dependency.py';other.write_text('CONSTANT = 1\n',encoding='utf-8')
        loader=importlib.util.spec_from_file_location('guard_fixture',file);module=importlib.util.module_from_spec(loader);loader.loader.exec_module(module)
        snap=source_envelope(root,('src/workflow.py',),('src',))
        m=pair(snap,name='Guarded authored workflow',frame='integer-record/1',
            first=('Produce record',('src/workflow.py','produce')),second=('Consume record',('src/workflow.py','consume')),
            meaning='Integer record',data_type='dict',projection='canonical-json')
        doc=m.document;doc['processes'].append({**doc['processes'][1],'id':'P0003','name':'Retain scalar',
            'inputs':['D0002'],'outputs':[],'sources':[bind_ref(snap,'src/workflow.py','retain')]})
        doc['edges'].append({'id':'E0002','source':'P0002','target':'P0003','data':'D0002','kind':'data',
            'condition':'Only condition-approved output may reach the next guarded consumer','claim':'DECLARED'})
        m=Architecture(doc);g=GuardedSession(root,m,snap,folder/'events.jsonl',required={'P0002':['equals']})
        condition=Condition.bind('equals','integer-record/1',equals_expected)
        accepted=False;reason=None;quarantine_blocked=None
        try:
            _,token=g.invoke('P0001',module.produce,raw={'value':3},output='D0001')
            if name=='wrong_condition_frame':condition=replace(condition,frame='another-frame')
            if name=='changed_condition_source':
                pred=root/'predicate.py';pred.write_text('def check(observed, expected):\n    return observed == expected\n',encoding='utf-8')
                loader=importlib.util.spec_from_file_location('changed_predicate',pred);p=importlib.util.module_from_spec(loader);loader.loader.exec_module(p)
                condition=Condition.bind('equals','integer-record/1',p.check)
                with pred.open('a') as stream:stream.write('\n# changed after binding\n')
            if name=='condition_exception':condition=Condition.bind('equals','integer-record/1',raises_error)
            if name=='unmapped_dependency_drift':other.write_text('CONSTANT = 2\n',encoding='utf-8')
            value,result=g.invoke('P0002',module.consume,bindings={'value':token},output='D0002',
                raw={'ignore':name in ('ignored_input','downstream_quarantine')},conditions=[(condition,6)])
            accepted=value==6 and g.audit(['E0001'])['status']=='SATISFIED'
        except AdmissionError as error:
            reason=str(error)
            if name=='downstream_quarantine':
                bad=Artifact(**g._base.calls[-1]['output'])
                try:g.invoke('P0003',module.retain,bindings={'value':bad})
                except AdmissionError as downstream:quarantine_blocked=str(downstream)=='QUARANTINED_OUTPUT'
                else:quarantine_blocked=False
        row={'case':name,'expected_accept':spec['accept'],'accepted':accepted,'reason':reason,
            'quarantine_blocked':quarantine_blocked,'condition_results':g.results,
            'source_envelope_files':len(snap['files']),'mapped_ast_files':len(snap['mapped_ast_files'])}
        save(folder/'result.json',row);save(folder/'declared.json',m.document);save(folder/'static.json',snap)
        return row


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',required=True);a=p.parse_args();out=Path(a.output);out.mkdir(parents=True,exist_ok=False)
    before=implementation_identity()
    protocol=json.loads((ROOT/'paper/protocol-improvement.json').read_text(encoding='utf-8'))
    cases=out/'guards';cases.mkdir();rows=[case_run(spec,cases) for spec in protocol['guard_cases']]
    workflow_dir=out/'workflows';workflow_dir.mkdir()
    original=json.loads((ROOT/'paper/protocol.json').read_text(encoding='utf-8'))
    workflows=public_workflows(original,workflow_dir,guarded=True)
    good=all(r['accepted']==r['expected_accept'] for r in rows) and all(r['quarantine_blocked'] is not False for r in rows) and all(
        r['functional_correct'] and r['handoff']=='SATISFIED' and r['guarded_status']=='SATISFIED' for r in workflows)
    after=implementation_identity();good=good and before==after
    result={'schema':'ism-improvement-campaign/1','status':'PASS' if good else 'FAIL','protocol_sha256':digest(protocol),
        'implementation_before':before,'implementation_after':after,'implementation_unchanged':before==after,
        'guards':rows,'workflows':workflows,'harness_source':inventory(ROOT,('ism',))['source_digest'],
        'interpretation':'Case-specific output predicates and an expanded source envelope; no general semantic proof.'}
    save(out/'summary.json',result);print(json.dumps({'status':result['status'],'guards':[(r['case'],r['accepted'],r['reason']) for r in rows],
        'public_workflows_passed':sum(r['functional_correct'] and r['guarded_status']=='SATISFIED' for r in workflows)}))
    return 0 if good else 1


if __name__=='__main__':raise SystemExit(main())
