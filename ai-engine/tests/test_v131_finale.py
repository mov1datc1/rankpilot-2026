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
        if schema is finale.FinaleC2:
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
        self.assertEqual([n for n, _ in log], ['FinaleBio', 'TeamProfiles', 'FinaleC2'])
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
            if schema is finale.FinaleC2 and 'correct_this' not in payload:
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
        for c2 in ('Our team is integrated.\n\nThis capability supports reconsideration of Delta Legal’s current Band 4 position.',
                   'Our team is integrated.\n\nThe firm sits in Tier 3 today.'):
            self.assertIn('C2', finale.code_findings(PACKAGE, {}, {**DEVELOPMENT, 'c2': c2}), c2)
        self.assertNotIn('C2', finale.code_findings(PACKAGE, {}, {**DEVELOPMENT, 'c2': 'We ask the researchers to reconsider how the coverage describes our controversy work.'}))

    def test_proof_labels_never_reach_the_submission(self):
        def invoke(state, role, schema, task, payload):
            value, trace = fake([])(state, role, schema, task, payload)
            if schema is finale.FinaleBio:
                value = {**value, 'submission_bio': 'Ana Ruiz Soto led the refund claim (P3). She won the appeal (P1, P2).'}
            return value, trace
        development, _ = finale.build(self.state(), invoke)
        self.assertEqual(development['candidates'][0]['submission_bio'], 'Ana Ruiz Soto led the refund claim. She won the appeal.')


if __name__ == '__main__':
    unittest.main()
