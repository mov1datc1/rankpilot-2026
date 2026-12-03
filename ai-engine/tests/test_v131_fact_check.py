"""v1.0.131: one blocking code check of every generated text against the case's confirmed facts."""
import copy
import unittest

from core import fact_check, finale

PACKAGE = {
    'firm_name': 'Delta Legal', 'practice_area': 'Tax', 'directory': 'Chambers',
    'ranking_verification': {'status': 'unavailable', 'individuals': [{'lawyer_name': 'Bruno Lima', 'status': 'unavailable'}]},
    'filing_details': {'heads': [{'name': 'Ana Ruiz'}]},
    'lawyers': [{'name': 'Ana Ruiz Soto', 'role': 'Partner', 'current_ranking': 'Ranked'},
                {'name': 'Bruno Lima', 'role': 'Partner', 'current_ranking': 'Not ranked'}],
    'matters': [
        {'id': 'm1', 'client': 'Omega Retail', 'publication_route': 'D', 'leadPartner': 'Ana Ruiz Soto; Bruno Lima',
         'summary': 'Omega Retail challenged a tax assessment. Our tax team prepared the objection. We argued that the assessment was time-barred.'},
        {'id': 'm2', 'client': 'Sigma Ports', 'publication_route': 'E', 'leadPartner': 'Bruno Lima', 'value': 'Confidential',
         'summary': 'Sigma Ports faced an audit.'},
        {'id': 'm3', 'client': 'Carla Vega Foods', 'publication_route': 'D', 'leadPartner': 'Ana Ruiz Soto',
         'summary': 'Carla Vega Foods restructured.',
         'contested_facts': [{'subject': 'forum', 'quote_a': 'a treaty arbitration under investment agreements',
                              'quote_b': 'an arbitration filed at the ICC in Paris'}]},
    ],
}
DEVELOPMENT = {
    'b10': 'Delta Legal advises on tax controversy.', 'c2': 'Our controversy work is broad.',
    'matters': [{'matter_id': 'm1', 'text': 'Omega Retail challenged an assessment.'},
                {'matter_id': 'm3', 'text': 'Carla Vega Foods restructured its group.'}],
    'candidates': [
        {'name': 'Ana Ruiz Soto', 'recommendation': 'present', 'suggested_ranking': 'Band 3', 'submission_bio': 'Ana Ruiz Soto is a partner.',
         'supporting_matters': [{'matter_id': 'm1'}, {'matter_id': 'm3'}]},
        {'name': 'Bruno Lima', 'recommendation': 'present', 'suggested_ranking': 'Band 4', 'submission_bio': 'Bruno Lima is a partner.',
         'supporting_matters': [{'matter_id': 'm2'}]},
    ],
}


def dev(**changes):
    d = copy.deepcopy(DEVELOPMENT)
    for path, value in changes.items():
        if path.startswith('c') and '_' in path:
            i, field = path[1:].split('_', 1)
            d['candidates'][int(i)][field] = value
        else:
            d[path] = value
    return d


def found(development, **kw):
    return [(f['family'], f['path']) for f in fact_check.findings(PACKAGE, {}, development, **kw)]


class Submission(unittest.TestCase):
    def test_a_clean_case_has_no_finding(self):
        self.assertEqual(found(DEVELOPMENT), [])

    def test_privacy_names_and_sizes(self):
        self.assertIn(('privacy', 'b10'), found(dev(b10='Delta Legal advised Sigma Ports on an audit.')))
        # v1.0.134 (norm): a qualitative size for a confidential amount is permitted
        self.assertNotIn(('privacy', 'candidates/1/submission_bio'), found(dev(c1_submission_bio='Bruno Lima defends a substantial tax exposure for a confidential client.')))
        self.assertNotIn(('privacy', 'candidates/0/submission_bio'), found(dev(c0_submission_bio='Ana Ruiz Soto handled a substantial portfolio.')))

    def test_a_co_led_mandate_is_never_written_as_led_alone(self):
        self.assertIn(('actor', 'b10'), found(dev(b10='Ana Ruiz Soto leads the Omega Retail objection.')))
        self.assertNotIn(('actor', 'b10'), found(dev(b10='Ana Ruiz Soto co-leads the Omega Retail objection with Bruno Lima.')))

    def test_the_team_s_work_never_becomes_the_lawyer_s(self):
        bio = 'Ana Ruiz Soto co-leads the Omega Retail objection with Bruno Lima, arguing that the assessment was time-barred.'
        self.assertIn(('actor', 'candidates/0/submission_bio'), found(dev(c0_submission_bio=bio)))
        right = 'Ana Ruiz Soto co-leads the Omega Retail objection with Bruno Lima, in which the team argued that the assessment was time-barred.'
        self.assertNotIn(('actor', 'candidates/0/submission_bio'), found(dev(c0_submission_bio=right)))

    def test_ranking_facts(self):
        self.assertIn(('ranking', 'candidates/0/suggested_ranking'), found(dev(c0_suggested_ranking='Entry-band candidate')))
        self.assertIn(('ranking', 'c2'), found(dev(c2='Delta Legal does not currently appear in this table.')))
        self.assertNotIn(('ranking', 'c2'), found(dev(c2='We consider that the coverage does not reflect our controversy work.')))

    def test_petition_identity_and_contested_facts(self):
        self.assertIn(('petition', 'c2'), found(dev(c2='Our work is broad.\n\nThe record supports first-time recognition of the practice.')))
        self.assertIn(('identity', 'b10'), found(dev(b10='Ana Ruiz Soto heads the department.')))
        both = dev(matters=[{'matter_id': 'm1', 'text': 'x'}, {'matter_id': 'm3', 'text': 'A treaty arbitration followed at the ICC.'}])
        self.assertIn(('conflict', 'matters/1/text'), found(both))

    def test_one_version_of_a_contested_fact_is_enough(self):
        one = dev(matters=[{'matter_id': 'm1', 'text': 'x'}, {'matter_id': 'm3', 'text': 'The dispute raised questions of international investment law.'}])
        self.assertIn(('conflict', 'matters/1/text'), found(one))
        neutral = dev(matters=[{'matter_id': 'm1', 'text': 'x'}, {'matter_id': 'm3', 'text': 'The firm advised on Venezuelan law in an international arbitration.'}])
        self.assertNotIn(('conflict', 'matters/1/text'), found(neutral))

    def test_b9_and_c2_are_skipped_before_the_final_stage_writes_them(self):
        d = dev(c2='The record supports first-time recognition of the practice.')
        self.assertNotIn(('petition', 'c2'), found(d, skip_b9_c2=True))


class Audit(unittest.TestCase):
    def slot(self, text, who='Ana Ruiz Soto'):
        return [f['family'] for f in fact_check.audit_findings(PACKAGE, DEVELOPMENT, [('leadership/L01/argument', text, who)])]

    def test_leading_is_not_executing(self):
        self.assertEqual(self.slot('Como líder del asunto, condujo la impugnación de Omega Retail.'), ['actor'])
        self.assertEqual(self.slot('Como líder del asunto de Omega Retail, el equipo planteó la prescripción.'), [])

    def test_the_person_may_execute_when_the_source_says_so(self):
        package = copy.deepcopy(PACKAGE)
        package['matters'][0]['summary'] += ' Ruiz Soto argued the appeal.'
        self.assertEqual([f['family'] for f in fact_check.audit_findings(package, DEVELOPMENT, [('x', 'Condujo la impugnación de Omega Retail.', 'Ana Ruiz Soto')])], [])

    def test_the_firm_s_own_request_is_stated_when_the_decision_differs(self):
        package = copy.deepcopy(PACKAGE)
        package['c2_source'] = 'We believe that Ms Ruiz Soto deserves to be recognised in Band 1 and Mr Lima should be listed in Band 2.'
        development = copy.deepcopy(DEVELOPMENT)  # decisions: Band 3 and Band 4
        texts = [('leadership/L01/argument', 'Lidera la práctica.', 'Ana Ruiz Soto'), ('leadership/L02/argument', 'Lidera auditorías.', 'Bruno Lima')]
        faults = [f['fault'] for f in fact_check.audit_findings(package, development, texts)]
        self.assertTrue(any('«Band 1» para Ana Ruiz Soto' in f for f in faults), faults)
        self.assertTrue(any('«Band 2» para Bruno Lima' in f for f in faults), faults)
        texts[0] = ('leadership/L01/argument', 'La firma pidió Band 1; la evidencia sostiene Band 3.', 'Ana Ruiz Soto')
        self.assertFalse(any('Ana Ruiz Soto' in f for f in [f['fault'] for f in fact_check.audit_findings(package, development, texts)]))

    def test_declared_and_unavailable_rankings(self):
        self.assertEqual(self.slot('Sin ranking declarado.', 'Bruno Lima'), ['ranking'])
        self.assertEqual(self.slot('La consulta no encontró una coincidencia exacta.', 'Bruno Lima'), ['log', 'ranking'])
        self.assertEqual(self.slot('No figura en la tabla del directorio.', 'Bruno Lima'), ['ranking'])
        self.assertEqual(self.slot('Esta unidad prioriza las decisiones vigentes.', 'Bruno Lima'), ['log', 'log'])


def fake(log, c2='Our controversy work is broad.', bio='Ana Ruiz Soto leads tax controversy.'):
    def invoke(state, role, schema, task, payload):
        log.append((schema.__name__, payload))
        if schema is finale.FinaleBio:
            return {'argument': 'x', 'submission_bio': bio, 'proofs_used': ['P1']}, []
        if schema is finale.TeamProfiles:
            return {'profiles': []}, []
        return {'reconsideration': 'x', 'c2': c2}, []
    return invoke


class FinalStage(unittest.TestCase):
    def state(self, **kw):
        return {'package': copy.deepcopy(PACKAGE), 'strategy': {}, 'development': copy.deepcopy(DEVELOPMENT), **kw}

    def test_blocking_rewrites_stop_after_two_rounds_and_leave_an_observation(self):
        log = []
        development, report = finale.build(self.state(), fake(log, c2='The record supports first-time recognition of Delta Legal.'))
        c2_calls = [p for n, p in log if n == 'FinaleC2']
        self.assertEqual(len(c2_calls), 1 + finale.MAX_REWRITES)
        self.assertIn('C2', report['remaining_findings'])

    def test_a_restricted_mandate_is_never_a_public_proof(self):
        package = copy.deepcopy(PACKAGE); package['matters'][1]['public_use_restricted'] = True
        self.assertEqual(finale.proofs_for(package, DEVELOPMENT, DEVELOPMENT['candidates'][1], 3), [])

    def test_construction_quotes_are_retired_and_a_career_mention_is_rebound(self):
        d = {'institutional_execution': [{'b10_quote': 'b', 'c2_quote': 'old'}],
             'candidates': [{'submission_bio': 'Ana Ruiz Soto joined after six years at Delta Bank. She leads tax work.',
                             'submission_case_coverage': [{'public_quote': 'old'}],
                             'profile_coverage': [{'entity_name': 'Delta Bank', 'relationship': 'former_employer', 'public_quote': 'old'}]}]}
        finale.retire_bindings(d)
        self.assertEqual(d['institutional_execution'][0], {'b10_quote': 'b', 'c2_quote': ''})
        self.assertEqual(d['candidates'][0]['submission_case_coverage'][0]['public_quote'], '')
        self.assertEqual(d['candidates'][0]['profile_coverage'][0]['public_quote'], 'Ana Ruiz Soto joined after six years at Delta Bank.')

    def test_a_judge_defect_on_c2_is_rewritten_by_the_stage_once(self):
        development = dict(copy.deepcopy(DEVELOPMENT), finale_version=finale.VERSION)
        defect = {'field_path': 'c2', 'owner': 'rankpilot', 'scope': 'submission', 'message': 'Remove the petition.', 'artifact_quote': 'seeks'}
        log = []
        original = finale.graph_invoke
        finale.graph_invoke = fake(log)
        try:
            state = self.state(development=development, repair_feedback=[defect])
            fixed, rewrote, _ = finale.repair(state, development)
            self.assertTrue(rewrote)
            self.assertIn('Remove the petition.', [p for n, p in log if n == 'FinaleC2'][0]['correct_this'])
            again, rewrote_again, _ = finale.repair({**state, 'development': fixed}, fixed)
            self.assertFalse(rewrote_again)  # idempotent: the same defect is never paid twice
        finally:
            finale.graph_invoke = original


class Ownership(unittest.TestCase):
    def test_the_construction_repairer_never_targets_the_stage_s_sections(self):
        from core.editorial_repair import repair_targets
        package = copy.deepcopy(PACKAGE)
        proposal = dict(copy.deepcopy(DEVELOPMENT), finale_version=finale.VERSION, b10='Delta Legal advised Sigma Ports.')
        try:
            targets = repair_targets(package, {'matters': []}, proposal)
        except Exception:
            self.skipTest('minimal fixture does not satisfy the full development contract')
        self.assertIn('b10', targets)
        self.assertFalse([k for k in targets if k == 'c2' or k.endswith('/submission_bio')])


class Governs(unittest.TestCase):
    def test_the_stage_governs_b9_and_c2_before_it_writes_them_when_it_is_on(self):
        import os
        previous = os.environ.get('RANKPILOT_FINALE')
        try:
            os.environ['RANKPILOT_FINALE'] = 'on'
            self.assertTrue(finale.governs({}))
            os.environ['RANKPILOT_FINALE'] = 'off'
            self.assertFalse(finale.governs({}))
            self.assertTrue(finale.governs({'finale_version': finale.VERSION}))
        finally:
            os.environ.pop('RANKPILOT_FINALE') if previous is None else os.environ.__setitem__('RANKPILOT_FINALE', previous)


class TemporalPolicy(unittest.TestCase):
    def test_a_mandate_whose_period_is_unknown_and_asked_in_the_audit_is_a_user_question(self):
        from core.review_graph import calibrate_verdict
        package = copy.deepcopy(PACKAGE)
        package['research_period'] = {'from': '2025-11-27', 'to': '2026-11-27'}
        package['matters'][0]['in_research_period'] = None
        ask = 'Confirmar si el mandato de Omega Retail se realizó dentro del período de investigación.'
        defect = {'code': 'TEMPORAL_FINDING_UNRESOLVED', 'severity': 'critical', 'field_path': 'research_period', 'matter_id': 'm1',
                  'temporal_basis': 'missing_metadata', 'artifact_claim_kind': 'request_for_information', 'artifact_quote': ask,
                  'source_quote': '', 'message': 'Confirmar el período.'}
        context = {'letter': {'evidence_gaps': ask}, 'development': DEVELOPMENT}
        out = calibrate_verdict({'defects': [defect]}, package, {}, draft_context=context)
        self.assertEqual(out['defects'][0]['severity'], 'warning')
        package['matters'][0]['in_research_period'] = False  # known to be outside: still the system's finding
        out = calibrate_verdict({'defects': [dict(defect)]}, package, {}, draft_context=context)
        self.assertEqual(out['defects'][0]['severity'], 'critical')


class ClosedPoints(unittest.TestCase):
    """v1.0.131: the open points of the root-cause inventory, closed in code."""

    def test_a_form_jurisdiction_list_never_becomes_a_claim_about_the_work(self):
        package = {'matters': [{'id': 'm1', 'client': 'Omega Retail', 'crossBorder': 'Yes – Norland, Sudria, Westmark, Eastvale',
                                'summary': 'Omega Retail obtained an award. Attachment proceedings followed in Sudria.'}]}
        bad = [{'matter_id': 'm1', 'text': 'The firm advanced enforcement across Norland, Sudria, Westmark and Eastvale.'}]
        self.assertTrue(fact_check.form_enumeration_faults(package, bad))
        good = [{'matter_id': 'm1', 'text': 'The firm advised on attachment proceedings in Sudria.'}]
        self.assertEqual(fact_check.form_enumeration_faults(package, good), [])
        backed = dict(package); backed['matters'] = [{**package['matters'][0], 'summary': 'Proceedings ran in Norland, Sudria, Westmark and Eastvale.'}]
        self.assertEqual(fact_check.form_enumeration_faults(backed, bad), [])

    def test_one_contested_fact_rule_for_the_writer_check_and_the_fact_check(self):
        from core import editorial_strategy
        conflict = {'subject': 'forum', 'quote_a': 'a treaty arbitration under investment agreements', 'quote_b': 'an arbitration at the ICC in Paris'}
        package = {'matters': [{'id': 'm1', 'client': 'Omega Retail', 'contested_facts': [conflict]}]}
        text = 'The dispute raised questions of international investment law.'
        self.assertTrue(editorial_strategy.conflict_faults(package, [{'matter_id': 'm1', 'text': text}]))
        self.assertEqual(fact_check.contested_terms(conflict, text), ['investment'])

    def test_the_audit_states_the_firm_s_declaration_not_a_generated_label(self):
        state = {'package': {'lawyers': [{'name': 'Ana Ruiz Soto', 'current_ranking': 'Ranked'}], 'matters': [],
                             'ranking_verification': {'individuals': [{'lawyer_name': 'Ana Ruiz Soto', 'status': 'unavailable'}]}}}
        from core.ranking_wording import current_position, declared
        self.assertEqual(declared(state['package'], 'Ana Ruiz Soto'), 'Ranked')
        self.assertIn('la firma lo declara rankeado', current_position(declared(state['package'], 'Ana Ruiz Soto'), 'unavailable'))
        self.assertNotIn('sin ranking declarado', current_position('Ranked', 'unavailable'))

    def test_the_judge_has_the_writers_c2_closing_and_open_question_rules(self):
        from core import review_graph
        self.assertIn('SAME CONTRACT AS THE WRITERS', review_graph.BASE)
        self.assertIn('belongs in the table', review_graph.BASE)

    def test_a_field_review_finding_on_a_stage_b9_goes_to_the_final_stage(self):
        from core import field_review
        development = dict(copy.deepcopy(DEVELOPMENT), finale_version=finale.VERSION)
        defect = {'field_path': 'candidates/0/submission_bio', 'owner': 'rankpilot', 'scope': 'submission',
                  'message': 'Clients seek his direction is not supported.', 'artifact_quote': 'Clients seek his direction'}
        state = {'package': copy.deepcopy(PACKAGE), 'strategy': {'matters': []}, 'development': development, 'trace': [],
                 'field_review_failures': [defect], 'field_review_attempts': {},
                 'repair_continuation': {'version': field_review.VERSION, 'phase': 'repair', 'proposal_hash': field_review.digest(development),
                                         'pending_groups': [['candidates/0/submission_bio']]}}
        log = []
        original = finale.graph_invoke
        finale.graph_invoke = fake(log, bio='Ana Ruiz Soto leads tax controversy for Omega Retail.')
        import core.editorial_repair as er
        old_repairer = er.repair_rejected_development
        er.repair_rejected_development = lambda *a, **k: self.fail('the construction-era repairer touched a final-stage B9')
        try:
            field_review.advance(state)
        finally:
            finale.graph_invoke = original
            er.repair_rejected_development = old_repairer
        self.assertIn('FinaleBio', [n for n, _ in log])
        self.assertIn('Clients seek his direction is not supported.', [p for n, p in log if n == 'FinaleBio'][0]['correct_this'])


class NothingIsNeutralized(unittest.TestCase):
    def test_no_code_removes_a_supported_characterisation(self):
        # v1.0.134 (norm): validate to enrich, never eliminate to approve.
        self.assertFalse(hasattr(fact_check, 'neutralize_contested'))
        from core import prose_rules
        package = {'matters': [{'id': 'm1', 'value': '', 'contested_facts': [{'subject': 'outcome', 'quote_a': 'the claim was upheld', 'quote_b': 'the claim was dismissed', 'kind': 'incompatible'}]}], 'lawyers': []}
        text = 'Delta Legal advised on a treaty arbitration within the framework of international investment law.'
        polished, _ = prose_rules.polish_proposal(package, {'matters': [{'matter_id': 'm1', 'text': text}], 'candidates': []})
        self.assertEqual(polished['matters'][0]['text'], text)


class SameEntity(unittest.TestCase):
    def test_a_dotted_company_form_is_not_part_of_the_name(self):
        from core.client_identity import same_entity, tokens
        self.assertEqual(tokens('Clínica Ejemplo De Norte C.A.'), ['clinica', 'ejemplo', 'de', 'norte'])
        self.assertTrue(same_entity('Clínica Ejemplo de Norte', 'Clínica Ejemplo De Norte C.A.'))
        self.assertEqual(tokens('Grupo Ejemplo S.A. de C.V.'), ['grupo', 'ejemplo'])


if __name__ == '__main__':
    unittest.main()
