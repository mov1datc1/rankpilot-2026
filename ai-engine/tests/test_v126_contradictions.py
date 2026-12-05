"""v1.0.126: contradictions between roles found across the real runs of several
practice areas (27 Nov). Synthetic names."""
import inspect
import unittest

from core import audit_construction as ac
from core import audit_decisions, editorial_construction as ec, fact_sheet, public_privacy
from core.editorial_development import MatterDraft


class ConfidentialValueHasOneRule(unittest.TestCase):
    def test_every_writer_has_the_same_rule_for_a_confidential_amount(self):
        # v1.0.134. The one rule is the norm's: never the figure, its range or its order of
        # magnitude; a qualitative characterisation is permitted. Until v1.0.133 ten statements
        # in six modules forbade "substantial", which the editorial owner allows.
        from core import fact_check, finale, norm
        bio = ec.bio_task()
        self.assertNotIn('a multi-million-dollar exposure', bio)
        self.assertIn('A non-monetary figure', bio)
        for text in (bio, ec.INSTITUTION_TASK, finale.BRIEF, inspect.getsource(public_privacy), inspect.getsource(fact_sheet), inspect.getsource(fact_check)):
            self.assertNotIn('no size at all', text)
            self.assertNotIn('never describe its size in words', text)
            self.assertNotIn('never give a size', text)
        self.assertIn('Turning a confidential figure into a qualitative argument is a\ncapability', norm.CONFIDENTIALITY)


class AuditHasRoomForThePeerContrasts(unittest.TestCase):
    # v1.0.136: each direct competitor has its own required slot in the competitive position;
    # the verdict no longer grows with them and the whole Audit still does.
    STATE = {'package': {}, 'ranking_verification': {'market_context': {'competitors': [
        {'name': 'Firm One', 'band': 'Band 3', 'comparison': 'entry band'}, {'name': 'Firm Two', 'band': 'Band 2', 'comparison': 'band above'}]},
        'profile_research': {'profiles': [
        {'subject': {'kind': 'competitor', 'name': 'Firm One'}, 'status': 'retrieved', 'commentary': 'Known for audits.'},
        {'subject': {'kind': 'competitor', 'name': 'Firm Two'}, 'status': 'retrieved', 'commentary': 'Known for M&A tax.'},
        {'subject': {'kind': 'competitor', 'name': 'Firm Three'}, 'status': 'retrieved', 'commentary': ''},
        {'subject': {'kind': 'firm', 'name': 'Our Firm'}, 'status': 'retrieved', 'commentary': 'Ours.'}]}}}

    def test_peers_with_commentary_raise_the_budget_and_the_cap(self):
        self.assertEqual(ac.peer_profiles(self.STATE), ['Firm One', 'Firm Two'])
        plan = {'peers': ac.peer_profiles(self.STATE)}
        self.assertEqual(ac.executive_words(plan), 220)
        slots = ac.contract.contrast_slots(self.STATE)
        self.assertEqual([(s['name'], s['band'], s['comparison']) for s in slots.values()],
                         [('Firm One', 'Band 3', 'banda de entrada'), ('Firm Two', 'Band 2', 'banda inmediatamente superior')])
        self.assertEqual(ac.word_limit(self.STATE), ac.WORD_LIMIT + 120)
        self.assertEqual(ac.word_limit({'package': {}}), ac.WORD_LIMIT)

    def test_writers_are_told_about_the_peer_allowance(self):
        self.assertIn('TWO ANALYSES, TWO QUESTIONS', ac.TASK)
        self.assertIn('benchmarks: one\nrequired slot per firm', ac.TASK)
        self.assertIn('Never reproduce a profile without drawing the conclusion', ac.TASK)
        self.assertIn('plus about 60\nwords for each retrieved peer profile', audit_decisions.WRITING_TASK)


class FirmStaysTheActor(unittest.TestCase):
    def test_matter_rules_keep_the_firm_as_actor(self):
        self.assertIn('never make the client its subject', MatterDraft.model_fields['text'].description)
        self.assertIn('never removes the firm as the actor of its work', ec.MATTER_TASK)


class FirmRequestedCategories(unittest.TestCase):
    PACKAGE = {'lawyers': [{'name': 'Ana María Ruiz Calvo'}, {'name': 'Bruno Soto Lima'}, {'name': 'Carla Inés Soto Vidal'}],
               'c2_source': 'Our practice is strong. In particular, we believe that Ms. Ana María Ruiz deserves to be recognised in Band 1, '
                            'and Carla Inés Soto should be highlighted as an associate to watch. Bruno Soto Lima is a Senior Statesperson.'}

    def test_requests_are_found_per_lawyer_and_descriptions_are_not_requests(self):
        found = fact_sheet.firm_requests(self.PACKAGE)
        self.assertIn('ana maria ruiz calvo', found)
        self.assertIn('carla ines soto vidal', found)
        self.assertNotIn('bruno soto lima', found)
        self.assertTrue(found['ana maria ruiz calvo'][0].startswith('In particular, we believe that Ms. Ana María Ruiz'))

    def test_the_audit_explains_a_different_decision(self):
        self.assertIn("the Audit's\nassessment of that person states what the firm asked for", fact_sheet.RULE)
        sheet = fact_sheet.build(self.PACKAGE, {}, None)
        by = {l['name']: l for l in sheet['lawyers']}
        self.assertIn('firm_request', by['Ana María Ruiz Calvo'])
        self.assertNotIn('firm_request', by['Bruno Soto Lima'])


class CurrentRankingIsEvidence(unittest.TestCase):
    def test_a_current_ranking_before_the_close_is_allowed(self):
        c2 = 'Ranked in Band 2, the practice leads complex audits.\n\nThe breadth of this work is that of a Band 1 practice.'
        self.assertEqual(ec.aspiration_faults({}, {'c2': c2}), [])


if __name__ == '__main__':
    unittest.main()
