"""v1.0.131: B9 and C2 written last, from the finished case, with one job and a small input."""
import unittest

from core import finale

PACKAGE = {
    'firm_name': 'Delta Legal', 'practice_area': 'Tax', 'directory': 'Chambers',
    'c2_source': 'We consider the coverage broadly accurate, but it does not reflect our controversy work.',
    'filing_details': {'heads': [{'name': 'Ana Ruiz Soto'}]},
    'lawyers': [{'name': 'Ana Ruiz Soto', 'role': 'Partner', 'bio': 'Ana leads tax controversy and advised Delta Bank on audits.'},
                {'name': 'Bruno Lima', 'role': 'Associate', 'bio': 'Bruno works on tax audits.'}],
    'matters': [
        {'id': 'm1', 'client': 'Delta Bank', 'publication_route': 'E', 'resolved_publication_status': 'confidential',
         'summary': 'Delta Bank faced an assessment of USD 4.5 million.', 'value': 'USD 4.5 million'},
        {'id': 'm2', 'client': 'Carla Vega Foods', 'publication_route': 'D', 'resolved_publication_status': 'publishable',
         'summary': 'Carla Vega Foods restructured its group.'},
        {'id': 'm3', 'client': 'Omega Retail', 'publication_route': 'D', 'resolved_publication_status': 'publishable',
         'summary': 'Omega Retail obtained a refund.'},
        {'id': 'm4', 'client': 'Sigma Ports', 'publication_route': 'D', 'resolved_publication_status': 'publishable',
         'summary': 'Sigma Ports won an appeal.'},
    ],
}
DEVELOPMENT = {
    'b10': 'Delta Legal is known for tax controversy.', 'c2': 'old c2',
    'matters': [{'matter_id': 'm1', 'text': 'Delta Bank faced an assessment of USD 4.5 million. The audit closed.', 'completion_status': 'Closed.'},
                {'matter_id': 'm2', 'text': 'Carla Vega Foods restructured its group. Done.', 'completion_status': 'Completed.'},
                {'matter_id': 'm3', 'text': 'Omega Retail obtained a refund.', 'completion_status': 'Refund obtained.'},
                {'matter_id': 'm4', 'text': 'Sigma Ports won an appeal.', 'completion_status': 'Appeal won.'}],
    'candidates': [
        {'name': 'Ana Ruiz Soto', 'recommendation': 'present', 'suggested_ranking': 'Band 3',
         'why_candidate': 'Leads audits for Delta Bank.', 'submission_bio': 'old',
         'supporting_matters': [{'matter_id': 'm2', 'personal_role': 'Team member'},
                                {'matter_id': 'm1', 'personal_role': 'Lead partner'},
                                {'matter_id': 'm3', 'personal_role': 'Lead partner', 'proof_clause': 'led the refund claim, which obtained the refund'},
                                {'matter_id': 'm4', 'personal_role': 'Lead partner'}]},
        {'name': 'Bruno Lima', 'recommendation': 'develop', 'submission_bio': 'old',
         'supporting_matters': [{'matter_id': 'm1', 'personal_role': 'Team member'}]},
    ],
}


def fake(log):
    def invoke(state, role, schema, task, payload):
        log.append((schema.__name__, payload))
        if schema is finale.FinaleBio:
            return {'argument': 'Ana runs the hardest audits.', 'submission_bio': 'Ana Ruiz Soto heads the practice.', 'proofs_used': ['P1']}, []
        if schema is finale.TeamProfiles:
            return {'profiles': [{'name': p['lawyer']['name'], 'submission_bio': 'Bruno Lima is an associate.'} for p in payload['lawyers']]}, []
        if issubclass(schema, finale.FinaleC2):
            return {'reconsideration': 'Controversy work.', 'c2': 'The coverage does not reflect our controversy work.'}, []
        raise AssertionError('no other call')
    return invoke


class Finale(unittest.TestCase):
    def state(self):
        import copy
        return {'package': copy.deepcopy(PACKAGE), 'strategy': {'matters': [{'matter_id': 'm1', 'disposition': 'core'}]},
                'development': copy.deepcopy(DEVELOPMENT)}

    def test_led_mandates_come_first_and_at_most_three(self):
        proofs = finale.proofs_for(PACKAGE, DEVELOPMENT, DEVELOPMENT['candidates'][0], finale.PRESENTED_PROOFS)
        self.assertEqual([p['matter_id'] for p in proofs], ['m1', 'm3', 'm4'])
        self.assertTrue(all(p['lead'] for p in proofs))
        self.assertEqual(proofs[1]['proof'], 'led the refund claim, which obtained the refund')

    def test_confidential_names_and_figures_never_reach_the_writers(self):
        log = []
        finale.build(self.state(), fake(log))
        for name, payload in log:
            text = str(payload)
            self.assertNotIn('Delta Bank', text, name)
            self.assertNotIn('4.5 million', text, name)
        self.assertIn('Carla Vega Foods', str(log))  # a publishable client keeps its name

    def test_one_call_per_presented_b9_one_for_the_team_one_c2_and_no_model_check(self):
        log = []
        development, report = finale.build(self.state(), fake(log))
        self.assertEqual(sorted(n for n, _ in log[:2]), ['FinaleBio', 'TeamProfiles'])  # written together
        self.assertEqual([n for n, _ in log[2:]], ['FinaleC2'])  # after the B9s
        self.assertEqual(report['rewrites'], [])
        self.assertEqual(development['candidates'][1]['submission_bio'], 'Bruno Lima is an associate.')
        self.assertEqual(development['c2'], 'The coverage does not reflect our controversy work.')
        self.assertEqual(development['finale_version'], finale.VERSION)

    def test_c2_and_b9_receive_what_is_already_said(self):
        log = []
        finale.build(self.state(), fake(log))
        c2 = next(p for n, p in log if n == 'FinaleC2')
        self.assertEqual(c2['already_said']['b10'], DEVELOPMENT['b10'])
        self.assertIn('Ana Ruiz Soto', c2['already_said']['b9'])
        bio = next(p for n, p in log if n == 'FinaleBio')
        self.assertEqual(bio['already_said']['b10'], DEVELOPMENT['b10'])

    def test_only_a_code_finding_buys_one_rewrite(self):
        log = []
        def invoke(state, role, schema, task, payload):
            value, trace = fake(log)(state, role, schema, task, payload)
            if issubclass(schema, finale.FinaleC2) and 'correct_this' not in payload:
                value = {**value, 'c2': 'Our work is broad.\n\nIt supports a move up one band.'}
            return value, trace
        development, report = finale.build(self.state(), invoke)
        self.assertEqual(report['rewrites'], ['C2'])
        self.assertIn('movement', [p for n, p in log if n == 'FinaleC2'][-1]['correct_this'])
        self.assertEqual(development['c2'], 'The coverage does not reflect our controversy work.')

    def test_a_b9_that_narrates_its_argument_and_a_c2_that_asks_to_move_up_are_found_in_code(self):
        development = {**DEVELOPMENT, 'c2': 'Our work is broad.\n\nIt supports a move up one band.',
                       'candidates': [{**DEVELOPMENT['candidates'][0], 'submission_bio': 'Her individual case rests on two audits.'}, DEVELOPMENT['candidates'][1]]}
        found = finale.code_findings(PACKAGE, {}, development)
        self.assertIn('B9:Ana Ruiz Soto', found)
        self.assertIn('C2', found)

    def test_the_firms_own_sentences_about_a_lawyer_reach_their_b9(self):
        package = {**PACKAGE, 'b10_source': 'Ana Ruiz Soto sets the strategy. Bruno handles filings. Ruiz Soto is the main contact.'}
        self.assertEqual(finale.firm_describes(package, 'Ana Ruiz Soto'), ['Ana Ruiz Soto sets the strategy.', 'Ruiz Soto is the main contact.'])

    def test_a_c2_petition_is_found_in_code(self):
        found = finale.code_findings(PACKAGE, {}, {**DEVELOPMENT, 'c2': 'Our work is broad.\n\nWe respectfully request that the firm be ranked in Band 1.'})
        self.assertIn('C2', found)

    def test_a_c2_that_names_its_current_band_or_asks_to_reconsider_it_is_found(self):
        for c2 in ('Our team is integrated.\n\nThis capability supports reconsideration of Delta Legal’s current Band 4 position.',):
            self.assertIn('C2', finale.code_findings(PACKAGE, {}, {**DEVELOPMENT, 'c2': c2}), c2)
        # v1.0.131 final run: naming the lawyers the firm presents, with their category stated once in the
        # closing, is what the C2 contract asks for; the check must never contradict the task.
        self.assertNotIn('C2', finale.code_findings(PACKAGE, {}, {**DEVELOPMENT, 'c2': 'Our team is integrated.\n\nAna Ruiz Soto and Bruno Lima are each presented as Entry-band candidates.'}))
        self.assertNotIn('C2', finale.code_findings(PACKAGE, {}, {**DEVELOPMENT, 'c2': 'We ask the researchers to reconsider how the coverage describes our controversy work.'}))
        # A positioning stated as the conclusion of the evidence is not a petition (v1.0.125).
        self.assertNotIn('C2', finale.code_findings(PACKAGE, {}, {**DEVELOPMENT, 'c2': 'Our controversy work is broad.\n\nThe breadth and results of this work are those of a Band 1 practice.'}))

    def test_the_b9_never_infers_client_behaviour_from_a_role(self):
        # v1.0.131 final run: "Clients seek his strategic direction" cost four field-review cycles.
        self.assertIn('Never\n   infer client behaviour', finale.B9_TASK)

    def test_proof_labels_never_reach_the_submission(self):
        def invoke(state, role, schema, task, payload):
            value, trace = fake([])(state, role, schema, task, payload)
            if schema is finale.FinaleBio:
                value = {**value, 'submission_bio': 'Ana Ruiz Soto led the refund claim (P3). She won the appeal (P1, P2).'}
            return value, trace
        development, _ = finale.build(self.state(), invoke)
        self.assertEqual(development['candidates'][0]['submission_bio'], 'Ana Ruiz Soto led the refund claim. She won the appeal.')

    def test_an_unverified_table_is_never_given_to_c2_as_a_fact(self):
        log = []
        state = self.state(); state['package']['ranking_verification'] = {'status': 'unavailable'}
        finale.build(state, fake(log))
        self.assertFalse(next(p for n, p in log if n == 'FinaleC2')['coverage_verified'])
        self.assertIn('coverage_verified is false', finale.C2_TASK)
        state = self.state(); state['package']['ranking_verification'] = {'status': 'verified_match'}
        log = []; finale.build(state, fake(log))
        self.assertTrue(next(p for n, p in log if n == 'FinaleC2')['coverage_verified'])

    def test_the_final_c2_passes_the_construction_prose_rules_and_a_recognition_petition_buys_a_rewrite(self):
        # v1.0.131 full run: the final C2 skipped prose_rules and "first-time recognition" came back.
        log = []
        def invoke(state, role, schema, task, payload):
            value, trace = fake(log)(state, role, schema, task, payload)
            if issubclass(schema, finale.FinaleC2) and 'correct_this' not in payload:
                value = {**value, 'c2': 'Our controversy work is broad.\n\nTaken together, the record supports first-time recognition for the practice.'}
            if issubclass(schema, finale.FinaleC2) and 'correct_this' in payload:
                value = {**value, 'c2': 'Our controversy work is broad.\n\nIts first-time coverage should reflect the audits Ana Ruiz Soto leads.'}
            return value, trace
        development, report = finale.build(self.state(), invoke)
        self.assertEqual(report['rewrites'], ['C2'])
        self.assertIn('supports recognition for the practice', [p for n, p in log if n == 'FinaleC2'][-1]['correct_this'])
        self.assertNotIn('first-time', development['c2'])

    def test_a_recognition_petition_is_found_but_recognition_as_law_is_not(self):
        for c2 in ('The record supports recognition of the practice.', 'Delta Legal merits inclusion in the table.',
                   'Ana Ruiz Soto deserves individual recognition.', 'It supports first-time recognition of Delta Legal.'):
            self.assertIn('C2', finale.code_findings(PACKAGE, {}, {**DEVELOPMENT, 'c2': c2}), c2)
        for c2 in ('The ruling supports recognition of foreign judgments.', 'Ana Ruiz Soto obtained the recognition of a foreign arbitral award.'):
            self.assertNotIn('C2', finale.code_findings(PACKAGE, {}, {**DEVELOPMENT, 'c2': c2}), c2)

    def test_the_team_s_work_reaches_the_b9_and_a_b9_that_makes_the_lawyer_its_author_is_found(self):
        # v1.0.131 full run: "He leads the challenge ..., advancing legal-hierarchy arguments" when the
        # source said "Our team prepared the response" and "We argued that ...".
        package = {**PACKAGE, 'matters': [{**m, 'summary': m['summary'] + ' Our tax team prepared the objection. We argued that the assessment was time-barred.'}
                                          if m['id'] == 'm3' else m for m in PACKAGE['matters']]}
        proofs = finale.proofs_for(package, DEVELOPMENT, DEVELOPMENT['candidates'][0], finale.PRESENTED_PROOFS)
        m3 = next(p for p in proofs if p['matter_id'] == 'm3')
        self.assertEqual(m3['team_work'], ['Our tax team prepared the objection.', 'We argued that the assessment was time-barred.'])
        self.assertIn('team_work', finale.B9_TASK)
        candidate = {**DEVELOPMENT['candidates'][0], 'finale_proofs': [m3],
                     'submission_bio': 'Ana Ruiz Soto leads the refund claim of Omega Retail, arguing that the assessment was time-barred.'}
        found = finale.code_findings(package, {}, {**DEVELOPMENT, 'candidates': [candidate]})
        self.assertIn('the author of work the source attributes to the team', ' '.join(found['B9:Ana Ruiz Soto']))
        right = {**candidate, 'submission_bio': 'Ana Ruiz Soto leads the refund claim of Omega Retail, in which the team argued that the assessment was time-barred.'}
        self.assertNotIn('B9:Ana Ruiz Soto', finale.code_findings(package, {}, {**DEVELOPMENT, 'candidates': [right]}))
        # When the source makes the lawyer the author, the B9 may too.
        own = {**package, 'matters': [{**m, 'summary': m['summary'] + ' Ruiz Soto argued the appeal.'} if m['id'] == 'm3' else m for m in package['matters']]}
        self.assertNotIn('B9:Ana Ruiz Soto', finale.code_findings(own, {}, {**DEVELOPMENT, 'candidates': [candidate]}))


class Graph(unittest.TestCase):
    """The final stage inside the graph: writer node, review obligations, model per section."""

    def setUp(self):
        import os
        self.env = dict(os.environ)
        os.environ['RANKPILOT_FINALE'] = '1'

    def tearDown(self):
        import os
        os.environ.clear(); os.environ.update(self.env)

    def state(self, **extra):
        import copy
        return {'package': copy.deepcopy(PACKAGE), 'strategy': {'matters': [{'matter_id': m, 'disposition': 'core'} for m in ('m1', 'm2', 'm3', 'm4')]},
                'development': copy.deepcopy(DEVELOPMENT), 'trace': [{'role': 'development'}], **extra}

    def test_the_writer_node_writes_the_b9s_then_the_audit_then_c2(self):
        # v1.0.137: until then C2 was written before the Audit and could not follow it.
        from unittest import mock
        from core import review_graph
        seen = {}
        def audit(state):
            seen['bio'] = state['development']['candidates'][0]['submission_bio']
            seen['c2'] = state['development']['c2']
            return {'letter': {'leadership': 'ok', 'executive_assessment': 'El objetivo recomendado es Band 1.'},
                    'trace': list(state['trace']) + [{'role': 'writer'}], 'errors': []}
        def invoke(state, role, schema, task, payload):
            value, _ = fake([])(state, role, schema, task, payload)
            seen.setdefault('payloads', {})[schema.__name__] = payload
            return value, list(state.get('trace', [])) + [{'role': role, 'schema': schema.__name__}]
        with mock.patch.object(review_graph, 'writer', audit), mock.patch.object(finale, 'graph_invoke', invoke):
            result = review_graph.create_review_graph().invoke({**self.state(), 'operation': 'writer'})
        self.assertEqual(seen['bio'], 'Ana Ruiz Soto heads the practice.')  # the Audit reads the final B9s
        self.assertEqual(seen['c2'], 'old c2')                              # and C2 does not exist yet
        self.assertEqual(result['development']['finale_version'], finale.VERSION)
        self.assertEqual(result['development']['c2'], 'The coverage does not reflect our controversy work.')
        order = [t.get('schema') or t['role'] for t in result['trace'][1:]]
        self.assertEqual(order.count('FinaleBio'), 1)
        self.assertLess(order.index('FinaleBio'), order.index('writer'))
        self.assertEqual(order[-2:], ['writer', 'FinaleC2'])                # every call costed, C2 last
        self.assertEqual(seen['payloads']['FinaleC2']['audit']['verdict'], 'El objetivo recomendado es Band 1.')
        self.assertEqual(result['development']['c2_basis']['version'], finale.C2_VERSION)
        self.assertEqual(result['finale_report']['calls'][-1], 'C2')

    def test_on_by_default_switchable_off_and_never_on_a_letter_repair_or_twice(self):
        import os
        os.environ.pop('RANKPILOT_FINALE')
        self.assertTrue(finale.due(self.state()))
        self.assertFalse(finale.due(self.state(letter={'leadership': 'x'})))
        done = self.state(); done['development']['finale_version'] = finale.VERSION
        self.assertFalse(finale.due(done))
        os.environ['RANKPILOT_FINALE'] = 'off'
        self.assertFalse(finale.due(self.state()))

    def test_the_final_judge_checks_b9_and_c2_against_the_final_contract_not_the_inventory(self):
        from core.editorial_case import obligations
        state = self.state()
        development, _ = finale.build(state, fake([]))
        found = obligations(state['package'], state['strategy'], development)
        b9 = [o['id'] for o in found if o['field'].endswith('/submission_bio')]
        self.assertIn('finale:0:b9', b9)
        self.assertFalse([i for i in b9 if i.split(':')[0] in ('personal_case', 'depth', 'profile', 'candidate')], b9)
        self.assertEqual([o['id'] for o in found if o['field'] == 'c2'], ['finale:c2'])
        self.assertIn('finale:0:audit', [o['id'] for o in found if o['field'] == 'leadership'])
        self.assertIn('head:0:b9', b9)  # a confirmed department head is a fact, still checked

    def test_before_the_final_stage_the_field_review_skips_what_it_rewrites(self):
        import os
        self.assertTrue(finale.reviewed_later('candidates/0/submission_bio'))
        self.assertTrue(finale.reviewed_later('c2'))
        self.assertFalse(finale.reviewed_later('b10'))
        os.environ['RANKPILOT_FINALE'] = 'off'
        self.assertFalse(finale.reviewed_later('c2'))

    def test_a_section_can_be_routed_to_claude(self):
        import os
        from unittest import mock
        os.environ['RANKPILOT_FINALE_C2_MODEL'] = 'claude-sonnet-5-5'
        with mock.patch('utils.anthropic_role.invoke_claude', return_value=({'reconsideration': 'r', 'c2': 'c'}, [])) as claude, \
             mock.patch('core.review_graph.invoke_role', return_value=({}, [])) as openai:
            finale.graph_invoke({}, 'development', finale.FinaleC2, 'task', {})
            finale.graph_invoke({}, 'development', finale.FinaleBio, 'task', {})
        self.assertEqual(claude.call_args.args[-1], 'claude-sonnet-5-5')
        self.assertEqual(openai.call_count, 1)  # B9 stays on the graph's model

    def test_the_claude_call_sends_the_same_prompt_and_records_usage_and_cost(self):
        import sys, types
        from unittest import mock
        sent = {}
        class Stream:
            def __enter__(self): return self
            def __exit__(self, *a): return False
            def get_final_message(self):
                return types.SimpleNamespace(usage=types.SimpleNamespace(input_tokens=1000, output_tokens=500), model='claude-sonnet-5-5',
                                             stop_reason='end_turn', id='msg_1',
                                             content=[types.SimpleNamespace(type='text', text='{"reconsideration": "r", "c2": "c"}')])
        class Client:
            def __init__(self, **kw):
                self.beta = types.SimpleNamespace(messages=types.SimpleNamespace(stream=lambda **kw: sent.update(kw) or Stream()))
        fake_sdk = types.SimpleNamespace(Anthropic=Client)
        from utils.anthropic_role import invoke_claude
        with mock.patch.dict(sys.modules, {'anthropic': fake_sdk}):
            value, trace = invoke_claude({'trace': []}, 'development', finale.FinaleC2, 'TASK X', {'a': 1}, 'claude-sonnet-5-5')
        self.assertEqual(value, {'reconsideration': 'r', 'c2': 'c'})
        self.assertIn('TASK X', sent['system'])
        self.assertEqual(sent['output_config']['format']['type'], 'json_schema')
        self.assertEqual(trace[-1]['usage']['input_tokens'], 1000)
        self.assertAlmostEqual(trace[-1]['cost_usd'], 0.007)



class Validation(unittest.TestCase):
    """After the final stage, B9/C2 are validated against its contract, not the construction's quotes."""

    def test_the_c2_quote_of_the_construction_no_longer_binds_a_rewritten_c2(self):
        from core.editorial_execution import institutional_errors
        proposal = {'case_plan': {'institutional_arguments': [{}]}, 'b10': 'Delta Legal is known for tax controversy.',
                    'c2': 'The coverage does not reflect our controversy work.',
                    'institutional_execution': [{'argument_index': 0, 'b10_quote': 'Delta Legal is known for tax controversy.', 'c2_quote': 'an old C2 passage'}]}
        import os
        previous = os.environ.get('RANKPILOT_FINALE')
        os.environ['RANKPILOT_FINALE'] = 'off'  # the construction contract binds only without the stage
        try:
            self.assertTrue(any('c2_quote' in e for e in institutional_errors(proposal)))
        finally:
            os.environ.pop('RANKPILOT_FINALE') if previous is None else os.environ.__setitem__('RANKPILOT_FINALE', previous)
        self.assertEqual(institutional_errors({**proposal, 'finale_version': finale.VERSION}), [])
        broken = {**proposal, 'finale_version': finale.VERSION, 'institutional_execution': [{'argument_index': 0, 'b10_quote': 'gone', 'c2_quote': ''}]}
        self.assertTrue(any('b10_quote' in e for e in institutional_errors(broken)))  # B10 is still bound

    def test_final_stage_code_findings_are_release_errors(self):
        from core.editorial_development import development_errors
        development = {**DEVELOPMENT, 'finale_version': finale.VERSION, 'c2': 'Our work is broad.\n\nIt supports a move up one band.'}
        errors = development_errors(PACKAGE, {'matters': []}, development)
        self.assertTrue(any(e.startswith('Etapa final C2') for e in errors), errors)
        self.assertFalse([e for e in errors if e.startswith(('Perfil B9', 'Caso personal B9'))])


if __name__ == '__main__':
    unittest.main()
