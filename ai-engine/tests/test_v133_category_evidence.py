"""v1.0.133: a paraphrase in the internal category evidence never stops a case.

A real job was rejected four times for the same passage of an internal list that no document
prints, and ended as failed: since v1.0.131 that fault had no repairer. The answer is known in
code: a passage that is not literally the lawyer's own is not evidence. Synthetic names only.
"""
import copy
import unittest

from core import editorial_strategy
from core.editorial_development import bind_development
from core.personal_quality import PERSONAL_QUALITY_CONTRACT, personal_quality_errors, settle_category_evidence

LITERAL = 'Ana Ruiz Soto has advised regulated companies for twenty years.'
MANDATE = 'Ana Ruiz Soto led the appeal before the tax court.'
PARAPHRASE = 'Ana Ruiz Soto is a Senior Partner and one of the two identified department heads.'


def package():
    return {'practice_area': 'Tax',
            'lawyers': [{'name': 'Ana Ruiz Soto', 'role': 'Senior Partner', 'bio': LITERAL},
                        {'name': 'Bruno Lima', 'role': '', 'bio': 'Bruno Lima joined the team in 2024.'}],
            'matters': [{'id': 'm1', 'client': 'Delta Bank', 'leadPartner': 'Ana Ruiz Soto', 'summary': MANDATE,
                         'rawNotes': MANDATE, 'source_excerpt': MANDATE}]}


STRATEGY = {'matters': [{'matter_id': 'm1', 'disposition': 'core'}], 'hero_matter_id': 'm1'}


def assessment(stage, growth=()):
    return {'decision': 'supported', 'criterion': 'established_individual', 'career_stage_evidence': list(stage),
            'growth_evidence': list(growth), 'career_stage_assessment': 'Established.', 'alternative_category': 'Category pending',
            'alternative_comparison': 'The evidence supports the proposed category.', 'counterevidence': 'None in the sources.'}


def proposal(stage, growth=(), name='Ana Ruiz Soto', recommendation='present', category='Band 2'):
    return {'personal_quality_contract': PERSONAL_QUALITY_CONTRACT,
            'candidates': [{'name': name, 'recommendation': recommendation, 'suggested_ranking': category,
                            'submission_bio': 'Ana Ruiz Soto leads the tax practice.', 'supporting_matters': [],
                            'category_assessment': assessment(stage, growth)}]}


def settled(stage, growth=(), **kw):
    return settle_category_evidence(package(), STRATEGY, proposal(stage, growth, **kw))['candidates'][0]['category_assessment']


class Settle(unittest.TestCase):
    def test_a_paraphrase_is_removed_and_literal_passages_stay(self):
        result = settled([LITERAL, PARAPHRASE, MANDATE, 'Senior Partner'])
        self.assertEqual(result['career_stage_evidence'], [LITERAL, MANDATE, 'Senior Partner'])

    def test_growth_evidence_follows_the_same_rule(self):
        self.assertEqual(settled([LITERAL], [PARAPHRASE, MANDATE])['growth_evidence'], [MANDATE])

    def test_the_rest_of_the_assessment_and_the_candidate_are_untouched(self):
        before = proposal([LITERAL, PARAPHRASE])
        after = settle_category_evidence(package(), STRATEGY, copy.deepcopy(before))
        a, b = before['candidates'][0], after['candidates'][0]
        self.assertEqual({k: v for k, v in a.items() if k != 'category_assessment'}, {k: v for k, v in b.items() if k != 'category_assessment'})
        skip = ('career_stage_evidence', 'growth_evidence')
        self.assertEqual({k: v for k, v in a['category_assessment'].items() if k not in skip},
                         {k: v for k, v in b['category_assessment'].items() if k not in skip})

    def test_a_list_emptied_by_the_correction_keeps_the_title_of_the_profile(self):
        self.assertEqual(settled([PARAPHRASE])['career_stage_evidence'], ['Senior Partner'])

    def test_a_list_that_was_already_empty_is_left_empty(self):
        self.assertEqual(settled([])['career_stage_evidence'], [])

    def test_without_a_title_the_list_stays_empty(self):
        result = settled(['Bruno Lima is a rising associate.'], name='Bruno Lima', recommendation='develop', category='Category pending')
        self.assertEqual(result['career_stage_evidence'], [])

    def test_another_lawyers_passage_is_not_own_evidence(self):
        self.assertEqual(settled(['Bruno Lima joined the team in 2024.', LITERAL])['career_stage_evidence'], [LITERAL])

    def test_an_earlier_contract_is_not_touched(self):
        old = {**proposal([PARAPHRASE]), 'personal_quality_contract': 'earlier'}
        self.assertEqual(settle_category_evidence(package(), STRATEGY, copy.deepcopy(old)), old)


class Validation(unittest.TestCase):
    FAULT = 'evidencia propia literal'

    def test_the_fault_that_stopped_the_job_no_longer_reaches_validation(self):
        raw = proposal([LITERAL, PARAPHRASE])
        self.assertTrue(any(self.FAULT in e for e in personal_quality_errors(package(), STRATEGY, raw, final_stage=True)))
        bound = bind_development(package(), raw, STRATEGY)
        self.assertFalse(any(self.FAULT in e for e in personal_quality_errors(package(), STRATEGY, bound, final_stage=True)))

    def test_binding_without_the_strategy_changes_nothing(self):
        raw = proposal([LITERAL, PARAPHRASE])
        self.assertEqual(bind_development(package(), raw)['candidates'][0]['category_assessment']['career_stage_evidence'], [LITERAL, PARAPHRASE])

    def test_the_validator_accepts_exactly_what_the_correction_keeps(self):
        for stage in ([LITERAL], [MANDATE], ['Senior Partner'], [LITERAL, MANDATE, PARAPHRASE]):
            with self.subTest(stage=stage):
                bound = bind_development(package(), proposal(stage), STRATEGY)
                self.assertFalse(any(self.FAULT in e for e in personal_quality_errors(package(), STRATEGY, bound, final_stage=True)))


class CurrentPosition(unittest.TestCase):
    def test_a_category_set_to_the_current_position_is_a_supported_one(self):
        plan = {'candidates': [{'name': 'Ana Ruiz Soto', 'recommendation': 'present', 'suggested_ranking': 'Entry-band candidate',
                                'category_assessment': {**assessment([LITERAL]), 'decision': 'pending', 'criterion': 'pending'}}]}
        facts = {'lawyers': [{'name': 'Ana Ruiz Soto', 'current_ranking': 'Ranked'}],
                 'ranking_verification': {'individuals': [{'lawyer_name': 'Ana Ruiz Soto', 'status': 'verified_match', 'observed_band': 'Band 2'}]}}
        decided = editorial_strategy.apply_candidacy(plan, facts)['candidates'][0]
        self.assertEqual(decided['suggested_ranking'], 'Band 2')
        self.assertEqual((decided['category_assessment']['decision'], decided['category_assessment']['criterion']), ('supported', 'established_individual'))
        self.assertEqual(decided['category_assessment']['career_stage_evidence'], [LITERAL])


if __name__ == '__main__':
    unittest.main()
