"""Output-condition gates over invocation evidence, with rejected-output quarantine."""
from dataclasses import dataclass
import inspect
from pathlib import Path
from .model import digest
from .runtime import Evidence
from .static import sha
from .invocation import Session,AdmissionError


@dataclass(frozen=True)
class Condition:
    identity: str
    frame: str
    predicate: object
    source_hash: str
    source_file: str

    @classmethod
    def bind(cls,identity,frame,predicate):
        file=inspect.getsourcefile(predicate)
        if not identity or not frame or file is None:raise AdmissionError('CONDITION_SOURCE_REQUIRED')
        return cls(identity,frame,predicate,sha(file),str(Path(file).resolve()))

    def descriptor(self):
        return {'id':self.identity,'frame':self.frame,'symbol':self.predicate.__qualname__,'source_sha256':self.source_hash}

    def fresh(self):
        path=Path(self.source_file)
        if not path.is_file() or sha(path)!=self.source_hash:raise AdmissionError('CONDITION_SOURCE_CHANGED')


class GuardedSession:
    def __init__(self,root,architecture,snapshot,path,*,required=None):
        self._base=Session(root,architecture,snapshot,path)
        self.required={p:set(ids) for p,ids in (required or {}).items()};self.quarantined=set();self.results=[]
        if not self.required.keys()<=architecture.processes.keys():raise AdmissionError('UNKNOWN_CONDITION_PROCESS')
        self.evidence=Evidence(str(path)+'.conditions.jsonl',{'schema':'ism-conditions/1',
            'invocation_contract':self._base.evidence.events[0]['hash'],
            'required':{p:sorted(ids) for p,ids in self.required.items()}})

    def invoke(self,process,function,*,conditions=(),**kwargs):
        identities=[condition.identity for condition,_ in conditions]
        if len(set(identities))!=len(identities) or set(identities)!=self.required.get(process,set()):
            self.evidence.append('refused',{'process':process,'reason':'MISSING_OR_EXTRA_OUTPUT_CONDITION'})
            raise AdmissionError('MISSING_OR_EXTRA_OUTPUT_CONDITION')
        for artifact in (kwargs.get('bindings') or {}).values():
            if artifact.identity in self.quarantined:
                self.evidence.append('refused',{'process':process,'reason':'QUARANTINED_OUTPUT'})
                raise AdmissionError('QUARANTINED_OUTPUT')
        try:
            for condition,_ in conditions:
                if condition.frame!=self._base.map.processes[process]['frame']:raise AdmissionError('CONDITION_FRAME')
                condition.fresh()
        except AdmissionError as error:
            self.evidence.append('refused',{'process':process,'reason':str(error)})
            raise
        value,artifact=self._base.invoke(process,function,**kwargs)
        rows=[];failure=None
        for condition,expected in conditions:
            row={**condition.descriptor(),'expected_sha256':digest(expected),'status':'FAILED'}
            try:
                condition.fresh()
                passed=condition.predicate(value,expected)
                condition.fresh()
                if digest(expected)!=row['expected_sha256']:raise AdmissionError('CONDITION_MUTATED_EXPECTATION')
                if artifact and digest((kwargs.get('project') or (lambda x:x))(value))!=artifact.payload_hash:
                    raise AdmissionError('CONDITION_MUTATED_OUTPUT')
                if type(passed) is not bool:raise AdmissionError('CONDITION_BOOLEAN_REQUIRED')
                row['status']='PASSED' if passed else 'FAILED'
                if not passed:failure='OUTPUT_CONDITION_FAILED'
            except Exception as error:
                row['reason']=str(error) if isinstance(error,AdmissionError) else type(error).__name__
                failure='CONDITION_EXCEPTION'
            rows.append(row)
        record={'process':process,'invocation':self._base.calls[-1]['invocation'],
            'artifact':artifact.identity if artifact else None,'conditions':rows,
            'status':'FAILED' if failure else 'CHECKED_ON_CASE' if rows else 'NOT_REQUESTED'}
        self.results.append(record);self.evidence.append('condition_result',record)
        if failure:
            if artifact:self.quarantined.add(artifact.identity)
            self.evidence.append('quarantine',{'artifact':artifact.identity if artifact else None,'reason':failure})
            raise AdmissionError(failure)
        return value,artifact

    def audit(self,required_edges=()):
        delivery=self._base.audit(required_edges)
        failed=any(r['status']=='FAILED' for r in self.results)
        checked=any(r['status']=='CHECKED_ON_CASE' for r in self.results)
        functional='FAILED' if failed else 'CHECKED_ON_CASE' if checked else 'NOT_CHECKED'
        return {'delivery':delivery,'functional':functional,'condition_results':self.results,
            'quarantined':sorted(self.quarantined),'status':'SATISFIED' if delivery['status']=='SATISFIED' and not failed and
                (checked or not self.required) else 'OPEN',
            'scope':'Only the supplied source-bound conditions on observed cases; delivery and functional predicates are distinct.'}
