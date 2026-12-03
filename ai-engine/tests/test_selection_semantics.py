from selection_answer_fixture import repair_answer
import copy
import unittest
from unittest.mock import patch
from pydantic import ValidationError
from core.selection_review import review_selection
from core.review_graph import create_review_graph, register_gate, run_editorial_stage
from utils.rag_router import RAGRouter
from utils.ranking_verifier import market_context

SOURCE='The firm challenged a zoning decree restricting residential development and property rights. The challenge remains pending.'
MATTER={'id':'property-1','client':'Synthetic Owner','rawNotes':SOURCE,'publish_status':'non_publishable','confidentialityConfirmed':True}
BAD={'matters':[{'matter_id':'property-1','disposition':'reserve','legal_understanding':'Tax controversy','rationale':'No property nexus','source_quote':SOURCE}], 'hero_matter_id':None,'pending_questions':[],'thesis':'Tax controversy'}
GOOD={**BAD,'matters':[{**BAD['matters'][0],'disposition':'core','legal_understanding':'Pending challenge to zoning restrictions and property rights.','rationale':'Direct property rights work'}],'hero_matter_id':'property-1'}

def verdict(status='supported',quote=''):
    return {'checks':{'M01':{'status':status,'explanation':'Property rights, not a tax assessment.', 'source_quote':quote,'decision_quote':'core' if status=='repair_required' else ''}}}

class SelectionSemanticTests(unittest.TestCase):
    def test_recovery_requires_new_evidenced_failure_and_keeps_a_hard_limit(self):
        from core.selection_review import can_repair_selection
        self.assertTrue(can_repair_selection({'selection_review_attempts':1,'selection_failure_history':[['a']]}))
        self.assertTrue(can_repair_selection({'selection_review_attempts':2,'selection_failure_history':[['a'],['b']]}))
        self.assertFalse(can_repair_selection({'selection_review_attempts':2,'selection_failure_history':[['a'],['a','b']]}))
        self.assertFalse(can_repair_selection({'selection_review_attempts':3,'selection_failure_history':[['a'],['b'],['c']]}))
        self.assertFalse(can_repair_selection({'selection_failure_history':[[]]}))

    def test_resuming_exhausted_repair_does_not_make_another_paid_call(self):
        from core.review_graph import select_or_reuse
        state={'package':{'matters':[MATTER]},'strategy':BAD,'selection_review_attempts':3,
               'selection_failure_history':[['a'],['b'],['c']],
               'selection_feedback':{'semantic_rejection':True,'strategy':BAD,'errors':['Still rejected']}}
        with patch('core.review_graph.invoke_role') as invoke:
            result=select_or_reuse(state)
        invoke.assert_not_called()
        self.assertFalse(result['selection_validated'])

    def test_exhausted_rejection_with_valid_core_and_hero_never_becomes_approval(self):
        from core.review_graph import select_or_reuse, selection_review
        state={'package':{'directory':'Chambers','practice_area':'Real Estate','matters':[MATTER]},
               'strategy':GOOD,'selection_review_attempts':3,
               'selection_failure_history':[['property-1']],
               'selection_feedback':{'semantic_rejection':True,'strategy':GOOD,'errors':['Still rejected']}}
        with patch('core.review_graph.invoke_role') as invoke:
            result=select_or_reuse(state)
        invoke.assert_not_called()
        self.assertFalse(result['selection_validated'])
        self.assertFalse(result['selection_review_validated'])
        with patch('core.review_graph.invoke_role',return_value=(verdict('repair_required',SOURCE),[])):
            result=selection_review({**state,'selection_review_attempts':2})
        self.assertFalse(result['selection_review_validated'])
        self.assertTrue(result['errors'])

    def test_repeated_rejection_stops_graph_before_drafting_even_with_valid_structure(self):
        calls=[]
        def invoke(state,role,*args):
            calls.append(role)
            if role=='strategist':return {'core_corrections':GOOD['matters'],'other_corrections':[],'unresolved':[]},[]
            return verdict('repair_required',SOURCE),[]
        with patch('core.review_graph.strategist',return_value={'strategy':GOOD,'errors':[]}),patch('core.review_graph.invoke_role',side_effect=invoke),patch('core.review_graph.develop') as develop:
            result=create_review_graph().invoke({'package':{'directory':'Chambers','practice_area':'Real Estate','matters':[MATTER]}})
        develop.assert_not_called()
        self.assertEqual(calls,['selection_reviewer','strategist','selection_reviewer'])
        self.assertFalse(result['selection_review_validated'])
        self.assertFalse(result['release_verdict']['passed'])
        self.assertTrue(result['errors'])

    def test_new_failure_can_be_repaired_without_recreating_unaffected_decisions(self):
        peer={**MATTER,'id':'property-2'}
        strategy={**GOOD,'matters':[GOOD['matters'][0],{**GOOD['matters'][0],'matter_id':'property-2','disposition':'reserve'}]}
        calls=[]
        def invoke(state,role,schema,instruction,payload):
            calls.append(role)
            if role=='strategist':
                self.assertEqual(len(payload['rejected_decisions']),1)
                fixed=[{**d,'rationale':d['rationale']+' Corrected interpretation.'} for d in payload['rejected_decisions']]
                return repair_answer(payload,fixed),[]
            attempt=calls.count('selection_reviewer')
            checks={f'M{i:02d}':{'status':'repair_required' if attempt==i else 'supported','explanation':'Concrete source distinction','source_quote':SOURCE,'decision_quote':strategy['matters'][i-1]['rationale'],
                'review_dependencies':['M01'] if i==2 else []} for i in (1,2) if f'M{i:02d}' in payload['review_targets']}
            return {'checks':checks},[]
        with patch('core.review_graph.strategist',return_value={'strategy':strategy,'errors':[]}),patch('core.review_graph.invoke_role',side_effect=invoke):
            result=create_review_graph().invoke({'package':{'directory':'Chambers','matters':[MATTER,peer]},'operation':'strategy'})
        self.assertEqual(calls,['selection_reviewer','strategist','selection_reviewer','strategist','selection_reviewer'])
        self.assertTrue(result['selection_review_validated'])
        self.assertEqual(result['strategy']['hero_matter_id'],strategy['hero_matter_id'])
        self.assertTrue(all(d['rationale'].endswith('Corrected interpretation.') for d in result['strategy']['matters']))


    def test_semantic_rejection_repairs_before_any_development(self):
        package={'directory':'Chambers','practice_area':'Real Estate','matters':[MATTER]}
        before=copy.deepcopy(package); calls=[]
        def select(state):
            calls.append('select')
            return {'strategy':BAD if len(calls)==1 else GOOD,'errors':[]}
        def invoke(state,role,*args):
            calls.append(role)
            if role=='strategist':return {'core_corrections':GOOD['matters'],'other_corrections':[],'unresolved':[]},[]
            return (verdict('repair_required',SOURCE) if calls.count(role)==1 else verdict()),[]
        # Use a nonempty core on first attempt so the deterministic selection gate passes.
        bad_core={**BAD,'matters':[{**BAD['matters'][0],'disposition':'core'}],'hero_matter_id':'property-1'}
        def select_core(state):
            result=select(state)
            if result['strategy'] is BAD: result['strategy']=bad_core
            return result
        with patch('core.review_graph.strategist',side_effect=select_core),patch('core.review_graph.invoke_role',side_effect=invoke):
            result=create_review_graph().invoke({'package':package,'operation':'strategy'})
        self.assertEqual(calls,['select','selection_reviewer','strategist','selection_reviewer'])
        self.assertTrue(result['selection_review_validated'])
        self.assertEqual(result['strategy'],GOOD)
        self.assertEqual(package,before)

    def test_reviewer_checks_excluded_matter_and_requires_source_support(self):
        state={'package':{'matters':[MATTER]},'strategy':BAD}
        result=review_selection(state,lambda *args:({'checks':{'M01':{**verdict('repair_required',SOURCE)['checks']['M01'],'decision_quote':'Tax controversy'}}},[]))
        self.assertFalse(result['selection_validated'])
        self.assertIn('property-1',result['selection_review']['checks'])
        self.assertTrue(result['selection_feedback']['semantic_rejection'])
        invalid=review_selection(state,lambda *args:(verdict('repair_required','invented assertion'),[]))
        self.assertFalse(invalid['selection_review_validated'])

    def test_missing_review_entry_cannot_pass(self):
        with self.assertRaises(ValidationError):
            review_selection({'package':{'matters':[MATTER]},'strategy':BAD},lambda *a:({'checks':{}},[]))

    def test_unknown_confidentiality_stops_before_paid_nodes(self):
        m={**MATTER,'publish_status':'confirmation_required','confidentialityConfirmed':False}
        with patch('core.review_graph.invoke_role') as model:
            result=create_review_graph().invoke({'package':{'matters':[m]},'operation':'strategy'})
        model.assert_not_called();self.assertTrue(result['errors'])
        self.assertEqual(register_gate({'package':{'matters':[MATTER]}})['errors'],[])

    def test_development_requires_semantic_review(self):
        with self.assertRaisesRegex(ValueError,'semantic'):
            run_editorial_stage('development',{'selection_validated':True})

    def test_semantic_reviewer_receives_saved_role_resolutions(self):
        lawyers=[{'name':'Synthetic Lawyer','role':'Associate','isPartner':False,'roleResolution':{'confirmed':True,'role':'Associate','reason':'User confirmed from source'}}]
        def invoke(state,role,schema,instruction,payload):
            self.assertEqual(payload['lawyers'],lawyers)
            return verdict(),[]
        self.assertTrue(review_selection({'package':{'matters':[MATTER],'lawyers':lawyers},'strategy':GOOD},invoke)['selection_review_validated'])

    def test_review_deferred_before_provider_call_reuses_saved_selection(self):
        import time
        from core.review_graph import selection_review, select_or_reuse
        state={'package':{'matters':[MATTER]},'strategy':GOOD,'stage_deadline':time.monotonic()+45,'trace':[{'role':'strategist'}]}
        with patch('core.review_graph.create_chat_model') as model:
            result=selection_review(state)
        model.assert_not_called()
        self.assertTrue(result['selection_review_deferred'])
        self.assertFalse(result['selection_review_validated'])
        with patch('core.review_graph.strategist') as select:
            reused=select_or_reuse({**state,**result})
        select.assert_not_called(); self.assertEqual(reused['strategy']['hero_matter_id'],'property-1')

    def test_studio_saved_confidential_decision_does_not_reopen_permission(self):
        for status in ('confidential', 'non_publishable', 'publishable'):
            matter={**MATTER,'publish_status':status,'confidentialityConfirmed':True}
            self.assertEqual(register_gate({'package':{'matters':[matter]}})['errors'],[])
            self.assertTrue(register_gate({'package':{'matters':[{**matter,'confidentialityConfirmed':False}]}})['errors'])
        for status in (None, '', 'confirmation_required', 'unknown'):
            self.assertTrue(register_gate({'package':{'matters':[{**MATTER,'publish_status':status}]}})['errors'])

    def test_tax_venezuela_has_no_mexican_examples(self):
        router=RAGRouter()
        for task in ['strategist tax portfolio','selection_reviewer legal issue','editor tax currency jurisdiction','writer authority outcomes']:
            chunks=router.retrieve('Tax','Chambers','Venezuela',task=task)
            self.assertTrue(any(c.source=='Tax_Editorial_Methodology.txt' for c in chunks))
            text=' '.join(c.text for c in chunks)
            self.assertNotRegex(text,r'\bSAT\b|\bPRODECON\b')
            self.assertFalse(any(c.source=='Rankpilot Tax Guides Context Mapping - Chambers.txt' for c in chunks))

    def test_real_estate_rag_contains_no_named_case_answers(self):
        chunks=RAGRouter().retrieve('Real Estate','Chambers','Mexico',task='property rights zoning')
        text=' '.join(c.text for c in chunks)
        self.assertTrue(any(c.source=='Real_Estate_Editorial_Methodology.txt' for c in chunks))
        self.assertNotIn('Familia De Anda',text);self.assertNotIn('Band 4',text)

    def test_table_observation_is_not_full_market_calibration(self):
        benchmark={'firms':[{'name':'Our Firm','band':'Band 2'},{'name':'Peer','band':'Band 1'}]}
        self.assertEqual(market_context({'status':'not_found'},benchmark)['status'],'unavailable')
        result=market_context({'status':'verified_match','firm_name':'Our Firm'},benchmark)
        # v1.0.135: the downloaded table reaches the analysis whole (firms by band, the direct
        # competitor and why, the categories and the ranked lawyers), without a disclaimer.
        self.assertEqual(result['status'],'table_and_universe');self.assertEqual([c['name'] for c in result['competitors']],['Peer'])
        self.assertEqual(result['competitors'][0]['comparison'],'band above');self.assertEqual(result['limitations'],[])
        self.assertEqual(result['firm_bands'],[{'band':'Band 1','firms':['Peer']},{'band':'Band 2','firms':['Our Firm']}])
        self.assertTrue(result['firm_in_table'])

    def test_unavailable_reviewer_preserves_selector_without_fabricating_approval(self):
        from core.review_graph import selection_review, select_or_reuse
        state={'package':{'matters':[MATTER]},'strategy':GOOD,'trace':[{'role':'strategist'}]}
        with patch('core.review_graph.invoke_role',side_effect=TimeoutError('provider unavailable')):
            result=selection_review(state)
        self.assertFalse(result['selection_review_validated'])
        self.assertFalse(result['selection_feedback']['semantic_rejection'])
        with patch('core.review_graph.strategist') as model:
            reused=select_or_reuse({**state,**result})
        model.assert_not_called();self.assertEqual(reused['strategy']['hero_matter_id'],'property-1')

    def test_stage_deadline_stops_before_starting_another_paid_call(self):
        from core.review_graph import invoke_role
        with patch('core.review_graph.create_chat_model') as factory:
            with self.assertRaises(TimeoutError):
                invoke_role({'stage_deadline':0},'selection_reviewer',None,'test',{})
        factory.assert_not_called()

    def test_reference_label_numbers_do_not_become_local_matter_claims(self):
        from core.review_graph import selection_gate
        peer={**MATTER,'id':'peer','client':'Peer manufacturer with 150 years and 17000 employees'}
        own={**GOOD['matters'][0],'rationale':'Compare with '+peer['client']+'.'}
        other={**GOOD['matters'][0],'matter_id':'peer','disposition':'reserve','rationale':'Reserve for overlapping work.'}
        state={'package':{'matters':[MATTER,peer]},'strategy':{**GOOD,'matters':[own,other]}}
        self.assertTrue(selection_gate(state)['selection_validated'])
        state['strategy']['matters'][0]['rationale']+=' This mandate covers 17000 employees.'
        self.assertFalse(selection_gate(state)['selection_validated'])

    def test_bounded_selection_repair_preserves_every_unaffected_decision(self):
        from core.selection_review import repair_selection
        peer={**MATTER,'id':'peer','client':'Other Client'}
        untouched={**GOOD['matters'][0],'matter_id':'peer','disposition':'reserve','rationale':'Distinct source-backed decision.'}
        previous={**GOOD,'matters':[GOOD['matters'][0],untouched]}
        repaired={**GOOD['matters'][0],'rationale':'Qualified outcome; the source does not establish final resolution.'}
        state={'package':{'matters':[MATTER,peer]},'strategy':previous,'selection_feedback':{'strategy':previous,'semantic_rejection':True,'failed_checks':{'property-1':{'status':'repair_required','source_quote':SOURCE}}}}
        result=repair_selection(state,lambda *args:({'core_corrections':[repaired],'other_corrections':[],'unresolved':[]},[]))
        self.assertEqual(result['strategy']['matters'][1],untouched)
        self.assertEqual(result['selection_repair_report']['corrected_matter_ids'],['property-1'])
        self.assertEqual(previous['matters'][0],GOOD['matters'][0])
