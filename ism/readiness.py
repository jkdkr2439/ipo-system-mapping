"""Descriptive map gaps. Counts do not measure semantic understanding."""
def assess(architecture):
    result=[]
    for identity,p in architecture.processes.items():
        connections=[e['id'] for e in architecture.edges.values() if identity in (e['source'],e['target'])]
        gaps=[]
        if p['sources'] and not p['inputs'] and not p['outputs']:gaps.append('NO_DECLARED_PORTS')
        if p['sources'] and not connections:gaps.append('NO_DECLARED_CONNECTIONS')
        if not p['sources']:gaps.append('GROUPING_WITHOUT_SOURCE_BINDING')
        result.append({'process':identity,'gaps':gaps,'inputs':p['inputs'],'outputs':p['outputs'],'edges':connections})
    return {'schema':'ism-readiness/1','map':architecture.identity,'processes':result,
        'interpretation':'Review prompts, not completeness scores. A source or sink can legitimately have one empty side.'}
