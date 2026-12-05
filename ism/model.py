"""Declared semantic identities, data identity, hierarchy and bounded dependency queries."""
import copy
import hashlib
import json
from pathlib import Path, PurePosixPath
import re


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False)


def digest(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def safe_path(root, relative):
    name = PurePosixPath(relative)
    if name.is_absolute() or '..' in name.parts or '\\' in relative or ':' in relative or not name.parts:
        raise ValueError('repository-relative path required')
    root = Path(root).resolve(); path = (root / relative).resolve()
    if not path.is_relative_to(root):
        raise ValueError('path escapes repository')
    return path


def data_identity(row):
    return tuple(row[k] for k in ('meaning', 'origin', 'version', 'frame', 'type'))


class Architecture:
    def __init__(self, document):
        self.document = copy.deepcopy(document)
        self.processes = self._index('processes', 'P')
        self.data = self._index('data', 'D')
        self.edges = self._index('edges', 'E')
        self.validate()

    def _index(self, key, prefix):
        rows = self.document[key]; result = {}
        for row in rows:
            identity = row['id']
            if not re.fullmatch(prefix+r'[0-9]{4}', identity) or identity in result:
                raise ValueError('duplicate or invalid identity: '+identity)
            result[identity] = row
        return result

    @property
    def identity(self):
        return digest(self.document)

    def validate(self):
        if self.document.get('schema') != 'ism/1':
            raise ValueError('map schema')
        for row in self.data.values():
            if not all(isinstance(v, str) and v for v in data_identity(row)):
                raise ValueError('data identity requires meaning/origin/version/frame/type')
        for p in self.processes.values():
            for key in ('name', 'operation', 'goal', 'frame', 'authorship'):
                if not p.get(key): raise ValueError('missing process '+key)
            if type(p['level']) is not int or not 0 <= p['level'] <= 4:
                raise ValueError('fractal level')
            if not p.get('invariants'): raise ValueError('process invariants required')
            parent = p.get('parent')
            if parent and (parent not in self.processes or self.processes[parent]['level'] >= p['level']):
                raise ValueError('invalid containment')
            if any(d not in self.data for d in p['inputs']+p['outputs']):
                raise ValueError('dangling data port')
            ancestors = set(); node = p
            while node.get('parent'):
                if node['parent'] in ancestors: raise ValueError('containment cycle')
                ancestors.add(node['parent']); node = self.processes[node['parent']]
            for source in p['sources']:
                safe_path(Path.cwd(), source['file'])
                if not source.get('symbol') or not re.fullmatch('[0-9a-f]{64}', source['sha256']):
                    raise ValueError('source identity')
                if type(source['start']) is not int or type(source['end']) is not int or not 1 <= source['start'] <= source['end']:
                    raise ValueError('source region')
        for edge in self.edges.values():
            if edge['source'] not in self.processes or edge['target'] not in self.processes:
                raise ValueError('dangling process edge')
            if edge['kind'] not in ('data', 'control', 'state') or not edge.get('condition'):
                raise ValueError('typed conditioned edge required')
            if edge['kind'] in ('data', 'state'):
                data = edge.get('data')
                if data not in self.processes[edge['source']]['outputs'] or data not in self.processes[edge['target']]['inputs']:
                    raise ValueError('edge must bind actual declared output/input ports')
            if edge.get('claim') != 'DECLARED':
                raise ValueError('declarations cannot self-certify runtime evidence')
        return True

    def walk(self, identity, direction='downstream', depth=8, kinds=('data','control','state')):
        if identity not in self.processes: raise KeyError(identity)
        if direction not in ('upstream','downstream') or type(depth) is not int or not 0 <= depth <= 64:
            raise ValueError('bounded direction/depth')
        seen = {identity}; frontier = [identity]; links = set(); reached = []
        for _ in range(depth):
            nxt = []
            for node in frontier:
                for e in self.edges.values():
                    if e['kind'] not in kinds: continue
                    start,end = (e['source'],e['target']) if direction=='downstream' else (e['target'],e['source'])
                    if start != node: continue
                    links.add(e['id'])
                    if end not in seen: seen.add(end); nxt.append(end); reached.append(end)
            frontier = nxt
            if not frontier: break
        return {'start':identity, 'direction':direction, 'processes':reached, 'edges':sorted(links),
                'depth_limit':depth, 'frontier':frontier, 'scope':'Declared possible impact, not proven runtime causality.'}

    def zoom(self, identity):
        p=self.processes[identity]
        return {'process':copy.deepcopy(p), 'parent':p.get('parent'),
                'children':[q['id'] for q in self.processes.values() if q.get('parent')==identity],
                'upstream':self.walk(identity,'upstream',1), 'downstream':self.walk(identity,'downstream',1)}

    def impact(self, files):
        direct=sorted(p['id'] for p in self.processes.values() if any(s['file'] in files for s in p['sources']))
        affected=set(direct)
        for identity in direct: affected.update(self.walk(identity)['processes'])
        return {'changed_files':sorted(files), 'direct':direct, 'potentially_affected':sorted(affected),
                'tests':sorted({t for p in affected for t in self.processes[p].get('tests',[])}),
                'scope':'Bounded declared dependency reach; unmodeled dependencies remain unknown.'}

    def merge_data(self, keep, remove, reason):
        if keep==remove or not reason or data_identity(self.data[keep]) != data_identity(self.data[remove]):
            raise ValueError('data merge requires identical source/meaning/version/frame/type and a reason')
        doc=copy.deepcopy(self.document)
        doc['data']=[d for d in doc['data'] if d['id']!=remove]
        for p in doc['processes']:
            for side in ('inputs','outputs'): p[side]=list(dict.fromkeys(keep if d==remove else d for d in p[side]))
        for e in doc['edges']:
            if e.get('data')==remove:e['data']=keep
        doc.setdefault('history',[]).append({'kind':'DATA_ALIAS','from':remove,'to':keep,'reason':reason,'before':self.identity})
        return Architecture(doc)

    def migrate(self, replacements, *, kind, old_ids, new_ids, reason):
        if kind not in ('RELOCATE','SPLIT','MERGE') or not reason:
            raise ValueError('explicit identity migration required')
        if not set(old_ids)<=self.processes.keys():raise ValueError('unknown former identity')
        if not old_ids or not new_ids or len(set(old_ids))!=len(old_ids) or len(set(new_ids))!=len(new_ids):
            raise ValueError('nonempty unique migration identities required')
        if kind=='SPLIT' and not (len(old_ids)==1 and len(new_ids)>1):raise ValueError('split is one to many')
        if kind=='MERGE' and not (len(old_ids)>1 and len(new_ids)==1):raise ValueError('merge is many to one')
        result=Architecture(replacements)
        if not set(new_ids)<=result.processes.keys():raise ValueError('unknown successor identity')
        if kind=='RELOCATE' and old_ids!=new_ids:raise ValueError('relocation preserves semantic identity')
        result.document.setdefault('history',[]).append({'kind':kind,'from':old_ids,'to':new_ids,'reason':reason,'before':self.identity})
        return result
