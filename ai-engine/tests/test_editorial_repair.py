import copy
import unittest
from unittest.mock import patch
from test_editorial_development import PACKAGE, STRATEGY, DEV
from core.editorial_development import develop
from core.editorial_repair import repair_targets, apply_corrections

class TargetedRepairTests(unittest.TestCase):
    def test_immutable_source_value_never_buys_locator_or_blocks_located_text_repairs(self):
        from core.editorial_repair import repair_rejected_development
        from core.review_graph import calibrate_verdict
        package=copy.deepcopy(PACKAGE);package['matters'][0]['value']='USD 710,000'
        source={'code':'REVIEW_REQUIRED','owner':'rankpilot','severity':'critical','scope':'facts',
                'matter_id':'m1','field_path':'value','artifact_quote':'USD 710,000','message':'Economic concept is absent.'}
        prose={'code':'EDITORIAL_OMISSION','owner':'rankpilot','severity':'critical','scope':'submission',
               'matter_id':'m1','field_path':'matters/0/text','artifact_quote':DEV['matters'][0]['text'],
               'message':'Preserve the original documented scale.'}
        with patch('core.review_graph.invoke_role',side_effect=AssertionError('No locator for immutable source')),patch('core.editorial_repair.repair_development',return_value={}) as repair:
            repair_rejected_development({'package':package,'strategy':STRATEGY},DEV,[source,prose])
        self.assertEqual(set(repair.call_args.args[2]),{'matters/0/text'})
        question=calibrate_verdict({'defects':[source]},package,STRATEGY)['defects'][0]
        self.assertEqual(question['owner'],'user');self.assertEqual(question['action'],'confirm')
        self.assertIn('qué representa',question['message'])
        invented=calibrate_verdict({'defects':[{**source,'artifact_quote':'USD 999,000'}]},package,STRATEGY)['defects'][0]
        self.assertEqual(invented['owner'],'rankpilot')

    def test_public_bio_privacy_never_edits_matching_confidential_matter_or_sends_other_sources(self):
        from core.editorial_repair import repair_rejected_development
        proposal=copy.deepcopy(DEV)
        proposal['candidates'][0]['submission_bio']=proposal['matters'][0]['text']
        defect={'code':'UNSUPPORTED_CLAIM','severity':'critical','owner':'rankpilot','scope':'submission',
            'matter_id':'m1','field_path':'candidates/0/submission_bio',
            'artifact_quote':proposal['candidates'][0]['submission_bio'],
            'message':'Generalize this confidential result in public B9.'}
        with patch('core.editorial_repair.repair_development',return_value={}) as repair:
            repair_rejected_development({'package':PACKAGE,'strategy':STRATEGY},proposal,[defect])
        targets=repair.call_args.args[2]
        self.assertEqual(set(targets),{'candidates/0/submission_bio'})
        evidence=targets['candidates/0/submission_bio']['source_evidence']
        self.assertEqual(evidence['matter']['id'],'m1');self.assertNotIn('package',evidence)

    def test_privacy_repair_covers_all_flagged_overviews_with_only_affected_source(self):
        from core.editorial_repair import repair_rejected_development
        proposal=copy.deepcopy(DEV)
        defect={'code':'UNSUPPORTED_CLAIM','severity':'critical','owner':'rankpilot','scope':'submission',
            'matter_id':'m1','field_path':'c2','artifact_quote':proposal['c2'],
            'message':'B10/C2 reproduce identifying confidential metrics. Generalize both public fields.'}
        with patch('core.editorial_repair.repair_development',return_value={}) as repair:
            repair_rejected_development({'package':PACKAGE,'strategy':STRATEGY},proposal,[defect])
        targets=repair.call_args.args[2]
        self.assertEqual(set(targets),{'b10','c2'})
        for target in targets.values():
            self.assertEqual(target['source_evidence']['matter']['id'],'m1')
            self.assertNotIn('package',target['source_evidence'])

    def test_residual_keeps_applied_public_fix_and_repairs_other_flagged_field(self):
        proposal=copy.deepcopy(DEV);proposal['c2']='Corrected public position.'
        proposal['matters'][0]['completion_status']='The source does not state an outcome.'
        defect={'code':'UNSUPPORTED_CLAIM','severity':'critical','owner':'rankpilot','scope':'submission',
            'matter_id':'m1','field_path':'c2','artifact_quote':'Old public claim.',
            'message':'Generalize confidential metrics in B10/C2.'}
        state={'package':PACKAGE,'strategy':STRATEGY,'development':proposal,'development_reusable':True,
            'repair_report':{'corrected_paths':['c2','matters/0/completion_status']},'repair_feedback':[defect]}
        with patch('core.editorial_repair.repair_development',return_value={}) as repair:
            develop(state)
        self.assertEqual(set(repair.call_args.args[2]),{'b10','matters/0/completion_status'})
        self.assertEqual(state['development']['c2'],'Corrected public position.')

    def test_saved_delta_repairs_only_local_residual_without_replaying_old_feedback(self):
        proposal=copy.deepcopy(DEV)
        proposal['c2']='Corrected public positioning.'
        proposal['matters'][0]['completion_status']='The source does not state a final outcome.'
        feedback=[{'code':'UNSUPPORTED_CLAIM','severity':'critical','owner':'rankpilot',
                   'scope':'submission','field_path':'c2','artifact_quote':'Old public claim.',
                   'message':'Correct the old public claim.'}]
        state={'package':PACKAGE,'strategy':STRATEGY,'development':proposal,'development_reusable':True,
               'repair_feedback':feedback,'repair_report':{'corrected_paths':['c2','matters/0/completion_status']}}
        fix={'corrections':[{'path':'matters/0/completion_status','value':'The matter remains ongoing.',
                            'reason':'State the supported status directly.'}],'unresolved':[]}
        with patch('core.review_graph.invoke_role',return_value=(fix,[])) as model:
            result=develop(state)
        self.assertTrue(result['development_validated']);model.assert_called_once()
        self.assertEqual(set(model.call_args.args[4]['repair_targets']),{'matters/0/completion_status'})
        self.assertEqual(result['development']['c2'],proposal['c2'])
        self.assertEqual(state['repair_feedback'],feedback)
        self.assertNotIn('approved_artifact',result)

    def test_development_delta_schema_binds_each_path_to_its_value_type(self):
        from core.editorial_repair import repair_development
        from pydantic import ValidationError
        targets={p:{'current_value':v,'source_evidence':{}} for p,v in
                 [('b10',DEV['b10']),('candidates/0',DEV['candidates'][0])]}
        with patch('core.review_graph.invoke_role',return_value=({'corrections':[],'unresolved':['Fixture']},[])) as model:
            repair_development({'package':PACKAGE,'strategy':STRATEGY},DEV,targets)
        schema=model.call_args.args[2]
        answer={'results':{'T01':{'path':'b10','status':'corrected','value':'Supported prose.','reason':'Correction'},
                           'T02':{'path':'candidates/0','status':'corrected','value':DEV['candidates'][0],'reason':'Correction'}},'source_notes':[]}
        for path,value in [('b10',DEV['candidates'][0]),('candidates/0','Wrong shape')]:
            with self.subTest(path=path),self.assertRaises(ValidationError):
                bad=copy.deepcopy(answer);bad['results']['T01' if path=='b10' else 'T02']['value']=value
                schema.model_validate(bad)
        schema.model_validate(answer)

    def test_renderer_value_restriction_does_not_buy_a_prose_locator(self):
        package=copy.deepcopy(PACKAGE)
        package['matters'][0].update(value='A six-figure amount.\nConfidential.',publish_status='publishable')
        defect={'owner':'rankpilot','severity':'critical','scope':'submission','field_path':'value',
                'matter_id':package['matters'][0]['id'],'artifact_quote':'A six-figure amount.\nConfidential.'}
        with patch('core.review_graph.invoke_role',side_effect=AssertionError('No paid locator for renderer field')):
            result=develop({'package':package,'strategy':STRATEGY,'development':DEV,'development_reusable':True,'repair_feedback':[defect]})
        self.assertTrue(result['development_validated'])
        self.assertNotIn('release_verdict',result)
        from core.editorial_development import renderer_owned_finding
        self.assertFalse(renderer_owned_finding({**defect,'artifact_quote':'Invented amount.'},package))
        self.assertFalse(renderer_owned_finding({**defect,'field_path':'teamMembers'},package))

    def test_exact_matter_repair_uses_only_its_own_full_source(self):
        from core.editorial_repair import repair_rejected_development
        package=copy.deepcopy(PACKAGE)
        package['matters'].append({'id':'unrelated','rawNotes':'Unrelated private source'})
        defect={'scope':'submission','matter_id':DEV['matters'][0]['matter_id'],
                'artifact_quote':DEV['matters'][0]['text'],'message':'Restore the documented contribution.'}
        with patch('core.editorial_repair.repair_development',return_value={}) as repair:
            repair_rejected_development({'package':package,'strategy':STRATEGY},DEV,[defect])
        targets=repair.call_args.args[2]
        evidence=targets['matters/0/text']['source_evidence']
        self.assertEqual(evidence['matter']['id'],DEV['matters'][0]['matter_id'])
        self.assertNotIn('package',evidence)
        self.assertNotIn('Unrelated private source',str(evidence))

    def broken(self):
        proposal=copy.deepcopy(DEV)
        proposal['matters'][0]['decisive_source_quotes']=['The team prevented a walkout.']
        proposal['candidates'][0]['suggested_ranking']='Associate to Watch'
        return proposal
    def test_repair_can_only_touch_validator_identified_fields(self):
        proposal=self.broken();targets=repair_targets(PACKAGE,STRATEGY,proposal)
        self.assertEqual(set(targets),{'matters/0/decisive_source_quotes/0','candidates/0/suggested_ranking'})
        for path in ['matters/0/text','matters/0/matter_id','candidates/0/name','b10','approved']:
            with self.assertRaises(ValueError):apply_corrections(proposal,targets,{'corrections':[{'path':path,'value':'Overwrite','reason':'change'}]})
    def test_different_errors_repaired_in_one_call_without_full_regeneration(self):
        proposal=self.broken()
        repair={'corrections':[{'path':'matters/0/decisive_source_quotes/0','value':'prevented a strike','reason':'Exact source clause'},{'path':'candidates/0/suggested_ranking','value':'Partner candidacy','reason':'Confirmed partner'}],'unresolved':[]}
        with patch('core.review_graph.invoke_role',return_value=(repair,[{'role':'repair'}])) as model:
            result=develop({'package':PACKAGE,'strategy':STRATEGY,'development':proposal,'development_reusable':True})
        self.assertTrue(result['development_validated']);model.assert_called_once();self.assertEqual(model.call_args.args[1],'repair')
        fixed=result['development'];self.assertEqual(fixed['matters'][0]['text'],proposal['matters'][0]['text']);self.assertEqual(fixed['b10'],proposal['b10']);self.assertEqual(fixed['candidates'][0]['submission_bio'],proposal['candidates'][0]['submission_bio'])
    def test_ai_cannot_claim_success_with_invented_replacement(self):
        repair={'corrections':[{'path':'matters/0/decisive_source_quotes/0','value':'won a billion dollars','reason':'unsupported'}],'unresolved':[]}
        with patch('core.review_graph.invoke_role',return_value=(repair,[{'role':'repair'}])):
            result=develop({'package':PACKAGE,'strategy':STRATEGY,'development':self.broken(),'development_reusable':True})
        self.assertFalse(result['development_validated']);self.assertTrue(result['errors'])
    def test_missing_evidence_remains_unresolved_and_does_not_loop(self):
        with patch('core.review_graph.invoke_role',return_value=({'corrections':[],'unresolved':['No support for the proposed claim']},[])) as model:
            result=develop({'package':PACKAGE,'strategy':STRATEGY,'development':self.broken(),'development_reusable':True})
        model.assert_called_once();self.assertFalse(result['development_validated'])
    def test_length_and_missing_public_sections_are_repair_targets(self):
        proposal=copy.deepcopy(DEV);proposal['b10']='word '*1001;proposal['c2']=''
        targets=repair_targets(PACKAGE,STRATEGY,proposal)
        self.assertEqual(set(targets),{'b10','c2'})

    def test_unsupported_attribution_repairs_the_candidate_without_rewriting_matters(self):
        proposal=copy.deepcopy(DEV)
        proposal['candidates'][0]['supporting_matters'].append({'matter_id':proposal['matters'][0]['matter_id'],'personal_role':'Invented leadership','source_quote':'This person won an unrelated case.'})
        proposal['candidates'][0]['submission_bio']='Includes an unsupported attribution.'
        targets=repair_targets(PACKAGE,STRATEGY,proposal)
        self.assertEqual(set(targets),{'candidates/0'})
        repair={'corrections':[{'path':'candidates/0','value':DEV['candidates'][0],'reason':'Withdraw unsupported attribution and reconcile bio.'}],'unresolved':[]}
        with patch('core.review_graph.invoke_role',return_value=(repair,[{'role':'repair'}])) as model:
            result=develop({'package':PACKAGE,'strategy':STRATEGY,'development':proposal,'development_reusable':True})
        self.assertTrue(result['development_validated']);model.assert_called_once()
        self.assertEqual(result['development']['matters'],proposal['matters'])
        self.assertEqual(result['development']['b10'],proposal['b10'])
        self.assertEqual(result['development']['candidates'],DEV['candidates'])

    def test_candidate_repair_cannot_rename_person(self):
        proposal=copy.deepcopy(DEV);proposal['candidates'][0]['supporting_matters'][0]['source_quote']='Invented attribution'
        targets=repair_targets(PACKAGE,STRATEGY,proposal)
        other={**DEV['candidates'][0],'name':'Another Person'}
        with self.assertRaisesRegex(ValueError,'identity'):
            apply_corrections(proposal,targets,{'corrections':[{'path':'candidates/0','value':other,'reason':'rename'}]})

    def test_repeating_the_same_support_cannot_inflate_a_candidacy(self):
        from core.editorial_development import development_errors
        proposal=copy.deepcopy(DEV)
        proposal['candidates'][0]['supporting_matters']*=2
        self.assertTrue(any('duplicados' in e for e in development_errors(PACKAGE,STRATEGY,proposal)))
        self.assertEqual(set(repair_targets(PACKAGE,STRATEGY,proposal)),{'candidates/0'})

    def test_prior_generated_prose_is_not_passed_as_repair_source_evidence(self):
        package=copy.deepcopy(PACKAGE)
        package['matters'][0]['optimizedText']='Generated false claim'
        proposal=copy.deepcopy(DEV);proposal['candidates'][0]['supporting_matters'][0]['source_quote']='Wrong generated quote'
        target=repair_targets(package,STRATEGY,proposal)['candidates/0']
        self.assertNotIn('optimizedText',target['source_evidence']['eligible_source_matters'][0])
        self.assertEqual(package['matters'][0]['optimizedText'],'Generated false claim')

    def test_audit_voice_is_detected_and_repaired_locally(self):
        from core.editorial_development import development_errors
        for path in ('b10','c2','matters/0/text','candidates/0/submission_bio'):
            with self.subTest(path=path):
                proposal=copy.deepcopy(DEV)
                parts=path.split('/');parent=proposal
                for part in parts[:-1]:parent=parent[int(part)] if isinstance(parent,list) else parent[part]
                original=parent[parts[-1]]
                parent[parts[-1]]='The source does not state a completed outcome. '+original
                self.assertIn('Voz auditora en Submission: '+path,development_errors(PACKAGE,STRATEGY,proposal))
                self.assertEqual(set(repair_targets(PACKAGE,STRATEGY,proposal)),{path})
                repair={'corrections':[{'path':path,'value':original,'reason':'Remove commentary; retain supported work.'}],'unresolved':[]}
                with patch('core.review_graph.invoke_role',return_value=(repair,[])) as model:
                    result=develop({'package':PACKAGE,'strategy':STRATEGY,'development':proposal,'development_reusable':True})
                self.assertTrue(result['development_validated']);self.assertEqual(result['development'],DEV)
                self.assertEqual(model.call_args.args[1],'repair');model.assert_called_once()

    def test_actual_legal_evidence_and_audit_work_are_not_source_commentary(self):
        from core.editorial_development import submission_voice_paths
        for text in ('The team challenged the evidence submitted by the tax authority.',
                     'We advised on a tax audit and the defensibility of the assessment.',
                     'Proceedings remain pending; the team secured interim relief.'):
            self.assertEqual(submission_voice_paths({'b10':text,'matters':[{'text':text}]}),[])

    def test_another_lawyers_literal_quote_does_not_prove_personal_attribution(self):
        from core.editorial_development import development_errors
        package=copy.deepcopy(PACKAGE)
        package['matters'][0].update(source_excerpt='Partner Laura Vega led the negotiations.',leadPartner='Laura Vega')
        proposal=copy.deepcopy(DEV)
        proposal['candidates'][0]['supporting_matters'][0]['source_quote']='Partner Laura Vega led the negotiations.'
        errors=development_errors(package,STRATEGY,proposal)
        self.assertTrue(any('Atribución personal sin nombre' in e for e in errors))
        targets=repair_targets(package,STRATEGY,proposal)
        self.assertIn('candidates/0',targets)
        self.assertEqual(targets['candidates/0']['current_value'],proposal['candidates'][0])

    def test_bound_internal_attribution_repairs_one_candidate_without_a_paid_locator(self):
        package=copy.deepcopy(PACKAGE);strategy=copy.deepcopy(STRATEGY);original=copy.deepcopy(DEV)
        source='Laura Vega led a separate appeal.'
        package['matters'].append({'id':'m3','source_excerpt':source,'leadPartner':'Laura Vega'})
        strategy['matters'].append({'matter_id':'m3','disposition':'core'})
        original['matters'].append({'matter_id':'m3','text':source,'decisive_source_quotes':[source]})
        proposal=copy.deepcopy(original)
        proposal['candidates'][0]['supporting_matters'].append({'matter_id':'m3','source_quote':source,'personal_role':'Lead lawyer of the separate appeal.'})
        defect={'code':'UNSUPPORTED_CLAIM','severity':'critical','owner':'rankpilot','scope':'submission','field_path':'candidates/0','matter_id':'m3','source_quote':source,'artifact_quote':'Lead lawyer of the separate appeal.','message':'Remove the mandate wrongly attributed to this candidate.'}
        fix={'corrections':[{'path':'candidates/0','value':original['candidates'][0],'reason':'Retain the actual personally attributed support only.'}],'unresolved':[]}
        before=copy.deepcopy(package)
        with patch('core.review_graph.invoke_role',return_value=(fix,[])) as paid:
            result=develop({'package':package,'strategy':strategy,'development':proposal,'development_reusable':True,'repair_feedback':[defect]})
        paid.assert_called_once();self.assertTrue(result['development_validated'])
        self.assertEqual(result['development'],original);self.assertEqual(package,before)

    def test_voice_repair_retaining_commentary_does_not_pass(self):
        proposal=copy.deepcopy(DEV);proposal['matters'][0]['text']='The verified evidentiary record demonstrates success.'
        repair={'corrections':[{'path':'matters/0/text','value':'Our analysis indicates success.','reason':'Changed wording'}],'unresolved':[]}
        with patch('core.review_graph.invoke_role',return_value=(repair,[])):
            result=develop({'package':PACKAGE,'strategy':STRATEGY,'development':proposal,'development_reusable':True})
        self.assertFalse(result['development_validated'])

    def test_observed_b9_c2_and_status_defects_repair_together_in_one_call(self):
        original=copy.deepcopy(DEV);original['matters'][0]['completion_status']='N/A'
        proposal=copy.deepcopy(original)
        proposal['c2']='The firm respectfully seeks recognition. '+original['c2']
        proposal['candidates'][0]['submission_bio']='The supplied profile describes leadership. '+original['candidates'][0]['submission_bio']
        proposal['matters'][0]['completion_status']='Matter status field: N/A; no concluded representation outcome is stated.'
        paths=['c2','candidates/0/submission_bio','matters/0/completion_status']
        def at(value,path):
            for part in path.split('/'):value=value[int(part)] if isinstance(value,list) else value[part]
            return value
        fix={'corrections':[{'path':path,'value':at(original,path),'reason':'Direct firm voice, preserving supported work and absent status.'} for path in paths],'unresolved':[]}
        package=copy.deepcopy(PACKAGE)
        with patch('core.review_graph.invoke_role',return_value=(fix,[])) as paid:
            result=develop({'package':package,'strategy':STRATEGY,'development':proposal,'development_reusable':True})
        paid.assert_called_once()
        self.assertTrue(result['development_validated'])
        self.assertEqual(result['development'],original)
        self.assertEqual(package,PACKAGE)

    def test_semantic_repair_locates_one_field_and_preserves_rest(self):
        proposal=copy.deepcopy(DEV)
        proposal['matters'][0]['text']='The team negotiated.'
        defects=[{'severity':'critical','owner':'rankpilot','code':'EDITORIAL_OMISSION','matter_id':'m1','message':'Omitted strike prevention and exposure reduction.'}]
        plan={'locations':[{'path':'matters/0/text','defect_index':0,'reason':'Restore documented results in this matter.'}],'unresolved':[]}
        fix={'corrections':[{'path':'matters/0/text','value':DEV['matters'][0]['text'],'reason':'Restore source-backed outcomes.'}],'unresolved':[]}
        with patch('core.review_graph.invoke_role',side_effect=[(plan,[]),(fix,[])]) as model:
            result=develop({'package':PACKAGE,'strategy':STRATEGY,'development':proposal,'development_reusable':True,'repair_feedback':defects})
        self.assertEqual(result['development'],DEV);self.assertTrue(result['development_validated'])
        self.assertEqual([call.args[1] for call in model.call_args_list],['repair','repair'])
        self.assertEqual(result['repair_report']['corrected_paths'],['matters/0/text'])

    def test_unlocatable_semantic_defect_does_not_trigger_full_regeneration(self):
        defects=[{'severity':'critical','owner':'rankpilot','code':'EDITORIAL_OMISSION','message':'Acceptance check missing.'}]
        with patch('core.review_graph.invoke_role',return_value=({'locations':[],'unresolved':['No concrete omitted fact identified.']},[])) as model:
            result=develop({'package':PACKAGE,'strategy':STRATEGY,'development':DEV,'development_reusable':True,'repair_feedback':defects})
        self.assertFalse(result['development_validated']);self.assertEqual(result['development'],DEV)
        model.assert_called_once();self.assertEqual(model.call_args.args[1],'repair')

        self.assertTrue(result['development_repair_unlocatable'])

    def test_audit_delta_preserves_other_sections_and_submission(self):
        from core.editorial_repair import repair_letter
        letter={'executive_assessment':'Incorrect diagnostic.','portfolio':'Ordered source-backed portfolio.','leadership':'Source-backed candidates.','evidence_gaps':'Meaningful reserves.','next_steps':'No se identifican acciones adicionales con la información disponible.','next_actions':[]}
        state={'package':PACKAGE,'strategy':STRATEGY,'development':DEV,'letter':letter,'repair_feedback':[{'scope':'letter','message':'Withdraw incorrect diagnostic.'}]}
        response={'corrections':[{'path':'executive_assessment','value':'Qualified strategic recommendation.','reason':'The original source supports the B10 figures.'}],'unresolved':[]}
        with patch('core.review_graph.invoke_role',return_value=(response,[])):
            result=repair_letter(state)
        self.assertTrue(result['writer_validated'])
        for field in ('portfolio','leadership','evidence_gaps','next_steps','next_actions'):self.assertEqual(result['letter'][field],letter[field])
        self.assertEqual(state['development'],DEV);self.assertEqual(state['letter'],letter)
        self.assertEqual(result['letter_repair_report']['corrected_fields'],['executive_assessment'])

    def test_mixed_scope_defects_do_not_send_audit_issue_to_submission_locator(self):
        proposal=copy.deepcopy(DEV)
        proposal['matters'][0]['text']='The team negotiated.'
        submission={'severity':'critical','owner':'rankpilot','scope':'submission','code':'EDITORIAL_OMISSION','message':'Restore supported outcome.'}
        letter={'severity':'critical','owner':'rankpilot','scope':'letter','code':'UNSUPPORTED_CLAIM','message':'Core matter incorrectly described as reserve.'}
        plan={'locations':[{'path':'matters/0/text','defect_index':0,'reason':'Restore the omitted outcome.'}],'unresolved':[]}
        fix={'corrections':[{'path':'matters/0/text','value':DEV['matters'][0]['text'],'reason':'Restore source-backed result.'}],'unresolved':[]}
        state={'package':PACKAGE,'strategy':STRATEGY,'development':proposal,'development_reusable':True,'repair_feedback':[submission,letter]}
        with patch('core.review_graph.invoke_role',side_effect=[(plan,[]),(fix,[])]) as model:
            result=develop(state)
        self.assertTrue(result['development_validated'])
        self.assertEqual(model.call_args_list[0].args[4]['defects'],[submission])
        self.assertEqual(state['repair_feedback'],[submission,letter])

class NoOpRepairTests(unittest.TestCase):
    def test_unchanged_development_cannot_claim_correction(self):
        proposal={'b10':'Same generated text'}
        targets={'b10':{'current_value':proposal['b10']}}
        with self.assertRaisesRegex(ValueError,'unchanged'):
            apply_corrections(proposal,targets,{'corrections':[{'path':'b10','value':proposal['b10'],'reason':'Claimed fix'}]})
        with self.assertRaisesRegex(ValueError,'unchanged'):
            apply_corrections(proposal,targets,{'corrections':[]})
    def test_unchanged_audit_with_critical_letter_feedback_is_rejected(self):
        from core.editorial_repair import repair_letter
        letter={k:'Unchanged text.' for k in ['executive_assessment','portfolio','leadership','evidence_gaps','next_steps']}
        state={'package':{'matters':[]},'strategy':{'matters':[]},'letter':letter,'repair_feedback':[{'scope':'letter','severity':'critical','message':'Incorrect classification.'}]}
        with patch('core.review_graph.invoke_role',return_value=({'corrections':[],'unresolved':[]},[])):
            result=repair_letter(state)
        self.assertFalse(result['writer_validated'])

class AuditResponsibilityTests(unittest.TestCase):
    def state(self):
        return {'package':{'matters':[]},'strategy':{'matters':[]},'letter':{**{k:'Source-backed text.' for k in ('executive_assessment','portfolio','leadership','evidence_gaps')},'next_steps':'No se identifican acciones adicionales con la información disponible.','next_actions':[]}}

    def test_unanswered_source_question_is_context_not_a_required_generated_change(self):
        from core.editorial_repair import repair_letter
        state=self.state()
        question={'scope':'letter','severity':'critical','owner':'user','code':'SOURCE_CONFLICT','message':'Two original records state different amounts.'}
        state['repair_feedback']=[question]
        with patch('core.review_graph.invoke_role',return_value=({'corrections':[],'unresolved':[]},[])) as model:
            result=repair_letter(state)
        self.assertTrue(result['writer_validated'])
        self.assertEqual(model.call_args.args[4]['defects'],[])
        self.assertEqual(model.call_args.args[4]['source_questions'],[question])
        self.assertEqual(result['repair_feedback'],[question])
        self.assertEqual(result['letter']['evidence_gaps'],state['letter']['evidence_gaps'])

    def test_audit_delta_reads_changed_matter_sources_without_discarding_the_full_dossier(self):
        from core.editorial_repair import repair_letter
        state=self.state()
        state['package']['matters']=[{'id':'changed','rawNotes':'Supported contribution.'},{'id':'unrelated','rawNotes':'Other source.'}]
        state['development']={'matters':[{'matter_id':'changed','text':'Restored contribution.'},{'matter_id':'unrelated','text':'Unchanged.'}]}
        state['repair_feedback']=[{'scope':'submission','severity':'critical','owner':'rankpilot','code':'EDITORIAL_OMISSION','matter_id':'changed'}]
        with patch('core.review_graph.invoke_role',return_value=({'corrections':[],'unresolved':[]},[])) as model:
            repair_letter(state)
        payload=model.call_args.args[4]
        self.assertEqual([m['id'] for m in payload['package']['matters']],['changed'])
        self.assertEqual([m['matter_id'] for m in payload['development']['matters']],['changed'])
        self.assertEqual(len(state['package']['matters']),2)
        self.assertEqual(len(state['development']['matters']),2)
        state['repair_feedback'].append({'owner':'user','scope':'facts','code':'SOURCE_CONFLICT'})
        with patch('core.review_graph.invoke_role',return_value=({'corrections':[],'unresolved':[]},[])) as model:
            repair_letter(state)
        self.assertEqual(len(model.call_args.args[4]['package']['matters']),2)

    def test_audit_schema_binds_each_field_to_its_actual_value_type(self):
        from core.editorial_repair import repair_letter
        from pydantic import ValidationError
        state=self.state();state['repair_feedback']=[]
        with patch('core.review_graph.invoke_role',return_value=({'corrections':[],'unresolved':[]},[])) as model:
            repair_letter(state)
        schema=model.call_args.args[2]
        for field,value in [('portfolio',[]),('next_actions','Not an action list')]:
            with self.subTest(field=field),self.assertRaises(ValidationError):
                schema.model_validate({'corrections':[{'path':field,'value':value,'reason':'Invalid shape'}],'unresolved':[]})
        schema.model_validate({'corrections':[{'path':'portfolio','value':'Supported comparison.','reason':'Correction'},{'path':'next_actions','value':[],'reason':'Resolved actions'}],'unresolved':[]})

    def test_shared_repair_evidence_is_sent_once_without_changing_distinct_sources(self):
        from core.editorial_repair import repair_development
        shared={'package':PACKAGE,'strategy':STRATEGY}
        targets={key:{'current_value':DEV[key],'source_evidence':copy.deepcopy(shared)} for key in ('b10','c2')}
        targets['matters/0/text']={'current_value':DEV['matters'][0]['text'],'source_evidence':{'package':{'other':'Different source'},'strategy':STRATEGY}}
        before=copy.deepcopy(targets)
        with patch('core.review_graph.invoke_role',return_value=({'corrections':[],'unresolved':['Fixture has no repair']},[])) as model:
            repair_development({'package':PACKAGE,'strategy':STRATEGY},DEV,targets)
        payload=model.call_args.args[4]
        self.assertEqual([m['id'] for m in payload['shared_source_evidence']['package']['matters']], ['m1'])
        self.assertEqual(shared, before['b10']['source_evidence'])
        for key in ('b10','c2'):self.assertEqual(payload['repair_targets'][key]['source_evidence'],{'reference':'shared_source_evidence'})
        self.assertEqual(payload['repair_targets']['matters/0/text'],before['matters/0/text'])
        self.assertEqual(targets,before)

    def test_warning_sector_containment_still_runs_the_automatic_repair(self):
        state={'package':PACKAGE,'strategy':STRATEGY,'development':DEV,'development_reusable':True,'repair_feedback':[{'severity':'warning','owner':'rankpilot','scope':'submission','code':'SOURCE_CONFLICT','field_path':'client_sector','artifact_quote':'Disputed optional sector','conflicting_artifact_term':'sector','conflict_resolution':'omit_nonessential_descriptor'}]}
        for semantic_path in (False,True):
            trial=copy.deepcopy(state)
            if semantic_path:
                trial['repair_feedback'][0].update(field_path='matters/0/text',source_field_path='client_sector')
            with patch('core.editorial_repair.repair_rejected_development',return_value={'development_validated':False}) as locator:
                result=develop(trial)
            locator.assert_called_once()
            self.assertFalse(result['development_validated'])

    def test_submission_repairs_are_context_not_audit_field_tasks(self):
        from core.editorial_repair import repair_letter
        state=self.state()
        defect={'scope':'submission','severity':'critical','owner':'rankpilot','code':'UNSUPPORTED_CLAIM','field_path':'filing_details.heads','message':'Withdraw unsupported head title from Submission.'}
        state['repair_feedback']=[defect]
        with patch('core.review_graph.invoke_role',return_value=({'corrections':[],'unresolved':[]},[])) as model:
            result=repair_letter(state)
        self.assertTrue(result['writer_validated'])
        self.assertEqual(model.call_args.args[4]['defects'],[])
        self.assertEqual(model.call_args.args[4]['submission_review_context'],[defect])
        self.assertEqual(result['repair_feedback'],[defect])

class LiteralRepairRoutingTests(unittest.TestCase):
    def test_matter_specific_claim_in_overview_uses_unique_literal_location(self):
        from core.editorial_repair import repair_rejected_development
        proposal={'b10':'In a recent tax controversy, the firm challenged the assessment.',
                  'c2':'The firm requests appropriate coverage.',
                  'matters':[{'matter_id':'m','text':'The firm challenged the assessment.'}]}
        defect={'code':'UNSUPPORTED_CLAIM','severity':'critical','scope':'submission','matter_id':'m',
                'artifact_quote':proposal['b10'],'message':'Remove ungrounded recency.'}
        with patch('core.editorial_repair.repair_development',return_value={}) as repair,patch('core.review_graph.invoke_role') as locator:
            repair_rejected_development({'package':{'matters':[]},'strategy':{}},proposal,[defect])
        locator.assert_not_called()
        self.assertEqual(set(repair.call_args.args[2]),{'b10'})

    def test_duplicate_warnings_and_critical_claims_use_one_direct_repair_without_locator(self):
        from core.editorial_repair import repair_rejected_development
        proposal={'matters':[{'matter_id':'m','text':'An industrial employer retained the firm.','completion_status':'Ongoing work for an industrial workforce.'}]}
        defect={'code':'SOURCE_CONFLICT','severity':'warning','scope':'submission','matter_id':'m','field_path':'client_sector','conflict_resolution':'omit_nonessential_descriptor','conflicting_artifact_term':'industrial','artifact_quote':'An industrial employer retained the firm.','message':'Withdraw only the optional sector.'}
        state={'package':{'matters':[]},'strategy':{},'trace':[]}
        with patch('core.editorial_repair.repair_development',return_value={'development_validated':True}) as repair,patch('core.review_graph.invoke_role') as locator:
            repair_rejected_development(state,proposal,[defect,{**defect,'severity':'critical'}])
        locator.assert_not_called()
        self.assertEqual(set(repair.call_args.args[2]),{'matters/0/text','matters/0/completion_status'})
        self.assertEqual(len(repair.call_args.args[0]['repair_feedback']),1)
    def test_known_style_path_still_requires_the_rejected_quote_to_match(self):
        from core.editorial_repair import repair_rejected_development
        proposal={'matters':[{'matter_id':'m','text':'Legal work.','completion_status':'The source records a settlement.'}]}
        defect={'code':'EDITORIAL_STYLE','severity':'critical','scope':'submission','field_path':'matters/0/completion_status','artifact_quote':'The source records a settlement.','message':'Describe the settlement directly.'}
        with patch('core.editorial_repair.repair_development',return_value={}) as repair,patch('core.review_graph.invoke_role') as locator:
            repair_rejected_development({'package':{'matters':[]},'strategy':{}},proposal,[defect])
        locator.assert_not_called();self.assertEqual(list(repair.call_args.args[2]),['matters/0/completion_status'])


# v1.0.131: these tests verify the construction-era B9/C2 contract (literal bindings, the
# construction repairer on B9/C2). With the final stage on, the stage governs B9/C2 from the
# start (core.finale.governs); that contract runs only with RANKPILOT_FINALE=off.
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
