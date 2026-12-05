"""Source-bound line observations and explicit artifact handoffs, with no argument dumps."""
import copy
import json
import os
from pathlib import Path
import sys
from .model import canonical, digest


class Evidence:
    def __init__(self,path,contract):
        self.path=Path(path);self.path.parent.mkdir(parents=True,exist_ok=True);self.events=[]
        if self.path.exists():
            previous='GENESIS'
            for line in self.path.read_text(encoding='utf-8').splitlines():
                e=json.loads(line);h=e.pop('hash')
                if e['seq']!=len(self.events) or e['previous']!=previous or digest(e)!=h:raise ValueError('evidence chain')
                e['hash']=h;self.events.append(e);previous=h
            if not self.events or self.events[0]['kind']!='contract' or self.events[0]['body']!=contract:raise ValueError('evidence contract drift')
        else:self.append('contract',contract)

    def append(self,kind,body):
        event={'seq':len(self.events),'previous':self.events[-1]['hash'] if self.events else 'GENESIS',
               'kind':kind,'body':copy.deepcopy(body)}
        event['hash']=digest(event)
        with self.path.open('a',encoding='utf-8',newline='\n') as stream:stream.write(canonical(event)+'\n')
        self.events.append(event);return event['hash']


class Flow:
    def __init__(self,architecture,evidence):self.map=architecture;self.evidence=evidence;self.artifacts={}
    def produce(self,process,data,payload):
        if data not in self.map.processes[process]['outputs']:raise ValueError('undeclared output')
        token={'producer':process,'data':data,'payload_sha256':digest(payload),'ordinal':len(self.artifacts),
               'contract':self.evidence.events[0]['hash']}
        identity=digest(token);self.artifacts[identity]=token
        self.evidence.append('produce',{'artifact':identity,**token});return identity
    def consume(self,process,artifact,payload):
        token=self.artifacts[artifact]
        if token['data'] not in self.map.processes[process]['inputs'] or digest(payload)!=token['payload_sha256']:
            raise ValueError('handoff identity/payload mismatch')
        return self.evidence.append('consume',{'process':process,'artifact':artifact,'data':token['data']})


class LineTrace:
    def __init__(self,root,architecture,max_lines=200000):
        self.root=Path(root).resolve();self.map=architecture;self.max_lines=max_lines
        self.files={os.path.normcase(str((self.root/r['file']).resolve())):r['file'] for p in architecture.processes.values() for r in p['sources']}
        self.allowed={(r['file'],r['symbol']) for p in architecture.processes.values() for r in p['sources']}
        self.rows={};self.observations=0;self.truncated=False;self.previous=None
    def _global(self,frame,event,arg):
        if event!='call':return None
        filename=os.path.normcase(frame.f_code.co_filename)
        if filename not in self.files:return None
        file=self.files[filename];symbol=frame.f_code.co_qualname
        if (file,symbol) not in self.allowed:return None
        key=file+'::'+symbol
        row=self.rows.setdefault(key,{'file':file,'symbol':symbol,'calls':0,'lines':set(),'exceptions':set()})
        row['calls']+=1
        def local(f,e,a):
            if e=='line':
                if self.observations<self.max_lines:
                    row['lines'].add(f.f_lineno);self.observations+=1
                else:self.truncated=True
            elif e=='exception':row['exceptions'].add(a[0].__name__)
            return local
        return local
    def __enter__(self):self.previous=sys.gettrace();sys.settrace(self._global);return self
    def __exit__(self,*exc):sys.settrace(self.previous)
    def result(self):
        rows=[{**r,'lines':sorted(r['lines']),'exceptions':sorted(r['exceptions'])} for r in self.rows.values()]
        return {'schema':'ism-runtime/1','map':self.map.identity,'source_digest':self.map.document['source_digest'],
                'symbols':rows,'line_events':self.observations,'truncated':self.truncated,
                'scope':'Observed Python lines in this process; child processes, threads, unexecuted branches and semantics are not certified.'}
