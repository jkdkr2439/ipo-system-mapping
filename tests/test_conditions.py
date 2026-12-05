from pathlib import Path
import tempfile
import unittest
import test_invocation as fixtures
from ism.conditions import Condition,GuardedSession
from ism.invocation import AdmissionError
from benchmarks.oracles import equals_expected
from benchmarks.improvements import case_run


class ConditionTests(unittest.TestCase):
    setUp=fixtures.InvocationTests.setUp
    tearDown=fixtures.InvocationTests.tearDown

    def guard(self):return GuardedSession(self.root,self.map,self.snap,self.root/'guard.jsonl',required={'P0002':['eq']})
    def first(self,g):return g.invoke('P0001',self.module.produce,raw={'value':3},output='D0001')
    def test_ignored_input_is_rejected_but_delivery_record_is_preserved(self):
        g=self.guard();_,a=self.first(g);c=Condition.bind('eq','integer-record/1',equals_expected)
        with self.assertRaisesRegex(AdmissionError,'OUTPUT_CONDITION_FAILED'):
            g.invoke('P0002',self.module.consume,bindings={'value':a},raw={'ignore':True},output='D0002',conditions=[(c,6)])
        audit=g.audit(['E0001']);self.assertEqual(audit['delivery']['status'],'SATISFIED')
        self.assertEqual(audit['functional'],'FAILED');self.assertEqual(audit['status'],'OPEN');self.assertEqual(len(audit['quarantined']),1)
    def test_declared_condition_cannot_be_silently_omitted(self):
        g=self.guard();_,a=self.first(g)
        with self.assertRaisesRegex(AdmissionError,'MISSING'):
            g.invoke('P0002',self.module.consume,bindings={'value':a},output='D0002')
        self.assertEqual(len(g._base.calls),1)
    def test_missing_predicate_source_is_a_recorded_refusal(self):
        from dataclasses import replace
        g=self.guard();_,a=self.first(g)
        c=replace(Condition.bind('eq','integer-record/1',equals_expected),source_file=str(self.root/'missing.py'))
        with self.assertRaisesRegex(AdmissionError,'CONDITION_SOURCE_CHANGED'):
            g.invoke('P0002',self.module.consume,bindings={'value':a},output='D0002',conditions=[(c,6)])
        self.assertEqual(g.evidence.events[-1]['kind'],'refused');self.assertEqual(len(g._base.calls),1)
    def test_truthy_non_boolean_predicate_is_refused(self):
        def invalid(observed,expected):return 'yes'
        g=self.guard();_,a=self.first(g);c=Condition.bind('eq','integer-record/1',invalid)
        with self.assertRaises(AdmissionError):g.invoke('P0002',self.module.consume,bindings={'value':a},output='D0002',conditions=[(c,6)])
        self.assertEqual(g.results[-1]['conditions'][0]['reason'],'CONDITION_BOOLEAN_REQUIRED')
    def test_predicate_cannot_mutate_the_output_it_certifies(self):
        def mutator(observed,expected):observed['value']=99;return True
        g=GuardedSession(self.root,self.map,self.snap,self.root/'guard.jsonl',required={'P0001':['eq']})
        c=Condition.bind('eq','integer-record/1',mutator)
        with self.assertRaises(AdmissionError):g.invoke('P0001',self.module.produce,raw={'value':3},output='D0001',conditions=[(c,{'value':3})])
        self.assertEqual(g.results[-1]['conditions'][0]['reason'],'CONDITION_MUTATED_OUTPUT');self.assertEqual(len(g.quarantined),1)
    def test_registered_guard_counterexamples(self):
        names=['valid_output','ignored_input','wrong_condition_frame','changed_condition_source','condition_exception','downstream_quarantine','unmapped_dependency_drift']
        folder=self.root/'cases';folder.mkdir()
        for name in names:
            with self.subTest(case=name):
                row=case_run({'id':name,'accept':name=='valid_output'},folder)
                self.assertEqual(row['accepted'],name=='valid_output')
                if name=='downstream_quarantine':self.assertTrue(row['quarantine_blocked'])
                if name=='unmapped_dependency_drift':self.assertEqual(row['reason'],'STALE_SOURCE')


if __name__=='__main__':unittest.main()
