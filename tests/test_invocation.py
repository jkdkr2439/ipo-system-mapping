import copy
from dataclasses import replace
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from benchmarks.profiles import pair
from ism.static import inventory
from ism.model import digest
from ism.invocation import Session,AdmissionError,audit_invocations


class InvocationTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name);(self.root/'src').mkdir()
        source=Path(__file__).resolve().parents[1]/'benchmarks/subjects/workflow.py'
        self.file=self.root/'src/workflow.py';self.file.write_bytes(source.read_bytes())
        spec=importlib.util.spec_from_file_location('fixture',self.file);self.module=importlib.util.module_from_spec(spec);spec.loader.exec_module(self.module)
        self.snap=inventory(self.root,('src',))
        self.map=pair(self.snap,name='fixture',frame='integer-record/1',first=('Produce',('src/workflow.py','produce')),
            second=('Consume',('src/workflow.py','consume')),meaning='integer record',data_type='dict',projection='canonical-json')
        self.s=Session(self.root,self.map,self.snap,self.root/'events.jsonl')
    def tearDown(self):self.temp.cleanup()
    def produce(self,s=None):return (s or self.s).invoke('P0001',self.module.produce,raw={'value':3},output='D0001')
    def consume(self,a,**kw):return self.s.invoke('P0002',self.module.consume,bindings={'value':a},output='D0002',**kw)
    def test_actual_argument_and_completed_call_are_linked(self):
        value,a=self.produce();result,b=self.consume(a)
        self.assertEqual(result,6);audit=self.s.audit(['E0001'])
        self.assertEqual(audit['status'],'SATISFIED')
        w=audit['edges']['E0001']['witnesses'][0];self.assertEqual(w['producer'],a.invocation);self.assertEqual(w['consumer'],b.invocation)
    def test_equal_payloads_retain_distinct_producing_calls(self):
        _,a=self.produce();_,b=self.produce();self.assertNotEqual(a.identity,b.identity);self.assertEqual(a.payload_hash,b.payload_hash)
    def test_mutation_before_consumer_is_refused(self):
        value,a=self.produce();value['value']=99
        with self.assertRaisesRegex(AdmissionError,'MUTATED_ARTIFACT'):self.consume(a)
    def test_cross_session_reuse_is_refused(self):
        other=Session(self.root,self.map,self.snap,self.root/'other.jsonl');_,a=self.produce(other)
        with self.assertRaisesRegex(AdmissionError,'FOREIGN'):self.consume(a)
    def test_forged_handle_is_refused(self):
        _,a=self.produce()
        with self.assertRaisesRegex(AdmissionError,'FOREIGN'):self.consume(replace(a,invocation='fabricated'))
    def test_bound_argument_cannot_be_overridden(self):
        _,a=self.produce()
        with self.assertRaisesRegex(AdmissionError,'OVERRIDE'):self.consume(a,raw={'value':{'value':3}})
    def test_missing_required_handoff_stays_open(self):
        self.produce();self.assertEqual(self.s.audit(['E0001'])['status'],'OPEN')
    def test_source_drift_revokes_completed_witness(self):
        _,a=self.produce();self.consume(a)
        with self.file.open('a') as f:f.write('\n# drift\n')
        with self.assertRaisesRegex(AdmissionError,'STALE'):self.s.audit(['E0001'])
    def test_unrelated_callable_cannot_impersonate_consumer(self):
        _,a=self.produce()
        with self.assertRaisesRegex(AdmissionError,'UNOBSERVED'):
            self.s.invoke('P0002',self.module.unrelated,bindings={'value':a})
    def test_truncation_refuses_success_even_with_some_observed_lines(self):
        _,a=self.produce();self.s.max_lines=1
        with self.assertRaisesRegex(AdmissionError,'TRUNCATED'):self.consume(a)
    def test_exception_keeps_evidence_and_no_successful_handoff(self):
        _,a=self.produce()
        with self.assertRaises(ValueError):self.consume(a,raw={'fail':True})
        self.assertEqual(self.s.calls[-1]['status'],'EXCEPTION');self.assertEqual(self.s.audit(['E0001'])['status'],'OPEN')
    def test_semantic_ignoring_is_a_documented_blind_spot(self):
        _,a=self.produce();result,_=self.consume(a,raw={'ignore':True})
        self.assertEqual(self.s.audit(['E0001'])['status'],'SATISFIED');self.assertNotEqual(result,6)
    def test_raw_value_cannot_replace_declared_artifact_input(self):
        with self.assertRaisesRegex(AdmissionError,'INPUT_PORTS'):
            self.s.invoke('P0002',self.module.consume,raw={'value':{'value':3}})
    def test_tampered_chain_cannot_replay(self):
        self.produce();events=copy.deepcopy(self.s.evidence.events);events[-1]['body']['process']='P0002'
        with self.assertRaisesRegex(AdmissionError,'EVENT_CHAIN'):audit_invocations(self.map,self.snap,events)
    def test_rehashed_reordered_calls_are_refused(self):
        _,a=self.produce();self.consume(a);events=copy.deepcopy(self.s.evidence.events)
        events=[events[0],*events[3:5],*events[1:3]]
        for i,e in enumerate(events):
            e['seq']=i;e['previous']=events[i-1]['hash'] if i else 'GENESIS';e['hash']=digest({k:v for k,v in e.items() if k!='hash'})
        with self.assertRaisesRegex(AdmissionError,'PRODUCER_ORDER'):audit_invocations(self.map,self.snap,events)
    def test_changed_map_cannot_reuse_evidence(self):
        self.produce();doc=copy.deepcopy(self.map.document);doc['project']='new map'
        from ism.model import Architecture
        with self.assertRaisesRegex(AdmissionError,'CONTRACT'):audit_invocations(Architecture(doc),self.snap,self.s.evidence.events)


if __name__=='__main__':unittest.main()
