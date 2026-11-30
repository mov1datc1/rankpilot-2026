"""v1.0.131: the shared-decision Audit has one required slot per additional matter leader."""
import unittest

from core import audit_decisions
from core.review_graph import Letter

STATE = {
    'package': {'lawyers': [{'name': 'Ana Ruiz Soto'}],
                'matters': [{'id': 'm1', 'client': 'Carla Vega Foods', 'leadPartner': 'Ana Ruiz Soto, Bruno Lima',
                             'summary': 'Ana Ruiz Soto and Bruno Lima led the restructuring of Carla Vega Foods.'}]},
    'strategy': {'matters': [{'matter_id': 'm1', 'disposition': 'core'}]},
    'development': {'construction_contract': 'editorial-construction-v1',
                    'candidates': [{'name': 'Ana Ruiz Soto', 'recommendation': 'present', 'suggested_ranking': 'Band 3'}]},
}


class AuditLeaders(unittest.TestCase):
    def test_an_additional_leader_has_a_required_slot_and_is_rendered(self):
        schema = audit_decisions.letter_contract(STATE, Letter)
        fields = schema.model_fields['leadership'].annotation.model_fields
        self.assertEqual(sorted(fields), ['A01', 'L01'])
        self.assertIn('Bruno Lima', fields['A01'].description)
        letter = audit_decisions.project_letter(STATE, {'leadership': {'L01': 'Ana leads the practice.', 'A01': 'Bruno Lima led the restructuring; not nominated now.'}})
        self.assertIn('Otros líderes de asunto evaluados internamente:\n— Bruno Lima (Carla Vega Foods): Bruno Lima led the restructuring', letter['leadership'])

    def test_without_additional_leaders_the_audit_is_unchanged(self):
        state = {**STATE, 'package': {**STATE['package'], 'matters': [{**STATE['package']['matters'][0], 'leadPartner': 'Ana Ruiz Soto'}]}}
        fields = audit_decisions.letter_contract(state, Letter).model_fields['leadership'].annotation.model_fields
        self.assertEqual(list(fields), ['L01'])
        self.assertNotIn('Otros líderes', audit_decisions.project_letter(state, {'leadership': {'L01': 'x'}})['leadership'])


if __name__ == '__main__':
    unittest.main()
