"""Reconcile declared/static/runtime layers without turning absence into proof of dead code."""
from .static import binding_status
from .model import digest


def reconcile(architecture,snapshot,trace=None,events=()):
    bindings=binding_status(architecture,snapshot)
    runtime_valid=bool(trace and trace['map']==architecture.identity and trace['source_digest']==snapshot['source_digest'])
    previous='GENESIS'
    for index,event in enumerate(events):
        if event['seq']!=index or event['previous']!=previous or digest({k:v for k,v in event.items() if k!='hash'})!=event['hash']:
            raise ValueError('invalid audit evidence chain')
        previous=event['hash']
    evidence_valid=bool(events and events[0]['kind']=='contract' and events[0]['body'].get('map')==architecture.identity
                        and events[0]['body'].get('source_digest')==snapshot['source_digest'])
    observed={(r['file'],r['symbol']):set(r['lines']) for r in trace['symbols']} if runtime_valid else {}
    rows={}
    for identity,p in architecture.processes.items():
        counts=[]
        for r in p['sources']:
            hit=sorted(x for x in observed.get((r['file'],r['symbol']),set()) if r['start']<=x<=r['end'])
            counts.append({'file':r['file'],'symbol':r['symbol'],'region':[r['start'],r['end']],'observed_lines':hit})
        seen=sum(bool(r['observed_lines']) for r in counts)
        status=('STALE' if bindings[identity]['status']=='STALE' else 'UNBOUND' if not counts else
                'RUNTIME_OBSERVED' if seen==len(counts) else 'PARTIAL' if seen else
                'UNKNOWN_TRACE_TRUNCATED' if trace and trace.get('truncated') else 'UNOBSERVED')
        rows[identity]={'name':p['name'],'declared':'DECLARED','static':bindings[identity]['status'],
                        'runtime':status,'regions':counts,'semantics':'Authored decomposition; line execution alone is not correctness proof.'}
    produced={};handoffs=[];invalid=[]
    for e in events if evidence_valid else ():
        body=e['body']
        if e['kind']=='produce':
            token={k:v for k,v in body.items() if k!='artifact'}
            if digest(token)!=body['artifact']:invalid.append('artifact identity');continue
            p=architecture.processes.get(token.get('producer'))
            if not p or token.get('data') not in p['outputs'] or token.get('contract')!=events[0]['hash']:
                invalid.append('producer contract/port');continue
            produced[body['artifact']]=body
        elif e['kind']=='consume':
            token=produced.get(body['artifact'])
            if not token or token['data']!=body['data']:invalid.append('missing producer');continue
            p=architecture.processes.get(body.get('process'))
            if not p or body.get('data') not in p['inputs']:invalid.append('consumer port');continue
            handoffs.append({'source':token['producer'],'target':body['process'],'data':body['data'],
                             'producer_artifact':body['artifact'],'consumer_evidence':e['hash']})
    edges={}
    for identity,edge in architecture.edges.items():
        witnesses=[h for h in handoffs if all(h[k]==edge.get(k) for k in ('source','target','data'))]
        endpoints=all(rows[p]['runtime'] in ('RUNTIME_OBSERVED','PARTIAL') for p in (edge['source'],edge['target']))
        status=('STALE' if not runtime_valid and trace else 'HANDOFF_OBSERVED' if witnesses and endpoints else
                'WITNESS_WITHOUT_EXECUTION' if witnesses else 'DECLARED_UNOBSERVED')
        if edge['kind']=='control':status='DECLARED_CONTROL_NOT_PROVEN'
        edges[identity]={'kind':edge['kind'],'status':status,'witnesses':witnesses,
                         'scope':'Artifact handoff is software dependency evidence, not a physical causal proof.'}
    assigned={s['file']+'::'+s['symbol'] for p in architecture.processes.values() for s in p['sources']}
    return {'schema':'ism-audit/1','map':architecture.identity,'source_digest':snapshot['source_digest'],
            'runtime_binding_valid':runtime_valid,'evidence_binding_valid':evidence_valid,'processes':rows,'edges':edges,'invalid_evidence':invalid,
            'inventory':{'python_files':len(snapshot['files']),'symbols':len(snapshot['symbols']),
                         'mapped_symbols':len(assigned & snapshot['symbols'].keys()),
                         'unassigned_symbols':sorted(snapshot['symbols'].keys()-assigned),
                         'unresolved_calls':len(snapshot['unresolved_calls']),'parse_errors':snapshot['parse_errors']},
            'limits':['No complete interprocedural data-flow/alias analysis.','Unobserved does not mean absent or dead.',
                      'Trace and tests cover observed paths only.','Declared IDs and mechanism descriptions are authored.']}
