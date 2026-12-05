"""Sequential invocation-scoped handoffs; v1 aggregate evidence remains unchanged.

The adapter, projection, interpreter and evidence writer are trusted. An admitted
handoff is argument delivery with observed regions, not semantic use of the input.
"""
from dataclasses import dataclass
from pathlib import Path
import uuid
from .model import digest, safe_path
from .runtime import Evidence, LineTrace
from .static import binding_status, sha


class AdmissionError(ValueError):
    """A specified evidence admission condition was not met."""


@dataclass(frozen=True)
class Artifact:
    identity: str
    session: str
    invocation: str
    process: str
    data: str
    payload_hash: str
    projection: str


class Session:
    """Run actual callables with artifact-bound keyword arguments.

    Raw arguments may supply external inputs. Every declared input port must have
    an artifact binding. A consumer cannot override a bound argument with a raw one.
    This API is intentionally sequential and does not implement distributed tracing.
    """
    def __init__(self, root, architecture, snapshot, path, *, max_lines=200000):
        self.root=Path(root).resolve(); self.map=architecture; self.snapshot=snapshot
        self.identity=uuid.uuid4().hex; self.max_lines=max_lines; self._values={}; self.calls=[]
        self._busy=False
        if snapshot['source_digest']!=architecture.document['source_digest']:
            raise AdmissionError('SOURCE_CONTRACT')
        if Path(path).exists():raise AdmissionError('NEW_SESSION_PATH_REQUIRED')
        self.evidence=Evidence(path,{'schema':'ism-invocation/2','session':self.identity,
            'map':architecture.identity,'source_digest':snapshot['source_digest']})
        self._check_source()

    def _check_source(self):
        for name,expected in self.snapshot['files'].items():
            path=safe_path(self.root,name)
            if not path.is_file() or sha(path)!=expected:raise AdmissionError('STALE_SOURCE')

    def _refuse(self, process, reason):
        self.evidence.append('refused',{'process':process,'reason':reason})
        raise AdmissionError(reason)

    def invoke(self, process, function, *, raw=None, bindings=None, output=None,
               project=None, projection='canonical-json'):
        if self._busy:self._refuse(process,'CONCURRENT_OR_REENTRANT_CALL')
        if process not in self.map.processes:self._refuse(process,'UNKNOWN_PROCESS')
        p=self.map.processes[process];raw=dict(raw or {});bindings=dict(bindings or {})
        try:self._check_source()
        except AdmissionError as error:self._refuse(process,str(error))
        if binding_status(self.map,self.snapshot)[process]['status']!='BOUND':self._refuse(process,'UNBOUND_PROCESS')
        if set(raw)&set(bindings):self._refuse(process,'ARGUMENT_OVERRIDE')
        if set(a.data for a in bindings.values())!=set(p['inputs']):self._refuse(process,'INPUT_PORTS')
        if output is not None and output not in p['outputs']:self._refuse(process,'OUTPUT_PORT')
        if project is None:project=lambda value:value
        arguments=dict(raw);uses=[]
        for arg,artifact in bindings.items():
            stored=self._values.get(artifact.identity)
            if artifact.session!=self.identity or stored is None or stored[0]!=artifact:
                self._refuse(process,'FOREIGN_OR_FORGED_ARTIFACT')
            _,value,encoder=stored
            if digest(encoder(value))!=artifact.payload_hash:self._refuse(process,'MUTATED_ARTIFACT')
            matching=[e['id'] for e in self.map.edges.values() if e['source']==artifact.process and
                e['target']==process and e.get('data')==artifact.data and e['kind'] in ('data','state')]
            if not matching:self._refuse(process,'UNDECLARED_HANDOFF')
            arguments[arg]=value
            uses.append({'argument':arg,'artifact':artifact.identity,'producer_invocation':artifact.invocation,
                         'data':artifact.data,'payload_hash':artifact.payload_hash,'edges':matching})
        call_id=f'{self.identity}:{len(self.calls)}'
        row={'invocation':call_id,'process':process,'inputs':uses,'output':None,'status':'STARTED'}
        self.calls.append(row);self.evidence.append('start',dict(row));self._busy=True
        trace=LineTrace(self.root,self.map,max_lines=self.max_lines)
        try:
            with trace:value=function(**arguments)
            self._check_source()
            observed={(s['file'],s['symbol']):s['lines'] for s in trace.result()['symbols']}
            regions=[{'file':r['file'],'symbol':r['symbol'],'start':r['start'],'end':r['end'],
                'lines':[n for n in observed.get((r['file'],r['symbol']),[]) if r['start']<=n<=r['end']]}
                for r in p['sources']]
            row['regions']=regions
            if trace.truncated:raise AdmissionError('TRACE_TRUNCATED')
            if not regions or not all(r['lines'] for r in regions):raise AdmissionError('UNOBSERVED_REGION')
            for _,artifact in bindings.items():
                stored=self._values[artifact.identity]
                if digest(stored[2](stored[1]))!=artifact.payload_hash:raise AdmissionError('INPUT_MUTATED_DURING_CALL')
            artifact=None
            if output is not None:
                payload_hash=digest(project(value))
                identity=digest({'session':self.identity,'invocation':call_id,'data':output,
                                 'payload_hash':payload_hash,'projection':projection})
                artifact=Artifact(identity,self.identity,call_id,process,output,payload_hash,projection)
                self._values[identity]=(artifact,value,project)
                row['output']={**artifact.__dict__}
            row['status']='COMPLETED';self.evidence.append('end',dict(row))
            return value,artifact
        except BaseException as error:
            observed={(s['file'],s['symbol']):s['lines'] for s in trace.result()['symbols']}
            row['regions']=[{'file':r['file'],'symbol':r['symbol'],'start':r['start'],'end':r['end'],
                'lines':[n for n in observed.get((r['file'],r['symbol']),[]) if r['start']<=n<=r['end']]}
                for r in p['sources']]
            row['trace_truncated']=trace.truncated
            row['status']='REFUSED' if isinstance(error,AdmissionError) else 'EXCEPTION'
            row['reason']=str(error) if isinstance(error,AdmissionError) else type(error).__name__
            self.evidence.append('end',dict(row));raise
        finally:self._busy=False

    def audit(self,required_edges=()):
        self._check_source()
        return audit_invocations(self.map,self.snapshot,self.evidence.events,required_edges)


def audit_invocations(architecture,snapshot,events,required_edges=()):
    """Replay a sequential evidence chain. Non-witnessed obligations remain open."""
    previous='GENESIS'
    for index,event in enumerate(events):
        if event['seq']!=index or event['previous']!=previous or digest({k:v for k,v in event.items() if k!='hash'})!=event['hash']:
            raise AdmissionError('EVENT_CHAIN')
        previous=event['hash']
    if not events or events[0]['kind']!='contract':raise AdmissionError('CONTRACT')
    contract=events[0]['body']
    if contract.get('schema')!='ism-invocation/2' or contract.get('map')!=architecture.identity or \
       contract.get('source_digest')!=snapshot['source_digest'] or architecture.document['source_digest']!=snapshot['source_digest']:
        raise AdmissionError('CONTRACT')
    required=set(required_edges)
    if not required<=architecture.edges.keys():raise AdmissionError('UNKNOWN_OBLIGATION')
    starts={};complete={};produced={};witnesses={k:[] for k in architecture.edges};refused=[]
    statuses=binding_status(architecture,snapshot)
    for e in events[1:]:
        b=e['body'];kind=e['kind']
        if kind=='refused':refused.append(b);continue
        if kind=='start':
            call=b['invocation']
            if call in starts or call in complete or starts:raise AdmissionError('CALL_ORDER')
            if not call.startswith(contract['session']+':'):raise AdmissionError('CALL_SESSION')
            if b['process'] not in architecture.processes:raise AdmissionError('PROCESS')
            for use in b['inputs']:
                prior=produced.get(use['artifact'])
                if not prior or prior['invocation']!=use['producer_invocation'] or prior['data']!=use['data'] or prior['payload_hash']!=use['payload_hash']:
                    raise AdmissionError('PRODUCER_ORDER_OR_IDENTITY')
            starts[call]=b;continue
        if kind!='end':raise AdmissionError('UNKNOWN_EVENT')
        call=b['invocation'];start=starts.pop(call,None)
        if start is None or start['process']!=b['process'] or start['inputs']!=b['inputs']:raise AdmissionError('CALL_PAIR')
        complete[call]=b
        if b['status']!='COMPLETED':refused.append({'invocation':call,'reason':b.get('reason',b['status'])});continue
        p=architecture.processes[b['process']]
        if statuses[p['id']]['status']!='BOUND':raise AdmissionError('SOURCE_BINDING')
        expected={(r['file'],r['symbol'],r['start'],r['end']) for r in p['sources']}
        regions=b.get('regions',[])
        if not expected or {(r['file'],r['symbol'],r['start'],r['end']) for r in regions}!=expected or \
           not all(r['lines'] and all(r['start']<=n<=r['end'] for n in r['lines']) for r in regions):
            raise AdmissionError('REGION_WITNESS')
        if set(u['data'] for u in b['inputs'])!=set(p['inputs']):raise AdmissionError('INPUT_PORTS')
        if len({u['argument'] for u in b['inputs']})!=len(b['inputs']):raise AdmissionError('ARGUMENT_BINDING')
        for use in b['inputs']:
            prior=produced[use['artifact']]
            matches=[eid for eid,edge in architecture.edges.items() if edge['source']==prior['process'] and
                     edge['target']==p['id'] and edge.get('data')==use['data'] and edge['kind'] in ('data','state')]
            if not matches or set(matches)!=set(use['edges']):raise AdmissionError('EDGE_BINDING')
            for eid in matches:witnesses[eid].append({'producer':prior['invocation'],'consumer':call,
                'artifact':use['artifact'],'argument':use['argument']})
        output=b['output']
        if output:
            expected_id=digest({k:output[k] for k in ('session','invocation','data','payload_hash','projection')})
            if output['identity']!=expected_id or output['session']!=contract['session'] or output['invocation']!=call or \
               output['process']!=p['id'] or output['data'] not in p['outputs']:raise AdmissionError('OUTPUT_IDENTITY')
            produced[output['identity']]=output
    missing=sorted(e for e in required if not witnesses[e])
    return {'schema':'ism-invocation-audit/2','map':architecture.identity,'source_digest':snapshot['source_digest'],
        'edges':{eid:{'status':'INVOCATION_WITNESSED' if w else 'UNOBSERVED','witnesses':w} for eid,w in witnesses.items()},
        'required_edges':sorted(required),'missing_required_edges':missing,'unfinished_calls':sorted(starts),'refusals':refused,
        'status':'SATISFIED' if not missing and not starts else 'OPEN',
        'limits':['Trusted adapter and projections; no authenticated evidence.','Argument delivery is not semantic dependence.',
                  'Current-thread sequential calls only; observed regions are not branch coverage.']}
