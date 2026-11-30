import unittest
from unittest.mock import patch
from core.review_graph import create_review_graph, ACCEPTANCE_CRITERIA

SOURCE='The team represented Synthetic Client in a tax appeal. The appeal remains pending.'
PACKAGE={'directory':'Chambers','practice_area':'Tax','b10_source':'The department advises on tax disputes.','matters':[{'id':'m1','client':'Synthetic Client','rawNotes':SOURCE,'publish_status':'publishable','confidentialityConfirmed':True}]}
STRATEGY={'matters':[{'matter_id':'m1','disposition':'core','rationale':'Tax appeal','source_quote':'The appeal remains pending.'}],'hero_matter_id':'m1','pending_questions':[],'thesis':'Tax disputes'}
LETTER={k:'Source-grounded text.' for k in ['executive_assessment','portfolio','leadership','evidence_gaps','next_steps']}

def development(package):
    source=package['matters'][0].get('rawNotes',SOURCE)
    return {**{k:'Evidence-backed recommendation.' for k in ['filing_recommendation','positioning','target','target_rationale','principal_strength','principal_vulnerability','hero_rationale','b10','c2']},'case_plan':{'version':'editorial-case-v1','institutional_arguments':[{'proposition':'Tax appeal representation','evidence':[{'matter_id':'m1','source_quote':source}],'b10_contribution':'Explain the appeal','c2_contribution':'Support coverage through this work'}],'additional_leaders':[],'target_decision':'No requested band supplied'},'c2':'The firm requests recognition for its evidenced tax appeal representation.','institutional_execution':[{'argument_index':0,'b10_quote':'Evidence-backed recommendation.','c2_quote':'The firm requests recognition for its evidenced tax appeal representation.'}],'candidates':[],'comparisons':[], 'matters':[{'matter_id':'m1','text':source,'legal_issue_source_quote':source,'decisive_source_quotes':[source]}]}

class ReviewGraphTests(unittest.TestCase):
    def test_register_revalidation_preserves_paid_call_history(self):
        from core.review_graph import register_gate
        paid=[{'role':'strategist','provider_request_id':'prior-call','usage':{'total_tokens':500}}]
        result=register_gate({'package':PACKAGE,'trace':paid})
        self.assertEqual(result['trace'],paid)
        self.assertIsNot(result['trace'],paid)

    def test_word_and_studio_share_the_same_named_actions(self):
        from core.review_graph import reconcile_next_actions
        letter={'next_steps':'Obsolete instruction','next_actions':[{'kind':'matters','message':'Complete m1 evidence.'},{'kind':'matters','message':'Complete m1 evidence.'}]}
        result=reconcile_next_actions(letter,PACKAGE)
        self.assertEqual(result['next_steps'],'1. Complete Synthetic Client evidence.')
        self.assertEqual(len(result['next_actions']),1)
        self.assertEqual(result['next_actions'][0]['message'],'Complete Synthetic Client evidence.')

    def test_referees_are_internal_audit_inputs_not_public_evidence(self):
        from core.review_graph import role_payload
        payload={'package':{**PACKAGE,'internal_referee_notes':'Ana, private@example.test; potential referee'}}
        for role in ('strategist','development','selection_reviewer'):
            self.assertNotIn('internal_referee_notes',role_payload(payload,role)['package'])
        for role in ('writer','editor'):
            self.assertIn('internal_referee_notes',role_payload(payload,role)['package'])
        self.assertIn('internal_referee_notes',payload['package'])
        repair={'repair_targets':{'b10':{'source_evidence':payload}}}
        cleaned=role_payload(repair,'repair')
        self.assertNotIn('internal_referee_notes',cleaned['repair_targets']['b10']['source_evidence']['package'])
        self.assertIn('internal_referee_notes',repair['repair_targets']['b10']['source_evidence']['package'])


    def run_graph(self, strategy=STRATEGY, judge=None, package=PACKAGE):
        calls=[]
        def invoke(state,role,*args):
            calls.append(role)
            if role=='selection_reviewer':
                return {'checks':{f'M{i+1:02d}':{'status':'supported','explanation':'Source supports the legal nature and decision.','source_quote':''} for i,m in enumerate(package['matters'])}},state.get('trace',[])+[{'role':role}]
            result=strategy if role=='strategist' else development(package) if role=='development' else LETTER if role=='writer' else (judge or {'passed':True,'defects':[], 'acceptance':[{'criterion':k,'status':'met','evidence':SOURCE} for k in ACCEPTANCE_CRITERIA]})
            if role=='development':
                from construction_fixture import answer
                result=answer(args[0],args[2],result)
            if role=='writer' and args and 'corrections' in args[0].model_fields:
                result={'corrections':[{'path':'executive_assessment',
                    'value':LETTER['executive_assessment']+' Corrected attribution.',
                    'reason':'Apply the judge-directed Audit delta.'}],'unresolved':[]}
            if role=='editor' and 'acceptance' not in result:
                result={**result,'acceptance':[{'criterion':k,'status':'met','evidence':SOURCE} for k in ACCEPTANCE_CRITERIA]}
            if role=='editor' and state.get('development',{}).get('version') in ('editorial-development-v3','editorial-development-v4'):
                from core.editorial_case import obligations, execution_output
                result={**result,'case_checks':[{'obligation_id':o['id'],'status':'met','artifact_quote':execution_output(package,state['development'],LETTER,o['field'])[0],'source_quote':source.get('rawNotes') or source.get('source_excerpt'),'reason':'Synthetic reviewer executes source-backed field'} for o in obligations(package,state['strategy'],state['development']) for source in o['sources'][:1]]}
            return result, state.get('trace',[])+[{'role':role}]
        def select(state):
            result, trace = invoke(state, 'strategist')
            return {'strategy': result, 'trace': trace}
        with patch('core.review_graph.invoke_role',side_effect=invoke), patch('core.review_graph.strategist',side_effect=select):
            result=create_review_graph().invoke({'package':package})
        return result,calls

    def test_three_roles_share_one_strategy(self):
        result,calls=self.run_graph()
        self.assertEqual(calls,['strategist','selection_reviewer','development','development','development','writer','editor'])
        self.assertTrue(result['render_gate']['passed']);self.assertFalse(result['release_verdict']['passed'])

    def test_unknown_id_stops_before_writing(self):
        strategy={**STRATEGY,'matters':[{**STRATEGY['matters'][0],'matter_id':'invented'}]}
        result,calls=self.run_graph(strategy=strategy)
        self.assertEqual(calls,['strategist'])
        self.assertFalse(result['release_verdict']['passed'])

    def test_invented_quote_stops_before_writing(self):
        strategy={**STRATEGY,'matters':[{**STRATEGY['matters'][0],'source_quote':'The client won USD 90 million.'}]}
        result,calls=self.run_graph(strategy=strategy)
        self.assertEqual(calls,['strategist','strategist'])  # one bounded field repair, never approval
        self.assertFalse(result['release_verdict']['passed'])

    def test_letter_repair_is_bounded_and_does_not_redo_strategy(self):
        result,calls=self.run_graph(judge={'passed':False,'defects':[{'severity':'critical','scope':'letter','matter_id':None,'message':'Unsupported claim'}]})
        self.assertEqual(calls,['strategist','selection_reviewer','development','development','development','writer','editor','writer','editor'])
        self.assertFalse(result['release_verdict']['passed'])

    def test_missing_permission_overrides_positive_model_judge(self):
        package={**PACKAGE,'matters':[{**PACKAGE['matters'][0],'confidentialityConfirmed':False,'publish_status':'confirmation_required'}]}
        result,_=self.run_graph(package=package)
        self.assertFalse(result['release_verdict']['passed'])

    def test_duplicate_register_never_calls_a_model(self):
        result,calls=self.run_graph(package={**PACKAGE,'matters':PACKAGE['matters']*2})
        self.assertEqual(calls,[])
        self.assertFalse(result['release_verdict']['passed'])

    def test_unverified_ranking_overrides_positive_judge(self):
        result,_=self.run_graph(package={**PACKAGE,'current_band':'Band 2','ranking_verification':{'status':'verified_mismatch','observed_band':'Band 3'}})
        self.assertFalse(result['release_verdict']['passed'])

    def test_post_render_letter_repair_is_bounded_and_preserves_artifact(self):
        from core.review_graph import review_rendered_package
        state={'package':{**PACKAGE,'rendered_artifact':'EXACT DOCX TEXT'},'strategy':STRATEGY,'letter':LETTER,'trace':[]}
        defect={'passed':False,'defects':[{'severity':'critical','scope':'letter','matter_id':None,'message':'Stale letter'}]}
        with patch('core.review_graph.editor',return_value={'judge':defect,'trace':[]}) as judge, patch('core.review_graph.writer',return_value={'letter':LETTER,'writer_attempts':1,'trace':[]}) as writer:
            result=review_rendered_package(state)
        self.assertEqual(judge.call_count,1);writer.assert_not_called();self.assertFalse(result['judge']['passed']);self.assertEqual(state['package']['rendered_artifact'],'EXACT DOCX TEXT')

    def test_post_render_matter_defect_cannot_be_repaired_by_letter_writer(self):
        from core.review_graph import review_rendered_package
        defect={'passed':False,'defects':[{'severity':'critical','scope':'submission','matter_id':'m1','message':'Unsupported outcome'}]}
        with patch('core.review_graph.editor',return_value={'judge':defect,'trace':[]}), patch('core.review_graph.writer') as writer:
            result=review_rendered_package({'package':PACKAGE,'strategy':STRATEGY,'letter':LETTER,'trace':[]})
        writer.assert_not_called();self.assertFalse(result['judge']['passed'])

    def test_literal_clause_with_terminal_period_accepts_source_comma(self):
        package={**PACKAGE,'matters':[{**PACKAGE['matters'][0],'rawNotes':'The appeal remains pending, with a hearing scheduled.'}]}
        result,calls=self.run_graph(package=package)
        self.assertTrue(result['selection_validated'])
        self.assertEqual(calls,['strategist','selection_reviewer','development','development','development','writer','editor'])

    def test_terminal_tolerance_does_not_accept_changed_words(self):
        strategy={**STRATEGY,'matters':[{**STRATEGY['matters'][0],'source_quote':'The appeal was successful.'}]}
        result,calls=self.run_graph(strategy=strategy)
        self.assertFalse(result['selection_validated'])
        self.assertEqual(calls,['strategist','strategist'])  # one bounded field repair, never approval
        self.assertNotIn('Editorial review did not approve this package.',result['release_verdict']['errors'])

    def test_source_quotes_cannot_join_two_different_fields(self):
        package={**PACKAGE,'matters':[{**PACKAGE['matters'][0],'source_excerpt':'The appeal remains','rawNotes':'pending.'}]}
        result,calls=self.run_graph(package=package)
        self.assertFalse(result['selection_validated'])
        self.assertEqual(calls,['strategist','strategist'])  # one bounded field repair, never approval

class PublicationRepairOwnershipTests(unittest.TestCase):
    def test_known_permissions_make_generated_leak_a_system_repair(self):
        from core.review_graph import calibrate_verdict
        defect={'code':'PUBLICATION_PERMISSION','severity':'critical','scope':'submission','message':'Client identity leaked','matter_id':'x'}
        for confirmed, expected in [(True,'rankpilot'),(False,'user')]:
            result=calibrate_verdict({'passed':False,'defects':[defect]}, {'matters':[{'id':'x','confidentialityConfirmed':confirmed,'publish_status':'confidential'}]})
            self.assertEqual(result['defects'][0]['owner'],expected)


# v1.0.131: these tests cover the construction-era B9/C2 path (field review of every
# B9 obligation, its call sequence), kept behind RANKPILOT_FINALE=off. The final stage,
# on by default, has its own graph tests in test_v131_finale.
_FINALE_ENV = None


def setUpModule():
    import os
    global _FINALE_ENV
    _FINALE_ENV = os.environ.get('RANKPILOT_FINALE')
    os.environ['RANKPILOT_FINALE'] = 'off'


def tearDownModule():
    import os
    if _FINALE_ENV is None:
        os.environ.pop('RANKPILOT_FINALE', None)
    else:
        os.environ['RANKPILOT_FINALE'] = _FINALE_ENV
