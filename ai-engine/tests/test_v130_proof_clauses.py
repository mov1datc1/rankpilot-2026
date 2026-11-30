"""v1.0.130: the plan decides each lawyer's proof of each mandate; B9 and C2 cite it.

The v1.0.129 probes showed B9 re-telling the matters whatever surface rule it was
given (team as subject, then long sentences, then subordinate clauses), because it
received each matter's full narrative. These tests pin the new input contract.
"""
import copy
import unittest

from core import editorial_strategy as es

CLAUSE = 'led the constitutional challenge that preserved the client\'s non-financial services'


class ProofClauseSelection(unittest.TestCase):
    def test_a_usable_clause_is_kept_and_a_weak_one_falls_back_to_the_record(self):
        candidate = {'name': 'Ana Ruiz Soto', 'supporting_matters': [
            {'matter_id': 'm1', 'proof_clause': CLAUSE},
            {'matter_id': 'm2', 'proof_clause': ''},
            {'matter_id': 'm3', 'proof_clause': ' '.join(['word'] * (es.PROOF_LIMIT + 1))},
            {'matter_id': 'm4', 'proof_clause': 'was part of the team that obtained the permits'},
            {'matter_id': 'm1', 'proof_clause': 'a second clause for the same mandate'}]}
        self.assertEqual(es.proof_clauses(candidate), {'m1': CLAUSE, 'm4': 'was part of the team that obtained the permits'})
        self.assertEqual(es.proof_clauses(candidate, eligible={'m4'}), {'m4': 'was part of the team that obtained the permits'})
        self.assertEqual(es.proof_clauses({'name': 'x', 'supporting_matters': [{'matter_id': 'm1', 'personal_role': 'Lead'}]}), {})

    def test_the_record_keeps_identity_roles_stage_and_restrictions_but_not_the_narrative(self):
        matter = {'id': 'm1', 'client': 'Delta Bank', 'leadPartner': 'Ana Ruiz Soto', 'teamMembers': 'Bruno Lima',
                  'completionDate': 'Ongoing', 'value': 'Confidential', 'publish_status': 'publishable',
                  'confidentialityEvidence': {'basis': 'matter_field_or_heading'},
                  'summary': 'The team prepared expert testimony on the autonomy of state entities.',
                  'rawNotes': 'Long notes.', 'source_excerpt': 'D1 Name of client ...', 'otherInfo': 'More.'}
        record = es.proof_record(matter, CLAUSE)
        for key in ('summary', 'rawNotes', 'source_excerpt', 'otherInfo'):
            self.assertNotIn(key, record)
        for key in ('id', 'client', 'leadPartner', 'teamMembers', 'completionDate', 'value', 'publish_status', 'confidentialityEvidence'):
            self.assertEqual(record[key], matter[key])
        self.assertEqual(record['proof_clause'], CLAUSE)
        self.assertIn('summary', matter)  # the register itself is untouched

    def test_c2_receives_only_the_presented_lawyers_proofs(self):
        candidates = [{'name': 'Ana Ruiz Soto', 'recommendation': 'present', 'supporting_matters': [{'matter_id': 'm1', 'proof_clause': CLAUSE}]},
                      {'name': 'Carla Vega', 'recommendation': 'develop', 'supporting_matters': [{'matter_id': 'm2', 'proof_clause': CLAUSE}]},
                      {'name': 'Bruno Lima', 'recommendation': 'present', 'supporting_matters': [{'matter_id': 'm3'}]}]
        self.assertEqual(es.presented_proofs(candidates), {'Ana Ruiz Soto': [{'matter_id': 'm1', 'proof_clause': CLAUSE}]})


class ProofsAreSharedDecisions(unittest.TestCase):
    def test_an_entry_without_a_clause_serialises_as_before(self):
        from core.editorial_development import SupportingMatter
        plain = {'matter_id': 'm', 'personal_role': 'Lead', 'source_quote': 'q'}
        self.assertEqual(SupportingMatter.model_validate(plain).model_dump(), plain)
        self.assertEqual(SupportingMatter.model_validate({**plain, 'proof_clause': CLAUSE}).model_dump()['proof_clause'], CLAUSE)

    def test_a_repair_keeps_the_plan_clauses_and_cannot_add_one(self):
        current = {'name': 'Ana Ruiz Soto', 'supporting_matters': [
            {'matter_id': 'm1', 'personal_role': 'Lead', 'source_quote': 'q1', 'proof_clause': CLAUSE},
            {'matter_id': 'm2', 'personal_role': 'Team', 'source_quote': 'q2'}]}
        repaired = {'name': 'Ana Ruiz Soto', 'submission_bio': 'New text.', 'supporting_matters': [
            {'matter_id': 'm1', 'personal_role': 'Lead', 'source_quote': 'q1'},
            {'matter_id': 'm2', 'personal_role': 'Team', 'source_quote': 'q2', 'proof_clause': 'invented by the repair'}]}
        kept = es.keep_proofs(repaired, current)
        self.assertEqual(kept['supporting_matters'], current['supporting_matters'])
        self.assertEqual(kept['submission_bio'], 'New text.')
        self.assertNotIn('proof_clause', repaired['supporting_matters'][0])  # input untouched
        self.assertEqual(es.keep_proofs({'name': 'x'}, current), {'name': 'x'})

    def test_a_biography_repair_that_omits_the_clause_is_not_rejected(self):
        from core.editorial_repair import apply_corrections
        from test_editorial_construction import ConstructionTests
        _, v = ConstructionTests().fixture()
        v = copy.deepcopy(v)
        v['candidates'][0]['supporting_matters'][0]['proof_clause'] = CLAUSE
        target = {'current_value': copy.deepcopy(v['candidates'][0]), 'mutable_fields': ['submission_bio']}
        fixed = copy.deepcopy(v['candidates'][0])
        fixed['supporting_matters'][0].pop('proof_clause')
        fixed['submission_bio'] = fixed['submission_bio'] + ' She also leads the team.'
        result = apply_corrections(v, {'candidates/0': target}, {'corrections': [{'path': 'candidates/0', 'value': fixed, 'reason': 'Bio.'}]})
        self.assertEqual(result['candidates'][0]['supporting_matters'][0]['proof_clause'], CLAUSE)


class PlanAndWriters(unittest.TestCase):
    def test_the_plan_asks_for_the_clause_and_its_schema_carries_it(self):
        from core.editorial_construction import PLAN_TASK
        from core.editorial_development import SupportingMatter
        self.assertIn(es.PROOF_CLAUSES, PLAN_TASK)
        self.assertIn('proof_clause', SupportingMatter.model_fields)
        self.assertEqual(SupportingMatter(matter_id='m', personal_role='Lead', source_quote='q').proof_clause, '')

    def _run(self, clause):
        from core.editorial_construction import advance
        from test_editorial_construction import ConstructionTests
        case = ConstructionTests(); state, v = case.fixture(); calls = []
        v = copy.deepcopy(v)
        support = v['candidates'][0]['supporting_matters'][0]
        support['proof_clause'] = clause
        result = advance(state, case.provider(v, calls))
        return state, v, calls, result, support['matter_id']

    def test_b9_receives_the_clause_instead_of_the_narrative_and_c2_receives_the_proofs(self):
        state, v, calls, result, mid = self._run(CLAUSE)
        self.assertTrue(result['development_validated'], result['errors'])
        bio = next(p for name, p in calls if name == 'OwnedBiography')
        own = next(m for m in bio['package']['matters'] if m['id'] == mid)
        self.assertEqual(own['proof_clause'], CLAUSE)
        self.assertFalse(set(es.NARRATIVE_KEYS) & set(own))
        # The plan's own clause is kept; the mandates it left out were completed by one small call.
        self.assertEqual(bio['proof_clauses'][mid], CLAUSE)
        self.assertEqual([name for name, _ in calls].count('ProofCompletion'), 1)
        completion = next(p for name, p in calls if name == 'ProofCompletion')
        self.assertNotIn(mid, {v['matter_id'] for v in completion['missing'].values()})
        self.assertEqual(set(bio['proof_clauses']) - {mid}, {v['matter_id'] for v in completion['missing'].values()})
        self.assertFalse(bio['mandate_results'])
        original = next(m for m in state['package']['matters'] if m['id'] == mid)
        self.assertTrue(any(k in original for k in ('summary', 'rawNotes', 'source_excerpt')))  # the case itself keeps it
        institutional = next(p for name, p in calls if name == 'InstitutionalProse')
        self.assertEqual(v['candidates'][0]['recommendation'], 'present')
        self.assertEqual(institutional['proof_clauses'][v['candidates'][0]['name']][0]['proof_clause'], CLAUSE)

    def test_a_failed_completion_never_stops_the_case_and_is_not_bought_twice(self):
        from core.editorial_construction import advance
        from test_editorial_construction import ConstructionTests
        case = ConstructionTests(); state, v = case.fixture(); calls = []
        v = copy.deepcopy(v); mid = v['candidates'][0]['supporting_matters'][0]['matter_id']
        v['candidates'][0]['supporting_matters'][0]['proof_clause'] = CLAUSE
        inner = case.provider(v, calls)
        def invoke(st, role, schema, instruction, payload):
            value, trace = inner(st, role, schema, instruction, payload)
            return ({'proofs': [{'key': 'P99', 'proof_clause': 'x'}]} if schema.__name__ == 'ProofCompletion' else value), trace
        result = advance(state, invoke)
        self.assertTrue(result['development_validated'], result['errors'])
        self.assertEqual([name for name, _ in calls].count('ProofCompletion'), 1)
        bio = next(p for name, p in calls if name == 'OwnedBiography')
        self.assertEqual(bio['proof_clauses'], {mid: CLAUSE})  # the rest reach B9 with their full record

    def test_completion_targets_only_named_mandates_and_drops_unusable_answers(self):
        package = {'matters': [{'id': 'm1', 'leadPartner': 'Ana Ruiz Soto'}, {'id': 'm2', 'teamMembers': 'Ana Ruiz Soto, Bruno Lima'},
                               {'id': 'm3', 'leadPartner': 'Carla Vega'}, {'id': 'm4', 'leadPartner': 'Ana Ruiz Soto'}]}
        strategy = {'matters': [{'matter_id': 'm1', 'disposition': 'core'}, {'matter_id': 'm2', 'disposition': 'reserve'},
                                {'matter_id': 'm3', 'disposition': 'core'}, {'matter_id': 'm4', 'disposition': 'excluded'}]}
        candidates = [{'name': 'Bruno Lima', 'recommendation': 'develop', 'supporting_matters': []},
                      {'name': 'Ana Ruiz Soto', 'recommendation': 'present', 'supporting_matters': [{'matter_id': 'm1', 'proof_clause': CLAUSE}]}]
        missing = es.missing_proofs(package, strategy, candidates)
        self.assertEqual([(v['lawyer'], v['matter_id'], v['role']) for v in missing.values()],
                         [('Ana Ruiz Soto', 'm2', 'named in the record, not as lead'), ('Bruno Lima', 'm2', 'named in the record, not as lead')])
        done = es.completed_proofs(missing, [{'key': 'P01', 'proof_clause': 'was part of the team that obtained the permits'},
                                             {'key': 'P02', 'proof_clause': ' '.join(['w'] * 40)}, {'key': 'P77', 'proof_clause': 'x'}])
        self.assertEqual(done, {'Ana Ruiz Soto': {'m2': 'was part of the team that obtained the permits'}})
        self.assertEqual(es.missing_proofs(package, strategy, candidates, done), {'P01': missing['P02']})

    def test_a_b9_at_argument_length_is_developed(self):
        from core.biography_depth import settle_depth
        limited = {'decision': 'source_limited', 'source_limitation': 'Thin.', 'information_to_add': 'More.'}
        long_bio = {'submission_bio': ' '.join(['word'] * 215), 'biography_depth': limited}
        settled, changed = settle_depth(long_bio)
        self.assertTrue(changed)
        self.assertEqual(settled['biography_depth'], {'decision': 'developed', 'source_limitation': '', 'information_to_add': ''})
        short_bio = {'submission_bio': ' '.join(['word'] * 125), 'biography_depth': limited}
        self.assertEqual(settle_depth(short_bio), (short_bio, False))

    def test_without_a_clause_b9_reads_the_complete_record_as_before(self):
        state, v, calls, result, mid = self._run('')
        self.assertTrue(result['development_validated'], result['errors'])
        self.assertNotIn('ProofCompletion', [name for name, _ in calls])  # a pre-v1.0.130 plan is not completed
        bio = next(p for name, p in calls if name == 'OwnedBiography')
        self.assertNotIn('proof_clauses', bio)
        original = next(m for m in state['package']['matters'] if m['id'] == mid)
        self.assertEqual(next(m for m in bio['package']['matters'] if m['id'] == mid), original)


if __name__ == '__main__':
    unittest.main()
